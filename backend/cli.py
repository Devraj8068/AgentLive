"""
============================================================
main.py -- Entry Point for the AI Agent Browser
============================================================
This is the file you run to start the project:

    python main.py

It does three things:
  1. Asks you for a search query.
  2. Sends the query to the AI agent.
  3. Prints the agent's response (comprehensive research).

The AI agent will automatically:
  - Open a Chromium browser (you'll see it pop up!)
  - Navigate to Google
  - Type your query and search
  - Extract the top 5 results
  - Visit EACH result website and read its content
  - Close the browser
  - Synthesize a comprehensive answer from all sources
============================================================
"""

import sys

from backend.common.config import load_environment
from backend.common.logging import setup_logging, get_logger

# ----------------------------------------------------------
# Step 1: Initialize logging FIRST (before any other imports)
# ----------------------------------------------------------
setup_logging()
log = get_logger("main")

from backend.agent.logic import run_agent
from backend.agent.tools import get_browser


def main():
    """
    Main entry point: get a query and let the AI agent handle it.
    """
    # ----------------------------------------------------------
    # Step 1: Load environment variables (OPENAI_API_KEY)
    # ----------------------------------------------------------
    load_environment()

    # ----------------------------------------------------------
    # Step 2: Print a welcome banner
    # ----------------------------------------------------------
    print()
    print("=" * 60)
    print("   AI AGENT BROWSER  --  Powered by LangChain + Playwright")
    print("=" * 60)
    print()
    print("This AI agent will:")
    print("  1. Open a real browser")
    print("  2. Go to Google and search your query")
    print("  3. Visit each result website and read its content")
    print("  4. Synthesize a comprehensive answer from all sources")
    print()

    # ----------------------------------------------------------
    # Step 3: Get the user's query
    # ----------------------------------------------------------
    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:])
    else:
        query = input("Enter your search query: ").strip()

    if not query:
        log.error("No query provided. Exiting.")
        sys.exit(1)

    log.info(f'Query: "{query}"')
    print()

    # ----------------------------------------------------------
    # Step 4: Run the AI agent
    # ----------------------------------------------------------
    try:
        result = run_agent(query)

        # ----------------------------------------------------------
        # Step 5: Display the final results
        # ----------------------------------------------------------
        print("\n" + "=" * 60)
        print("   AGENT'S FINAL ANSWER")
        print("=" * 60)
        print(result)
        print("=" * 60 + "\n")

    except KeyboardInterrupt:
        log.warning("Interrupted by user.")
    except Exception as e:
        log.error(f"Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        try:
            get_browser().stop()
        except Exception:
            pass


if __name__ == "__main__":
    main()
