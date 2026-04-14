"""
============================================================
browser_controller.py -- Browser Automation Layer
============================================================
This module handles ALL browser interactions using Playwright.
Think of it as the "hands" of the AI agent — it can open a
browser, navigate to pages, type into search boxes, click
buttons, and read content from web pages.

Key concepts:
  - Playwright launches a real Chromium browser.
  - We use SYNCHRONOUS Playwright so the code reads top-to-bottom
    (easier for beginners).
  - Each public function does ONE thing (Single Responsibility).

STEALTH MODE:
  Google may show a CAPTCHA if it detects automated browsing.
  To reduce this we:
    1. Use a persistent browser profile (cookies survive restarts).
    2. Set a realistic user-agent string.
    3. Override navigator.webdriver so sites can't detect automation.
  If a CAPTCHA still appears, the CaptchaSolver uses GPT-4o Vision
  to automatically identify and click the correct image tiles.

THREADING NOTE:
  Playwright's sync API is bound to the thread that creates it.
  When used with LangGraph (which may call tools from different
  threads), we solve this by running ALL Playwright operations
  on a single dedicated background thread using a
  ThreadPoolExecutor with max_workers=1.
============================================================
"""

import os
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from urllib.parse import urlparse, urljoin
from playwright.sync_api import sync_playwright, Page, Browser

from backend.common.logging import get_logger
from backend.common.paths import BROWSER_PROFILE_DIR, SCREENSHOTS_DIR

log = get_logger("browser")

# ----------------------------------------------------------
# Single-thread executor for Playwright
# ----------------------------------------------------------
# Playwright's synchronous API uses greenlet internally and
# MUST be used from the same thread that created it.
# LangGraph may call our tools from different threads, so we
# route every Playwright call through this dedicated thread.
_playwright_executor = ThreadPoolExecutor(max_workers=1)

# Persistent browser profile directory — keeps cookies/history
# so Google is less likely to trigger CAPTCHA on repeat runs.
_USER_DATA_DIR = os.path.join(
    str(BROWSER_PROFILE_DIR)
)

# Realistic Chrome user-agent string (matches the Playwright Chromium version)
_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)

# Directory to store screenshots captured during browsing
_SCREENSHOTS_DIR = os.path.join(
    str(SCREENSHOTS_DIR)
)
os.makedirs(_SCREENSHOTS_DIR, exist_ok=True)


def _run_on_pw_thread(fn, *args, **kwargs):
    """
    Run a function on the dedicated Playwright thread and
    wait for the result. This ensures all Playwright calls
    happen on the same thread regardless of which thread
    calls our methods.
    """
    future = _playwright_executor.submit(fn, *args, **kwargs)
    return future.result()


