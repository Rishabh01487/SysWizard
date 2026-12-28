/**
 * AI Client — multi-provider chat completions wrapper.
 *
 * Provider chain (first configured wins):
 *   1. OpenRouter        — set OPENROUTER_API_KEY (optional OPENROUTER_MODEL)
 *   2. Custom endpoint   — set AI_BASE_URL + AI_API_KEY (OpenAI-compatible)
 *   3. z-ai SDK fallback — works with no configuration (sandbox default)
 *
 * OpenRouter is OpenAI-compatible: https://openrouter.ai/api/v1
 *
 * FREE models (no charge, verified against the live catalog):
 *   "openrouter/free"                    — auto-router across all free models
 *   "z-ai/glm-5.3:free"                  — 1M ctx, strong general model
 *   "nvidia/nemotron-3.5-lightning:free" — 1M ctx, fast
 *   "nvidia/nemotron-3-ultra-550b-a55b:free" — largest free MoE
 *   "google/gemma-4-31b-it:free"         — solid Google open model
 *
 * The default is a FALLBACK CHAIN of free models: if one is rate-limited
 * or briefly down, the next free model answers instead. Set
 * OPENROUTER_MODEL to pin a specific model (still with free fallbacks).
 */

interface ChatMessage {
  role: "system" | "user" | "assistant";
  content: string;
}

interface ChatCompletionOptions {
  model?: string;
  /** Explicit model chain — overrides `model` and the default free chain. */
  modelChain?: string[];
  messages: ChatMessage[];
  /** Chain-of-thought — only honored by providers that support it (z-ai). */
  thinking?: { type: "enabled" | "disabled" };
  temperature?: number;
  /** Upper bound on tokens (OpenRouter). */
  maxTokens?: number;
  /** Per-model / per-provider request timeout in ms (default 45s). A slow
   *  model yields to the next one in the chain instead of eating the whole
   *  serverless function window. */
  timeoutMs?: number;
  /** Total wall-clock budget across ALL fallback attempts (default 52s,
   *  capped 55s) — always answers before Vercel's 60s function kill. */
  budgetMs?: number;
  /** Race every model in the chain simultaneously; first valid answer
   *  wins. Free models are zero-cost, so a few extra requests buy latency:
   *  one healthy model is all it takes. (OpenRouter provider only.) */
  parallel?: boolean;
}

interface ChatCompletionResponse {
  choices: Array<{
    message: { content: string; role: string };
    finish_reason: string;
  }>;
  model?: string;
  usage?: {
    prompt_tokens: number;
    completion_tokens: number;
    total_tokens: number;
  };
}

export type ProviderId = "openrouter" | "custom" | "zai";

/** Which provider would serve the next request (for status surfacing). */
export function activeProvider(): ProviderId {
  if (process.env.OPENROUTER_API_KEY) return "openrouter";
  if (process.env.AI_BASE_URL && process.env.AI_API_KEY) return "custom";
  return "zai";
}

const OPENROUTER_BASE = "https://openrouter.ai/api/v1";

/**
 * Free-model fallback chain (all verified free on OpenRouter).
 * "openrouter/free" is OpenRouter's auto-router that picks the best
 * available free model per request — perfect default for a free key.
 */
const OPENROUTER_FREE_CHAIN = [
  "openrouter/free",
  "z-ai/glm-5.3:free",
  "nvidia/nemotron-3.5-lightning:free",
  "google/gemma-4-31b-it:free",
];

/** Requested model first (env or per-call), then the free fallbacks. */
function openrouterModelChain(requested?: string): string[] {
  const primary = (requested || process.env.OPENROUTER_MODEL || "").trim();
  if (!primary) return [...OPENROUTER_FREE_CHAIN];
  return [primary, ...OPENROUTER_FREE_CHAIN.filter((m) => m !== primary)];
}

/** Transient/model-level failures worth retrying on the next model. */
function isRetryableOpenRouterError(msg: string): boolean {
  return /\(429\)|\(5\d\d\)|rate.?limit|not found|no endpoints|quota|empty response|unavailable|timed.?out|timeout|abort/i.test(
    msg,
  );
}

/** Chain failure carrying per-model attempt details for diagnostics. */
export class ProviderChainError extends Error {
  attempts: Array<{ model: string; error: string; ms: number }>;
  constructor(
    message: string,
    attempts: Array<{ model: string; error: string; ms: number }>,
  ) {
    super(message);
    this.name = "ProviderChainError";
    this.attempts = attempts;
  }
}

export async function createChatCompletion(
  opts: ChatCompletionOptions,
): Promise<ChatCompletionResponse> {
  const provider = activeProvider();
  if (provider === "openrouter") return openrouterCompletion(opts);
  if (provider === "custom") return customCompletion(opts);
  return zaiCompletion(opts);
}

