#!/usr/bin/env python3
"""Generate styled code-figure HTML files (One Dark editor look) from real
SysWizard source excerpts, for screenshotting into the report."""
import html
from pygments import highlight
from pygments.lexers import TypeScriptLexer, get_lexer_by_name
from pygments.formatters import HtmlFormatter
import os

OUT = "/home/z/my-project/syswizard-report/code-figs"
os.makedirs(OUT, exist_ok=True)

LEXER = TypeScriptLexer()
FMT = HtmlFormatter(style="one-dark", noclasses=True, linenos=False)

def render_code(code: str) -> str:
    return highlight(code.strip(), LEXER, FMT)

PAGE = """<!DOCTYPE html>
<html><head><meta charset="utf-8">
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{ background: #282c34; width: {width}px; }}
  .editor {{
    width: {width}px; background: #282c34; border-radius: 10px;
    overflow: hidden;
    box-shadow: 0 0 0 1px #181a1f, 0 18px 50px rgba(0,0,0,.5);
  }}
  .titlebar {{
    display: flex; align-items: center; gap: 10px;
    background: #21252b; padding: 13px 18px;
    border-bottom: 1px solid #181a1f;
  }}
  .dot {{ width: 13px; height: 13px; border-radius: 50%; }}
  .dot.r {{ background: #ff5f57; }} .dot.y {{ background: #febc2e; }} .dot.g {{ background: #28c840; }}
  .fname {{
    flex: 1; text-align: center; color: #9da5b4; font: 500 15px "Segoe UI", system-ui, sans-serif;
  }}
  .lang {{
    color: #abb2bf; background: #2c313a; border-radius: 5px; padding: 3px 9px;
    font: 600 12px "Segoe UI", system-ui, sans-serif; letter-spacing: .5px;
  }}
  .code {{ padding: 20px 24px 22px 0; overflow: hidden; }}
  .code pre {{ font: 400 {fs}px/{lh} "JetBrains Mono","Fira Code",Consolas,monospace; }}
  .gutterrow {{ display: flex; }}
  .gutter {{
    user-select: none; text-align: right; padding: 20px 14px 22px 18px;
    white-space: pre; flex: 0 0 auto;
    color: #495162; font: 400 {fs}px/{lh} "JetBrains Mono",Consolas,monospace;
    background: #282c34; border-right: 1px solid #21252b;
  }}
  .code {{ min-width: 0; }}
  .footer {{
    display: flex; justify-content: space-between; align-items: center;
    background: #21252b; border-top: 1px solid #181a1f; padding: 8px 18px;
    color: #5c6370; font: 500 12px "Segoe UI", system-ui, sans-serif;
  }}
</style></head>
<body>
  <div class="editor">
    <div class="titlebar">
      <div style="display:flex;gap:8px">
        <div class="dot r"></div><div class="dot y"></div><div class="dot g"></div>
      </div>
      <div class="fname">{fname}</div>
      <div class="lang">TypeScript</div>
    </div>
    <div class="gutterrow">
      <div class="gutter">{lineno}</div>
      <div class="code" style="flex:1">{code}</div>
    </div>
    <div class="footer"><span>SysWizard — {caption}</span><span>{nlines} lines</span></div>
  </div>
</body></html>"""

def make(fname_html, caption, code, width, fs, lh, out):
    n = len(code.strip().splitlines())
    lines = "\n".join(f"{i}" for i in range(1, n + 1))
    htmlout = PAGE.format(width=width, fname=html.escape(fname_html),
                          lineno=lines, code=render_code(code),
                          caption=html.escape(caption), nlines=n, fs=fs, lh=lh)
    with open(out, "w") as f:
        f.write(htmlout)
    print("wrote", out, f"({n} lines)")

