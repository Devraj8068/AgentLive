"""
============================================================
server.py -- FastAPI Backend with WebSocket Streaming
============================================================
This is the backend server that bridges the AI agent with
the React frontend via WebSocket. It streams:
  - Agent step-by-step actions
  - Browser screenshots (base64)
  - Current URL changes
  - Final research reports
  - Agent thoughts / reasoning

Run with:
    uvicorn server:app --host 0.0.0.0 --port 8000 --reload

============================================================
"""

import os
import re
import json
import time
import base64
import asyncio
import threading
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.common.config import get_settings, load_environment
from backend.common.logging import setup_logging, get_logger
from backend.common.paths import EXPORTS_DIR, SCREENSHOTS_DIR

# ----------------------------------------------------------
# Initialize
# ----------------------------------------------------------
setup_logging()
load_environment()

settings = get_settings()

log = get_logger("server")

app = FastAPI(title="AI Agent Browser API", version="2.0.0")

# CORS — allow the Next.js dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin, "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1):\d+",
)

# Static file serving for screenshots and exports
_SCREENSHOTS_DIR = str(SCREENSHOTS_DIR)
_EXPORTS_DIR = str(EXPORTS_DIR)
os.makedirs(_SCREENSHOTS_DIR, exist_ok=True)
os.makedirs(_EXPORTS_DIR, exist_ok=True)

app.mount("/screenshots", StaticFiles(directory=_SCREENSHOTS_DIR), name="screenshots")
app.mount("/exports", StaticFiles(directory=_EXPORTS_DIR), name="exports")


# ----------------------------------------------------------
# REST Endpoints
# ----------------------------------------------------------

@app.get("/api/health")
async def health_check():
    return {"status": "ok", "timestamp": datetime.now().isoformat()}


@app.post("/api/export/{format}")
async def export_report(format: str, data: dict):
    """Export report to PDF or Markdown."""
    from backend.services.export_utils import export_to_pdf, export_to_markdown

    content = data.get("content", "")
    title = data.get("title", "AI Agent Research")

    if not content:
        return JSONResponse({"error": "No content provided"}, status_code=400)

    try:
        if format == "pdf":
            filepath = export_to_pdf(content, title)
        elif format in ("md", "markdown"):
            filepath = export_to_markdown(content, title)
        else:
            return JSONResponse({"error": f"Unknown format: {format}"}, status_code=400)

        filename = os.path.basename(filepath)
        return FileResponse(
            filepath,
            filename=filename,
            media_type="application/octet-stream",
        )
    except Exception as e:
        log.error(f"Export error: {e}")
        return JSONResponse({"error": str(e)}, status_code=500)


@app.get("/api/screenshots")
async def list_screenshots():
    """List available screenshot files."""
    import glob
    files = sorted(
        glob.glob(os.path.join(_SCREENSHOTS_DIR, "*.png")),
        key=os.path.getmtime,
        reverse=True,
    )
    return [
        {
            "filename": os.path.basename(f),
            "url": f"/screenshots/{os.path.basename(f)}",
            "timestamp": os.path.getmtime(f),
        }
        for f in files[:30]
    ]


# ----------------------------------------------------------
# WebSocket: Agent Research Session
# ----------------------------------------------------------

