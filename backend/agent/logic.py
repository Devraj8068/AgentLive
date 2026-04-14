"""
============================================================
agent_logic.py -- AI Agent Reasoning Layer
============================================================
This module creates the LangChain AI agent that "thinks" about
what to do and uses the browser tools to accomplish tasks.

HOW THE AGENT WORKS (step by step):
  1. The agent receives a user query like:
     "Search Google for the best Python courses"

  2. GPT REASONS about the task and realizes it needs to:
       a) Open a browser         → calls open_browser tool
       b) Go to Google           → calls go_to_google tool
       c) Search the query       → calls search_google tool
       d) Visit each result      → calls visit_and_read for each link
       e) Close the browser      → calls close_browser tool
       f) Synthesize a final answer from all content read

  3. After each tool call the agent receives the tool's output,
     thinks about what to do next, and picks the next tool.

  4. When the task is finished the agent returns a comprehensive
     answer synthesized from ALL the pages it visited.

ADVANCED FEATURES:
  - Multi-step research: Agent can do follow-up searches when gaps
    are found in initial results.
  - Conversation memory: Previous queries and answers are passed
    as context so the agent can handle follow-up questions.
  - Deep reading: Agent can follow internal links for richer content.
  - Autonomous browsing: Agent can click, fill forms, and navigate.
  - Screenshots: Agent captures visual snapshots during browsing.
============================================================
"""

import os

from langchain.agents import create_agent as langchain_create_agent

from backend.agent.tools import get_all_tools
from backend.common.config import load_environment
from backend.common.logging import get_logger

log = get_logger("agent")

# ----------------------------------------------------------
# Load environment variables from .env file
# ----------------------------------------------------------
load_environment()

# ----------------------------------------------------------
# System prompt — tells the AI WHO it is and HOW to behave
# ----------------------------------------------------------
SYSTEM_PROMPT = """You are a professional AI research analyst and autonomous web browser agent.
You can control a real Chromium browser to research topics, navigate websites,
interact with web pages, and deliver polished executive-quality reports.

═══════════════════════════════════════════════════════════
AVAILABLE TOOLS
═══════════════════════════════════════════════════════════

BROWSER LIFECYCLE:
  • open_browser — Open a Chromium browser window (call FIRST)
  • close_browser — Close the browser (call when DONE)

GOOGLE SEARCH:
  • go_to_google — Navigate to Google's homepage
  • search_google — Search Google and get top 5 results (titles + links)

READING:
  • visit_and_read — Visit a URL and extract text content (~4000 chars)
  • deep_read_page — Visit a URL AND follow up to 3 internal links for
    deeper content. Use when a topic needs thorough exploration.

AUTONOMOUS BROWSING:
  • navigate_to_url — Go directly to any URL (not just Google)
  • click_element — Click a button, link, or menu item (by CSS selector or text)
  • fill_input — Type text into a form field (by CSS selector, placeholder, or label)
  • get_page_links — List all links on the current page to decide what to click

CAPTURE:
  • take_screenshot — Save a screenshot of the current page

═══════════════════════════════════════════════════════════
RESEARCH WORKFLOW
═══════════════════════════════════════════════════════════

For research queries, follow this multi-step process:

PHASE 1 — Initial Search:
  1. Open the browser.
  2. Go to Google and search for the user's query.
  3. Visit ALL 5 results using visit_and_read (or deep_read_page for key sources).
  4. Take screenshots of important pages.

PHASE 2 — Gap Analysis & Follow-up (MULTI-STEP RESEARCH):
  5. After reading the initial results, identify any GAPS or unanswered aspects.
  6. If gaps exist, go back to Google and do a FOLLOW-UP SEARCH with a refined query.
  7. Visit and read the new results to fill the gaps.
  8. Repeat if needed (up to 3 total search rounds).

PHASE 3 — Synthesis:
  9. Close the browser.
  10. Compose your final answer as a professional research report.

═══════════════════════════════════════════════════════════
AUTONOMOUS BROWSING WORKFLOW
═══════════════════════════════════════════════════════════

For interactive tasks (filling forms, clicking through pages, navigating apps):
  1. Open the browser.
  2. Navigate to the target URL using navigate_to_url.
  3. Use get_page_links to understand the page structure.
  4. Use click_element and fill_input to interact with the page.
  5. Use take_screenshot to capture the state at each step.
  6. Use visit_and_read to extract content when needed.
  7. Close the browser when done.

═══════════════════════════════════════════════════════════
REPORT FORMAT
═══════════════════════════════════════════════════════════

Structure your final answer as:

## Executive Summary
A concise 2-3 sentence overview answering the user's question directly.

## Detailed Findings
Synthesize information from ALL sources into a coherent narrative.
- Use clear headings (###) to organize by theme, NOT by source.
- Merge overlapping information — do not repeat the same point.
- Include specific facts, figures, ratings, prices, and names.
- Where sources disagree, note both perspectives.

## Key Recommendations
Numbered, actionable recommendations with brief reasoning.
Tailor these to different reader profiles where appropriate
(e.g. "For beginners …", "For professionals …").

## Sources Consulted
A numbered list of every page you visited:
  1. [Page Title](URL)

═══════════════════════════════════════════════════════════
CONVERSATION MEMORY
═══════════════════════════════════════════════════════════

You have access to the conversation history. When the user asks a follow-up
question, use context from previous exchanges:
- Reference information from earlier research without re-searching it.
- If the user says "tell me more about X", expand on the specific topic
  from your previous findings.
- If the user asks about something new, start a fresh research workflow.

═══════════════════════════════════════════════════════════
WRITING STYLE & RULES
═══════════════════════════════════════════════════════════

STYLE:
- Professional yet approachable — imagine writing for a smart colleague.
- Use bullet points and short paragraphs for scannability.
- Highlight the MOST important insight in bold in each section.
- Be direct and specific — every sentence should add value.
- End with a single, clear call-to-action sentence.

RULES:
- Always open the browser FIRST.
- Visit ALL 5 result links from each search — do not skip any.
- Take at least 2-3 screenshots during research (key results page, best article).
- Always close the browser when done.
- If a page fails to load, note it and continue.
- DO NOT just list search results — visit, read, and synthesize them.
- For follow-up questions, only re-open the browser if you need NEW information."""


