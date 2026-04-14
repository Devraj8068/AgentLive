/* ============================================================
   ChatPanel — Left-side chat interface with conversation memory
   ============================================================ */

"use client";

import { useState, useRef, useEffect, type FormEvent } from "react";
import { useAgentStore } from "@/store/agentStore";
import Markdown from "react-markdown";
import clsx from "clsx";
import {
  Send,
  Square,
  Loader2,
  User,
  Bot,
  Trash2,
  Sparkles,
} from "lucide-react";

interface ChatPanelProps {
  onSend: (message: string, history: { role: string; content: string }[]) => void;
  onStop: () => void;
  connected: boolean;
}

export default function ChatPanel({ onSend, onStop, connected }: ChatPanelProps) {
  const [input, setInput] = useState("");
  const scrollRef = useRef<HTMLDivElement>(null);

  const messages = useAgentStore((s) => s.messages);
  const status = useAgentStore((s) => s.status);
  const error = useAgentStore((s) => s.error);
  const addMessage = useAgentStore((s) => s.addMessage);
  const clearMessages = useAgentStore((s) => s.clearMessages);
  const resetSession = useAgentStore((s) => s.resetSession);

  const isActive = status === "starting" || status === "researching";
  const isReady = connected && !isActive;

  /* Auto-scroll to bottom on new messages */
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, status]);

  /* Submit handler */
  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    const text = input.trim();
    if (!text || !isReady) return;

    // Add user message to store
    addMessage({
      id: `user-${Date.now()}`,
      role: "user",
      content: text,
      timestamp: new Date().toLocaleTimeString(),
    });

    // Build history from existing messages
    const history = messages.map((m) => ({
      role: m.role,
      content: m.content,
    }));

    setInput("");
    onSend(text, history);
  };

  /* Clear all */
  const handleClear = () => {
    clearMessages();
    resetSession();
  };

  /* Example prompts */
  const examples = [
    "Compare the top open-source browser automation frameworks",
    "What are the best AI agent projects for QA workflows?",
    "Navigate to news.ycombinator.com and summarize top stories",
  ];

  return (
    <div className="flex flex-col h-full bg-slate-950/40">
      {/* Panel Header */}
      <div className="flex-shrink-0 flex items-center justify-between px-4 py-3 border-b border-white/5">
        <div className="flex items-center gap-2">
          <Sparkles className="w-4 h-4 text-cyan-400" />
          <span className="text-sm font-semibold text-white">Research Chat</span>
          {messages.length > 0 && (
            <span className="text-[10px] text-slate-500 bg-slate-800 px-1.5 py-0.5 rounded-full">
              {messages.length} msgs
            </span>
          )}
        </div>
        <button
          onClick={handleClear}
          className="text-slate-500 hover:text-red-400 transition-colors p-1 rounded"
          title="Clear conversation"
        >
          <Trash2 className="w-3.5 h-3.5" />
        </button>
      </div>

      {/* Messages Area */}
      <div ref={scrollRef} className="flex-1 overflow-y-auto px-4 py-3 space-y-3">
        {messages.length === 0 && (
          <div className="flex flex-col items-center justify-center h-full gap-4 text-center">
            <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-cyan-500/20 to-blue-500/20 flex items-center justify-center">
              <Bot className="w-6 h-6 text-cyan-400" />
            </div>
            <div>
              <p className="text-sm font-medium text-slate-300">
                AI Research Agent
              </p>
              <p className="text-xs text-slate-500 mt-1 max-w-[240px]">
                Ask a research question. The agent will browse the web, analyze sources,
                and stream results in real-time.
              </p>
            </div>
            <div className="space-y-2 w-full max-w-[280px]">
              <p className="text-[10px] uppercase tracking-wider text-slate-600 font-medium">
                Try asking
              </p>
              {examples.map((ex, i) => (
                <button
                  key={i}
                  onClick={() => setInput(ex)}
                  className="w-full text-left text-xs text-slate-400 bg-slate-800/50 hover:bg-slate-800 border border-white/5 rounded-xl px-3 py-2.5 transition-colors"
                >
                  {ex}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg) => (
          <div
            key={msg.id}
            className={clsx(
              "flex gap-2.5",
              msg.role === "user" ? "flex-row-reverse" : "flex-row"
            )}
          >
            {/* Avatar */}
            <div
              className={clsx(
                "w-7 h-7 rounded-lg flex-shrink-0 flex items-center justify-center",
                msg.role === "user"
                  ? "bg-blue-500/20"
                  : "bg-gradient-to-br from-cyan-500/20 to-emerald-500/20"
              )}
            >
              {msg.role === "user" ? (
                <User className="w-3.5 h-3.5 text-blue-400" />
              ) : (
                <Bot className="w-3.5 h-3.5 text-cyan-400" />
              )}
            </div>

            {/* Bubble */}
            <div
              className={clsx(
                "max-w-[85%] rounded-2xl px-3.5 py-2.5 text-sm leading-relaxed",
                msg.role === "user"
                  ? "bg-blue-600/20 text-blue-100 rounded-tr-md"
                  : "bg-slate-800/60 text-slate-200 rounded-tl-md"
              )}
            >
              {msg.role === "assistant" ? (
                <div className="prose prose-sm prose-invert max-w-none prose-headings:text-cyan-300 prose-strong:text-white prose-a:text-cyan-400">
                  <Markdown>{msg.content}</Markdown>
                </div>
              ) : (
                <p>{msg.content}</p>
              )}
              <p className="text-[10px] text-slate-500 mt-1.5">{msg.timestamp}</p>
            </div>
          </div>
        ))}

        {/* Typing indicator */}
        {isActive && (
          <div className="flex items-center gap-2.5">
            <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-cyan-500/20 to-emerald-500/20 flex items-center justify-center">
              <Bot className="w-3.5 h-3.5 text-cyan-400" />
            </div>
            <div className="bg-slate-800/60 rounded-2xl rounded-tl-md px-4 py-3">
              <div className="flex gap-1.5">
                <div className="w-2 h-2 rounded-full bg-cyan-400 animate-bounce" style={{ animationDelay: "0ms" }} />
                <div className="w-2 h-2 rounded-full bg-cyan-400 animate-bounce" style={{ animationDelay: "150ms" }} />
                <div className="w-2 h-2 rounded-full bg-cyan-400 animate-bounce" style={{ animationDelay: "300ms" }} />
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Input Area */}
      <div className="flex-shrink-0 border-t border-white/5 px-3 py-3">
        {!connected && (
          <div className="mb-2 rounded-lg border border-amber-500/20 bg-amber-500/10 px-3 py-2 text-xs text-amber-200">
            Connecting to backend websocket...
          </div>
        )}
        {error && connected && (
          <div className="mb-2 rounded-lg border border-red-500/20 bg-red-500/10 px-3 py-2 text-xs text-red-200">
            {error}
          </div>
        )}
        <form onSubmit={handleSubmit} className="flex gap-2">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={
              !connected
                ? "Waiting for live connection..."
                : isActive
                  ? "Agent is working..."
                  : "Ask a research question..."
            }
            disabled={!connected || isActive}
            className="flex-1 bg-slate-800/50 border border-white/10 rounded-xl px-4 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-cyan-500/50 focus:ring-1 focus:ring-cyan-500/20 disabled:opacity-50 transition-all"
          />
          {isActive ? (
            <button
              type="button"
              onClick={onStop}
              className="flex-shrink-0 w-10 h-10 rounded-xl bg-red-500/20 hover:bg-red-500/30 text-red-400 flex items-center justify-center transition-colors"
              title="Stop agent"
            >
              <Square className="w-4 h-4" />
            </button>
          ) : (
            <button
              type="submit"
              disabled={!input.trim() || !connected}
              className="flex-shrink-0 w-10 h-10 rounded-xl bg-cyan-500/20 hover:bg-cyan-500/30 text-cyan-400 flex items-center justify-center transition-colors disabled:opacity-30"
              title="Send"
            >
              <Send className="w-4 h-4" />
            </button>
          )}
        </form>
      </div>
    </div>
  );
}
