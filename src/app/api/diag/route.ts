import { NextResponse } from "next/server";

export const runtime = "nodejs";
export const maxDuration = 60;

/**
 * TEMPORARY provider diagnostic probe — NOT part of the app surface.
 *
 * Probes each free OpenRouter model twice (tiny prompt, then a
 * design-style JSON prompt) and reports status/content/reasoning per
 * attempt so provider behavior can be diagnosed from the outside
 * (Vercel logs aren't accessible from this sandbox).
 *
 * REMOVE after diagnosis is complete.
 */

const BASE = "https://openrouter.ai/api/v1";

const MODELS = [
  "nvidia/nemotron-3.5-lightning:free",
  "z-ai/glm-5.3:free",
  "google/gemma-4-31b-it:free",
  "openrouter/free",
];

interface ProbeResult {
  model: string;
  test: "tiny" | "design";
  ms: number;
  status?: number;
  content?: string;
  reasoning?: string;
  finish?: string;
  errorField?: string;
  error?: string;
}

async function probe(
  apiKey: string,
  model: string,
  test: "tiny" | "design",
): Promise<ProbeResult> {
  const started = Date.now();
  const body =
    test === "tiny"
      ? {
          model,
          messages: [{ role: "user", content: "Reply with exactly: OK" }],
          max_tokens: 500,
        }
      : {
          model,
          messages: [
            {
              role: "system",
              content:
                'You output ONLY valid JSON. Given an app idea, output {"name": string, "tagline": string, "components": [{"icon": emoji, "name": string, "desc": string}]} with 6 components. No markdown fences, no commentary.',
            },
            {
              role: "user",
              content: "Design the architecture for: A WhatsApp-style chat app",
            },
          ],
          max_tokens: 1600,
        };
  try {
    const res = await fetch(`${BASE}/chat/completions`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${apiKey}`,
        "HTTP-Referer": "https://syswizard.app",
        "X-Title": "SysWizard",
      },
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(12_000),
    });
    const text = await res.text();
    let parsed: {
      choices?: Array<{
        message?: { content?: string; reasoning?: string };
        finish_reason?: string;
      }>;
      error?: { message?: string };
    } | null = null;
    try {
      parsed = JSON.parse(text) as typeof parsed;
    } catch {
      parsed = null;
    }
    const choice = parsed?.choices?.[0];
    return {
      model,
      test,
      ms: Date.now() - started,
      status: res.status,
      content: (choice?.message?.content || "").slice(0, 60),
      reasoning: (choice?.message?.reasoning || "").slice(0, 60),
      finish: choice?.finish_reason,
      errorField: parsed?.error?.message?.slice(0, 150),
      ...(parsed ? {} : { error: `unparseable body: ${text.slice(0, 120)}` }),
    } satisfies ProbeResult;
  } catch (err) {
    return {
      model,
      test,
      ms: Date.now() - started,
      error: err instanceof Error ? err.message.slice(0, 150) : String(err),
    } satisfies ProbeResult;
  }
}

export async function POST() {
  const apiKey = process.env.OPENROUTER_API_KEY;
  if (!apiKey) {
    return NextResponse.json(
      { error: "OPENROUTER_API_KEY not configured" },
      { status: 500 },
    );
  }

  const results: ProbeResult[] = [];
  for (const model of MODELS) {
    for (const test of ["tiny", "design"] as const) {
      results.push(await probe(apiKey, model, test));
    }
  }

  return NextResponse.json({
    ts: new Date().toISOString(),
    results,
  });
}

export async function GET() {
  return POST();
}
