/* ============================================================
   ActionTimeline — Bottom panel showing agent step-by-step log
   ============================================================
   Displays a structured timeline of agent actions with:
   - Step number
   - Action name with icon
   - Status (running/completed/failed)
   - Arguments / result preview
   - Timestamps
   - Summary vs Detailed view toggle
   ============================================================ */

"use client";

import { useRef, useEffect } from "react";
import { useAgentStore } from "@/store/agentStore";
import clsx from "clsx";
import {
  Globe,
  Search,
  BookOpen,
  Eye,
  MousePointer,
  Keyboard,
  Link2,
  Camera,
  Compass,
  X,
  Check,
  Loader2,
  ChevronDown,
  ChevronUp,
  ListFilter,
  Clock,
  Brain,
} from "lucide-react";

const ACTION_ICONS: Record<string, React.ElementType> = {
  open_browser: Globe,
  go_to_google: Search,
  search_google: Search,
  visit_and_read: BookOpen,
  deep_read_page: Eye,
  close_browser: X,
  take_screenshot: Camera,
  navigate_to_url: Compass,
  click_element: MousePointer,
  fill_input: Keyboard,
  get_page_links: Link2,
};

const ACTION_LABELS: Record<string, string> = {
  open_browser: "Opening Browser",
  go_to_google: "Going to Google",
  search_google: "Searching Google",
  visit_and_read: "Reading Page",
  deep_read_page: "Deep Reading",
  close_browser: "Closing Browser",
  take_screenshot: "Taking Screenshot",
  navigate_to_url: "Navigating",
  click_element: "Clicking Element",
  fill_input: "Filling Input",
  get_page_links: "Getting Links",
};

export default function ActionTimeline() {
  const steps = useAgentStore((s) => s.steps);
  const thoughts = useAgentStore((s) => s.thoughts);
  const viewMode = useAgentStore((s) => s.viewMode);
  const toggleViewMode = useAgentStore((s) => s.toggleViewMode);
  const status = useAgentStore((s) => s.status);
  const scrollRef = useRef<HTMLDivElement>(null);

  /* Auto-scroll to latest step */
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [steps, thoughts]);

  /* Merge steps and thoughts into unified timeline */
  const timeline = [
    ...thoughts.map((t, i) => ({
      kind: "thought" as const,
      sortKey: i * 0.5,
      data: t,
    })),
    ...steps.map((s) => ({
      kind: "step" as const,
      sortKey: s.id,
      data: s,
    })),
  ].sort((a, b) => a.sortKey - b.sortKey);

  return (
    <div className="flex flex-col h-full bg-slate-950/40">
      {/* Panel Header */}
      <div className="flex-shrink-0 flex items-center justify-between px-4 py-2.5 border-b border-white/5">
        <div className="flex items-center gap-2">
          <ListFilter className="w-3.5 h-3.5 text-slate-400" />
          <span className="text-xs font-semibold text-slate-300 uppercase tracking-wider">
            Agent Activity
          </span>
          {steps.length > 0 && (
            <span className="text-[10px] text-cyan-400 bg-cyan-500/10 px-1.5 py-0.5 rounded-full font-medium">
              {steps.length} steps
            </span>
          )}
        </div>
        <button
          onClick={toggleViewMode}
          className="flex items-center gap-1 text-[10px] px-2 py-1 rounded-md bg-slate-800/50 text-slate-400 hover:text-slate-300 transition-colors uppercase tracking-wider font-medium"
        >
          {viewMode === "summary" ? (
            <>
              <ChevronDown className="w-3 h-3" /> Detail
            </>
          ) : (
            <>
              <ChevronUp className="w-3 h-3" /> Summary
            </>
          )}
        </button>
      </div>

      {/* Timeline */}
      <div ref={scrollRef} className="flex-1 overflow-y-auto px-3 py-2">
        {timeline.length === 0 ? (
          <div className="flex items-center justify-center h-full">
            <p className="text-xs text-slate-600">
              {status === "idle"
                ? "Agent activity will appear here..."
                : "Waiting for first action..."}
            </p>
          </div>
        ) : (
          <div className="space-y-1">
            {timeline.map((item, idx) => {
              if (item.kind === "thought") {
                const thought = item.data as (typeof thoughts)[0];
                return (
                  <div
                    key={`thought-${idx}`}
                    className="flex items-start gap-2 px-2 py-1.5"
                  >
                    <Brain className="w-3 h-3 text-purple-400 mt-0.5 flex-shrink-0" />
                    <p className="text-[11px] text-purple-300/80 italic">
                      {thought.text}
                    </p>
                  </div>
                );
              }

              const step = item.data as (typeof steps)[0];
              const Icon = ACTION_ICONS[step.action] || Globe;
              const label = ACTION_LABELS[step.action] || step.action;

              return (
                <div
                  key={`step-${step.id}`}
                  className={clsx(
                    "flex items-start gap-2.5 rounded-lg px-2.5 py-2 transition-colors",
                    step.status === "running" && "bg-cyan-500/5",
                    step.status === "completed" && "bg-slate-800/20",
                    step.status === "failed" && "bg-red-500/5"
                  )}
                >
                  {/* Step number */}
                  <div className="flex-shrink-0 w-5 h-5 rounded-md bg-slate-800 flex items-center justify-center">
                    <span className="text-[10px] font-bold text-slate-400 tabular-nums">
                      {step.id}
                    </span>
                  </div>

                  {/* Icon */}
                  <div
                    className={clsx(
                      "flex-shrink-0 w-6 h-6 rounded-md flex items-center justify-center",
                      step.status === "running" && "bg-cyan-500/10",
                      step.status === "completed" && "bg-emerald-500/10",
                      step.status === "failed" && "bg-red-500/10"
                    )}
                  >
                    <Icon
                      className={clsx(
                        "w-3 h-3",
                        step.status === "running" && "text-cyan-400",
                        step.status === "completed" && "text-emerald-400",
                        step.status === "failed" && "text-red-400"
                      )}
                    />
                  </div>

                  {/* Content */}
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-medium text-slate-200">
                        {label}
                      </span>

                      {/* Status badge */}
                      {step.status === "running" && (
                        <Loader2 className="w-3 h-3 text-cyan-400 animate-spin" />
                      )}
                      {step.status === "completed" && (
                        <Check className="w-3 h-3 text-emerald-400" />
                      )}
                      {step.status === "failed" && (
                        <X className="w-3 h-3 text-red-400" />
                      )}
                    </div>

                    {/* Detailed info */}
                    {viewMode === "detailed" && (
                      <>
                        {step.args && (
                          <p className="text-[10px] text-slate-500 font-mono mt-0.5 truncate">
                            {step.args}
                          </p>
                        )}
                        {step.result && (
                          <p className="text-[10px] text-slate-500 mt-0.5 truncate">
                            → {step.result}
                          </p>
                        )}
                      </>
                    )}
                  </div>

                  {/* Timestamp */}
                  <div className="flex-shrink-0 flex items-center gap-1">
                    <Clock className="w-2.5 h-2.5 text-slate-600" />
                    <span className="text-[10px] text-slate-600 font-mono tabular-nums">
                      {step.timestamp}
                    </span>
                  </div>
                </div>
              );
            })}

            {/* Active indicator at bottom */}
            {(status === "starting" || status === "researching") && (
              <div className="flex items-center gap-2 px-2 py-2">
                <div className="w-1.5 h-1.5 rounded-full bg-cyan-400 animate-pulse" />
                <span className="text-[10px] text-cyan-400/80">
                  Agent is working...
                </span>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
