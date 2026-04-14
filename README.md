# AgentLive

![AgentLive logo](frontend/src/app/icon.svg)

`AgentLive` is a browser automation and live web research workspace with a dedicated Python backend and a modern Next.js frontend.

## Brand direction

Final product name: `AgentLive`

The current product feel is:

- dark, operator-style AI workspace
- split-screen research cockpit
- live browser view with URL bar and activity timeline
- cyan and blue neon accents on a deep navy background
- modern, premium, technical, trustworthy

This makes the app feel less like a simple chatbot and more like an AI operations console for real-time web research.

Brand logo direction:

- faceted geometric `A` mark
- blue, cyan, and violet glass-like gradients
- subtle browser-control dots under the mark
- premium dark background
- sleek, modern, technical SaaS identity

## Image generation prompt

Use this prompt to generate a hero image, social preview, or app marketing artwork based on the current UI:

> Create a polished product hero image for a futuristic AI web research application. The interface should feel like a premium dark-mode operator dashboard. Show a widescreen desktop UI with a left panel for "Research Chat", a large central-right live browser preview, and a lower-right activity timeline showing step-by-step agent actions. The top header should include a modern product title, a subtle version badge, and a live status indicator. The browser panel should show a clean tab bar, URL field, and a live webpage preview. The chat panel should contain elegant rounded prompt cards and a message input. The bottom activity section should show structured AI actions, timestamps, status indicators, and subtle icons. Use a deep navy and charcoal background with cyan, teal, and soft blue highlights, glassy panels, subtle gradients, soft glows, crisp typography, and refined shadows. The composition should look like a real SaaS product screenshot mixed with high-end concept art. Emphasize clarity, premium UI detail, real-time automation, and autonomous browsing intelligence. Keep the scene minimal, cinematic, and professional. No people. No clutter. No low-quality text. No cartoon style. 16:9 aspect ratio, ultra-detailed, sharp, modern product design, startup landing page quality.

Suggested negative prompt:

> blurry text, distorted UI, crowded layout, too many floating windows, cartoon, anime, low contrast, messy composition, poor alignment, low-resolution icons, random browser chrome, extra hands, humans, unrealistic reflections, noisy neon overload, cheap cyberpunk aesthetic

If you want a logo-style image instead of a full interface scene, use this variation:

> Design a premium logo mark and brand card for `AgentLive`, an AI browser automation and live research platform. Use a faceted geometric capital `A` as the hero symbol, inspired by crystalline glass panels. Blend electric blue, cyan, teal, and a subtle violet accent across the triangular facets. Place a compact row of browser-style control dots beneath the mark to hint at a live browser console. Use a dark, cinematic background with soft gradients, realistic reflections, precise edges, and a polished SaaS brand feel. The result should look modern, sharp, intelligent, premium, and ready for an app icon, landing page hero, and GitHub branding.

## What the backend uses

The backend is built with:

- FastAPI for HTTP and WebSocket APIs
- LangChain for tool-calling agent orchestration
- Playwright for real browser automation
- OpenAI models for reasoning and CAPTCHA vision support

So the main backend stack is FastAPI + WebSockets + LangChain + Playwright.

## Project structure

```text
agent-browser-project/
├── backend/
│   ├── api/
│   │   └── server.py            # FastAPI app and WebSocket streaming
│   ├── agent/
│   │   ├── logic.py             # Agent prompt, orchestration, streaming
│   │   └── tools.py             # LangChain tool definitions
│   ├── browser/
│   │   ├── controller.py        # Playwright browser controller
│   │   └── captcha_solver.py    # Vision-based CAPTCHA handling
│   ├── common/
│   │   ├── logging.py           # Shared colored logging
│   │   └── paths.py             # Centralized project paths
│   ├── services/
│   │   └── export_utils.py      # PDF and Markdown export helpers
│   ├── cli.py                   # CLI entrypoint
│   └── README.md                # Backend-specific notes
├── frontend/                    # Next.js frontend with live activity view
├── screenshots/                 # Captured browser screenshots
├── exports/                     # Generated PDF and Markdown reports
├── main.py                      # Compatibility launcher for CLI
├── server.py                    # Compatibility launcher for FastAPI
├── backend/.env.example         # Backend-only secret template
├── frontend/.env.local.example  # Frontend local runtime template
├── .gitignore                   # Keeps secrets and generated files out of git
├── requirements.txt
└── README.md
```

