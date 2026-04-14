/* ============================================================
   Header — Top navigation bar
   ============================================================ */

"use client";

import { useAgentStore } from "@/store/agentStore";
import { Activity, Wifi, WifiOff } from "lucide-react";
import clsx from "clsx";
import AgentLiveLogo from "@/components/AgentLiveLogo";

interface HeaderProps {
  connected: boolean;
}

export default function Header({ connected }: HeaderProps) {
  const status = useAgentStore((s) => s.status);

  const statusConfig: Record<string, { label: string; color: string }> = {
    idle: { label: "Ready", color: "bg-slate-400" },
    starting: { label: "Starting", color: "bg-amber-400 animate-pulse" },
    researching: { label: "Researching", color: "bg-cyan-400 animate-pulse" },
    done: { label: "Complete", color: "bg-emerald-400" },
    error: { label: "Error", color: "bg-red-400" },
    stopped: { label: "Stopped", color: "bg-slate-400" },
  };

  const { label, color } = statusConfig[status] ?? statusConfig.idle;

  return (
    <header className="h-14 flex-shrink-0 border-b border-white/10 bg-slate-900/80 backdrop-blur-md flex items-center justify-between px-5">
      <div className="flex items-center gap-3">
        <div className="flex items-center gap-2">
          <AgentLiveLogo className="w-7 h-7" />
          <span className="text-base font-bold text-white tracking-tight">
            AgentLive
          </span>
        </div>
        <span className="text-[11px] font-medium text-slate-400 bg-slate-800 px-2 py-0.5 rounded-full">
          v2.0
        </span>
      </div>

      <div className="flex items-center gap-4">
        {/* Agent status pill */}
        <div className="flex items-center gap-2 bg-slate-800/80 rounded-full px-3 py-1">
          <Activity className="w-3.5 h-3.5 text-slate-400" />
          <div className={clsx("w-2 h-2 rounded-full", color)} />
          <span className="text-xs font-medium text-slate-300">{label}</span>
        </div>

        {/* Connection indicator */}
        <div className="flex items-center gap-1.5">
          {connected ? (
            <Wifi className="w-3.5 h-3.5 text-emerald-400" />
          ) : (
            <WifiOff className="w-3.5 h-3.5 text-red-400" />
          )}
          <span
            className={clsx(
              "text-[11px] font-medium",
              connected ? "text-emerald-400" : "text-red-400"
            )}
          >
            {connected ? "Live" : "Offline"}
          </span>
        </div>
      </div>
    </header>
  );
}