/* ────────────────────────── Provider 1 · OpenRouter ────────────────────────── */

async function openrouterCompletion(
  opts: ChatCompletionOptions,
): Promise<ChatCompletionResponse> {
  const apiKey = process.env.OPENROUTER_API_KEY as string;
  const chain = opts.modelChain ?? openrouterModelChain(opts.model);
  const perModelMs = opts.timeoutMs ?? 45_000;
  /* Overall wall-clock budget — the loop must answer or fail before the
     serverless function is killed (Vercel: 60s), so the route can still
     return a proper JSON error and the client can fall back gracefully. */
  const deadline = Date.now() + Math.min(opts.budgetMs ?? 52_000, 55_000);
  let lastError: unknown = null;
  const attempts: Array<{ model: string; error: string; ms: number }> = [];

  /* Race mode: fire the whole chain at once, first valid answer wins.
     Loaded models no longer block the lane — a healthy sibling answers
     while the slow one is still thinking. */
  if (opts.parallel && chain.length > 1) {
    return openrouterRace(chain, opts, apiKey, perModelMs, deadline);
  }

  /* Try each model in the chain until one answers. Auth errors (401/403)
     and bad requests (400) fail fast — only transient/model-level issues
     (429 rate limits, 5xx, timeouts, model not found, empty responses)
     fall through to the next model, and only while the budget allows. */
  for (const model of chain) {
    const remaining = deadline - Date.now();
    if (remaining < 6_000) break; // not enough budget left for another try
    const attemptStart = Date.now();
    try {
      return await openrouterRequest(model, opts, apiKey, Math.min(perModelMs, remaining));
    } catch (err) {
      lastError = err;
      const msg = err instanceof Error ? err.message : String(err);
      attempts.push({ model, error: msg.slice(0, 200), ms: Date.now() - attemptStart });
      if (!isRetryableOpenRouterError(msg)) throw err;
    }
  }
  throw new ProviderChainError(
    lastError instanceof Error
      ? lastError.message
      : "OpenRouter: all models failed or timed out",
    attempts,
  );
}

/* Race every model in the chain simultaneously and take the first valid
   answer. Each lane gets its own per-model timeout; the race rejects only
   when EVERY lane has failed (or there was no budget left to launch any). */
function openrouterRace(
  chain: string[],
  opts: ChatCompletionOptions,
  apiKey: string,
  perModelMs: number,
  deadline: number,
): Promise<ChatCompletionResponse> {
  return new Promise<ChatCompletionResponse>((resolve, reject) => {
    const attempts: Array<{ model: string; error: string; ms: number }> = [];
    let settled = false;
    let pending = 0;

    for (const model of chain) {
      const cap = Math.min(perModelMs, deadline - Date.now());
      if (cap < 4_000) continue; // effectively no time left for this lane
      pending++;
      const started = Date.now();
      openrouterRequest(model, opts, apiKey, cap).then(
        (data) => {
          if (!settled) {
            settled = true;
            resolve(data);
          }
        },
        (err) => {
          if (settled) return;
          const msg = err instanceof Error ? err.message : String(err);
          attempts.push({ model, error: msg.slice(0, 200), ms: Date.now() - started });
          if (--pending === 0) {
            reject(
              new ProviderChainError(
                attempts[attempts.length - 1]?.error ??
                  "OpenRouter: all models failed or timed out",
                attempts,
              ),
            );
          }
        },
      );
    }

    if (pending === 0) {
      reject(
        new ProviderChainError("OpenRouter: no time left to race models", attempts),
      );
    }
  });
}

