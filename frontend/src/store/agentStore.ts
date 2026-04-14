/* ============================================================
   Zustand Store — Global Agent State
   ============================================================
  Centralized state management for AgentLive.
   All components read from this store; WebSocket events write to it.
   ============================================================ */

import { create } from "zustand";
import type {
  AgentStatus,
  AgentStep,
  ChatMessage,
  ScreenshotFrame,
  AgentThought,
} from "@/types";

interface AgentState {
  /* ---- Chat ---- */
  messages: ChatMessage[];
  addMessage: (msg: ChatMessage) => void;
  clearMessages: () => void;

  /* ---- Agent Status ---- */
  status: AgentStatus;
  setStatus: (s: AgentStatus) => void;
  error: string | null;
  setError: (e: string | null) => void;

  /* ---- Steps / Timeline ---- */
  steps: AgentStep[];
  addStep: (step: AgentStep) => void;
  updateStep: (id: number, updates: Partial<AgentStep>) => void;
  clearSteps: () => void;

  /* ---- Live Browser View ---- */
  currentScreenshot: ScreenshotFrame | null;
  screenshotHistory: ScreenshotFrame[];
  setScreenshot: (frame: ScreenshotFrame) => void;
  clearScreenshots: () => void;
  currentUrl: string;
  currentTitle: string;
  setCurrentUrl: (url: string, title: string) => void;

  /* ---- Thoughts ---- */
  thoughts: AgentThought[];
  addThought: (t: AgentThought) => void;
  clearThoughts: () => void;

  /* ---- View Mode ---- */
  viewMode: "summary" | "detailed";
  toggleViewMode: () => void;

  /* ---- Playback ---- */
  playbackIndex: number;
  setPlaybackIndex: (i: number) => void;
  isPlayback: boolean;
  setIsPlayback: (b: boolean) => void;

  /* ---- Full Reset ---- */
  resetSession: () => void;
}

export const useAgentStore = create<AgentState>((set, get) => ({
  /* ---- Chat ---- */
  messages: [],
  addMessage: (msg) =>
    set((s) => ({ messages: [...s.messages, msg] })),
  clearMessages: () => set({ messages: [] }),

  /* ---- Status ---- */
  status: "idle",
  setStatus: (status) => set({ status }),
  error: null,
  setError: (error) => set({ error }),

  /* ---- Steps ---- */
  steps: [],
  addStep: (step) =>
    set((s) => {
      // Update existing step if same id, otherwise add
      const existing = s.steps.find((st) => st.id === step.id);
      if (existing) {
        return {
          steps: s.steps.map((st) =>
            st.id === step.id ? { ...st, ...step } : st
          ),
        };
      }
      return { steps: [...s.steps, step] };
    }),
  updateStep: (id, updates) =>
    set((s) => ({
      steps: s.steps.map((st) =>
        st.id === id ? { ...st, ...updates } : st
      ),
    })),
  clearSteps: () => set({ steps: [] }),

  /* ---- Screenshots ---- */
  currentScreenshot: null,
  screenshotHistory: [],
  setScreenshot: (frame) =>
    set((s) => ({
      currentScreenshot: frame,
      screenshotHistory: [...s.screenshotHistory.slice(-29), frame],
    })),
  clearScreenshots: () =>
    set({ currentScreenshot: null, screenshotHistory: [] }),
  currentUrl: "",
  currentTitle: "",
  setCurrentUrl: (url, title) => set({ currentUrl: url, currentTitle: title }),

  /* ---- Thoughts ---- */
  thoughts: [],
  addThought: (t) =>
    set((s) => ({ thoughts: [...s.thoughts, t] })),
  clearThoughts: () => set({ thoughts: [] }),

  /* ---- View Mode ---- */
  viewMode: "summary",
  toggleViewMode: () =>
    set((s) => ({
      viewMode: s.viewMode === "summary" ? "detailed" : "summary",
    })),

  /* ---- Playback ---- */
  playbackIndex: 0,
  setPlaybackIndex: (i) => set({ playbackIndex: i }),
  isPlayback: false,
  setIsPlayback: (b) => set({ isPlayback: b }),

  /* ---- Reset ---- */
  resetSession: () =>
    set({
      status: "idle",
      error: null,
      steps: [],
      currentScreenshot: null,
      screenshotHistory: [],
      currentUrl: "",
      currentTitle: "",
      thoughts: [],
      playbackIndex: 0,
      isPlayback: false,
    }),
}));