# ---------------------------------------------------------------- excerpt 1
registry = r'''
import { FUNDAMENTALS } from "./fundamentals";
import { CORE_INFRA } from "./coreInfra";
import { COMMUNICATION } from "./communication";
import { SECURITY, PERFORMANCE } from "./securityPerformance";
import { DISTRIBUTED } from "./distributed";
import { PATTERNS } from "./patterns";
import { DATA_STORAGE } from "./dataStorage";
import { REAL_WORLD } from "./realWorld";
import { ALGORITHMS } from "./algorithms";
import { EXPANDED } from "./expanded";
import { FULLSTACK } from "./fullstack";
import { SOFTWARE_ENG } from "./softwareEng";

/* 13 category modules composed into the topic registry */
export const CATEGORIES: Category[] = [
  FUNDAMENTALS, CORE_INFRA, COMMUNICATION, SECURITY, DISTRIBUTED,
  PATTERNS, DATA_STORAGE, PERFORMANCE, REAL_WORLD, ALGORITHMS,
  EXPANDED, FULLSTACK, SOFTWARE_ENG,
];

/** Flat list of all topics with their category info attached */
export function getAllTopics(): FlatTopic[] {
  const all: FlatTopic[] = [];
  for (const cat of CATEGORIES) {
    for (const topic of cat.topics) {
      all.push({
        ...topic,
        category: cat.id,
        categoryName: cat.name,
        categoryIcon: cat.icon,
        level: cat.level,
      });
    }
  }
  return all; // 206 topics across 13 categories
}
'''.strip()

# ---------------------------------------------------------------- excerpt 2
engine = r'''
/* Explicit per-topic pipelines: every intermediate process is named */
const PIPELINES: Record<string, Pipeline> = {
  "http-rest-apis": {
    layout: "linear",
    nodes: [
      N("client", "Client App", "calls endpoint"),
      N("loadbalancer", "DNS", "resolves host"),
      N("gateway", "API Gateway", "route + auth"),
      N("server", "Controller", "parses body"),
      N("server", "Service Layer", "business logic"),
      N("database", "Database", "persists"),
      N("cache", "Cache", "fast read"),
    ],
    edgeLabels: ["GET", "route", "validate", "process", "query", "lookup"],
  }, // ... ~150 hand-authored pipelines
};

/** Send a packet that traverses the chain hop-by-hop, so the viewer
 *  watches data ripple through every intermediate entity. */
function sendMultiHopPacket(engine: AnimationEngine, nodes: BuiltNode[],
                            fromIdx: number, toIdx: number, opts = {}) {
  const lo = Math.min(fromIdx, toIdx), hi = Math.max(fromIdx, toIdx);
  let current = lo;
  const sendNext = () => {
    if (current >= hi) return;
    const packet = new DataPacket(nodes[current].entity,
                                  nodes[current + 1].entity, {
      color: opts.color || COLORS.accent,
      label: current === lo ? (opts.label || "") : "",
    });
    packet.onArrive = () => {
      current++;
      if (current < hi) sendNext(); // chain the next hop on arrival
    };
    engine.addParticle(packet);
  };
  sendNext();
}
'''.strip()

# ---------------------------------------------------------------- excerpt 3
api = r'''
export async function POST(req: NextRequest) {
  const { messages, topic, fast } = (await req.json()) as ChatRequestBody;

  /* Topic-aware context appended to the system prompt */
  const systemContent = topic
    ? `${SYSTEM_PROMPT}\n\n## Current topic context\n`
      + `The user is viewing the **${topic}** topic.`
    : SYSTEM_PROMPT;

  /* Keep the last 16 messages for multi-turn context */
  const allMessages = [
    { role: "system", content: systemContent },
    ...messages.slice(-16),
  ];

  /* Adaptive reasoning: quick questions skip chain-of-thought */
  const isQuick = fast === true || lastText.length < 60
    || /^(hi|hey|hello|thanks|ok)\b/.test(lastText);
  const isArchitectural =
    /\b(design|architecture|trade-?off|compare|scale|bottleneck)\b/
      .test(lastText);
  const wantThinking = !isQuick && (isArchitectural || lastText.length > 120);

  const completion = await createChatCompletion({
    messages: allMessages,
    thinking: { type: wantThinking ? "enabled" : "disabled" },
    temperature: 0.7,
  });

  return NextResponse.json({
    response: completion.choices[0]?.message?.content,
    model: completion.model || "tutor",
    thinking: wantThinking,
    provider: activeProvider(),
  });
}
'''.strip()

make("src/lib/topics/index.ts", "Topic Registry Module Setup",
     registry, width=1240, fs=17, lh=1.62, out=f"{OUT}/code-registry.html")
make("src/lib/engine/genericAnimation.ts", "Multi-Hop Packet Animation Engine",
     engine, width=1240, fs=16.5, lh=1.58, out=f"{OUT}/code-engine.html")
make("src/app/api/ai/route.ts", "AI Tutor API Endpoint",
     api, width=1240, fs=16.5, lh=1.58, out=f"{OUT}/code-api.html")
