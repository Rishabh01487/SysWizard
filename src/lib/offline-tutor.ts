/**
 * Offline Tutor — built-in knowledge responder for Rishi.
 *
 * When no AI provider is reachable (e.g. a deployment with no
 * OPENROUTER_API_KEY and no sandbox SDK config), Rishi falls back to
 * SysWizard's local library of 200+ curated topics so the learner still
 * gets a structured, useful answer instead of a dead error bubble.
 *
 * Everything here is synchronous and dependency-free: it runs on any
 * host (Vercel, Node, edge) with zero configuration.
 */

import { getAllTopics, CATEGORIES, type FlatTopic } from "@/lib/topics";

/* ─────────────────────────────── text utils ─────────────────────────────── */

const STOPWORDS = new Set([
  "a", "an", "the", "is", "are", "was", "were", "be", "been", "being", "to",
  "of", "in", "on", "at", "by", "for", "with", "about", "into", "and", "or",
  "but", "if", "then", "than", "so", "as", "it", "its", "this", "that",
  "these", "those", "i", "you", "we", "they", "he", "she", "me", "my",
  "your", "our", "what", "which", "who", "whom", "when", "where", "why",
  "how", "do", "does", "did", "can", "could", "should", "would", "will",
  "shall", "may", "might", "must", "have", "has", "had", "not", "no", "yes",
  "explain", "tell", "describe", "give", "please", "some", "any", "there",
  "here", "from", "up", "down", "out", "over", "under", "again", "once",
  "all", "both", "each", "few", "more", "most", "other", "such", "only",
  "own", "same", "too", "very", "just", "also", "between", "vs", "versus",
  "vs.", "difference", "differences", "better", "best", "simple", "simply",
  "means", "mean", "like", "really", "actually", "know", "let", "us",
  "use", "uses", "used", "using", "work", "works", "working", "thing",
  "things", "stuff", "good", "bad", "make", "makes", "made", "want",
  "need", "different", "types", "type", "kind", "basically", "exactly",
]);

