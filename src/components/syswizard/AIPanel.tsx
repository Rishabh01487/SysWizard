"use client";

import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Bot, Send, X, Loader2, Sparkles, RefreshCw } from "lucide-react";

interface Message {
  role: "user" | "assistant";
  content: string;
}

interface AIPanelProps {
  open: boolean;
  onClose: () => void;
  currentTopic?: string;
  seed?: string;
}

const SUGGESTIONS = [
  "Explain load balancing simply",
  "When should I use Kafka vs RabbitMQ?",
  "Design a URL shortener",
  "What is the CAP theorem?",
];

export function AIPanel({ open, onClose, currentTopic, seed }: AIPanelProps) {
  const [messages, setMessages] = useState<Message[]>([
    {
      role: "assistant",
      content:
        "🧙‍♂️ I'm **Rishi**, your system design AI mentor. Ask me about any topic — architecture, algorithms, scaling, interview prep — or describe an app you want to design!",
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [model, setModel] = useState("");
  const [offlineMode, setOfflineMode] = useState(false);
  const [retryPrompt, setRetryPrompt] = useState<string | null>(null);
  const [elapsed, setElapsed] = useState(0);
  const scrollRef = useRef<HTMLDivElement>(null);
  const seedSentRef = useRef("");

  // Auto-send seed prompt when opened from Design Generator
  useEffect(() => {
    if (open && seed && seed.trim() && seedSentRef.current !== seed) {
      seedSentRef.current = seed;
      void send(seed);
    }
  }, [open, seed]);

  // Elapsed-seconds counter while thinking (so it never looks frozen)
  useEffect(() => {
    if (!loading) { setElapsed(0); return; }
    const t0 = Date.now();
    const iv = setInterval(() => setElapsed(Math.floor((Date.now() - t0) / 1000)), 1000);
    return () => clearInterval(iv);
  }, [loading]);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, loading]);

  /** Single POST to /api/ai with a hard timeout. */
  async function callApi(msgs: Message[], topic?: string): Promise<{ response: string; model?: string; source?: string }> {
    const res = await fetch("/api/ai", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ messages: msgs, topic }),
      signal: AbortSignal.timeout(50_000),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || `Request failed (${res.status})`);
    if (!data.response) throw new Error("Empty response");
    return data;
  }

  async function send(text: string, isRetry = false) {
    const trimmed = text.trim();
    if (!trimmed || loading) return;
    setInput("");
    if (isRetry) {
      // Drop the previous error bubble before retrying
      setMessages((m) => m.filter((x) => x.role !== "assistant" || !x.content.startsWith("⚠️")));
    } else {
      setMessages((m) => [...m, { role: "user", content: trimmed }]);
    }
    setRetryPrompt(null);
    setLoading(true);

    // Build the message list for the API (all messages + this prompt)
    const history = isRetry
      ? messages.filter((x) => x.role !== "assistant" || !x.content.startsWith("⚠️"))
      : [...messages, { role: "user" as const, content: trimmed }];

    try {
      let data: { response: string; model?: string; source?: string };
      try {
        data = await callApi(history, currentTopic);
      } catch {
        // One automatic retry — transient network hiccups shouldn't kill the chat
        await new Promise((r) => setTimeout(r, 1200));
        data = await callApi(history, currentTopic);
      }
      if (data.model && typeof data.model === "string") setModel(data.model);
      setOfflineMode(data.source === "offline");
      setMessages((m) => [...m, { role: "assistant", content: data.response }]);
    } catch {
      setRetryPrompt(trimmed);
      setMessages((m) => [
        ...m,
        {
          role: "assistant",
          content:
            "⚠️ Rishi couldn't reach the AI service just now — the connection may have hiccupped. Tap **Retry** below, or ask again in a moment.",
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  if (!open) return null;

  return (
    <aside className="fixed right-0 top-0 bottom-0 w-[380px] max-w-[92vw] z-50 flex flex-col bg-popover border-l border-border shadow-2xl sw-slide-in-right">
      {/* Header */}
      <div className="flex items-center gap-2.5 px-4 py-3 border-b border-border"
        style={{ background: "var(--grad-primary)" }}>
        <div className="w-8 h-8 rounded-lg bg-white/20 flex items-center justify-center">
          <Bot className="w-5 h-5 text-white" />
        </div>
        <div className="flex-1">
          <h3 className="text-white font-bold text-sm">Rishi — System Design AI</h3>
          <p className="text-white/70 text-[11px] truncate">
            {offlineMode
              ? "🧠 Built-in knowledge mode"
              : model
                ? `Powered by ${prettyModelName(model)}`
                : "Ask me anything about systems"}
          </p>
        </div>
        <Button variant="ghost" size="icon" onClick={onClose} className="text-white hover:bg-white/15 h-8 w-8">
          <X className="w-4 h-4" />
        </Button>
      </div>

      {/* Messages */}
      <div ref={scrollRef} className="flex-1 overflow-y-auto sw-scroll px-3 py-4 space-y-3">
        {offlineMode && (
          <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 px-3 py-2.5 text-[11px] leading-relaxed text-amber-700 dark:text-amber-300">
            <strong className="font-semibold">Built-in knowledge mode</strong> — no AI provider is
            configured on this deployment, so I&apos;m answering from SysWizard&apos;s local library
            of 200+ topics. Ask &quot;What is X?&quot; or &quot;X vs Y&quot; for best results.
          </div>
        )}
        {messages.map((m, i) => (
          <div
            key={i}
            className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}
          >
            <div
              className={`max-w-[85%] rounded-2xl px-3.5 py-2.5 text-sm leading-relaxed ${
                m.role === "user"
                  ? "bg-primary text-primary-foreground rounded-br-md"
                  : "bg-muted text-foreground rounded-bl-md"
              }`}
            >
              <FormattedContent content={m.content} />
            </div>
          </div>
        ))}
        {loading && (
          <div className="flex justify-start">
            <div className="bg-muted rounded-2xl rounded-bl-md px-4 py-3 flex items-center gap-2 text-sm text-muted-foreground">
              <Loader2 className="w-4 h-4 animate-spin" /> Thinking{elapsed > 3 ? `… ${elapsed}s` : "…"}
            </div>
          </div>
        )}
        {!loading && retryPrompt && (
          <div className="flex justify-center">
            <button
              onClick={() => send(retryPrompt, true)}
              className="flex items-center gap-1.5 text-xs font-semibold px-3.5 py-2 rounded-full bg-primary/10 border border-primary/30 text-primary hover:bg-primary/20 transition-colors"
            >
              <RefreshCw className="w-3.5 h-3.5" /> Retry last question
            </button>
          </div>
        )}
      </div>

      {/* Suggestions */}
      {messages.length <= 1 && (
        <div className="px-3 pb-2 flex flex-wrap gap-1.5">
          {SUGGESTIONS.map((s) => (
            <button
              key={s}
              onClick={() => send(s)}
              className="text-[11px] px-2.5 py-1.5 rounded-full bg-muted hover:bg-accent/20 border border-border text-muted-foreground hover:text-foreground transition-colors flex items-center gap-1"
            >
              <Sparkles className="w-3 h-3" /> {s}
            </button>
          ))}
        </div>
      )}

      {/* Input */}
      <div className="p-3 border-t border-border flex gap-2">
        <Input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter") send(input); }}
          placeholder="Ask about system design..."
          className="flex-1 h-10 bg-muted/50"
          disabled={loading}
        />
        <Button
          size="icon"
          onClick={() => send(input)}
          disabled={loading || !input.trim()}
          className="h-10 w-10 text-white border-0 shrink-0"
          style={{ background: "var(--grad-primary)" }}
        >
          <Send className="w-4 h-4" />
        </Button>
      </div>
    </aside>
  );
}

/** Minimal markdown-ish formatter for **bold**, `code`, and line breaks */
function FormattedContent({ content }: { content: string }) {
  const html = content
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/`([^`]+)`/g, '<code style="font-family:monospace;background:rgba(0,0,0,0.15);padding:0.1rem 0.3rem;border-radius:3px;font-size:0.85em">$1</code>')
    .replace(/\n/g, "<br />");
  return <div dangerouslySetInnerHTML={{ __html: html }} />;
}

/** "z-ai/glm-5.3:free" → "GLM 5.3 (free)" for the header badge. */
const MODEL_ACRONYMS = new Set(["glm", "gpt", "ai", "vl", "b"]);
function prettyModelName(m: string): string {
  if (m === "built-in-knowledge") return "SysWizard's built-in library";
  if (m === "openrouter/free") return "OpenRouter free models";
  const short = m.split("/").pop() ?? m;
  const cleaned = short.replace(/:free$/, " (free)").replace(/[-_]/g, " ");
  return cleaned
    .split(" ")
    .map((w) => {
      const lw = w.toLowerCase();
      if (MODEL_ACRONYMS.has(lw)) return lw.toUpperCase();
      return w.charAt(0).toUpperCase() + w.slice(1);
    })
    .join(" ");
}
