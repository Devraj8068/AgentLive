# Backend Overview

This folder contains the Python backend for AgentLive.

## Modules

- [api/](api) — FastAPI server and WebSocket transport
- [agent/](agent) — LangChain prompt, runtime, and tools
- [browser/](browser) — Playwright browser control and CAPTCHA solver
- [common/](common) — shared logging and path configuration
- [services/](services) — export helpers
- [cli.py](cli.py) — command-line runner

## Preferred entrypoints

- FastAPI: `python -m uvicorn backend.api.server:app --host 0.0.0.0 --port 8000`
- CLI: `python -m backend.cli "your query"`

## Design goals

- keep transport code separate from agent code
- keep browser automation separate from LLM orchestration
- centralize filesystem paths in [common/paths.py](common/paths.py)
- avoid a flat root-level Python file layout

## Environment policy

- backend secrets live in [backend/.env.example](.env.example) / `backend/.env`
- centralize config access through [common/config.py](common/config.py)
- keep the real `backend/.env` out of version control
- never pass secret values into frontend bundles
