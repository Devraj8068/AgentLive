"""
============================================================
captcha_solver.py -- Automated CAPTCHA Solver using GPT-4o Vision
============================================================
This module detects and solves Google reCAPTCHA challenges
automatically using OpenAI's GPT-4o vision model.

HOW IT WORKS:
  1. Detects if Google redirected to a CAPTCHA page (/sorry/).
  2. Finds the reCAPTCHA iframe and clicks "I'm not a robot".
  3. If an image challenge appears (e.g. "Select all traffic lights"):
     a) Takes a screenshot of the challenge grid.
     b) Sends the screenshot to GPT-4o Vision.
     c) GPT-4o identifies which tiles match the prompt.
     d) Clicks the matching tiles automatically.
     e) Clicks "Verify" and repeats if needed.
  4. After solving, submits the form to continue to search results.

NOTES:
  - Uses GPT-4o (not mini) for best image understanding.
  - reCAPTCHA lives inside iframes, so we use frame_locator().
  - Multiple attempts are supported (new tiles may load).
============================================================
"""

import base64
import json
import time

from openai import OpenAI
from playwright.sync_api import Page, TimeoutError as PlaywrightTimeout

from backend.common.config import require_openai_api_key


class CaptchaSolver:
    """
    Automatically detects and solves Google reCAPTCHA challenges
    using GPT-4o Vision to identify correct image tiles.
    """

    def __init__(self, page: Page):
        """
        Args:
            page: The active Playwright page/tab.
        """
        self._page = page
        # Create a direct OpenAI client for vision requests
        self._client = OpenAI(api_key=require_openai_api_key())

    # ==============================================================
    # Detection
    # ==============================================================

    def is_captcha_page(self) -> bool:
        """
        Check if the current page is Google's CAPTCHA/sorry page.
        Google redirects to /sorry/ when it suspects bot activity.
        """
        return "/sorry/" in self._page.url

    def _has_recaptcha_checkbox(self) -> bool:
        """Check if a reCAPTCHA checkbox iframe is present."""
        try:
            iframe = self._page.locator("iframe[title*='reCAPTCHA']")
            return iframe.count() > 0
        except Exception:
            return False

    def _has_image_challenge(self) -> bool:
        """
        Check if a reCAPTCHA image challenge is currently visible.
        The challenge lives in a separate iframe from the checkbox.
        """
        try:
            # The challenge iframe has a different title
            challenge_iframe = self._page.locator(
                "iframe[title*='recaptcha challenge']"
            )
            if challenge_iframe.count() == 0:
                return False

            # Check if the image selection instructions are visible
            frame = self._page.frame_locator(
                "iframe[title*='recaptcha challenge']"
            )
            instructions = frame.locator(".rc-imageselect-instructions")
            return instructions.count() > 0
        except Exception:
            return False

    # ==============================================================
    # Main solver entry point
    # ==============================================================

    def solve(self) -> bool:
        """
        Attempt to solve the CAPTCHA on the current page.

        Returns:
            True if CAPTCHA was solved successfully,
            False if it could not be solved.
        """
        print("\n[CAPTCHA] CAPTCHA detected! Attempting to solve...")

        # ----------------------------------------------------------
        # Step 1: Click the "I'm not a robot" checkbox
        # ----------------------------------------------------------
        if not self._click_recaptcha_checkbox():
            print("[CAPTCHA] Could not find reCAPTCHA checkbox.")
            return False

        # Give reCAPTCHA time to evaluate (sometimes checkbox alone works)
        self._page.wait_for_timeout(3000)

        # ----------------------------------------------------------
        # Step 2: Check if an image challenge appeared
        # ----------------------------------------------------------
        if not self._has_image_challenge():
            print("[CAPTCHA] No image challenge — checkbox was enough!")
            self._submit_sorry_form()
            return True

        # ----------------------------------------------------------
        # Step 3: Solve the image challenge (up to 5 rounds)
        # ----------------------------------------------------------
        solved = self._solve_image_challenge(max_rounds=5)

        if solved:
            print("[CAPTCHA] Image challenge solved!")
            self._page.wait_for_timeout(2000)
            self._submit_sorry_form()
        else:
            print("[CAPTCHA] Could not solve image challenge after all attempts.")

        return solved

    # ==============================================================
    # Checkbox handling
    # ==============================================================

    def _click_recaptcha_checkbox(self) -> bool:
        """
        Find and click the reCAPTCHA "I'm not a robot" checkbox.
        The checkbox lives inside an iframe.
        """
        try:
            print("[CAPTCHA] Looking for reCAPTCHA checkbox...")

            # Wait for the reCAPTCHA iframe to appear
            self._page.wait_for_selector(
                "iframe[title*='reCAPTCHA']", timeout=10000
            )

            # Access the iframe's content
            recaptcha_frame = self._page.frame_locator(
                "iframe[title*='reCAPTCHA']"
            )

            # Click the checkbox anchor
            checkbox = recaptcha_frame.locator("#recaptcha-anchor")
            checkbox.click()
            print("[CAPTCHA] Clicked 'I'm not a robot' checkbox.")

            self._page.wait_for_timeout(2000)
            return True

        except PlaywrightTimeout:
            print("[CAPTCHA] reCAPTCHA checkbox not found (timeout).")
            return False
        except Exception as e:
            print(f"[CAPTCHA] Error clicking checkbox: {e}")
            return False

    # ==============================================================
    # Image challenge solver
    # ==============================================================

    def _solve_image_challenge(self, max_rounds: int = 5) -> bool:
        """
        Solve the reCAPTCHA image challenge using GPT-4o Vision.
        May need multiple rounds if new tiles load after clicking.

        Args:
            max_rounds: Maximum number of solve attempts.

        Returns:
            True if solved, False otherwise.
        """
        for attempt in range(1, max_rounds + 1):
            print(f"\n[CAPTCHA] Solve attempt {attempt}/{max_rounds}")

            if not self._has_image_challenge():
                print("[CAPTCHA] Challenge is gone — solved!")
                return True

            try:
                # --- Get the challenge iframe ---
                challenge_frame = self._page.frame_locator(
                    "iframe[title*='recaptcha challenge']"
                )

                # --- Read the prompt text ---
                prompt_el = challenge_frame.locator(
                    ".rc-imageselect-desc-wrapper"
                )
                prompt_text = prompt_el.inner_text(timeout=5000)
                print(f"[CAPTCHA] Challenge prompt: \"{prompt_text}\"")

                # --- Determine grid size ---
                grid_rows, grid_cols = self._detect_grid_size(challenge_frame)
                print(f"[CAPTCHA] Grid size: {grid_rows}x{grid_cols}")

                # --- Take a screenshot of the challenge area ---
                challenge_iframe_el = self._page.locator(
                    "iframe[title*='recaptcha challenge']"
                )
                screenshot_bytes = challenge_iframe_el.screenshot()
                screenshot_b64 = base64.b64encode(screenshot_bytes).decode()
                print("[CAPTCHA] Screenshot captured, sending to GPT-4o Vision...")

                # --- Ask GPT-4o which tiles to click ---
                tiles_to_click = self._analyze_with_vision(
                    screenshot_b64, prompt_text, grid_rows, grid_cols
                )

                if not tiles_to_click:
                    print("[CAPTCHA] GPT-4o found no matching tiles.")
                    # Try clicking verify anyway (maybe none is correct)
                    self._click_verify(challenge_frame)
                    self._page.wait_for_timeout(2000)
                    continue

                print(f"[CAPTCHA] GPT-4o identified tiles: {tiles_to_click}")

                # --- Click the identified tiles ---
                self._click_tiles(challenge_frame, tiles_to_click)

                # Wait for any new tiles to appear (fade-in animation)
                self._page.wait_for_timeout(2000)

                # --- Check if new tiles loaded (dynamic challenges) ---
                # Some challenges replace clicked tiles with new images
                # We check by looking for tiles still loading
                try:
                    loading = challenge_frame.locator(
                        ".rc-imageselect-dynamic-selected"
                    )
                    if loading.count() > 0:
                        print("[CAPTCHA] New tiles loading, waiting...")
                        self._page.wait_for_timeout(3000)
                except Exception:
                    pass

                # --- Click Verify ---
                self._click_verify(challenge_frame)
                self._page.wait_for_timeout(3000)

            except PlaywrightTimeout as e:
                print(f"[CAPTCHA] Timeout during solve: {e}")
                continue
            except Exception as e:
                print(f"[CAPTCHA] Error during solve: {e}")
                continue

        # Final check
        return not self._has_image_challenge()

    def _detect_grid_size(self, challenge_frame) -> tuple[int, int]:
        """
        Detect the grid dimensions (e.g. 3x3 or 4x4).
        """
        try:
            # Try to find the table with image tiles
            table = challenge_frame.locator("table.rc-imageselect-table")
            if table.count() == 0:
                return 3, 3  # Default fallback

            rows = table.locator("tr")
            num_rows = rows.count()
            if num_rows == 0:
                return 3, 3

            num_cols = rows.first.locator("td").count()
            return num_rows, num_cols
        except Exception:
            return 3, 3  # Safe default

    def _click_tiles(self, challenge_frame, tiles: list[list[int]]):
        """
        Click specific tiles in the CAPTCHA grid.

        Args:
            challenge_frame: The frame_locator for the challenge iframe.
            tiles: List of [row, col] pairs (1-indexed).
        """
        for row, col in tiles:
            try:
                # CSS nth-child is 1-indexed
                selector = (
                    f"table.rc-imageselect-table "
                    f"tr:nth-child({row}) td:nth-child({col})"
                )
                tile = challenge_frame.locator(selector)
                if tile.count() > 0:
                    tile.click()
                    print(f"[CAPTCHA] Clicked tile [{row},{col}]")
                    self._page.wait_for_timeout(400)
                else:
                    print(f"[CAPTCHA] Tile [{row},{col}] not found, skipping.")
            except Exception as e:
                print(f"[CAPTCHA] Error clicking tile [{row},{col}]: {e}")

    def _click_verify(self, challenge_frame):
        """Click the Verify / Next button in the challenge."""
        try:
            verify_btn = challenge_frame.locator("#recaptcha-verify-button")
            if verify_btn.count() > 0:
                verify_btn.click()
                print("[CAPTCHA] Clicked 'Verify' button.")
        except Exception as e:
            print(f"[CAPTCHA] Error clicking Verify: {e}")

    # ==============================================================
    # Submit the /sorry/ form after solving
    # ==============================================================

    def _submit_sorry_form(self):
        """
        After solving the CAPTCHA, submit the Google /sorry/ form
        to continue to the original search results page.
        """
        try:
            print("[CAPTCHA] Submitting form to continue...")

            # Look for the Submit button on the sorry page
            submit_btn = self._page.locator("input[type='submit']")
            if submit_btn.count() > 0:
                submit_btn.first.click()
                self._page.wait_for_timeout(3000)
                print(f"[CAPTCHA] Redirected to: {self._page.url}")
            else:
                print("[CAPTCHA] No submit button found, "
                      "page may have auto-redirected.")
        except Exception as e:
            print(f"[CAPTCHA] Error submitting form: {e}")

    # ==============================================================
    # GPT-4o Vision analysis
    # ==============================================================

    def _analyze_with_vision(
        self,
        image_b64: str,
        prompt_text: str,
        rows: int,
        cols: int,
    ) -> list[list[int]]:
        """
        Send the CAPTCHA screenshot to GPT-4o Vision and get
        which tiles to click.

        Args:
            image_b64:   Base64-encoded PNG screenshot.
            prompt_text: The CAPTCHA instruction (e.g. "Select all
                         images with traffic lights").
            rows:        Number of rows in the grid.
            cols:        Number of columns in the grid.

        Returns:
            A list of [row, col] pairs (1-indexed) to click.
        """
        try:
            response = self._client.chat.completions.create(
                model="gpt-4o",  # Full GPT-4o for best vision quality
                messages=[
                    {
                        "role": "system",
                        "content": (
                            f"You are analyzing a reCAPTCHA image challenge.\n"
                            f"The image shows a {rows}x{cols} grid of tiles.\n"
                            f"The CAPTCHA instruction is: \"{prompt_text}\"\n\n"
                            f"TASK: Identify which tiles match the instruction.\n"
                            f"Return ONLY a JSON array of [row, col] pairs.\n"
                            f"Rows and columns are 1-indexed "
                            f"(top-left tile = [1,1]).\n\n"
                            f"Example response: [[1,2],[2,3],[3,1]]\n"
                            f"If no tiles match: []\n\n"
                            f"IMPORTANT:\n"
                            f"- Look carefully at EVERY tile.\n"
                            f"- Include tiles where the target object is "
                            f"partially visible.\n"
                            f"- Return ONLY the JSON array, no other text."
                        ),
                    },
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": (
                                        f"data:image/png;base64,{image_b64}"
                                    ),
                                    "detail": "high",
                                },
                            },
                            {
                                "type": "text",
                                "text": (
                                    f"This is a {rows}x{cols} CAPTCHA grid. "
                                    f"The instruction says: \"{prompt_text}\". "
                                    f"Which tiles contain the requested objects? "
                                    f"Return ONLY a JSON array of [row,col] pairs."
                                ),
                            },
                        ],
                    },
                ],
                max_tokens=200,
                temperature=0,
            )

            # Parse the response
            result_text = response.choices[0].message.content.strip()
            print(f"[CAPTCHA] GPT-4o raw response: {result_text}")

            # Clean up markdown formatting if present
            result_text = (
                result_text
                .replace("```json", "")
                .replace("```", "")
                .strip()
            )

            tiles = json.loads(result_text)

            # Validate: each entry should be [row, col] with valid range
            valid_tiles = []
            for tile in tiles:
                if (
                    isinstance(tile, list)
                    and len(tile) == 2
                    and 1 <= tile[0] <= rows
                    and 1 <= tile[1] <= cols
                ):
                    valid_tiles.append(tile)

            return valid_tiles

        except json.JSONDecodeError as e:
            print(f"[CAPTCHA] Failed to parse GPT-4o response as JSON: {e}")
            return []
        except Exception as e:
            print(f"[CAPTCHA] Error calling GPT-4o Vision: {e}")
            return []
