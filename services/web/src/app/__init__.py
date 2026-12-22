"""Application package and command-line entry point."""

import argparse
from pathlib import Path

import uvicorn

from app.app import create_app


def main() -> None:
    """Run the app or its database commands."""
    parser = argparse.ArgumentParser(prog="ai-demo")
    commands = parser.add_subparsers(dest="command")
    database = commands.add_parser("db", help="Manage the tasks database")
    database_commands = database.add_subparsers(dest="database_command", required=True)
    database_commands.add_parser("upgrade", help="Apply pending migrations")
    revision = database_commands.add_parser("revision", help="Create a migration draft")
    revision.add_argument("-m", "--message", required=True, help="Describe the schema change")
    database_commands.add_parser("current", help="Show the current database revision")
    stamp = database_commands.add_parser("stamp", help="Record a database revision without running migrations")
    stamp.add_argument("revision", help="Revision to record, such as head")
    args = parser.parse_args()

    if args.command == "db":
        from alembic import command
        from alembic.config import Config

        config = Config(str(Path(__file__).parent / "modules/tasks/configurations/alembic.ini"))
        locations = config.get_main_option("version_locations").split()
        config.set_main_option("version_locations", " ".join(str(Path(p).resolve()) for p in locations))
        if args.database_command == "upgrade":
            command.upgrade(config, "head")
        elif args.database_command == "revision":
            command.revision(config, message=args.message, autogenerate=True)
        elif args.database_command == "stamp":
            command.stamp(config, args.revision)
        else:
            command.current(config)
        return

    uvicorn.run("app.app:create_app", factory=True, reload=True)


__all__ = ["create_app", "main"]
