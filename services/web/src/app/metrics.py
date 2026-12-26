"""Process-local API instrumentation for the single Uvicorn worker."""

from threading import Lock
from time import monotonic

from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram, ProcessCollector
from sqlalchemy import Engine
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.database.metrics import DatabaseMetrics


class Metrics:
    def __init__(self, engine: Engine) -> None:
        self.registry = CollectorRegistry()
        ProcessCollector(registry=self.registry)
        self.registry.register(DatabaseMetrics(engine))
        self.inflight = Gauge("ph_http_inflight", "Requests in progress", registry=self.registry)
        self.requests = Counter(
            "ph_http_requests", "API requests", ["route", "status"], registry=self.registry
        )
        self.duration = Histogram(
            "ph_http_duration_seconds", "Full API response time including streaming",
            buckets=(.005, .01, .025, .05, .1, .25, .5, 1, 2.5, 5, 10, 30, 60, 120, 300),
            registry=self.registry,
        )
        self.authenticated = Counter(
            "ph_authenticated_requests", "Requests with a validated account", registry=self.registry
        )
        self.lock = Lock()
        self.seen: dict[str, float] = {}
        Gauge("ph_active_users", "Distinct accounts active in five minutes",
              registry=self.registry).set_function(self.active_users)

    def record_user(self, subject: str) -> None:
        self.authenticated.inc()
        with self.lock:
            self.seen[subject] = monotonic()

    def active_users(self) -> int:
        with self.lock:
            cutoff = monotonic() - 300
            self.seen = {key: t for key, t in self.seen.items() if t > cutoff}
            return len(self.seen)

    def middleware(self, app: ASGIApp) -> ASGIApp:
        async def observe(scope: Scope, receive: Receive, send: Send) -> None:
            if scope["type"] != "http" or scope["path"] == "/openapi.json":
                await app(scope, receive, send)
                return
            status = 500

            async def capture(message: Message) -> None:
                nonlocal status
                if message["type"] == "http.response.start":
                    status = message["status"]
                await send(message)

            with self.inflight.track_inprogress(), self.duration.time():
                try:
                    await app(scope, receive, capture)
                finally:
                    route = getattr(scope.get("route"), "path", "unmatched")
                    self.requests.labels(route, str(status)).inc()

        return observe