function tokenize(text: string): string[] {
  return text
    .toLowerCase()
    .replace(/[^a-z0-9+#.\s-]/g, " ")
    .split(/\s+/)
    .filter((t) => t.length > 1 && !STOPWORDS.has(t));
}

/** Convert the library's inline HTML (<strong>, <em>) into chat markdown. */
function md(html: string): string {
  return html
    .replace(/<\/?strong>/g, "**")
    .replace(/<\/?em>/g, "*")
    .replace(/<[^>]+>/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

function list(items: string[], max: number, marker = "-"): string {
  return items
    .slice(0, max)
    .map((s) => `${marker} ${md(s)}`)
    .join("\n");
}

/* ───────────────────────────── topic matching ────────────────────────────── */

interface TopicMatch {
  topic: FlatTopic;
  score: number;
  /** Question contains a token that equals one of the topic's tags (e.g. "kafka"). */
  exactTagHits: number;
}

/** Relevance score between a question's tokens and a topic. */
function matchTopic(topic: FlatTopic, tokens: string[]): TopicMatch {
  let score = 0;
  let exactTagHits = 0;
  if (!tokens.length) return { topic, score, exactTagHits };

  const title = topic.title.toLowerCase();
  const titleTokens = new Set(title.split(/[^a-z0-9]+/).filter((t) => t.length > 1));
  const desc = topic.description.toLowerCase();
  const tags = topic.tags.map((t) => t.toLowerCase());

  const joined = tokens.join(" ");

  // Whole-phrase containment — strongest signal ("what is load balancing")
  if (title.includes(joined)) score += 10;
  // Token overlap
  for (const tok of tokens) {
    if (titleTokens.has(tok)) score += 5;
    else if (title.includes(tok)) score += 3;
    for (const tag of tags) {
      if (tag === tok) {
        score += 4;
        exactTagHits++;
      } else if (tag.includes(tok) || tok.includes(tag)) {
        score += 2;
      }
    }
    if (desc.includes(tok)) score += 1;
  }
  return { topic, score, exactTagHits };
}

function rankTopics(question: string, contextTopic?: string): TopicMatch[] {
  const all = getAllTopics();
  const tokens = tokenize(question);
  const context = contextTopic?.toLowerCase() ?? "";

  return all
    .map((t) => {
      const m = matchTopic(t, tokens);
      // Gentle boost for the topic the user is currently viewing
      if (context && t.title.toLowerCase().includes(context)) m.score += 2;
      return m;
    })
    .filter((m) => m.score > 0)
    .sort((a, b) => b.score - a.score);
}

/** Is this match strong enough to give a confident topic answer? */
function isStrongMatch(m: TopicMatch): boolean {
  return m.score >= 8 || m.exactTagHits >= 1;
}

/* ──────────────────────────── answer builders ────────────────────────────── */

const FOOTER = (t: FlatTopic) =>
  `—\n🧠 Answered from SysWizard's built-in library. Open the ${t.icon} **${t.title}** topic in the sidebar for the step-by-step animation.`;

function topicAnswer(t: FlatTopic): string {
  const parts: string[] = [];

  parts.push(`${t.icon} **${t.title}** — ${md(t.content.overview)}`);

  if (t.content.howItWorks.length) {
    parts.push(
      "**How it works**\n" +
        t.content.howItWorks
          .slice(0, 6)
          .map((s, i) => `${i + 1}. ${md(s)}`)
          .join("\n"),
    );
  }

  if (t.content.keyConcepts.length) {
    parts.push("**Key concepts**\n" + list(t.content.keyConcepts, 5));
  }

  if (t.content.realWorld) {
    parts.push(`**In the real world**\n${md(t.content.realWorld)}`);
  }

  const { pros, cons } = t.content.tradeoffs;
  const tradeoffs: string[] = [];
  if (pros.length) tradeoffs.push(`✅ Pros: ${pros.slice(0, 3).join("; ")}`);
  if (cons.length) tradeoffs.push(`⚠️ Cons: ${cons.slice(0, 3).join("; ")}`);
  if (tradeoffs.length) parts.push(`**Trade-offs**\n${tradeoffs.join("\n")}`);

  if (t.content.interviewTips.length) {
    parts.push("**Interview tip**\n" + list(t.content.interviewTips, 2));
  }

  parts.push(FOOTER(t));
  return parts.join("\n\n");
}

function compareAnswer(a: FlatTopic, b: FlatTopic): string {
  const block = (t: FlatTopic) =>
    `${t.icon} **${t.title}**\n${md(t.content.overview)}\n` +
    `✅ ${t.content.tradeoffs.pros.slice(0, 3).join("; ") || "—"}\n` +
    `⚠️ ${t.content.tradeoffs.cons.slice(0, 3).join("; ") || "—"}`;

  return [
    `**${a.title} vs ${b.title}** — here's the honest comparison:`,
    block(a),
    block(b),
    "**How to choose**\n" +
      `- Reach for **${a.title}** when its pros matter most: ${a.content.tradeoffs.pros[0]?.toLowerCase() ?? "it fits your requirements"}.`,
    `- Reach for **${b.title}** when ${b.content.tradeoffs.pros[0]?.toLowerCase() ?? "your requirements favor it"} matters more.`,
    `Both appear across real systems — check ${a.icon} **${a.title}** and ${b.icon} **${b.title}** in the sidebar for animations of each.`,
  ].join("\n\n");
}

function designAnswer(question: string, ranked: TopicMatch[]): string {
  const components = ranked.slice(0, 5).map((m) => m.topic);
  const compLines = components
    .map((t) => `${t.icon} **${t.title}** — ${md(t.description)}`)
    .join("\n");

  return [
    "Great idea! Here's the framework I'd use to design it (and the SysWizard topics that map to each step):",
    "**1. Clarify requirements** — functional (what must it do?) and non-functional (scale? latency budget? consistency needs?).\n" +
      "📐 **System Design Process** covers the full framework.",
    "**2. Back-of-envelope estimation** — users, requests/sec, storage, read/write ratio. Numbers drive every later choice.\n" +
      "⏱️ **Latency & Throughput** + 📈 **Vertical vs Horizontal Scaling**.",
    "**3. High-level architecture** — client → API gateway → services → storage, with a cache and a queue in the hot path.",
    "**4. Components you'll likely need for this idea**\n" + (compLines || "- Start with the ⚖️ Load Balancing and ⚡ Caching topics — they're in nearly every design."),
    "**5. Deep-dive + bottlenecks** — pick the 1-2 riskiest components, discuss failure modes, and state trade-offs explicitly.",
    "—\n🧠 Answered from SysWizard's built-in library. Ask me about any component above for a deeper dive!",
  ].join("\n\n");
}

function roadmapAnswer(): string {
  const catLines = CATEGORIES
    .map((c) => `${c.icon} **${c.name}** (${c.topics.length} topics)`)
    .join("\n");
  return [
    "Here's the recommended learning path through SysWizard:",
    catLines,
    "Work through them in that order — fundamentals first, then infrastructure, then the distributed-systems deep waters. Watch each animation, read the notes, and quiz yourself in the Game Arena.",
    "—\n🧠 Answered from SysWizard's built-in library. Ask me about any topic for a full explanation!",
  ].join("\n\n");
}

function greetAnswer(): string {
  return [
    "Hey! I'm **Rishi**, your system design mentor 🧙",
    "Ask me things like:\n- What is load balancing?\n- Kafka vs RabbitMQ?\n- Design a URL shortener\n- Explain the CAP theorem",
    "🧠 Heads up: this deployment is running on my built-in knowledge base (200+ curated topics), so I answer best on system design, distributed systems, DSA, and full-stack topics.",
  ].join("\n\n");
}

function capabilityAnswer(): string {
  return [
    "Here's what I can do:",
    "- **Explain any topic** in the SysWizard library — caching, sharding, CAP theorem, Raft, consistent hashing, and 200+ more",
    "- **Compare technologies** — ask \"X vs Y\" (e.g. Kafka vs RabbitMQ, SQL vs NoSQL)",
    "- **Walk you through a design** — describe an app idea and I'll outline the architecture framework and the components to study",
    "- **Point you to animations** — every answer maps to a step-by-step visualization in the sidebar",
    "🧠 Currently answering from the built-in knowledge base on this deployment.",
  ].join("\n\n");
}

function fallbackAnswer(ranked: TopicMatch[]): string {
  if (ranked.length) {
    const suggestions = ranked
      .slice(0, 4)
      .map((m) => `${m.topic.icon} **${m.topic.title}** — ${md(m.topic.description)}`)
      .join("\n");
    return [
      "I don't have that one in my built-in knowledge bank, but here are the closest topics I *can* explain in depth:",
      suggestions,
      "—\n🧠 Answered from SysWizard's built-in library. Tip: ask \"What is X?\" or \"X vs Y\" for best results.",
    ].join("\n\n");
  }
  return [
    "Hmm, that one's outside my built-in knowledge bank on this deployment.",
    "Try asking about topics like **caching**, **load balancing**, **CAP theorem**, **Kafka vs RabbitMQ**, **database sharding**, **consistent hashing**, or describe an app you want to design.",
    "🧠 Tip: on this deployment I answer from SysWizard's local library of 200+ topics — no cloud AI is configured.",
  ].join("\n\n");
}

/* ─────────────────────────────── main entry ──────────────────────────────── */

/**
 * Produce a structured answer from the built-in topic library.
 * Returns a markdown string (Rishi's chat bubble renders **bold** and
 * `code`).
 */
export function offlineAnswer(question: string, contextTopic?: string): string {
  const q = (question || "").trim();
  if (!q) return greetAnswer();

  const lower = q.toLowerCase();

  /* Intent: greeting */
  if (
    /^(hi|hey|hello|yo|sup|namaste|hola|good (morning|afternoon|evening))\b/.test(lower) &&
    q.length < 30
  ) {
    return greetAnswer();
  }

  /* Intent: thanks */
  if (/(thank|thanks|thx|appreciate|awesome|great job|nice work)/.test(lower) && q.length < 40) {
    return "Anytime! Keep the questions coming — every topic you master makes you a stronger engineer 💪";
  }

  /* Intent: capabilities */
  if (/(what can you (do|help)|who are you|how (do|to) (i )?use (this|the app)|what are you)/.test(lower)) {
    return capabilityAnswer();
  }

  /* Intent: roadmap */
  if (/(roadmap|learning path|where (do|should) i start|study plan|how (do|to) learn)/.test(lower)) {
    return roadmapAnswer();
  }

  const ranked = rankTopics(q, contextTopic);

  /* Intent: design question */
  if (/\b(design|architect|build|create)\b.*\b(app|system|service|platform|backend|clone|api|website|feed|shortener|game|chat|stream)\b/.test(lower) || /^design\b/.test(lower)) {
    return designAnswer(q, ranked);
  }

  /* Intent: comparison — "X vs Y" (needs two reasonably-scored topics) */
  if (/\bvs\.?\b|compare|difference between/.test(lower) && ranked.length >= 2 && ranked[1].score >= 4) {
    return compareAnswer(ranked[0].topic, ranked[1].topic);
  }

  /* Intent: direct topic question */
  if (ranked.length && isStrongMatch(ranked[0])) {
    return topicAnswer(ranked[0].topic);
  }

  /* Intent: loose topic mention (weaker threshold when user is inside a topic) */
  if (contextTopic && ranked.length) {
    const ctx = getAllTopics().find((t) => t.title.toLowerCase().includes(contextTopic.toLowerCase()));
    if (ctx) return topicAnswer(ctx);
  }

  return fallbackAnswer(ranked);
}