class BrowserController:
    """
    Controls a Chromium browser through Playwright with stealth
    settings and automatic CAPTCHA solving.

    Usage:
        controller = BrowserController()
        controller.start()             # opens the browser
        controller.go_to_google()      # navigates to google.com
        results = controller.search_google("Python tutorials")
        controller.stop()              # closes the browser
    """

    def __init__(self, headless: bool = True, slow_mo_ms: int = 0):
        """
        Initialize the BrowserController.

        Args:
            headless (bool): If True the browser runs invisibly
                             (no window). Set to False so you can
                             watch the agent work.
        """
        # These will be set when start() is called
        self._playwright = None   # Playwright instance
        self._context = None      # Browser context (persistent profile)
        self._browser: Browser = None      # The browser process
        self._page: Page = None            # The active browser tab
        self._headless = headless  # Whether to show the browser window
        self._slow_mo_ms = slow_mo_ms

    # ----------------------------------------------------------
    # Lifecycle helpers
    # ----------------------------------------------------------

    def start(self):
        """
        Launch the browser and open a new blank page.
        Call this BEFORE any other method.
        """
        return _run_on_pw_thread(self._start_impl)

    def _start_impl(self):
        """Internal: runs on the dedicated Playwright thread."""
        log.info("Starting Chromium browser (stealth mode)...")
        self._playwright = sync_playwright().start()

        # ----------------------------------------------------------
        # Use a PERSISTENT browser context so cookies and history
        # survive between runs. This makes Google less suspicious.
        # ----------------------------------------------------------
        self._context = self._playwright.chromium.launch_persistent_context(
            user_data_dir=_USER_DATA_DIR,
            headless=self._headless,
            slow_mo=self._slow_mo_ms,
            user_agent=_USER_AGENT,    # Realistic user-agent
            viewport={"width": 1366, "height": 768},  # Common resolution
            locale="en-US",
            timezone_id="America/New_York",
            # Extra Chromium flags to reduce bot detection
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-first-run",
                "--no-default-browser-check",
            ],
        )

        # Override navigator.webdriver so JS can't detect automation
        self._context.add_init_script("""
            // Remove the webdriver flag that reveals automation
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined,
            });
            // Override plugins to look like a real browser
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5],
            });
            // Override languages
            Object.defineProperty(navigator, 'languages', {
                get: () => ['en-US', 'en'],
            });
        """)

        # Use the first page if one exists, otherwise open a new one
        if self._context.pages:
            self._page = self._context.pages[0]
        else:
            self._page = self._context.new_page()

        # Keep a reference for compatibility
        self._browser = self._context

        log.info("Browser is ready (stealth mode active).")

    def capture_preview(self, quality: int = 70) -> tuple[bytes, str, str] | tuple[None, None, None]:
        """Capture the current browser viewport for live streaming."""
        return _run_on_pw_thread(self._capture_preview_impl, quality)

    def _capture_preview_impl(self, quality: int = 70) -> tuple[bytes, str, str] | tuple[None, None, None]:
        """Internal: runs on the dedicated Playwright thread."""
        if not self._page:
            return None, None, None

        screenshot_bytes = self._page.screenshot(type="jpeg", quality=quality)

        url = ""
        title = ""
        try:
            url = self._page.url
            title = self._page.title()
        except Exception:
            pass

        return screenshot_bytes, url, title

    def stop(self):
        """
        Close the browser and free resources.
        Always call this when you are done.
        """
        return _run_on_pw_thread(self._stop_impl)

    def _stop_impl(self):
        """Internal: runs on the dedicated Playwright thread."""
        log.info("Closing browser...")
        if self._context:
            self._context.close()
        if self._playwright:
            self._playwright.stop()
        log.info("Browser closed.")

    # ----------------------------------------------------------
    # Navigation
    # ----------------------------------------------------------

    def go_to_google(self):
        """
        Navigate the browser to Google's homepage.
        """
        return _run_on_pw_thread(self._go_to_google_impl)

    def _go_to_google_impl(self):
        """Internal: runs on the dedicated Playwright thread."""
        log.info("Navigating to Google...")
        self._page.goto("https://www.google.com", wait_until="domcontentloaded")

        # Handle Google's cookie consent dialog (GDPR regions)
        self._dismiss_consent()

        log.info("Google homepage loaded.")

    def _dismiss_consent(self):
        """
        Dismiss Google's cookie consent dialog if it appears.
        Google shows "Before you continue" in some regions.
        """
        try:
            # Look for common consent button selectors
            for selector in [
                "button:has-text('Accept all')",
                "button:has-text('Accept All')",
                "button:has-text('I agree')",
                "button:has-text('Reject all')",
                "#L2AGLb",  # Google's "Accept All" button ID
            ]:
                btn = self._page.locator(selector)
                if btn.count() > 0:
                    btn.first.click()
                    log.info("Dismissed cookie consent dialog.")
                    self._page.wait_for_timeout(1000)
                    return
        except Exception:
            pass  # No consent dialog — continue normally

    # ----------------------------------------------------------
    # Search
    # ----------------------------------------------------------

    def search_google(self, query: str) -> list[dict]:
        """
        Type a query into Google's search bar, press Enter,
        wait for results, and extract the first 5 results.

        Args:
            query (str): The search term, e.g. "best Python courses".

        Returns:
            list[dict]: A list of dicts, each with 'title' and 'link'.
                        Example:
                        [
                            {"title": "Learn Python ...", "link": "https://..."},
                            ...
                        ]
        """
        return _run_on_pw_thread(self._search_google_impl, query)

    def _search_google_impl(self, query: str) -> list[dict]:
        """Internal: runs on the dedicated Playwright thread."""
        # ---- Step 1: Type the query into the search box ----
        # Google's search input has the name attribute "q"
        log.info(f'Typing search query: "{query}"')
        search_box = self._page.locator('textarea[name="q"]')

        # If Google shows the classic <input> instead of <textarea>
        if search_box.count() == 0:
            search_box = self._page.locator('input[name="q"]')

        search_box.first.click()
        search_box.first.fill(query)

        # ---- Step 2: Press Enter to submit the search ----
        log.info("Pressing Enter...")
        search_box.first.press("Enter")

        # ---- Step 3: Wait for results OR detect CAPTCHA ----
        log.info("Waiting for results to load...")
        self._page.wait_for_load_state("domcontentloaded")

        # Check if Google redirected to a CAPTCHA page
        if "/sorry/" in self._page.url:
            self._handle_captcha()

        # Now wait for the actual search results
        try:
            self._page.wait_for_selector("#search", timeout=15000)
        except Exception:
            # If still no results after CAPTCHA attempt, check again
            if "/sorry/" in self._page.url:
                log.warning("Still on CAPTCHA page after solving attempt.")
                self._handle_captcha()
                self._page.wait_for_selector("#search", timeout=15000)
            else:
                raise

        # ---- Step 4: Extract the first 5 result titles & links ----
        results = self._extract_results()
        return results

    def _handle_captcha(self):
        """
        Detect and solve Google's CAPTCHA using GPT-4o Vision.
        This is called automatically when Google redirects to /sorry/.
        """
        from backend.browser.captcha_solver import CaptchaSolver

        solver = CaptchaSolver(self._page)
        if solver.is_captcha_page():
            solved = solver.solve()
            if solved:
                log.info("CAPTCHA solved, continuing...")
                self._page.wait_for_load_state("domcontentloaded")
            else:
                log.warning("CAPTCHA could not be solved automatically.")
                log.warning("Please solve it manually in the browser window.")
                log.warning("Waiting up to 60 seconds...")
                # Fallback: wait for user to solve manually
                self._page.wait_for_url(
                    "**/search?**", timeout=60000
                )

    # ----------------------------------------------------------
    # Visit & Read a webpage
    # ----------------------------------------------------------

    def visit_and_read(self, url: str) -> str:
        """
        Navigate to a URL and extract readable text content.

        Args:
            url (str): The full URL to visit, e.g. "https://example.com/article".

        Returns:
            str: The extracted text content (truncated to ~4000 chars).
        """
        return _run_on_pw_thread(self._visit_and_read_impl, url)

    def _visit_and_read_impl(self, url: str) -> str:
        """Internal: runs on the dedicated Playwright thread."""
        log.info(f"Visiting: {url}")
        try:
            self._page.goto(url, wait_until="domcontentloaded", timeout=20000)
        except Exception as e:
            log.warning(f"Page load timeout/error for {url}: {e}")
            # Try to read whatever loaded
            pass

        # Wait for body to render
        try:
            self._page.wait_for_selector("body", timeout=5000)
        except Exception:
            pass

        self._page.wait_for_timeout(2000)

        log.info("Extracting page content...")

        # Try to read from main content containers first (cleaner text)
        content = ""
        for selector in [
            "article",
            "main",
            "[role='main']",
            ".post-content",
            ".article-content",
            ".entry-content",
            "#content",
            ".content",
        ]:
            try:
                el = self._page.locator(selector).first
                if el.count() > 0:
                    text = el.inner_text(timeout=5000)
                    if text and len(text.strip()) > 200:
                        content = text.strip()
                        log.info(f"Extracted content using <{selector}> ({len(content)} chars)")
                        break
            except Exception:
                continue

        # Fallback: grab the full body text
        if not content:
            try:
                body_text = self._page.locator("body").inner_text(timeout=5000)
                content = body_text.strip()
                log.info(f"Extracted full body text ({len(content)} chars)")
            except Exception as e:
                log.warning(f"Could not extract text: {e}")
                return "Error: Could not extract page content."

        # Clean the text: collapse whitespace, remove excessive blank lines
        content = re.sub(r'\n{3,}', '\n\n', content)
        content = re.sub(r' {2,}', ' ', content)

        # Truncate to avoid overwhelming the LLM context window
        max_chars = 4000
        if len(content) > max_chars:
            content = content[:max_chars] + "\n\n... [content truncated]"
            log.info(f"Truncated to {max_chars} chars")

        page_title = ""
        try:
            page_title = self._page.title()
        except Exception:
            pass

        log.info(f"Done reading: {page_title or url}")
        return f"PAGE TITLE: {page_title}\nURL: {url}\n\nCONTENT:\n{content}"

    # ----------------------------------------------------------
    # Private helpers
    # ----------------------------------------------------------

    def _extract_results(self, max_results: int = 5) -> list[dict]:
        """
        Scrape titles and URLs from the Google results page.

        Google frequently changes its HTML structure, so we try
        multiple selector strategies as fallbacks.
        """
        # Wait a moment for JavaScript rendering to complete
        self._page.wait_for_timeout(2000)

        results: list[dict] = []

        # ----------------------------------------------------------
        # Strategy 1: Find all <a> tags that contain an <h3>
        # This is the most reliable approach regardless of wrapper divs
        # ----------------------------------------------------------
        links_with_h3 = self._page.locator("#search a:has(h3)")
        count = links_with_h3.count()
        log.info(f"Strategy 1 — Found {count} links with <h3> headings.")

        for i in range(min(count, max_results + 5)):
            if len(results) >= max_results:
                break

            link = links_with_h3.nth(i)
            try:
                title = link.locator("h3").first.inner_text(timeout=2000)
                href = link.get_attribute("href")
                if title and href and href.startswith("http"):
                    # Avoid duplicate URLs
                    if not any(r["link"] == href for r in results):
                        results.append({"title": title, "link": href})
            except Exception:
                continue

        # ----------------------------------------------------------
        # Strategy 2: Classic div.g blocks (fallback)
        # ----------------------------------------------------------
        if len(results) == 0:
            log.info("Strategy 1 found nothing, trying div.g blocks...")
            result_blocks = self._page.locator("div.g")
            count = result_blocks.count()
            log.info(f"Strategy 2 — Found {count} div.g blocks.")

            for i in range(min(count, max_results + 5)):
                if len(results) >= max_results:
                    break
                block = result_blocks.nth(i)
                try:
                    link_el = block.locator("a:has(h3)").first
                    if link_el.count() == 0:
                        continue
                    title = link_el.locator("h3").first.inner_text(timeout=2000)
                    href = link_el.get_attribute("href")
                    if title and href and href.startswith("http"):
                        results.append({"title": title, "link": href})
                except Exception:
                    continue

        # ----------------------------------------------------------
        # Strategy 3: Use data-snhf attribute or other containers
        # ----------------------------------------------------------
        if len(results) == 0:
            log.info("Strategy 2 found nothing, trying broader search...")
            all_h3 = self._page.locator("#search h3")
            count = all_h3.count()
            log.info(f"Strategy 3 — Found {count} <h3> headings in #search.")

            for i in range(min(count, max_results + 5)):
                if len(results) >= max_results:
                    break
                try:
                    h3 = all_h3.nth(i)
                    title = h3.inner_text(timeout=2000)
                    # Walk up to find the nearest <a> ancestor
                    parent_a = h3.locator("xpath=ancestor::a")
                    if parent_a.count() > 0:
                        href = parent_a.first.get_attribute("href")
                    else:
                        # Check sibling/parent structure
                        parent_a = h3.locator("xpath=../ancestor::a")
                        href = parent_a.first.get_attribute("href") if parent_a.count() > 0 else None

                    if title and href and href.startswith("http"):
                        results.append({"title": title, "link": href})
                except Exception:
                    continue

        log.info(f"Extracted {len(results)} results.")

        # Debug: if still 0 results, save a screenshot for troubleshooting
        if len(results) == 0:
            try:
                debug_path = os.path.join(_SCREENSHOTS_DIR, "debug_screenshot.png")
                self._page.screenshot(path=debug_path, full_page=True)
                log.warning(f"DEBUG: Saved screenshot to {debug_path}")
                log.warning(f"DEBUG: Current URL = {self._page.url}")
            except Exception:
                pass

        return results

    # ----------------------------------------------------------
    # Screenshot capture
    # ----------------------------------------------------------

    def take_screenshot(self, label: str = "") -> str:
        """
        Take a screenshot of the current browser page.

        Args:
            label (str): Optional short label for the filename.

        Returns:
            str: The file path of the saved screenshot.
        """
        return _run_on_pw_thread(self._take_screenshot_impl, label)

    def _take_screenshot_impl(self, label: str = "") -> str:
        """Internal: runs on the dedicated Playwright thread."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_label = re.sub(r'[^\w\-]', '_', label)[:50] if label else "page"
        filename = f"{timestamp}_{safe_label}.png"
        filepath = os.path.join(_SCREENSHOTS_DIR, filename)

        self._page.screenshot(path=filepath, full_page=False)
        log.info(f"Screenshot saved: {filename}")

        page_title = ""
        try:
            page_title = self._page.title()
        except Exception:
            pass

        return f"Screenshot saved: {filepath}\nPage: {page_title}\nURL: {self._page.url}"

    # ----------------------------------------------------------
    # Deep reading mode
    # ----------------------------------------------------------

    def deep_read(self, url: str, max_subpages: int = 3) -> str:
        """
        Visit a URL, extract content, then follow internal links
        for deeper content from the same site.

        Args:
            url (str): The URL to start reading from.
            max_subpages (int): Maximum number of sub-pages to follow.

        Returns:
            str: Combined content from the main page and sub-pages.
        """
        return _run_on_pw_thread(self._deep_read_impl, url, max_subpages)

    def _deep_read_impl(self, url: str, max_subpages: int = 3) -> str:
        """Internal: runs on the dedicated Playwright thread."""
        # Step 1: Read the main page
        main_content = self._visit_and_read_impl(url)

        # Step 2: Find internal links on the page
        base_domain = urlparse(url).netloc
        links = []

        try:
            all_links = self._page.locator("a[href]")
            count = all_links.count()
            for i in range(min(count, 50)):
                try:
                    href = all_links.nth(i).get_attribute("href")
                    text = all_links.nth(i).inner_text(timeout=1000).strip()
                    if href and text and len(text) > 10:
                        full_url = urljoin(url, href)
                        parsed = urlparse(full_url)
                        # Only follow links on the same domain
                        if parsed.netloc == base_domain and full_url != url:
                            # Skip anchors, images, downloads
                            if not any(full_url.endswith(ext) for ext in
                                       ['.pdf', '.jpg', '.png', '.zip', '.mp4', '#']):
                                if not any(l[0] == full_url for l in links):
                                    links.append((full_url, text))
                except Exception:
                    continue
        except Exception:
            pass

        log.info(f"Deep read: found {len(links)} internal links on {url}")

        # Step 3: Visit the most promising sub-pages
        sub_contents = []
        for sub_url, link_text in links[:max_subpages]:
            try:
                log.info(f"Deep read: following '{link_text[:50]}' → {sub_url}")
                sub_content = self._visit_and_read_impl(sub_url)
                sub_contents.append(
                    f"\n--- Sub-page: {link_text} ({sub_url}) ---\n{sub_content}"
                )
            except Exception as e:
                log.warning(f"Deep read: failed to read {sub_url}: {e}")
                continue

        # Combine all content
        result = main_content
        if sub_contents:
            result += "\n\n=== DEEP READ: Additional pages from same site ===\n"
            result += "\n".join(sub_contents)

        log.info(f"Deep read complete: {1 + len(sub_contents)} pages read")
        return result

    # ----------------------------------------------------------
    # Autonomous browsing — click, fill, navigate, inspect
    # ----------------------------------------------------------

    def click_element(self, selector: str) -> str:
        """
        Click an element on the current page by CSS selector or text.

        Args:
            selector (str): CSS selector (e.g. 'button.submit') or
                           visible text (e.g. 'Sign Up').

        Returns:
            str: Confirmation message with current URL.
        """
        return _run_on_pw_thread(self._click_element_impl, selector)

    def _click_element_impl(self, selector: str) -> str:
        """Internal: runs on the dedicated Playwright thread."""
        # Try as CSS selector first
        try:
            el = self._page.locator(selector)
            if el.count() > 0:
                el.first.click()
                self._page.wait_for_timeout(2000)
                log.info(f"Clicked element: {selector}")
                return f"Clicked element: {selector}. Current URL: {self._page.url}"
        except Exception:
            pass

        # Try as visible text
        try:
            el = self._page.get_by_text(selector, exact=False)
            if el.count() > 0:
                el.first.click()
                self._page.wait_for_timeout(2000)
                log.info(f"Clicked element with text: '{selector}'")
                return (
                    f"Clicked element with text '{selector}'. "
                    f"Current URL: {self._page.url}"
                )
        except Exception:
            pass

        # Try as role-based locator
        try:
            for role in ["button", "link", "menuitem"]:
                el = self._page.get_by_role(role, name=selector)
                if el.count() > 0:
                    el.first.click()
                    self._page.wait_for_timeout(2000)
                    log.info(f"Clicked {role} with name: '{selector}'")
                    return (
                        f"Clicked {role} '{selector}'. "
                        f"Current URL: {self._page.url}"
                    )
        except Exception:
            pass

        return f"Could not find element matching: {selector}"

    def fill_input(self, selector: str, value: str) -> str:
        """
        Fill a form input on the current page.

        Args:
            selector (str): CSS selector or placeholder text of the input.
            value (str): The text to type into the input.

        Returns:
            str: Confirmation message.
        """
        return _run_on_pw_thread(self._fill_input_impl, selector, value)

    def _fill_input_impl(self, selector: str, value: str) -> str:
        """Internal: runs on the dedicated Playwright thread."""
        # Try as CSS selector
        try:
            el = self._page.locator(selector)
            if el.count() > 0:
                el.first.fill(value)
                log.info(f"Filled '{selector}' with value")
                return f"Filled '{selector}' with: {value}"
        except Exception:
            pass

        # Try by placeholder text
        try:
            el = self._page.get_by_placeholder(selector)
            if el.count() > 0:
                el.first.fill(value)
                log.info(f"Filled input with placeholder '{selector}'")
                return f"Filled input (placeholder: '{selector}') with: {value}"
        except Exception:
            pass

        # Try by label
        try:
            el = self._page.get_by_label(selector)
            if el.count() > 0:
                el.first.fill(value)
                log.info(f"Filled input with label '{selector}'")
                return f"Filled input (label: '{selector}') with: {value}"
        except Exception:
            pass

        return f"Could not find input matching: {selector}"

    def navigate_to(self, url: str) -> str:
        """
        Navigate the browser to any URL.

        Args:
            url (str): The full URL to navigate to.

        Returns:
            str: Page title and current URL after navigation.
        """
        return _run_on_pw_thread(self._navigate_to_impl, url)

    def _navigate_to_impl(self, url: str) -> str:
        """Internal: runs on the dedicated Playwright thread."""
        log.info(f"Navigating to: {url}")
        try:
            self._page.goto(url, wait_until="domcontentloaded", timeout=20000)
            self._page.wait_for_timeout(2000)
            title = self._page.title()
            log.info(f"Arrived at: {title}")
            return f"Navigated to: {title} ({self._page.url})"
        except Exception as e:
            log.warning(f"Navigation error: {e}")
            return f"Navigation error for {url}: {e}"

    def get_page_links(self, max_links: int = 20) -> str:
        """
        List all visible links on the current page.

        Args:
            max_links (int): Maximum number of links to return.

        Returns:
            str: Formatted list of links with their text.
        """
        return _run_on_pw_thread(self._get_page_links_impl, max_links)

    def _get_page_links_impl(self, max_links: int = 20) -> str:
        """Internal: runs on the dedicated Playwright thread."""
        links = []
        try:
            all_links = self._page.locator("a[href]")
            count = all_links.count()
            for i in range(min(count, max_links * 3)):
                if len(links) >= max_links:
                    break
                try:
                    href = all_links.nth(i).get_attribute("href")
                    text = all_links.nth(i).inner_text(timeout=1000).strip()
                    if href and text and href.startswith("http") and len(text) > 3:
                        # Clean up the text
                        text = text.replace('\n', ' ').strip()[:80]
                        links.append(f"- [{text}]({href})")
                except Exception:
                    continue
        except Exception:
            pass

        if not links:
            return "No links found on the current page."

        title = ""
        try:
            title = self._page.title()
        except Exception:
            pass

        return (
            f"Current page: {title} ({self._page.url})\n"
            f"Found {len(links)} links:\n" + "\n".join(links)
        )

    def get_current_url(self) -> str:
        """Get the current page URL and title."""
        return _run_on_pw_thread(self._get_current_url_impl)

    def _get_current_url_impl(self) -> str:
        """Internal: runs on the dedicated Playwright thread."""
        title = ""
        try:
            title = self._page.title()
        except Exception:
            pass
        return f"Current page: {title} ({self._page.url})"


# ==============================================================
# Quick standalone test — run this file directly to verify
# that browser automation works without involving the AI agent.
#
#   python browser_controller.py
# ==============================================================
if __name__ == "__main__":
    controller = BrowserController(headless=False)
    try:
        controller.start()
        controller.go_to_google()
        results = controller.search_google("LangChain AI agent tutorial")

        print("=" * 60)
        print("SEARCH RESULTS")
        print("=" * 60)
        for idx, r in enumerate(results, start=1):
            print(f"\n{idx}. {r['title']}")
            print(f"   {r['link']}")
    finally:
        controller.stop()
