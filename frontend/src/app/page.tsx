/* ============================================================
   Main Page — Split-screen layout
   ============================================================
   Layout:
     ┌──────────────────────────────────────────────┐
     │                   Header                      │
     ├──────────────┬───────────────────────────────┤
     │              │                               │
     │  Chat Panel  │      Browser View             │
     │   (left)     │       (right)                 │
     │              │                               │
     │              ├───────────────────────────────┤
     │              │     Action Timeline           │
     │              │      (bottom-right)           │
     └──────────────┴───────────────────────────────┘
   ============================================================ */

"use client";

import { useState } from "react";
import { useWebSocket } from "@/hooks/useWebSocket";
import { useAgentStore } from "@/store/agentStore";
import Header from "@/components/Header";
import ChatPanel from "@/components/ChatPanel";
import BrowserView from "@/components/BrowserView";
import ActionTimeline from "@/components/ActionTimeline";
import ExportPanel from "@/components/ExportPanel";

export default function Home() {
  const { connected, sendQuery, stopAgent } = useWebSocket();
  const status = useAgentStore((s) => s.status);
  const [browserFocused, setBrowserFocused] = useState(false);

  return (
    <div className="h-screen flex flex-col bg-[#0a0e17] text-white overflow-hidden">
      {/* Top Header */}
      <Header connected={connected} />

      {/* Main Content Area */}
      <div className="flex-1 flex min-h-0">
        {/* ═══════ LEFT: Chat Panel ═══════ */}
        <div className="w-[380px] flex-shrink-0 border-r border-white/5 flex flex-col">
          {/* Export buttons above chat when report is ready */}
          {status === "done" && (
            <div className="flex-shrink-0 border-b border-white/5 px-4 py-2 flex items-center justify-between">
              <span className="text-[10px] text-slate-500 uppercase tracking-wider font-medium">
                Export Report
              </span>
              <ExportPanel />
            </div>
          )}
          <div className="flex-1 min-h-0">
            <ChatPanel onSend={sendQuery} onStop={stopAgent} connected={connected} />
          </div>
        </div>

        {/* ═══════ RIGHT: Browser + Timeline ═══════ */}
        <div className="flex-1 min-h-0 min-w-0 grid" style={{ gridTemplateRows: browserFocused ? "minmax(0, 2.6fr) minmax(180px, 1fr)" : "minmax(0, 3fr) minmax(220px, 2fr)" }}>
          {/* Browser View (top-right) */}
          <div className="min-h-0 border-b border-white/5">
            <BrowserView
              expanded={browserFocused}
              onToggleExpanded={() => setBrowserFocused((current) => !current)}
            />
          </div>

          {/* Action Timeline (bottom-right) */}
          <div className="min-h-0">
            <ActionTimeline />
          </div>
        </div>
      </div>
    </div>
  );
}