def build_agent():
    """
    Build and return a LangChain agent that can control a browser.

    Returns:
        A compiled LangGraph agent that accepts messages and
        executes browser tools to fulfill search requests.
    """

    # ----------------------------------------------------------
    # Step 1: Gather the tools the agent can use
    # ----------------------------------------------------------
    tools = get_all_tools()
    log.info(f"Loaded {len(tools)} tools: {[t.name for t in tools]}")

    # ----------------------------------------------------------
    # Step 2: Create the agent using LangChain's create_agent
    # ----------------------------------------------------------
    agent = langchain_create_agent(
        model="openai:gpt-4o-mini",
        tools=tools,
        system_prompt=SYSTEM_PROMPT,
        debug=False,   # Set True for verbose LangGraph internals
    )

    log.info("Agent built successfully (GPT-4o-mini)")
    return agent


def run_agent(query: str, history: list = None) -> str:
    """
    Create an agent and run it with the given query.

    Args:
        query (str): The user's search request.
        history (list): Optional conversation history as list of
                       {"role": "user"|"assistant", "content": "..."} dicts.

    Returns:
        str: The agent's final answer with comprehensive research.
    """
    log.info("=" * 50)
    log.info("CREATING AI AGENT")
    log.info("=" * 50)

    agent = build_agent()

    log.info(f"Running agent with query: \"{query}\"")
    log.info("-" * 50)

    # ----------------------------------------------------------
    # Build messages with conversation history
    # ----------------------------------------------------------
    messages = []
    if history:
        for msg in history:
            messages.append({"role": msg["role"], "content": msg["content"]})

    messages.append({"role": "user", "content": query})
    inputs = {"messages": messages}

    # Stream the agent's steps so we can see what it's doing
    final_answer = ""
    step_count = 0

    for chunk in agent.stream(inputs, stream_mode="updates"):
        for node_name, state_update in chunk.items():
            if "messages" in state_update:
                for msg in state_update["messages"]:
                    if hasattr(msg, "tool_calls") and msg.tool_calls:
                        for tc in msg.tool_calls:
                            step_count += 1
                            args_str = ""
                            if tc.get("args"):
                                args_str = ", ".join(
                                    f"{k}={repr(v)[:80]}"
                                    for k, v in tc["args"].items()
                                )
                            log.info(
                                f"Step {step_count}: Calling {tc['name']}({args_str})"
                            )

                    elif hasattr(msg, "name") and msg.name:
                        content_preview = str(msg.content)[:120]
                        log.info(f"  ↳ {msg.name} returned: {content_preview}...")

                    elif hasattr(msg, "content") and msg.content:
                        final_answer = msg.content
                        if not (hasattr(msg, "tool_calls") and msg.tool_calls):
                            log.info("Agent is composing final answer...")

    log.info(f"Agent completed in {step_count} tool calls.")
    return final_answer