class AgentSession:
    """
    Manages a single agent research session over WebSocket.
    Runs the agent on a background thread and streams events
    to the frontend in real-time.
    """

    def __init__(self, websocket: WebSocket):
        self.ws = websocket
        self._stop_flag = False
        self._screenshot_task: Optional[asyncio.Task] = None
        self._browser = None

    async def send(self, msg_type: str, data: dict):
        """Send a typed JSON message to the client."""
        try:
            await self.ws.send_json({"type": msg_type, "data": data})
        except Exception:
            pass

    async def run_research(self, query: str, history: list = None):
        """
        Execute the full agent research pipeline and stream
        results back to the WebSocket client.
        """
        from backend.agent.tools import get_browser, get_all_tools
        from langchain.agents import create_agent as langchain_create_agent

        self._browser = get_browser()

        # Start screenshot streaming
        self._screenshot_task = asyncio.create_task(
            self._screenshot_loop()
        )

        await self.send("status", {"status": "starting", "query": query})

        step_count = 0
        final_answer = ""

        try:
            # Build the agent
            await self.send("thought", {
                "text": "Initializing AI agent with 11 browser tools..."
            })

            from backend.agent.logic import SYSTEM_PROMPT
            tools = get_all_tools()
            agent = langchain_create_agent(
                model="openai:gpt-4o-mini",
                tools=tools,
                system_prompt=SYSTEM_PROMPT,
                debug=False,
            )

            await self.send("status", {"status": "researching"})
            await self.send("thought", {
                "text": f"Starting research: {query}"
            })

            # Build messages with history
            messages = []
            if history:
                for msg in history:
                    messages.append({
                        "role": msg["role"],
                        "content": msg["content"],
                    })
            messages.append({"role": "user", "content": query})

            # Run agent in thread (sync Playwright)
            loop = asyncio.get_event_loop()

            def _stream_agent():
                nonlocal step_count, final_answer
                inputs = {"messages": messages}

                for chunk in agent.stream(inputs, stream_mode="updates"):
                    if self._stop_flag:
                        break

                    for node_name, state_update in chunk.items():
                        if "messages" not in state_update:
                            continue

                        for msg in state_update["messages"]:
                            # Tool calls
                            if hasattr(msg, "tool_calls") and msg.tool_calls:
                                for tc in msg.tool_calls:
                                    step_count += 1
                                    args_str = ""
                                    if tc.get("args"):
                                        args_str = ", ".join(
                                            f"{k}={repr(v)[:60]}"
                                            for k, v in tc["args"].items()
                                        )
                                    step_data = {
                                        "id": step_count,
                                        "action": tc["name"],
                                        "args": args_str,
                                        "status": "running",
                                        "timestamp": time.strftime("%H:%M:%S"),
                                    }
                                    asyncio.run_coroutine_threadsafe(
                                        self.send("step", step_data), loop
                                    ).result(timeout=5)

                                    # Also send URL change for navigation tools
                                    if tc["name"] in ("navigate_to_url", "visit_and_read", "deep_read_page"):
                                        url = tc["args"].get("url", "")
                                        if url:
                                            asyncio.run_coroutine_threadsafe(
                                                self.send("url_change", {
                                                    "url": url,
                                                    "title": "",
                                                }),
                                                loop,
                                            ).result(timeout=5)

                            # Tool results
                            elif hasattr(msg, "name") and msg.name:
                                preview = str(msg.content)[:150].replace("\n", " ")
                                step_data = {
                                    "id": step_count,
                                    "action": msg.name,
                                    "result": preview,
                                    "status": "completed",
                                    "timestamp": time.strftime("%H:%M:%S"),
                                }
                                asyncio.run_coroutine_threadsafe(
                                    self.send("step", step_data), loop
                                ).result(timeout=5)

                                # Capture screenshot after each tool
                                try:
                                    self._capture_and_send_sync(loop)
                                except Exception:
                                    pass

                            # Agent messages
                            elif hasattr(msg, "content") and msg.content:
                                final_answer = msg.content
                                if not (hasattr(msg, "tool_calls") and msg.tool_calls):
                                    asyncio.run_coroutine_threadsafe(
                                        self.send("thought", {
                                            "text": "Composing final answer..."
                                        }),
                                        loop,
                                    ).result(timeout=5)
                                    # Stream the answer in chunks
                                    asyncio.run_coroutine_threadsafe(
                                        self.send("message", {
                                            "role": "assistant",
                                            "content": final_answer,
                                            "streaming": False,
                                        }),
                                        loop,
                                    ).result(timeout=5)

            await loop.run_in_executor(None, _stream_agent)

            # Final completion
            await self.send("status", {
                "status": "done",
                "total_steps": step_count,
            })

        except Exception as e:
            log.error(f"Agent error: {e}")
            await self.send("status", {
                "status": "error",
                "error": str(e),
            })
        finally:
            self._stop_flag = True
            if self._screenshot_task:
                self._screenshot_task.cancel()
            try:
                get_browser().stop()
            except Exception:
                pass

        return final_answer

    def _capture_and_send_sync(self, loop):
        """Capture a screenshot synchronously and send via WebSocket."""
        try:
            if self._browser:
                screenshot_bytes, url, title = self._browser.capture_preview(
                    quality=settings.live_frame_quality
                )
                if not screenshot_bytes:
                    return
                b64 = base64.b64encode(screenshot_bytes).decode("utf-8")

                asyncio.run_coroutine_threadsafe(
                    self.send("screenshot", {
                        "image": b64,
                        "url": url,
                        "title": title,
                        "timestamp": time.strftime("%H:%M:%S"),
                    }),
                    loop,
                ).result(timeout=5)
        except Exception:
            pass

    async def _screenshot_loop(self):
        """
        Periodically capture and send browser screenshots.
        This runs as an async task alongside the agent.
        """
        await asyncio.sleep(0.5)
        while not self._stop_flag:
            try:
                from backend.agent.tools import get_browser
                browser = get_browser()
                loop = asyncio.get_event_loop()
                result = await loop.run_in_executor(
                    None,
                    lambda: browser.capture_preview(settings.live_frame_quality),
                )
                screenshot_bytes, url, title = result

                if screenshot_bytes:
                    b64 = base64.b64encode(screenshot_bytes).decode("utf-8")
                    await self.send("screenshot", {
                        "image": b64,
                        "url": url or "",
                        "title": title or "",
                        "timestamp": time.strftime("%H:%M:%S"),
                    })
            except Exception:
                pass

            await asyncio.sleep(max(settings.live_frame_interval_ms / 1000, 0.1))

    def stop(self):
        self._stop_flag = True


