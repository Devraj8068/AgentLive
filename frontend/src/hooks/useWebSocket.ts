/* ============================================================
   useWebSocket — Manages the WebSocket connection to the
   FastAPI backend and dispatches events to the Zustand store.
   ============================================================ */

"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useAgentStore } from "@/store/agentStore";
import { frontendConfig } from "@/lib/config";
import type { ServerMessage, ChatMessage } from "@/types";

const WS_URL = frontendConfig.wsUrl;

export function useWebSocket() {
  const wsRef = useRef<WebSocket | null>(null);
  const [connected, setConnected] = useState(false);
  const reconnectTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const pingTimer = useRef<ReturnType<typeof setInterval> | null>(null);

  const {
    addMessage,
    setStatus,
    setError,
    addStep,
    setScreenshot,
    setCurrentUrl,
    addThought,
    resetSession,
  } = useAgentStore();

  /* ---- Handle incoming messages ---- */
  const handleMessage = useCallback(
    (event: MessageEvent) => {
      try {
        const msg: ServerMessage = JSON.parse(event.data);
        const { type, data } = msg;

        switch (type) {
          case "status": {
            const status = data.status as string;
            if (status === "error") {
              setStatus("error");
              setError((data.error as string) || "Unknown error");
            } else if (status === "done") {
              setStatus("done");
            } else {
              setStatus(status as any);
            }
            break;
          }

          case "step": {
            addStep({
              id: data.id as number,
              action: data.action as string,
              args: (data.args as string) || "",
              result: (data.result as string) || undefined,
              status: data.status as any,
              timestamp: (data.timestamp as string) || new Date().toLocaleTimeString(),
            });
            break;
          }

          case "screenshot": {
            setScreenshot({
              image: data.image as string,
              url: (data.url as string) || "",
              title: (data.title as string) || "",
              timestamp: (data.timestamp as string) || new Date().toLocaleTimeString(),
            });
            break;
          }

          case "message": {
            const chatMsg: ChatMessage = {
              id: `msg-${Date.now()}`,
              role: data.role as "assistant",
              content: data.content as string,
              timestamp: new Date().toLocaleTimeString(),
            };
            addMessage(chatMsg);
            break;
          }

          case "thought": {
            addThought({
              text: data.text as string,
              timestamp: new Date().toLocaleTimeString(),
            });
            break;
          }

          case "url_change": {
            setCurrentUrl(
              (data.url as string) || "",
              (data.title as string) || ""
            );
            break;
          }

          case "pong":
            break;

          default:
            console.warn("Unknown WS message type:", type);
        }
      } catch (err) {
        console.error("WS message parse error:", err);
      }
    },
    [addMessage, setStatus, setError, addStep, setScreenshot, setCurrentUrl, addThought]
  );

  /* ---- Connect ---- */
  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;

    const ws = new WebSocket(WS_URL);

    ws.onopen = () => {
      setConnected(true);
      console.log("WebSocket connected");

      // Keep-alive ping every 25s
      pingTimer.current = setInterval(() => {
        if (ws.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ type: "ping", data: {} }));
        }
      }, 25000);
    };

    ws.onmessage = handleMessage;

    ws.onclose = () => {
      setConnected(false);
      if (pingTimer.current) clearInterval(pingTimer.current);
      // Auto-reconnect after 3s
      reconnectTimer.current = setTimeout(connect, 3000);
    };

    ws.onerror = (err) => {
      console.warn("WebSocket connection issue. Retrying...", err);
    };

    wsRef.current = ws;
  }, [handleMessage]);

  /* ---- Disconnect ---- */
  const disconnect = useCallback(() => {
    if (reconnectTimer.current) clearTimeout(reconnectTimer.current);
    if (pingTimer.current) clearInterval(pingTimer.current);
    wsRef.current?.close();
    wsRef.current = null;
    setConnected(false);
  }, []);

  /* ---- Send query ---- */
  const sendQuery = useCallback(
    (message: string, history: { role: string; content: string }[] = []) => {
      if (wsRef.current?.readyState !== WebSocket.OPEN) {
        setError("Live connection is not ready yet. Please wait a moment and try again.");
        console.warn("WebSocket not connected yet. Query was not sent.");
        return;
      }
      setError(null);
      resetSession();
      wsRef.current.send(
        JSON.stringify({
          type: "query",
          data: { message, history },
        })
      );
    },
    [resetSession, setError]
  );

  /* ---- Stop agent ---- */
  const stopAgent = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: "stop", data: {} }));
    }
  }, []);

  /* ---- Lifecycle ---- */
  useEffect(() => {
    connect();
    return () => disconnect();
  }, [connect, disconnect]);

  return { connected, sendQuery, stopAgent, connect, disconnect };
}
