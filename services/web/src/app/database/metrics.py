"""Collect aggregate PostgreSQL statistics without competing for API pool slots."""

from collections.abc import Iterator

import psycopg
from prometheus_client.core import CounterMetricFamily, GaugeMetricFamily, Metric
from psycopg.rows import dict_row
from sqlalchemy import Engine

_STATS = """
SELECT pg_database_size(datname) AS size_bytes,
       numbackends - 1 AS connections,
       (SELECT count(*) FROM pg_stat_activity
        WHERE datname = current_database() AND pid <> pg_backend_pid()
          AND backend_type = 'client backend' AND state = 'active') AS active_connections,
       (SELECT count(*) FROM pg_stat_activity
        WHERE datname = current_database() AND wait_event_type = 'Lock') AS lock_waiters,
       xact_commit AS commits, xact_rollback AS rollbacks,
       blks_hit AS blocks_hit, blks_read AS blocks_read, deadlocks
FROM pg_stat_database WHERE datname = current_database()
"""


class DatabaseMetrics:
    def __init__(self, engine: Engine) -> None:
        self.dsn = engine.url.set(drivername="postgresql").render_as_string(hide_password=False)

    def collect(self) -> Iterator[Metric]:
        try:
            with psycopg.connect(
                self.dsn, connect_timeout=2, options="-c statement_timeout=1500",
                autocommit=True, row_factory=dict_row,
            ) as connection:
                stats = connection.execute(_STATS).fetchone()
        except psycopg.Error:
            stats = None
        yield GaugeMetricFamily("ph_db_up", "PostgreSQL statistics available", value=int(bool(stats)))
        if stats:
            for name, value in stats.items():
                family = GaugeMetricFamily if name in {
                    "size_bytes", "connections", "active_connections", "lock_waiters"
                } else CounterMetricFamily
                yield family(f"ph_db_{name}", "PostgreSQL " + name.replace("_", " "), value=value)
