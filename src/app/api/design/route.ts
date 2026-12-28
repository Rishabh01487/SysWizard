import { NextRequest, NextResponse } from "next/server";
import { createChatCompletion, activeProvider } from "@/lib/ai-client";

export const runtime = "nodejs";
export const maxDuration = 60;

/**
 * Design Generator API — turns any app idea into a structured architecture
 * blueprint via the LLM (OpenRouter when configured, z-ai fallback).
 *
 * The model must answer with strict JSON matching the Blueprint schema below.
 * The client falls back to static archetype blueprints if this route fails.
 *
 * Evolve mode: when the body also carries a valid `evolveFrom` blueprint, the
 * prompt instead asks the model to evolve that architecture to `scaleStep`
 * times its current scale (default ×10) — same JSON shape, evolved content.
 */

interface BlueprintComponent {
  icon: string;
  name: string;
  desc: string;
}

interface Blueprint {
  name: string;
  tagline: string;
  components: BlueprintComponent[];
  flow: string[];
  db: string;
  cache: string;
  queue: string;
  cdn: boolean;
  realtime: boolean;
  geo: boolean;
  capacity: string;
  tradeoffs: string[];
  bottleneck: string;
}

const DESIGN_SYSTEM_PROMPT = `You are a principal solutions architect who designs production-scale systems. You output ONLY valid JSON — no markdown fences, no commentary.

Given an app idea, produce an architecture blueprint JSON with EXACTLY this shape:
{
  "name": "short system name, e.g. 'Real-Time Chat System'",
  "tagline": "one-sentence summary of what the architecture achieves (max 90 chars)",
  "components": [
    { "icon": "single emoji", "name": "Component name (2-4 words)", "desc": "what it does (max 60 chars)" }
  ],
  "flow": ["request path step 1", "...", "..."],
  "db": "database choice + why in <60 chars",
  "cache": "cache choice + why in <60 chars",
  "queue": "message queue/stream choice in <60 chars",
  "cdn": true/false,
  "realtime": true/false,
  "geo": true/false,
  "capacity": "back-of-envelope scale estimate, e.g. '~50M DAU · ~120k QPS read · 8k QPS write'",
  "tradeoffs": ["trade-off or failure mode to watch", "...", "..."],
  "bottleneck": "the single most likely bottleneck and the fix, one sentence"
}

Rules:
- 6 to 8 components, ordered along the request path (client-side first, storage last).
- 5 to 7 flow steps, each a concrete action ("<system> does X").
- 2 to 4 trade-offs, each a real engineering tension (consistency vs latency, cost vs redundancy...).
- Use realistic technology (PostgreSQL, Cassandra, Redis, Kafka, S3, CloudFront, Elasticsearch, WebSockets, S2/H3...).
- Match scale to the idea: a todo app needs no Kafka fan-out; a global platform needs multi-region.
- Icons must be a single emoji each.`;

/* Extra system instructions appended to the base prompt for evolve requests. */
const EVOLVE_SYSTEM_ADDENDUM = `

EVOLUTION MODE: the user message contains the CURRENT architecture as JSON and a scale multiplier. The system has grown to that multiple of its traffic. Return the EVOLVED architecture in the EXACT same JSON shape and following the same rules (6 to 8 components, 5 to 7 flow steps, 2 to 4 trade-offs), but:
- "name" must reflect the evolution and the multiplier (e.g. append "×10").
- "tagline" must explain what changed at the new scale.
- "capacity" must be recalculated at the multiplied scale.
- Components must show what was ADDED or CHANGED vs the current design, e.g. "Sharded DB Cluster (was: single Postgres)".
- "tradeoffs" and "bottleneck" must cover the new failure modes that only appear at this scale.`;

/* ── Robust JSON extraction — models sometimes wrap JSON in prose or fences ── */
function extractBlueprintJson(raw: string): string {
  let jsonText = raw
    .replace(/^```(?:json)?\s*/i, "")
    .replace(/\s*```$/, "")
    .trim();
  if (!jsonText.startsWith("{")) {
    const first = jsonText.indexOf("{");
    const last = jsonText.lastIndexOf("}");
    if (first !== -1 && last > first) {
      jsonText = jsonText.slice(first, last + 1);
    }
  }
  return jsonText;
}

/**
 * Fast model chain for blueprint generation, RACED in parallel.
 *
 * Live probes showed free-model latency swings from 7s to 30s+ depending
 * on upstream load (the openrouter/free auto-router even picked a
 * *reasoning* model that thought past Vercel's 60s function kill — the
 * original bug). Racing the chain means the first healthy model wins:
 * typically 7-15s, and a loaded model never blocks the lane. Free models
 * are zero-cost, so the extra lanes cost nothing but requests.
 */
