"""Application package and command-line entry point."""

from app.app import create_app


def main() -> None:
    """Run the development server."""
    create_app().run(debug=True)


__all__ = ["create_app", "main"]
