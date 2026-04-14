"""
============================================================
tools.py -- LangChain Tool Definitions
============================================================
This module wraps our browser automation functions as
LangChain "Tools".

WHY DO WE NEED THIS?
  An AI agent (like GPT) cannot run Python code by itself.
  LangChain Tools act as a bridge:
    1. The agent DECIDES which tool to call based on the task.
    2. LangChain EXECUTES the matching Python function.
    3. The result is sent BACK to the agent for reasoning.

  Think of tools like apps on your phone — the AI picks the
  right app for the job, uses it, and reads the result.

Key concepts:
  - @tool decorator turns a plain function into a LangChain Tool.
  - The docstring of each tool is critical — the AI reads it
    to understand WHEN and HOW to use the tool.
  - We keep a GLOBAL BrowserController so every tool shares
    the same browser session.
============================================================
"""

from langchain_core.tools import tool

from backend.browser.controller import BrowserController
from backend.common.config import get_settings
from backend.common.logging import get_logger

log = get_logger("tools")

# ----------------------------------------------------------
# Global browser instance — shared across all tools
# ----------------------------------------------------------
# We create one controller and reuse it so the agent works in
# a single browser window throughout the conversation.
settings = get_settings()
_browser = BrowserController(
    headless=settings.browser_headless,
    slow_mo_ms=settings.browser_slow_mo_ms,
)


def get_browser() -> BrowserController:
    """Return the shared BrowserController instance."""
    return _browser


# ==============================================================
# Tool 1: Open the browser
# ==============================================================
@tool
def open_browser() -> str:
    """
    Open a Chromium browser window.
    Call this FIRST before doing any web browsing.
    Returns a confirmation message.
    """
    log.info("Tool called: open_browser")
    _browser.start()
    return "Browser opened successfully."


# ==============================================================
# Tool 2: Navigate to Google
# ==============================================================
@tool
def go_to_google() -> str:
    """
    Navigate the browser to Google's homepage (https://www.google.com).
    The browser must already be open.
    Returns a confirmation message.
    """
    log.info("Tool called: go_to_google")
    _browser.go_to_google()
    return "Navigated to Google homepage."


# ==============================================================
# Tool 3: Search Google and extract results
# ==============================================================
@tool
def search_google(query: str) -> str:
    """
    Search Google for the given query and return the first 5 results.

    Args:
        query: The search term to type into Google.

    Returns:
        A formatted string containing the titles and links of
        the top 5 search results.
    """
    log.info(f"Tool called: search_google(\"{query}\")")
    results = _browser.search_google(query)

    if not results:
        return "No results found."

    # Format results into a readable string for the AI agent
    formatted = []
    for i, r in enumerate(results, start=1):
        formatted.append(f"{i}. {r['title']}\n   Link: {r['link']}")

    return "\n\n".join(formatted)


# ==============================================================
# Tool 4: Visit a website and read its content
# ==============================================================
@tool
def visit_and_read(url: str) -> str:
    """
    Visit a website URL and read its text content.
    Use this AFTER search_google to visit each result link and
    read the full page content for deeper understanding.

    Args:
        url: The full URL to visit and read,
             e.g. "https://example.com/article".

    Returns:
        The page title and extracted text content from the website.
    """
    log.info(f"Tool called: visit_and_read(\"{url}\")")
    return _browser.visit_and_read(url)


# ==============================================================
# Tool 5: Close the browser
# ==============================================================
@tool
def close_browser() -> str:
    """
    Close the browser and free resources.
    Call this when the browsing task is complete.
    Returns a confirmation message.
    """
    log.info("Tool called: close_browser")
    _browser.stop()
    return "Browser closed successfully."


# ==============================================================
# Tool 6: Take a screenshot of the current page
# ==============================================================
@tool
def take_screenshot(label: str = "page") -> str:
    """
    Capture a screenshot of the current browser page.
    Use this after visiting a page to save a visual snapshot.
    Screenshots are saved to the 'screenshots/' directory.

    Args:
        label: A short descriptive label for the screenshot,
               e.g. "google_results" or "article_page".

    Returns:
        The file path of the saved screenshot and page info.
    """
    log.info(f"Tool called: take_screenshot(\"{label}\")")
    return _browser.take_screenshot(label)


# ==============================================================
# Tool 7: Deep read — read a page and follow internal links
# ==============================================================
@tool
def deep_read_page(url: str) -> str:
    """
    Perform a DEEP READ of a website: visit the URL, read its content,
    then automatically follow up to 3 internal links on the same site
    for additional context and detail.

    Use this instead of visit_and_read when you need more comprehensive
    information from a single source — for example, when a page has
    "Read More", "Full Article", or navigation to related sub-pages.

    Args:
        url: The full URL to deep-read, e.g. "https://example.com/guide".

    Returns:
        Combined text content from the main page and up to 3 sub-pages.
    """
    log.info(f"Tool called: deep_read_page(\"{url}\")")
    return _browser.deep_read(url)


# ==============================================================
# Tool 8: Navigate to any URL
# ==============================================================
@tool
def navigate_to_url(url: str) -> str:
    """
    Navigate the browser to any URL (not just Google).
    Use this to visit specific websites, documentation pages,
    dashboards, or any web address directly.

    Args:
        url: The full URL to navigate to, e.g. "https://docs.python.org".

    Returns:
        The page title and current URL after navigation.
    """
    log.info(f"Tool called: navigate_to_url(\"{url}\")")
    return _browser.navigate_to(url)


# ==============================================================
# Tool 9: Click an element on the page
# ==============================================================
@tool
def click_element(selector: str) -> str:
    """
    Click an element on the current page. You can specify:
    - A CSS selector: e.g. "button.submit", "#login-btn", "a.nav-link"
    - Visible text: e.g. "Sign Up", "Read More", "Next Page"
    - A button/link name: e.g. "Submit", "Download"

    Use this for interactive browsing — clicking buttons, links,
    menu items, tabs, etc.

    Args:
        selector: A CSS selector or visible text of the element to click.

    Returns:
        Confirmation message with the current URL after clicking.
    """
    log.info(f"Tool called: click_element(\"{selector}\")")
    return _browser.click_element(selector)


# ==============================================================
# Tool 10: Fill a form input
# ==============================================================
@tool
def fill_input(selector: str, value: str) -> str:
    """
    Type text into a form input field on the current page.
    You can identify the input by:
    - CSS selector: e.g. "input[name='email']", "#search-box"
    - Placeholder text: e.g. "Enter your email"
    - Label text: e.g. "Email Address"

    Args:
        selector: CSS selector, placeholder text, or label of the input.
        value: The text to type into the input field.

    Returns:
        Confirmation message.
    """
    log.info(f"Tool called: fill_input(\"{selector}\", \"{value}\")")
    return _browser.fill_input(selector, value)


# ==============================================================
# Tool 11: List links on the current page
# ==============================================================
@tool
def get_page_links() -> str:
    """
    List all visible links on the current page (up to 20).
    Use this to discover what links/navigation options are
    available on the current page before deciding what to click.

    Returns:
        A formatted list of links with their visible text and URLs.
    """
    log.info("Tool called: get_page_links")
    return _browser.get_page_links()


# ==============================================================
# Collect all tools into a list for the agent
# ==============================================================
def get_all_tools() -> list:
    """
    Return a list of all available tools.
    This list is passed to the LangChain agent so it knows
    which tools it can use.
    """
    return [
        open_browser,
        go_to_google,
        search_google,
        visit_and_read,
        close_browser,
        take_screenshot,
        deep_read_page,
        navigate_to_url,
        click_element,
        fill_input,
        get_page_links,
    ]