const DESIGN_MODEL_CHAIN = [
  "nvidia/nemotron-3.5-lightning:free", // fast tier — the default workhorse
  "z-ai/glm-5.3:free", // strong generalist fallback
  "openrouter/free", // auto-router wildcard
];

/** Per-model timeout — covers the observed 11-28s range for the full
 *  blueprint prompt on a loaded-but-healthy model. */
const DESIGN_MODEL_TIMEOUT_MS = 30_000;

/** Route-level budget — the route answers or fails well before the 60s
 *  serverless function kill, so the client always gets a JSON response
 *  (and can fall back to its offline blueprint instantly on error). */
const DESIGN_BUDGET_MS = 52_000;

/* ── Validate + clamp the shape so the UI can trust it (shared by both modes) ── */
function sanitizeBlueprint(blueprint: Blueprint): Blueprint {
  const emojiOf = (s: unknown, fallback: string): string => {
    if (typeof s !== "string" || !s.trim()) return fallback;
    const first = Array.from(s.trim())[0];
    // crude emoji check — fall back when it's a plain ASCII char
    const code = first ? first.codePointAt(0) ?? 0 : 0;
    return code > 0x2000 ? s.trim().slice(0, 4) : fallback;
  };
  const str = (s: unknown, fallback: string, max = 120): string =>
    typeof s === "string" && s.trim() ? s.trim().slice(0, max) : fallback;

  const safeBlueprint: Blueprint = {
    name: str(blueprint.name, "Custom System", 60),
    tagline: str(blueprint.tagline, "AI-generated architecture blueprint", 120),
    components: Array.isArray(blueprint.components)
      ? blueprint.components
          .filter((c) => c && typeof c.name === "string")
          .slice(0, 8)
          .map((c, i) => ({
            icon: emojiOf(c.icon, ["🌐", "🖥️", "⚡", "🗄️", "📨", "📦", "🔧", "🛡️"][i % 8]),
            name: str(c.name, `Component ${i + 1}`, 40),
            desc: str(c.desc, "—", 80),
          }))
      : [],
    flow: Array.isArray(blueprint.flow)
      ? blueprint.flow.filter((f) => typeof f === "string" && f.trim()).slice(0, 7)
      : [],
    db: str(blueprint.db, "PostgreSQL", 80),
    cache: str(blueprint.cache, "Redis", 80),
    queue: str(blueprint.queue, "Kafka", 80),
    cdn: Boolean(blueprint.cdn),
    realtime: Boolean(blueprint.realtime),
    geo: Boolean(blueprint.geo),
    capacity: str(blueprint.capacity, "—", 120),
    tradeoffs: Array.isArray(blueprint.tradeoffs)
      ? blueprint.tradeoffs.filter((t) => typeof t === "string" && t.trim()).slice(0, 4)
      : [],
    bottleneck: str(blueprint.bottleneck, "—", 200),
  };

  if (safeBlueprint.components.length < 3 || safeBlueprint.flow.length < 3) {
    throw new Error("Blueprint was too thin — try rephrasing your idea.");
  }
  return safeBlueprint;
}

/* Extract, parse and validate a model response into a trustworthy blueprint. */
function parseBlueprint(raw: string): Blueprint {
  let blueprint: Blueprint;
  try {
    blueprint = JSON.parse(extractBlueprintJson(raw)) as Blueprint;
  } catch {
    throw new Error("The architect's response wasn't valid JSON — try again.");
  }
  return sanitizeBlueprint(blueprint);
}

