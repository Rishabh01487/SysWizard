"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import {
  Loader2, Wand2, ArrowLeft, Play, Pause, RotateCcw, Sparkles,
  Brain, Database, Zap, Layers, AlertTriangle, Gauge, Bot, CloudOff,
  Rocket, Copy, Download,
} from "lucide-react";
import { cn } from "@/lib/utils";

interface DesignGeneratorProps {
  onBack: () => void;
  onAskAI: (prompt: string) => void;
}

interface Blueprint {
  name: string;
  tagline: string;
  components: { icon: string; name: string; desc: string }[];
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

/* ─────────────────────────── Offline archetype fallbacks ─────────────────────────── */

const ARCHETYPES: { keys: string[]; bp: Blueprint }[] = [
  {
    keys: ["chat", "message", "whatsapp", "slack", "discord"],
    bp: {
      name: "Real-Time Chat System",
      tagline: "Low-latency messaging with fan-out delivery and offline sync",
      components: [
        { icon: "📱", name: "Client Apps", desc: "Web + mobile clients" },
        { icon: "🔌", name: "WebSocket Gateway", desc: "Persistent connections" },
        { icon: "💬", name: "Chat Service", desc: "Message routing + ordering" },
        { icon: "📨", name: "Message Queue", desc: "Offline delivery buffer" },
        { icon: "🗄️", name: "Message Store", desc: "Sharded by conversation" },
        { icon: "🔔", name: "Push Service", desc: "APNs / FCM notifications" },
      ],
      flow: ["Client connects via WebSocket", "Message sent → Chat Service", "Persist to Message Store", "Fan-out to online recipients", "Queue for offline users", "Push notification if away"],
      db: "Cassandra (messages) + Redis (presence)",
      cache: "Redis — presence + recent messages",
      queue: "Kafka",
      cdn: false, realtime: true, geo: true,
      capacity: "~50M DAU · ~2M concurrent sockets · 400k msg/s",
      tradeoffs: ["Ordering vs availability during partition", "Fan-out-on-write cost for group chats", "Push notification latency vs battery"],
      bottleneck: "WebSocket gateway memory — shard connections by user hash and autoscale on socket count.",
    },
  },
  {
    keys: ["video", "youtube", "netflix", "stream", "twitch"],
    bp: {
      name: "Video Streaming Platform",
      tagline: "Chunked uploads, adaptive transcoding, and global edge delivery",
      components: [
        { icon: "📤", name: "Upload Service", desc: "Chunked resumable uploads" },
        { icon: "🎬", name: "Transcoder", desc: "H.264/VP9 ladder 240p→4K" },
        { icon: "📦", name: "Object Storage", desc: "Original + transcoded assets" },
        { icon: "🌍", name: "CDN", desc: "Global edge delivery" },
        { icon: "🔍", name: "Search/Index", desc: "Elasticsearch metadata" },
        { icon: "📊", name: "Analytics", desc: "Watch-time + QoE metrics" },
      ],
      flow: ["Upload to S3", "Queue transcode jobs", "Generate HLS/DASH renditions", "Push to CDN edges", "Player streams adaptive bitrate", "Log QoE analytics"],
      db: "PostgreSQL (metadata) + Elasticsearch",
      cache: "Redis — trending + recommendation cache",
      queue: "Kafka (transcode events)",
      cdn: true, realtime: false, geo: true,
      capacity: "~200M DAU · ~40M concurrent streams · egress-bound",
      tradeoffs: ["Transcode cost vs startup latency", "Storage growth vs retention policy", "Bitrate ladder vs device diversity"],
      bottleneck: "Transcode fleet cost — spot instances + per-title encoding cut it ~40%.",
    },
  },
  {
    keys: ["ride", "uber", "taxi", "cab", "delivery", "food", "swiggy", "zomato"],
    bp: {
      name: "Ride-Hailing / Delivery Platform",
      tagline: "Geo-indexed matching with real-time tracking and idempotent payments",
      components: [
        { icon: "📍", name: "Geo Service", desc: "Geospatial index (S2/H3)" },
        { icon: "🚗", name: "Matching Engine", desc: "Driver-rider assignment" },
        { icon: "💳", name: "Payment Service", desc: "Idempotent charges" },
        { icon: "📡", name: "Tracking Service", desc: "Real-time location via WebSocket" },
        { icon: "🔔", name: "Notification Svc", desc: "Trip updates" },
        { icon: "📊", name: "Surge Engine", desc: "Dynamic pricing" },
      ],
      flow: ["Rider requests ride", "Geo service finds nearby drivers", "Matching engine assigns", "Drivers ping location every 4s", "Trip events → Kafka", "Payment captured at completion"],
      db: "PostGIS + Redis geosets",
      cache: "Redis geosets — live driver positions",
      queue: "Kafka (trip events)",
      cdn: false, realtime: true, geo: true,
      capacity: "~30M DAU · ~1M active drivers · 250k location updates/s",
      tradeoffs: ["Matching latency vs ride quality", "Surge accuracy vs rider trust", "Location write volume vs battery"],
      bottleneck: "Location ingest — batch pings per second per driver and downsample cold zones.",
    },
  },
  {
    keys: ["feed", "social", "twitter", "instagram", "facebook"],
    bp: {
      name: "Social Feed Platform",
      tagline: "Hybrid fan-out timelines with ML ranking at read time",
      components: [
        { icon: "📝", name: "Post Service", desc: "Create + fetch posts" },
        { icon: "📰", name: "Feed Service", desc: "Fan-out hybrid timeline" },
        { icon: "⚡", name: "Feed Cache", desc: "Redis per-user timelines" },
        { icon: "🗄️", name: "Post Store", desc: "Sharded by post ID" },
        { icon: "🧮", name: "Ranking Service", desc: "ML relevance scoring" },
        { icon: "👥", name: "Social Graph", desc: "Follow relationships" },
      ],
      flow: ["User creates post", "Fan-out to followers' caches", "Celebrities: fan-out-on-read", "Feed merges + ranks", "Serve paginated timeline", "Track engagement"],
      db: "Cassandra + Redis",
      cache: "Redis — per-user timeline windows",
      queue: "Kafka (fan-out workers)",
      cdn: true, realtime: true, geo: false,
      capacity: "~300M DAU · ~150k posts/s peak · read:write 100:1",
      tradeoffs: ["Fan-out-on-write vs on-read", "Feed freshness vs ranking depth", "Cache cost per idle user"],
      bottleneck: "Celebrity fan-out storms — cap inboxes and merge at read for accounts >1M followers.",
    },
  },
  {
    keys: ["url", "shortener", "short", "bitly"],
    bp: {
      name: "URL Shortener",
      tagline: "Tiny redirect service optimized for cache-hit reads",
      components: [
        { icon: "🔗", name: "Shortener API", desc: "Base62 code generation" },
        { icon: "⚡", name: "Redirect Cache", desc: "Hot code → URL map" },
        { icon: "🗄️", name: "URL Store", desc: "code, url, clicks" },
        { icon: "📊", name: "Analytics", desc: "Click tracking stream" },
        { icon: "🚦", name: "Rate Limiter", desc: "Abuse prevention" },
      ],
      flow: ["POST /shorten → generate code", "Store mapping", "GET /:code → check cache", "Cache hit → 302 redirect", "Log click event", "Analytics aggregation"],
      db: "PostgreSQL + Redis",
      cache: "Redis — 99% hit rate on hot codes",
      queue: "Kafka (click events)",
      cdn: true, realtime: false, geo: true,
      capacity: "~500M redirects/day · ~20k QPS read · 50 QPS write",
      tradeoffs: ["Counter accuracy vs write amplification", "Custom aliases vs code length", "Geo routing vs redirect latency"],
      bottleneck: "Redirect read path — serve the top 1% codes from edge caches, absorb the rest in Redis.",
    },
  },
  {
    keys: ["payment", "stripe", "billing", "fintech", "bank"],
    bp: {
      name: "Payment Processing System",
      tagline: "Double-entry ledger with fraud scoring and bank reconciliation",
      components: [
        { icon: "💳", name: "Payment API", desc: "Idempotency keys" },
        { icon: "🏦", name: "Ledger", desc: "Double-entry bookkeeping" },
        { icon: "🛡️", name: "Fraud Engine", desc: "ML risk scoring" },
        { icon: "🔄", name: "Reconciliation", desc: "Daily bank matching" },
        { icon: "📨", name: "Event Stream", desc: "Payment lifecycle events" },
      ],
      flow: ["Create payment intent", "Validate + fraud check", "Authorize with network", "Capture funds", "Write to ledger", "Reconcile with bank"],
      db: "PostgreSQL (ACID ledger)",
      cache: "Redis — idempotency key TTLs",
      queue: "Kafka",
      cdn: false, realtime: false, geo: false,
      capacity: "~10k payments/s peak · strict p99 < 300ms",
      tradeoffs: ["Strong consistency vs latency", "Retry safety vs duplicate charges", "Ledger immutability vs corrections"],
      bottleneck: "Ledger write contention — partition by account range and batch settlement postings.",
    },
  },
  {
    keys: ["game", "multiplayer", "gaming"],
    bp: {
      name: "Online Gaming Platform",
      tagline: "Authoritative server sims with regional matchmaking",
      components: [
        { icon: "🎮", name: "Game Servers", desc: "Authoritative state sims" },
        { icon: "🔌", name: "Gateway (UDP/WS)", desc: "Low-latency sessions" },
        { icon: "🏆", name: "Matchmaking", desc: "Skill-based pairing" },
        { icon: "⚡", name: "State Cache", desc: "Redis cluster" },
        { icon: "📊", name: "Leaderboards", desc: "Sorted sets" },
        { icon: "🛡️", name: "Anti-Cheat", desc: "Behavioral analytics" },
      ],
      flow: ["Client connects to gateway", "Matchmaking pairs players", "Game server runs authoritative sim", "State snapshots to cache", "Results to leaderboard", "Telemetry → analytics"],
      db: "MongoDB + Redis",
      cache: "Redis cluster — live session state",
      queue: "Redis Pub/Sub",
      cdn: true, realtime: true, geo: true,
      capacity: "~1M concurrent players · 20 tick/s · <80ms RTT target",
      tradeoffs: ["Tick rate vs server cost", "Authoritative server vs client prediction", "Region density vs fair matches"],
      bottleneck: "Game server density — bin-pack sims per host and drain via health checks at ~85% CPU.",
    },
  },
];

function offlineBlueprint(idea: string): Blueprint {
  const lower = idea.toLowerCase();
  for (const a of ARCHETYPES) {
    if (a.keys.some((k) => lower.includes(k))) return a.bp;
  }
  return {
    name: "Custom Web Application",
    tagline: "Classic three-tier web architecture with async processing",
    components: [
      { icon: "🌐", name: "Load Balancer", desc: "Traffic distribution" },
      { icon: "🖥️", name: "App Servers", desc: "Stateless API tier" },
      { icon: "⚡", name: "Cache Layer", desc: "Redis hot data" },
      { icon: "🗄️", name: "Primary Database", desc: "PostgreSQL cluster" },
      { icon: "📨", name: "Message Queue", desc: "Async task processing" },
      { icon: "📦", name: "Object Storage", desc: "Files + static assets" },
    ],
    flow: ["Client → Load Balancer", "App servers process request", "Check cache for hot data", "Query database as needed", "Async tasks via queue", "Static assets via CDN"],
    db: "PostgreSQL + Redis",
    cache: "Redis — session + hot reads",
    queue: "RabbitMQ",
    cdn: true, realtime: false, geo: false,
    capacity: "Starts small · scales horizontally behind the LB",
    tradeoffs: ["Cache invalidation complexity", "Queue lag vs user-facing freshness", "Stateless tier cost"],
    bottleneck: "Primary DB writes — add read replicas first, shard only past ~5k writes/s.",
  };
}

/* ─────────────────────────── Markdown export helper ─────────────────────────── */

/** Render a blueprint as a standalone Markdown design report. */
function blueprintToMarkdown(b: Blueprint): string {
  const badges: string[] = [
    ...(b.cdn ? ["🌍 CDN edge delivery"] : []),
    ...(b.realtime ? ["⚡ Real-time (WebSocket)"] : []),
    ...(b.geo ? ["🗺️ Geo-aware / multi-region"] : []),
  ];
  return [
    `# ${b.name}`,
    "",
    `> *${b.tagline}*`,
    "",
    "## Architecture",
    ...b.components.map((c) => `- ${c.icon} **${c.name}** — ${c.desc}`),
    "",
    "## Request Flow",
    ...b.flow.map((step, i) => `${i + 1}. ${step}`),
    "",
    "## Tech Choices",
    `- **Database:** ${b.db}`,
    `- **Cache:** ${b.cache}`,
    `- **Queue / Stream:** ${b.queue}`,
    ...(badges.length ? ["", ...badges.map((x) => `- ${x}`)] : []),
    "",
    "## Capacity",
    b.capacity || "—",
    "",
    "## Trade-offs",
    ...(b.tradeoffs.length ? b.tradeoffs.map((t) => `- ${t}`) : ["- —"]),
    "",
    "## Bottleneck",
    b.bottleneck || "—",
    "",
  ].join("\n");
}

/* ─────────────────────────── Flow walkthrough helpers ─────────────────────────── */

/** Map each flow-step index to a component index (proportional). */
function stepToComponent(step: number, steps: number, comps: number): number {
  if (comps <= 1) return 0;
  if (steps <= 1) return Math.min(step, comps - 1);
  return Math.min(comps - 1, Math.round((step / (steps - 1)) * (comps - 1)));
}

const WALK_MS = 2000;

/* ─────────────────────────── Loading stage messages ───────────────────────────
 * AI blueprint generation legitimately takes several seconds (the model
 * drafts 6-8 components, flow steps and trade-offs as strict JSON).
 * Rotating stage messages keep the wait feeling alive instead of showing
 * one frozen sentence. */
const DESIGN_STAGES = [
  "The wizard is consulting the principal architect…",
  "Sketching components along the request path…",
  "Choosing database, cache and queue tech…",
  "Weighing trade-offs and hunting bottlenecks…",
  "Polishing the blueprint…",
];
const EVOLVE_STAGES = [
  "Re-sharding for ×10 traffic…",
  "Adding redundancy and new failure modes…",
  "Recalculating capacity estimates…",
  "Polishing the evolved blueprint…",
];

/* Client-side abort — never wait longer than the server could possibly
 * answer (Vercel kills the function at 60s; the route budgets 46s). */
const FETCH_TIMEOUT_MS = 52_000;

/* ─────────────────────────── Component ─────────────────────────── */

export function DesignGenerator({ onBack, onAskAI }: DesignGeneratorProps) {
  const [idea, setIdea] = useState("");
  const [history, setHistory] = useState<Blueprint[]>([]);
  const [versionScales, setVersionScales] = useState<number[]>([]); // ×1 base design, ×10 evolved
  const [activeVersion, setActiveVersion] = useState(0);
  const [model, setModel] = useState<string>("");
  const [source, setSource] = useState<"ai" | "offline" | null>(null);
  const [loading, setLoading] = useState(false);
  const [evolving, setEvolving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [walkStep, setWalkStep] = useState(-1); // -1 = idle
  const [playing, setPlaying] = useState(false);
  const [loadStage, setLoadStage] = useState(0); // rotating loading message index
  const walkRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const copyTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const bp = history[activeVersion] ?? null;

  const examples = [
    "A WhatsApp-style chat app",
    "Video streaming like YouTube",
    "Uber for food delivery",
    "A Twitter-style news feed",
    "URL shortener like bit.ly",
    "Online multiplayer game",
    "AI flashcard app for med students",
  ];

  const stopWalk = useCallback(() => {
    if (walkRef.current) clearInterval(walkRef.current);
    walkRef.current = null;
    setPlaying(false);
    setWalkStep(-1);
  }, []);

  const startWalk = useCallback(() => {
    if (!bp) return;
    stopWalk();
    setPlaying(true);
    setWalkStep(0);
    walkRef.current = setInterval(() => {
      setWalkStep((s) => {
        if (s >= bp.flow.length - 1) {
          if (walkRef.current) clearInterval(walkRef.current);
          walkRef.current = null;
          setPlaying(false);
          return s;
        }
        return s + 1;
      });
    }, WALK_MS);
  }, [bp, stopWalk]);

  useEffect(() => stopWalk, [stopWalk]);

  // Clear the copy-feedback timer on unmount
  useEffect(() => () => {
    if (copyTimerRef.current) clearTimeout(copyTimerRef.current);
  }, []);

  async function generate(text: string) {
    const trimmed = (text || idea).trim();
    if (!trimmed || loading) return;
    stopWalk();
    setLoading(true);
    setEvolving(false);
    setError(null);
    setSource(null);
    try {
      const res = await fetch("/api/design", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ idea: trimmed }),
        signal: AbortSignal.timeout(FETCH_TIMEOUT_MS),
      });
      const data = await res.json();
      if (!res.ok || !data.blueprint) throw new Error(data.error || "Request failed");
      const next = data.blueprint as Blueprint;
      // Push as a new version and make it active
      setHistory((h) => {
        const nh = [...h, next];
        setActiveVersion(nh.length - 1);
        return nh;
      });
      setVersionScales((s) => [...s, 1]);
      setModel(typeof data.model === "string" ? data.model : "");
      setSource("ai");
      // Kick off the walkthrough shortly after render
      setTimeout(() => startWalkRef.current?.(), 500);
    } catch (err) {
      // Graceful fallback: static archetype
      const fallback = offlineBlueprint(trimmed);
      setHistory((h) => {
        const nh = [...h, fallback];
        setActiveVersion(nh.length - 1);
        return nh;
      });
      setVersionScales((s) => [...s, 1]);
      setModel("");
      setSource("offline");
      setError(err instanceof Error ? err.message : "AI unavailable");
      setTimeout(() => startWalkRef.current?.(), 500);
    } finally {
      setLoading(false);
    }
  }

  /* Evolve the active blueprint to ×10 scale — AI architect only */
  async function evolve() {
    if (!bp || loading) return;
    stopWalk();
    setLoading(true);
    setEvolving(true);
    setError(null);
    try {
      const res = await fetch("/api/design", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ idea: idea.trim(), evolveFrom: bp, scaleStep: 10 }),
        signal: AbortSignal.timeout(FETCH_TIMEOUT_MS),
      });
      const data = await res.json();
      if (!res.ok || !data.blueprint) throw new Error(data.error || "Request failed");
      const evolved = data.blueprint as Blueprint;
      // Append the evolved version and jump to it
      setHistory((h) => {
        const nh = [...h, evolved];
        setActiveVersion(nh.length - 1);
        return nh;
      });
      setVersionScales((s) => [...s, 10]);
      setModel(typeof data.model === "string" ? data.model : "");
      // Kick off the walkthrough shortly after render
      setTimeout(() => startWalkRef.current?.(), 500);
    } catch (err) {
      // Keep the current version in view — just surface the failure
      setError(err instanceof Error ? err.message : "Evolution failed");
    } finally {
      setLoading(false);
      setEvolving(false);
    }
  }

  /* Copy the active blueprint as JSON */
  async function copyJson() {
    if (!bp) return;
    try {
      await navigator.clipboard.writeText(JSON.stringify(bp, null, 2));
      setCopied(true);
      if (copyTimerRef.current) clearTimeout(copyTimerRef.current);
      copyTimerRef.current = setTimeout(() => setCopied(false), 1600);
    } catch {
      // clipboard unavailable (permissions / insecure context) — ignore
    }
  }

  /* Download the active blueprint as a Markdown report */
  function downloadMd() {
    if (!bp) return;
    const blob = new Blob([blueprintToMarkdown(bp)], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `syswizard-blueprint-v${activeVersion + 1}.md`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  // Keep a stable ref to startWalk for use in setTimeout after bp state set
  const startWalkRef = useRef<(() => void) | null>(null);
  useEffect(() => {
    startWalkRef.current = () => startWalk();
  }, [startWalk]);

  // Rotate the loading stage message every few seconds while the AI works;
  // Math.min clamping in the render keeps it settled on the last stage.
  useEffect(() => {
    if (!loading) {
      setLoadStage(0);
      return;
    }
    const t = setInterval(() => setLoadStage((s) => s + 1), 4500);
    return () => clearInterval(t);
  }, [loading]);

  const activeComp = bp && walkStep >= 0 ? stepToComponent(walkStep, bp.flow.length, bp.components.length) : -1;

  return (
    <div className="mx-auto max-w-5xl">
      {/* Header */}
      <div className="mb-5 flex items-center gap-3">
        <Button variant="ghost" size="sm" onClick={onBack} className="gap-1.5">
          <ArrowLeft className="w-4 h-4" /> Back
        </Button>
        <div className="min-w-0 flex-1">
          <h2 className="text-xl font-black">🏗️ Design Generator</h2>
          <p className="text-xs text-muted-foreground">Describe an app — get an animated architecture blueprint</p>
        </div>
        {source === "ai" && (
          <Badge className="gap-1 border-emerald-500/30 bg-emerald-500/10 text-emerald-600 dark:text-emerald-300" variant="outline">
            <Brain className="w-3 h-3" /> AI architect
          </Badge>
        )}
        {source === "offline" && (
          <Badge className="gap-1 border-amber-500/30 bg-amber-500/10 text-amber-600 dark:text-amber-300" variant="outline" title={error || undefined}>
            <CloudOff className="w-3 h-3" /> Offline mode
          </Badge>
        )}
      </div>

      {/* Input */}
      <div className="sw-glass rounded-2xl p-5 mb-5">
        <Textarea
          value={idea}
          onChange={(e) => setIdea(e.target.value)}
          placeholder="E.g., A global ride-sharing backend with a geo-spatial database and a pub-sub message queue for real-time tracking..."
          className="min-h-[90px] bg-transparent border-border resize-none text-sm mb-3"
        />
        <div className="flex flex-wrap gap-1.5 mb-3">
          {examples.map((ex) => (
            <button key={ex}
              onClick={() => { setIdea(ex); generate(ex); }}
              className="text-[11px] px-2.5 py-1 rounded-full bg-muted hover:bg-accent/20 border border-border text-muted-foreground hover:text-foreground transition-colors">
              {ex}
            </button>
          ))}
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button onClick={() => generate(idea)} disabled={loading || !idea.trim()}
            className="text-white border-0 gap-2" style={{ background: "var(--grad-primary)" }}>
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Wand2 className="w-4 h-4" />}
            {loading ? (evolving ? "Evolving..." : "Designing...") : "Generate Blueprint"}
          </Button>
          {bp && !loading && (
            <Button variant="outline" size="sm" onClick={() => generate(idea)} className="gap-1.5 text-xs">
              <RotateCcw className="w-3.5 h-3.5" /> Regenerate
            </Button>
          )}
          {bp && source === "ai" && (
            <Button variant="outline" size="sm" onClick={evolve} disabled={loading}
              className="gap-1.5 text-xs border-amber-500/40 text-amber-600 dark:text-amber-300 hover:bg-amber-500/10">
              <Rocket className="w-3.5 h-3.5" /> Evolve ×10
            </Button>
          )}
          {error && source === "offline" && (
            <span className="text-[11px] text-amber-600 dark:text-amber-400 truncate max-w-[280px]" title={error}>
              AI unavailable — showing classic blueprint
            </span>
          )}
          {error && source === "ai" && !loading && (
            <span className="text-[11px] text-amber-600 dark:text-amber-400 truncate max-w-[280px]" title={error}>
              Evolution failed — still on v{activeVersion + 1}
            </span>
          )}
        </div>
      </div>

      {/* Loading state */}
      {loading && (
        <div className="text-center py-12 text-muted-foreground text-sm">
          <div className="text-5xl mb-4 sw-float" aria-hidden>{evolving ? "🚀" : "🧙‍♂️"}</div>
          <p className="font-semibold text-foreground" aria-live="polite">
            {(evolving ? EVOLVE_STAGES : DESIGN_STAGES)[
              Math.min(loadStage, (evolving ? EVOLVE_STAGES : DESIGN_STAGES).length - 1)
            ]}
          </p>
          <p className="mt-1 text-xs">
            {evolving ? "Sharding · replication · new failure modes" : "Components · data flow · tech choices · trade-offs"}
          </p>
          <div className="mx-auto mt-5 flex max-w-xs items-center gap-2">
            {["🌐", "🖥️", "⚡", "🗄️"].map((e, i) => (
              <div key={i} className="flex-1 h-1.5 rounded-full bg-muted overflow-hidden">
                <div className="h-full w-full origin-left animate-pulse rounded-full" style={{ background: "var(--grad-primary)", animationDelay: `${i * 220}ms` }} />
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Blueprint */}
      {bp && !loading && (
        <div className="sw-fade-up space-y-5">

          {/* Version history — base design + evolutions */}
          {history.length > 1 && (
            <div className="flex flex-wrap items-center gap-1.5">
              {history.map((_, i) => (
                <button
                  key={i}
                  onClick={() => { stopWalk(); setActiveVersion(i); }}
                  className={cn(
                    "rounded-full border px-2.5 py-1 text-[11px] font-bold transition-colors",
                    i === activeVersion
                      ? "border-purple-500 bg-purple-500 text-white"
                      : "border-border bg-muted/50 text-muted-foreground hover:bg-accent/20 hover:text-foreground"
                  )}
                  title={versionScales[i] > 1 ? `Evolved ×${versionScales[i]} architecture` : "Base design"}
                >
                  v{i + 1}{versionScales[i] > 1 ? ` ×${versionScales[i]}` : ""}
                </button>
              ))}
            </div>
          )}

          {/* Title + capacity */}
          <div className="rounded-2xl border border-purple-500/30 bg-[#0f0b1e] p-5">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div className="min-w-0">
                <div className="text-xs font-bold uppercase tracking-wider text-purple-300">📐 Architecture blueprint</div>
                <h3 className="mt-0.5 text-xl font-black text-white">{bp.name}</h3>
                <p className="mt-1 text-sm text-purple-200/70">{bp.tagline}</p>
                <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
                  <button
                    onClick={copyJson}
                    className="inline-flex h-7 items-center gap-1.5 rounded-lg border border-white/10 bg-white/5 px-2.5 text-[11px] font-semibold text-zinc-300 transition-colors hover:bg-white/10 hover:text-white"
                  >
                    <Copy className="size-3" /> {copied ? "Copied ✓" : "Copy JSON"}
                  </button>
                  <button
                    onClick={downloadMd}
                    className="inline-flex h-7 items-center gap-1.5 rounded-lg border border-white/10 bg-white/5 px-2.5 text-[11px] font-semibold text-zinc-300 transition-colors hover:bg-white/10 hover:text-white"
                  >
                    <Download className="size-3" /> Download .md
                  </button>
                  {source === "ai" && model && (
                    <span className="text-[10px] text-muted-foreground/60 font-mono" title={model}>
                      designed by {model === "openrouter/free" ? "OpenRouter free router" : model}
                    </span>
                  )}
                </div>
              </div>
              {bp.capacity && bp.capacity !== "—" && (
                <div className="flex items-center gap-2 rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-xs text-zinc-300">
                  <Gauge className="size-4 shrink-0 text-orange-300" />
                  <span className="font-mono">{bp.capacity}</span>
                </div>
              )}
            </div>

            {/* Animated pipeline */}
            <div className="mt-5">
              <div className="mb-2.5 flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-zinc-400">Request path</span>
                <div className="flex items-center gap-2">
                  {walkStep >= 0 && (
                    <span className="text-[11px] font-mono text-purple-300">
                      step {walkStep + 1}/{bp.flow.length}
                    </span>
                  )}
                  <button
                    onClick={playing ? stopWalk : startWalk}
                    className="inline-flex h-7 items-center gap-1.5 rounded-lg border border-purple-400/40 bg-purple-400/10 px-2.5 text-[11px] font-bold text-purple-200 transition-colors hover:bg-purple-400/20"
                  >
                    {playing ? <Pause className="size-3" /> : <Play className="size-3 fill-current" />}
                    {playing ? "Pause" : walkStep >= 0 ? "Replay flow" : "Play flow"}
                  </button>
                </div>
              </div>

              <div className="sw-scroll -mx-1 overflow-x-auto px-1 pt-3 pb-2">
                <div className="flex min-w-max items-stretch gap-0">
                  {bp.components.map((comp, i) => {
                    const isActive = i === activeComp;
                    const isPast = walkStep >= 0 && i < activeComp;
                    return (
                      <div key={i} className="flex items-stretch">
                        <div
                          className={cn(
                            "relative w-36 shrink-0 rounded-xl border p-3 text-center transition-all duration-500 sw-fade-up",
                            isActive
                              ? "sw-stage-glow border-orange-400/60 bg-[#221536] scale-[1.04] z-10"
                              : isPast
                                ? "border-emerald-400/40 bg-emerald-400/5"
                                : "border-purple-500/25 bg-[#1a1230]"
                          )}
                          style={{ animationDelay: `${i * 90}ms` }}
                        >
                          <div className={cn("text-2xl mb-1 transition-transform", isActive && "scale-125")} aria-hidden>{comp.icon}</div>
                          <div className={cn("text-xs font-bold", isActive ? "text-white" : "text-purple-100")}>{comp.name}</div>
                          <div className="text-[10px] leading-tight text-purple-300/70 mt-0.5">{comp.desc}</div>
                          {isActive && (
                            <div className="absolute -top-2 left-1/2 -translate-x-1/2 rounded-full bg-orange-500 px-2 py-0.5 text-[9px] font-black uppercase tracking-wider text-white shadow-lg">
                              active
                            </div>
                          )}
                        </div>
                        {i < bp.components.length - 1 && (
                          <div className="relative flex w-10 shrink-0 items-center justify-center">
                            {/* Connector */}
                            <div className={cn(
                              "h-0.5 w-full rounded-full transition-colors duration-500",
                              isPast || isActive ? "bg-gradient-to-r from-emerald-400/70 to-orange-400/70" : "bg-purple-500/30"
                            )} />
                            {/* Travelling packet while playing */}
                            {playing && i === activeComp - 1 && (
                              <span className="sw-packet pointer-events-none absolute top-1/2 h-2 w-2 -translate-y-1/2 rounded-full bg-orange-400 shadow-[0_0_10px_2px_rgba(251,146,60,0.8)]" aria-hidden />
                            )}
                            <span className={cn("absolute right-1 text-[10px] transition-colors", isPast ? "text-emerald-300" : "text-purple-400/50")} aria-hidden>▶</span>
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Current step caption */}
              <div className="mt-1 min-h-[42px] rounded-xl border border-white/10 bg-black/30 px-4 py-2.5">
                {walkStep >= 0 ? (
                  <div className="flex items-center gap-2.5 text-sm">
                    <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-md bg-orange-500/20 text-[11px] font-black text-orange-300">{walkStep + 1}</span>
                    <span className="font-semibold text-white">{bp.flow[walkStep]}</span>
                  </div>
                ) : (
                  <p className="text-xs text-zinc-500">Press “Play flow” to watch a request travel through the system, step by step.</p>
                )}
              </div>

              {/* Step timeline dots */}
              {walkStep >= 0 && (
                <div className="mt-2.5 flex items-center gap-1.5">
                  {bp.flow.map((_, i) => (
                    <button
                      key={i}
                      onClick={() => { setPlaying(false); if (walkRef.current) clearInterval(walkRef.current); setWalkStep(i); }}
                      className={cn(
                        "h-1.5 rounded-full transition-all",
                        i === walkStep ? "w-8 bg-orange-400" : i < walkStep ? "w-3 bg-emerald-400/70" : "w-3 bg-white/15 hover:bg-white/30"
                      )}
                      aria-label={`Go to step ${i + 1}`}
                    />
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Tech choices */}
          <div className="grid gap-3 sm:grid-cols-3">
            {[
              { icon: Database, label: "Database", value: bp.db, color: "#a855f7" },
              { icon: Zap, label: "Cache", value: bp.cache, color: "#f47a20" },
              { icon: Layers, label: "Queue / Stream", value: bp.queue, color: "#f87171" },
            ].map(({ icon: Icon, label, value, color }) => (
              <div key={label} className="sw-fade-up rounded-xl border border-border bg-card p-4">
                <div className="mb-1.5 flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-muted-foreground">
                  <Icon className="size-3.5" style={{ color }} /> {label}
                </div>
                <div className="text-sm font-semibold leading-snug">{value}</div>
              </div>
            ))}
          </div>

          <div className="flex flex-wrap gap-1.5">
            {bp.cdn && <Badge variant="secondary">🌍 CDN edge delivery</Badge>}
            {bp.realtime && <Badge variant="secondary">⚡ Real-time (WebSocket)</Badge>}
            {bp.geo && <Badge variant="secondary">🗺️ Geo-aware / multi-region</Badge>}
          </div>

          {/* Trade-offs + bottleneck */}
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="rounded-xl border border-border bg-card p-4">
              <h3 className="mb-2.5 flex items-center gap-1.5 text-sm font-bold">
                <AlertTriangle className="size-4 text-amber-500" /> Trade-offs to watch
              </h3>
              <ul className="space-y-2">
                {bp.tradeoffs.map((t, i) => (
                  <li key={i} className="sw-fade-up flex gap-2 text-sm text-muted-foreground" style={{ animationDelay: `${i * 90}ms` }}>
                    <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-amber-500/70" />
                    <span>{t}</span>
                  </li>
                ))}
                {bp.tradeoffs.length === 0 && <li className="text-sm text-muted-foreground">—</li>}
              </ul>
            </div>
            <div className="flex flex-col gap-4">
              <div className="flex-1 rounded-xl border border-red-500/25 bg-red-500/[0.06] p-4">
                <h3 className="mb-2 flex items-center gap-1.5 text-sm font-bold text-red-500 dark:text-red-300">
                  <Gauge className="size-4" /> Most likely bottleneck
                </h3>
                <p className="text-sm leading-relaxed text-muted-foreground">{bp.bottleneck}</p>
              </div>
              <Button variant="outline" onClick={() => onAskAI(`Explain the architecture for: ${bp.name} (idea: ${idea}). Cover the ${bp.components.length} components, the request flow, tech trade-offs, and how it scales.`)}
                className="w-full text-xs h-10 gap-1.5">
                <Bot className="w-4 h-4" /> Ask Rishi to explain this design
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* Empty state */}
      {!bp && !loading && (
        <div className="rounded-2xl border border-dashed border-border p-10 text-center">
          <div className="text-4xl mb-3" aria-hidden>🏗️</div>
          <p className="text-sm font-semibold">Describe any app above</p>
          <p className="mx-auto mt-1 max-w-sm text-xs text-muted-foreground">
            The AI architect drafts components, request flow, tech stack, scale estimates and trade-offs — then animates the request travelling through it.
          </p>
          <div className="mt-4 flex flex-wrap justify-center gap-1.5">
            {["Components", "Flow walkthrough", "Tech choices", "Capacity", "Trade-offs"].map((f) => (
              <span key={f} className="flex items-center gap-1 rounded-full border border-border bg-muted/50 px-2.5 py-1 text-[11px] text-muted-foreground">
                <Sparkles className="size-3 text-purple-400" /> {f}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
