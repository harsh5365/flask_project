"""Application package and command-line entry point."""

import uvicorn

from app.app import create_app


def main() -> None:
    """Run the development server."""
    uvicorn.run("app.app:create_app", factory=True, reload=True)


__all__ = ["create_app", "main"]