async function openrouterRequest(
  model: string,
  opts: ChatCompletionOptions,
  apiKey: string,
  timeoutMs: number,
): Promise<ChatCompletionResponse> {
  const body: Record<string, unknown> = {
    model,
    messages: opts.messages, // OpenRouter understands the "system" role natively
    temperature: opts.temperature ?? 0.7,
  };
  if (opts.maxTokens) body.max_tokens = opts.maxTokens;
  /* Reasoning control (OpenRouter unified param): thinking-capable models
     burn generation tokens on HIDDEN reasoning first — with a tight
     max_tokens cap the reasoning can consume the entire budget and return
     an EMPTY content string (observed live). Callers that don't need
     thinking (structured JSON, quick factual answers) disable it and get
     direct, fast output. When thinking IS wanted, omit the param so each
     model follows its natural default. */
  if (opts.thinking?.type === "disabled") {
    body.reasoning = { enabled: false };
  }

  let res: Response;
  try {
    res = await fetch(`${OPENROUTER_BASE}/chat/completions`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${apiKey}`,
        // Optional OpenRouter attribution headers (safe no-ops without IDs)
        "HTTP-Referer": process.env.OPENROUTER_SITE_URL || "https://syswizard.app",
        "X-Title": "SysWizard",
      },
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(timeoutMs),
    });
    if (!res.ok) {
      const text = await res.text().catch(() => "");
      throw new Error(
        `OpenRouter request failed (${res.status}): ${text.slice(0, 300)}`,
      );
    }
    const data = (await res.json()) as ChatCompletionResponse & {
      error?: { message?: string };
    };
    if (data.error?.message) throw new Error(data.error.message);
    if (!data.choices?.[0]?.message?.content) {
      throw new Error("OpenRouter returned an empty response");
    }
    return data;
  } catch (err) {
    /* Surface aborts/timeouts as retryable model-level errors so the next
       model in the chain gets its turn instead of the request dying.
       NOTE: the abort can fire during the BODY read (res.json()) as well —
       headers arrive early, generation streams until the cap — so this
       catch must wrap the whole exchange, not just fetch(). */
    const name = (err as { name?: string })?.name || "";
    const message = err instanceof Error ? err.message : String(err);
    if (name === "TimeoutError" || name === "AbortError" || /abort|timed.?out/i.test(message)) {
      throw new Error(`OpenRouter model ${model} timed out after ${Math.round(timeoutMs / 1000)}s`);
    }
    throw err;
  }
}

/* ────────────────────────── Provider 2 · Custom endpoint ────────────────────────── */

async function customCompletion(
  opts: ChatCompletionOptions,
): Promise<ChatCompletionResponse> {
  const baseUrl = process.env.AI_BASE_URL?.replace(/\/$/, "") as string;
  const apiKey = process.env.AI_API_KEY as string;

  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    Authorization: `Bearer ${apiKey}`,
    "X-Z-AI-From": "Z",
  };
  if (process.env.AI_CHAT_ID) headers["X-Chat-Id"] = process.env.AI_CHAT_ID;
  if (process.env.AI_USER_ID) headers["X-User-Id"] = process.env.AI_USER_ID;
  if (process.env.AI_TOKEN) headers["X-Token"] = process.env.AI_TOKEN;

  const body: Record<string, unknown> = {
    model: opts.model || "glm-4.6",
    // z-ai style endpoints expect the system prompt as the first assistant turn
    messages: opts.messages.map((m) =>
      m.role === "system" ? { role: "assistant", content: m.content } : m,
    ),
    temperature: opts.temperature ?? 0.7,
  };
  if (opts.thinking) body.thinking = opts.thinking;

  const res = await fetch(`${baseUrl}/chat/completions`, {
    method: "POST",
    headers,
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(opts.timeoutMs ?? 45_000),
  });

  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(
      `AI request failed (${res.status}): ${text.slice(0, 300)}`,
    );
  }

  const data = (await res.json()) as ChatCompletionResponse;
  if (!data.choices?.[0]?.message?.content) {
    throw new Error("AI returned an empty response");
  }
  return data;
}

/* ────────────────────────── Provider 3 · z-ai SDK ────────────────────────── */

/** Hard timeout wrapper — a hung SDK call fails fast instead of blocking 60s. */
function withTimeout<T>(p: Promise<T>, ms: number, label: string): Promise<T> {
  return Promise.race([
    p,
    new Promise<T>((_, reject) =>
      setTimeout(() => reject(new Error(`${label} timed out after ${ms / 1000}s`)), ms),
    ),
  ]);
}

type ZaiClient = Awaited<
  ReturnType<(typeof import("z-ai-web-dev-sdk"))["default"]["create"]>
>;

/* Cached SDK instance — ZAI.create() does credential/network work on every
   call, so create it once per cold start (not once per request) and fail
   fast (8s) if the environment can't initialize it (e.g. serverless hosts
   without sandbox credentials). Failures are NOT cached — the next request
   retries the init. */
let zaiClientPromise: Promise<ZaiClient> | null = null;

function getZaiClient(): Promise<ZaiClient> {
  if (!zaiClientPromise) {
    zaiClientPromise = (async () => {
      const { default: ZAI } = await import("z-ai-web-dev-sdk");
      return withTimeout(Promise.resolve(ZAI.create()), 8_000, "z-ai init");
    })().catch((err: unknown) => {
      zaiClientPromise = null; // don't cache a failed init
      throw err;
    });
  }
  return zaiClientPromise;
}

async function zaiCompletion(
  opts: ChatCompletionOptions,
): Promise<ChatCompletionResponse> {
  const zai = await getZaiClient();

  const completion = await withTimeout(
    zai.chat.completions.create({
      // z-ai expects the system prompt as the first assistant turn
      messages: opts.messages.map((m) =>
        m.role === "system" ? { role: "assistant" as const, content: m.content } : m,
      ),
      thinking: { type: opts.thinking?.type === "enabled" ? "enabled" : "disabled" },
    }),
    opts.timeoutMs ?? 35_000,
    "z-ai completion",
  );

  return completion as ChatCompletionResponse;
}
