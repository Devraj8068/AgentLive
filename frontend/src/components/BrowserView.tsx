/* ============================================================
   BrowserView — Embedded live browser activity window
   ============================================================
   Streams screenshots from the Playwright browser as a live
   feed, showing the agent's real-time navigation and actions.
   Also shows the current URL bar and page title.
   ============================================================ */

"use client";

import { useState } from "react";
import { useAgentStore } from "@/store/agentStore";
import clsx from "clsx";
import {
  Globe,
  Lock,
  ChevronLeft,
  ChevronRight,
  RotateCcw,
  Maximize2,
  Minimize2,
  Monitor,
  Play,
  Pause,
  SkipBack,
  SkipForward,
} from "lucide-react";

interface BrowserViewProps {
  expanded: boolean;
  onToggleExpanded: () => void;
}

export default function BrowserView({ expanded, onToggleExpanded }: BrowserViewProps) {
  const currentScreenshot = useAgentStore((s) => s.currentScreenshot);
  const screenshotHistory = useAgentStore((s) => s.screenshotHistory);
  const currentUrl = useAgentStore((s) => s.currentUrl);
  const currentTitle = useAgentStore((s) => s.currentTitle);
  const status = useAgentStore((s) => s.status);
  const isPlayback = useAgentStore((s) => s.isPlayback);
  const playbackIndex = useAgentStore((s) => s.playbackIndex);
  const setPlaybackIndex = useAgentStore((s) => s.setPlaybackIndex);
  const setIsPlayback = useAgentStore((s) => s.setIsPlayback);

  const isActive = status === "starting" || status === "researching";

  /* Playback controls */
  const playbackFrame = isPlayback
    ? screenshotHistory[playbackIndex]
    : currentScreenshot;

  const prevFrame = () => {
    if (playbackIndex > 0) setPlaybackIndex(playbackIndex - 1);
  };

  const nextFrame = () => {
    if (playbackIndex < screenshotHistory.length - 1)
      setPlaybackIndex(playbackIndex + 1);
  };

  const togglePlayback = () => {
    if (isPlayback) {
      setIsPlayback(false);
    } else {
      setIsPlayback(true);
      setPlaybackIndex(screenshotHistory.length - 1);
    }
  };

  const displayUrl = isPlayback
    ? playbackFrame?.url || ""
    : currentUrl || currentScreenshot?.url || "";
  const displayTitle = isPlayback
    ? playbackFrame?.title || ""
    : currentTitle || currentScreenshot?.title || "";

  return (
    <div
      className={clsx(
        "flex h-full min-h-0 flex-col bg-slate-950/40 rounded-none overflow-hidden",
        expanded && "bg-slate-950/70"
      )}
    >
      {/* Browser Chrome — URL Bar */}
      <div className="flex-shrink-0 bg-slate-900/80 border-b border-white/5 px-3 py-2">
        {/* Tab bar */}
        <div className="flex items-center gap-2 mb-2">
          <div className="flex items-center gap-1.5">
            <div className="w-2.5 h-2.5 rounded-full bg-red-500/70" />
            <div className="w-2.5 h-2.5 rounded-full bg-amber-500/70" />
            <div className="w-2.5 h-2.5 rounded-full bg-emerald-500/70" />
          </div>
          <div className="flex-1 flex items-center gap-1.5 ml-2">
            <div className="bg-slate-800 rounded-md px-3 py-1 text-[11px] text-slate-300 font-medium truncate max-w-[200px]">
              {displayTitle || "New Tab"}
            </div>
          </div>
          <button
            onClick={onToggleExpanded}
            className="text-slate-500 hover:text-slate-300 p-1 transition-colors"
            title={expanded ? "Restore split view" : "Focus browser view"}
          >
            {expanded ? (
              <Minimize2 className="w-3.5 h-3.5" />
            ) : (
              <Maximize2 className="w-3.5 h-3.5" />
            )}
          </button>
        </div>

        {/* Address bar */}
        <div className="flex items-center gap-2">
          <div className="flex items-center gap-0.5">
            <button className="p-1 text-slate-500 hover:text-slate-400">
              <ChevronLeft className="w-3.5 h-3.5" />
            </button>
            <button className="p-1 text-slate-500 hover:text-slate-400">
              <ChevronRight className="w-3.5 h-3.5" />
            </button>
            <button className="p-1 text-slate-500 hover:text-slate-400">
              <RotateCcw className="w-3.5 h-3.5" />
            </button>
          </div>
          <div className="flex-1 flex items-center gap-2 bg-slate-800/80 rounded-lg px-3 py-1.5 border border-white/5">
            {displayUrl.startsWith("https") ? (
              <Lock className="w-3 h-3 text-emerald-400 flex-shrink-0" />
            ) : (
              <Globe className="w-3 h-3 text-slate-500 flex-shrink-0" />
            )}
            <span className="text-xs text-slate-300 truncate font-mono">
              {displayUrl || "about:blank"}
            </span>
          </div>
        </div>
      </div>

      {/* Viewport — Screenshot Stream */}
      <div className="flex-1 relative bg-slate-900 overflow-hidden flex items-center justify-center min-h-0">
        {playbackFrame ? (
          <img
            src={`data:image/jpeg;base64,${playbackFrame.image}`}
            alt="Browser view"
            className="max-w-full max-h-full object-contain"
          />
        ) : currentScreenshot ? (
          <img
            src={`data:image/jpeg;base64,${currentScreenshot.image}`}
            alt="Browser view"
            className="max-w-full max-h-full object-contain"
          />
        ) : (
          /* Empty state */
          <div className="flex flex-col items-center gap-3 text-center p-6">
            <div className="w-16 h-16 rounded-2xl bg-slate-800/50 flex items-center justify-center">
              <Monitor className="w-8 h-8 text-slate-600" />
            </div>
            <p className="text-sm text-slate-500">
              {isActive
                ? "Waiting for browser to open..."
                : "Browser view will appear here"}
            </p>
            {isActive && (
              <div className="w-6 h-6 border-2 border-cyan-400/30 border-t-cyan-400 rounded-full animate-spin" />
            )}
          </div>
        )}

        {/* Live indicator */}
        {isActive && currentScreenshot && !isPlayback && (
          <div className="absolute top-3 right-3 flex items-center gap-1.5 bg-red-500/80 backdrop-blur-sm rounded-full px-2.5 py-1">
            <div className="w-2 h-2 rounded-full bg-white animate-pulse" />
            <span className="text-[10px] font-bold text-white">LIVE</span>
          </div>
        )}
      </div>

      {/* Playback Controls */}
      {screenshotHistory.length > 1 && (
        <div className="flex-shrink-0 bg-slate-900/80 border-t border-white/5 px-3 py-2 flex items-center justify-between">
          <div className="flex items-center gap-1">
            <button
              onClick={prevFrame}
              disabled={!isPlayback || playbackIndex <= 0}
              className="p-1.5 text-slate-500 hover:text-slate-300 disabled:opacity-30 transition-colors"
            >
              <SkipBack className="w-3.5 h-3.5" />
            </button>
            <button
              onClick={togglePlayback}
              className={clsx(
                "p-1.5 rounded-md transition-colors",
                isPlayback
                  ? "text-cyan-400 bg-cyan-500/10"
                  : "text-slate-500 hover:text-slate-300"
              )}
            >
              {isPlayback ? (
                <Pause className="w-3.5 h-3.5" />
              ) : (
                <Play className="w-3.5 h-3.5" />
              )}
            </button>
            <button
              onClick={nextFrame}
              disabled={
                !isPlayback || playbackIndex >= screenshotHistory.length - 1
              }
              className="p-1.5 text-slate-500 hover:text-slate-300 disabled:opacity-30 transition-colors"
            >
              <SkipForward className="w-3.5 h-3.5" />
            </button>
          </div>

          {/* Timeline scrubber */}
          <div className="flex-1 mx-3">
            <input
              type="range"
              min={0}
              max={screenshotHistory.length - 1}
              value={isPlayback ? playbackIndex : screenshotHistory.length - 1}
              onChange={(e) => {
                if (!isPlayback) setIsPlayback(true);
                setPlaybackIndex(Number(e.target.value));
              }}
              className="w-full h-1 accent-cyan-400 bg-slate-700 rounded-full cursor-pointer"
            />
          </div>

          <span className="text-[10px] text-slate-500 font-mono tabular-nums">
            {isPlayback ? playbackIndex + 1 : screenshotHistory.length}/
            {screenshotHistory.length}
          </span>
        </div>
      )}
    </div>
  );
}