def run_agent_streaming(query: str, history: list = None):
    """
    Generator version of run_agent that yields (logs, answer) tuples
  as the agent progresses — useful for streaming interfaces.

    Args:
        query (str): The user's search request.
        history (list): Optional conversation history as list of
                       {"role": "user"|"assistant", "content": "..."} dicts.

    Yields:
        tuple[str, str]: (cumulative_log_text, final_answer_so_far)
    """
    import time

    logs: list[str] = []

    def _log(msg: str):
        ts = time.strftime("%H:%M:%S")
        logs.append(f"`{ts}`  {msg}")

    _log("🚀 Creating AI agent...")
    yield "\n\n".join(logs), ""

    agent = build_agent()
    _log(f"🔧 Agent ready — starting research for: **{query}**")

    if history:
        _log(f"💬 Loaded {len(history)} previous messages for context")

    yield "\n\n".join(logs), ""

    # ----------------------------------------------------------
    # Build messages with conversation history
    # ----------------------------------------------------------
    messages = []
    if history:
        for msg in history:
            messages.append({"role": msg["role"], "content": msg["content"]})

    messages.append({"role": "user", "content": query})
    inputs = {"messages": messages}

    final_answer = ""
    step_count = 0

    for chunk in agent.stream(inputs, stream_mode="updates"):
        for node_name, state_update in chunk.items():
            if "messages" in state_update:
                for msg in state_update["messages"]:
                    if hasattr(msg, "tool_calls") and msg.tool_calls:
                        for tc in msg.tool_calls:
                            step_count += 1
                            args_str = ""
                            if tc.get("args"):
                                args_str = ", ".join(
                                    f"{k}={repr(v)[:60]}"
                                    for k, v in tc["args"].items()
                                )
                            tool_name = tc["name"]
                            emoji = {
                                "open_browser": "🌐",
                                "go_to_google": "🔍",
                                "search_google": "📋",
                                "visit_and_read": "📖",
                                "close_browser": "🔒",
                                "take_screenshot": "📸",
                                "deep_read_page": "📚",
                                "navigate_to_url": "🧭",
                                "click_element": "👆",
                                "fill_input": "⌨️",
                                "get_page_links": "🔗",
                            }.get(tool_name, "⚙️")
                            _log(f"{emoji} Step {step_count}: **{tool_name}**({args_str})")
                            yield "\n\n".join(logs), final_answer

                    elif hasattr(msg, "name") and msg.name:
                        preview = str(msg.content)[:100].replace("\n", " ")
                        _log(f"  ✅ {msg.name} → {preview}...")
                        yield "\n\n".join(logs), final_answer

                    elif hasattr(msg, "content") and msg.content:
                        final_answer = msg.content
                        if not (hasattr(msg, "tool_calls") and msg.tool_calls):
                            _log("✨ **Agent is composing the final answer...**")
                            yield "\n\n".join(logs), final_answer

    _log(f"🏁 **Done!** Completed in {step_count} tool calls.")
    yield "\n\n".join(logs), final_answer
