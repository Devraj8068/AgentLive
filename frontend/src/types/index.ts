/* ============================================================
  TypeScript types for the AgentLive frontend
   ============================================================ */

/** Message roles in the chat */
export type Role = "user" | "assistant";

/** A single chat message */
export interface ChatMessage {
  id: string;
  role: Role;
  content: string;
  timestamp: string;
}

/** Status of the agent session */
export type AgentStatus =
  | "idle"
  | "starting"
  | "researching"
  | "done"
  | "error"
  | "stopped";

/** Status of a single agent step */
export type StepStatus = "running" | "completed" | "failed";

/** A single agent action step */
export interface AgentStep {
  id: number;
  action: string;
  args?: string;
  result?: string;
  status: StepStatus;
  timestamp: string;
}

/** A live browser screenshot frame */
export interface ScreenshotFrame {
  image: string; // base64 jpeg
  url: string;
  title: string;
  timestamp: string;
}

/** Agent thought / reasoning summary */
export interface AgentThought {
  text: string;
  timestamp: string;
}

/** URL change event */
export interface UrlChange {
  url: string;
  title: string;
}

/* ---- WebSocket Protocol Messages ---- */

export type ServerMessageType =
  | "status"
  | "step"
  | "screenshot"
  | "message"
  | "thought"
  | "url_change"
  | "pong";

export interface ServerMessage {
  type: ServerMessageType;
  data: Record<string, unknown>;
}

export type ClientMessageType = "query" | "stop" | "ping";

export interface ClientMessage {
  type: ClientMessageType;
  data: Record<string, unknown>;
}
