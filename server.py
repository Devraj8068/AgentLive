"""Compatibility entrypoint for the FastAPI backend."""

from backend.api.server import app


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend.api.server:app", host="0.0.0.0", port=8000, reload=False)