@app.websocket("/ws/research")
async def websocket_research(websocket: WebSocket):
    """
    WebSocket endpoint for agent research sessions.

    Client sends:
      {"type": "query", "data": {"message": "...", "history": [...]}}
      {"type": "stop"}

    Server streams:
      {"type": "status", "data": {...}}
      {"type": "step", "data": {...}}
      {"type": "screenshot", "data": {...}}
      {"type": "message", "data": {...}}
      {"type": "thought", "data": {...}}
      {"type": "url_change", "data": {...}}
    """
    await websocket.accept()
    log.info("WebSocket client connected")

    session: Optional[AgentSession] = None

    try:
        while True:
            raw = await websocket.receive_text()
            msg = json.loads(raw)
            msg_type = msg.get("type", "")

            if msg_type == "query":
                data = msg.get("data", {})
                query = data.get("message", "").strip()
                history = data.get("history", [])

                if not query:
                    await websocket.send_json({
                        "type": "status",
                        "data": {"status": "error", "error": "Empty query"},
                    })
                    continue

                # Stop any existing session
                if session:
                    session.stop()

                session = AgentSession(websocket)
                # Run research (awaitable, streams results)
                await session.run_research(query, history)

            elif msg_type == "stop":
                if session:
                    session.stop()
                    await websocket.send_json({
                        "type": "status",
                        "data": {"status": "stopped"},
                    })

            elif msg_type == "ping":
                await websocket.send_json({"type": "pong", "data": {}})

    except WebSocketDisconnect:
        log.info("WebSocket client disconnected")
        if session:
            session.stop()
    except Exception as e:
        log.error(f"WebSocket error: {e}")
        if session:
            session.stop()


# ----------------------------------------------------------
# Entry point
# ----------------------------------------------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.api.server:app",
        host=settings.backend_host,
        port=settings.backend_port,
        reload=False,
        log_level="info",
    )