export async function POST(req: NextRequest) {
  try {
    const body = (await req.json()) as {
      idea?: string;
      evolveFrom?: Blueprint;
      scaleStep?: number;
    };
    const idea = body.idea?.trim();

    if (!idea || idea.length < 3) {
      return NextResponse.json(
        { error: "Describe your app idea first (at least a few words)." },
        { status: 400 },
      );
    }
    if (idea.length > 600) {
      return NextResponse.json(
        { error: "Keep the idea under 600 characters." },
        { status: 400 },
      );
    }

    /* Evolve mode: only when the client sends a usable current blueprint (≥3 named components) */
    const rawEvolve = body.evolveFrom;
    const evolveFrom: Blueprint | null =
      rawEvolve &&
      Array.isArray(rawEvolve.components) &&
      rawEvolve.components.filter((c) => c && typeof c.name === "string").length >= 3
        ? rawEvolve
        : null;

    /* Scale multiplier for evolve mode — clamped to a sane range (default ×10) */
    const requestedScale = Number(body.scaleStep);
    const scaleStep = Number.isFinite(requestedScale)
      ? Math.min(1000, Math.max(2, Math.round(requestedScale)))
      : 10;

    /* Up to two model attempts: free-tier models occasionally wrap the JSON
       in prose or truncate it — a fresh attempt almost always produces clean
       JSON. The retry only reuses whatever is left of the route's time
       budget, so we can never blow the serverless function limit. */
    const startedAt = Date.now();
    let safeBlueprint: Blueprint | null = null;
    let completionModel = "architect";
    let lastError: unknown = null;

    for (let attempt = 0; attempt < 2 && !safeBlueprint; attempt++) {
      const remainingBudget = DESIGN_BUDGET_MS - (Date.now() - startedAt) - 2_000;
      if (remainingBudget < 8_000) break; // no room for another attempt

      try {
        const completion = await createChatCompletion({
          modelChain: DESIGN_MODEL_CHAIN,
          parallel: true, // race the chain — first healthy model wins
          // Blueprints are pure structured JSON — no thinking needed. On
          // reasoning-capable models this skips the hidden chain-of-thought
          // that otherwise eats the max_tokens budget and can return EMPTY
          // content (observed live at ~27s with 2000-token caps).
          thinking: { type: "disabled" },
          messages: [
            {
              role: "system",
              content: evolveFrom
                ? `${DESIGN_SYSTEM_PROMPT}\n${EVOLVE_SYSTEM_ADDENDUM}`
                : DESIGN_SYSTEM_PROMPT,
            },
            {
              role: "user",
              content: evolveFrom
                ? `Evolve this app's architecture to ×${scaleStep} scale:\n\n"""${idea}"""\n\nCURRENT architecture blueprint (JSON):\n\n${JSON.stringify(evolveFrom)}\n\nTraffic and scale have grown ×${scaleStep} — that means roughly ×${scaleStep} QPS, ~×${scaleStep} storage, and new failure modes that only appear at this scale. Return the EVOLVED architecture as JSON in the EXACT same shape, following the same rules (6-8 components, 5-7 flow steps, 2-4 trade-offs).`
                : `Design the architecture for this app idea:\n\n"""${idea}"""`,
            },
          ],
          // Cooler temperature on the retry — more literal, rule-following JSON.
          temperature: attempt === 0 ? 0.4 : 0.2,
          // Token cap tuned against live probes: reasoning-capable free
          // models burn thinking tokens against max_tokens, so a generous
          // cap makes them think LONGER (observed 22s+ at 3600) while a
          // tight one risks truncating the JSON. 2000/2400 finished a full
          // blueprint in ~11s in live tests — comfortably inside the
          // 22s per-model timeout.
          maxTokens: evolveFrom ? 2400 : 2000,
          timeoutMs: Math.min(DESIGN_MODEL_TIMEOUT_MS, remainingBudget),
          budgetMs: remainingBudget,
        });

        completionModel = completion.model || "architect";
        const raw = completion.choices[0]?.message?.content?.trim() || "";
        /* Shared extraction + validation + clamping (generate and evolve modes) */
        safeBlueprint = parseBlueprint(raw);
      } catch (err) {
        lastError = err;
        const msg = err instanceof Error ? err.message : "";
        /* Only malformed-output errors are worth another attempt — provider
           failures (timeouts, rate limits) have already burned the budget. */
        if (!/valid JSON|too thin/i.test(msg)) break;
        console.warn(
          `[design] attempt ${attempt + 1} produced unusable JSON — retrying (reason: ${msg})`,
        );
      }
    }

    if (!safeBlueprint) {
      throw lastError instanceof Error
        ? lastError
        : new Error("Blueprint generation failed");
    }

    return NextResponse.json({
      blueprint: safeBlueprint,
      provider: activeProvider(),
      model: completionModel,
    });
  } catch (error) {
    console.error("Design generation error:", error);
    const msg = error instanceof Error ? error.message : "Unknown error";
    /* Per-model attempt details ride along for diagnosability (the
       ProviderChainError from ai-client carries them). */
    const attempts =
      (error as { attempts?: Array<{ model: string; error: string; ms: number }> })
        ?.attempts;
    return NextResponse.json(
      {
        error: `Blueprint failed: ${msg}`,
        ...(attempts?.length ? { attempts } : {}),
      },
      { status: 500 },
    );
  }
}
