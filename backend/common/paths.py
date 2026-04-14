"""Centralized filesystem paths for the AI Agent Browser project."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"
FRONTEND_DIR = PROJECT_ROOT / "frontend"
SCREENSHOTS_DIR = PROJECT_ROOT / "screenshots"
EXPORTS_DIR = PROJECT_ROOT / "exports"
BROWSER_PROFILE_DIR = PROJECT_ROOT / ".browser_profile"

for directory in (SCREENSHOTS_DIR, EXPORTS_DIR, BROWSER_PROFILE_DIR):
    directory.mkdir(parents=True, exist_ok=True)
