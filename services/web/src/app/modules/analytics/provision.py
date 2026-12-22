"""Set up a restricted login after migrations, including on existing volumes."""

import os

from psycopg import sql

from app.modules.tasks.configurations.database import create_database


def main() -> None:
    engine, _ = create_database()
    with engine.begin() as db:
        cursor = db.connection.driver_connection.cursor()
        cursor.execute("SELECT 1 FROM pg_roles WHERE rolname='reporting'")
        if not cursor.fetchone():
            cursor.execute("CREATE ROLE reporting LOGIN")
        cursor.execute(
            sql.SQL("ALTER ROLE reporting PASSWORD {}").format(
                sql.Literal(os.environ["REPORT_PASSWORD"])
            )
        )
        cursor.execute("GRANT USAGE ON SCHEMA analytics TO reporting")
        cursor.execute(
            "GRANT SELECT ON analytics.activity, analytics.balances TO reporting"
        )


if __name__ == "__main__":
    main()