## Why this layout is cleaner

- Backend code is now isolated inside [backend/](backend)
- Backend responsibilities are split by concern: `api`, `agent`, `browser`, `services`, and `common`
- Shared filesystem paths are centralized in [backend/common/paths.py](backend/common/paths.py)
- Root-level Python files are now thin compatibility launchers only
- Frontend and backend are clearly separated

## Main backend components

### API layer
- [backend/api/server.py](backend/api/server.py) exposes REST endpoints and the WebSocket stream used by the React frontend.

### Agent layer
- [backend/agent/logic.py](backend/agent/logic.py) builds and runs the LangChain agent.
- [backend/agent/tools.py](backend/agent/tools.py) defines the tool-calling surface available to the model.

### Browser layer
- [backend/browser/controller.py](backend/browser/controller.py) manages Playwright and browser actions.
- [backend/browser/captcha_solver.py](backend/browser/captcha_solver.py) handles reCAPTCHA workflows.

### Shared services
- [backend/services/export_utils.py](backend/services/export_utils.py) handles PDF and Markdown export.
- [backend/common/config.py](backend/common/config.py) centralizes environment loading and runtime settings.
- [backend/common/logging.py](backend/common/logging.py) provides consistent logging.
- [backend/common/paths.py](backend/common/paths.py) keeps screenshots, exports, and browser profile locations consistent.

## Setup

### 1. Python
Use Python 3.12.

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
```

### 2. Frontend

```bash
cd frontend
npm install
```

### 3. Backend environment
Create `backend/.env` from [backend/.env.example](backend/.env.example):

```env
OPENAI_API_KEY=your_openai_key_here
```

### 4. Frontend environment
Create `frontend/.env.local` from [frontend/.env.local.example](frontend/.env.local.example).

This frontend env file is for runtime URLs only, not secrets.

## Environment loading policy

- Backend secrets live in `backend/.env`
- Frontend runtime URLs live in `frontend/.env.local`
- Environment loading is centralized in [backend/common/config.py](backend/common/config.py)
- The frontend must never contain secret API keys in shipped client code
- Commit only [backend/.env.example](backend/.env.example) and [frontend/.env.local.example](frontend/.env.local.example)
- Real env files are ignored by [.gitignore](.gitignore)
- If a secret is exposed, rotate it immediately instead of only deleting the file
- Prefer server-side API calls for any operation that needs credentials

Current backend secret expected by the project:

- `OPENAI_API_KEY` for backend model and vision requests

Current frontend runtime settings:

- `NEXT_PUBLIC_API_BASE_URL`
- `NEXT_PUBLIC_WS_URL`
- `BACKEND_API_ORIGIN`

## Run options

### Recommended: modern frontend + backend
Start the FastAPI backend:

```bash
python -m uvicorn backend.api.server:app --host 0.0.0.0 --port 8000
```

Then start the Next.js frontend:

```bash
cd frontend
npm run dev
```

Frontend URL:
- http://localhost:3000

Backend URL:
- http://localhost:8000

### CLI mode

```bash
python -m backend.cli "best Python courses 2026"
```

You can also still use:

```bash
python main.py "best Python courses 2026"
```

## Frontend features

The Next.js frontend includes:

- live screenshot streaming
- real-time action timeline
- chat-driven research flow
- playback mode for screenshot history
- PDF and Markdown export
- split-screen operator view

## Backend API summary

### REST
- `GET /api/health`
- `POST /api/export/{format}`
- `GET /api/screenshots`

### WebSocket
- `WS /ws/research`

The WebSocket streams:
- status updates
- tool execution steps
- browser screenshots
- current URL changes
- final assistant messages
- agent thoughts

## Notes

- The root launchers remain for convenience, but the source of truth is under [backend/](backend)
- Screenshots are stored in [screenshots/](screenshots)
- Exports are stored in [exports/](exports)
- Backend and frontend now use separate env files with separate templates
