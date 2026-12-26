import json
from collections import Counter
from datetime import UTC, datetime
from uuid import UUID

from celery import Celery
from kombu.exceptions import OperationalError
from redis import Redis, RedisError, WatchError

from app.broker import queues
from app.modules.queues.entities import QueueStatus
from app.modules.queues.errors import MonitorUnavailable
from app.modules.queues.failure import Failure
from app.modules.queues.snapshot import Snapshot

# Only these handlers claim a durable, idempotent outbox record by UUID.
REPLAYABLE = {"indexing.process", "analytics.process"}
HISTORY = "monitor:failures"
COUNTS = "monitor:counts"
DAY = 86400


class CeleryQueueRepository:
    def __init__(self, app: Celery):
        self.app = app
        self.redis = Redis.from_url(
            app.conf.broker_url, decode_responses=True,
            socket_connect_timeout=1, socket_timeout=1,
        )

    def record(self, task: str, task_id: str, args: tuple, state: str, result: object) -> None:
        queue = task.partition(".")[0]
        if queue not in queues or state not in ("SUCCESS", "FAILURE"):
            return
        job = str(UUID(str(args[0]))) if task in REPLAYABLE else None
        marker = f"monitor:retry:{task}:{job}"
        with self.redis.pipeline() as pipe:
            pipe.hincrby(COUNTS, f"{queue}:{state}", 1)
            if state == "FAILURE":
                # Never persist exception messages, tracebacks or provider inputs.
                event = dict(id=task_id, task=task, job=job,
                             occurred_at=datetime.now(UTC).isoformat(),
                             error=type(result).__name__)
                pipe.lpush(HISTORY, json.dumps(event))
                pipe.ltrim(HISTORY, 0, 49)
                if job:
                    pipe.set(marker, task_id, ex=DAY)
            elif job:
                pipe.delete(marker)
            pipe.execute()

    def snapshot(self) -> Snapshot:
        try:
            counts = self.redis.hgetall(COUNTS)
            inspector = self.app.control.inspect(timeout=1)
            bindings = inspector.active_queues() or {}
            workers = {
                binding["name"]: node.split("@")[0]
                for node, items in bindings.items() for binding in items
            }
            active = inspector.active() or {}
            running = Counter(
                item["delivery_info"]["routing_key"]
                for items in active.values() for item in items
            )
            with self.redis.pipeline() as pipe:
                for name in queues:
                    pipe.llen(name)
                lengths = pipe.execute()
            rows = [
                QueueStatus(name, workers.get(name), length, running[name],
                            int(counts.get(f"{name}:SUCCESS", 0)),
                            int(counts.get(f"{name}:FAILURE", 0)))
                for name, length in zip(queues, lengths, strict=True)
            ]
            events = [json.loads(raw) for raw in self.redis.lrange(HISTORY, 0, 49)]
            failures = []
            for event in events:
                task, job = event["task"], event["job"]
                eligible = task in REPLAYABLE and self.redis.get(
                    f"monitor:retry:{task}:{job}"
                ) == event["id"]
                failures.append(Failure(UUID(event["id"]), task,
                                        datetime.fromisoformat(event["occurred_at"]),
                                        event["error"], eligible))
            return Snapshot(rows, failures)
        except (RedisError, OperationalError, OSError) as error:
            raise MonitorUnavailable from error

    def retry(self, key: UUID) -> bool:
        try:
            for raw in self.redis.lrange(HISTORY, 0, 49):
                event = json.loads(raw)
                task = event["task"]
                if event["id"] != str(key) or task not in REPLAYABLE:
                    continue
                job = str(UUID(event["job"]))
                marker = f"monitor:retry:{task}:{job}"
                # A later attempt or another admin may have consumed this retry.
                with self.redis.pipeline() as pipe:
                    pipe.watch(marker)
                    if pipe.get(marker) != str(key):
                        return False
                    pipe.multi()
                    pipe.delete(marker)
                    pipe.execute()
                try:
                    self.app.send_task(task, args=[job], retry=False)
                except (RedisError, OperationalError, OSError):
                    self.redis.set(marker, str(key), ex=DAY, nx=True)
                    raise
                return True
            return False
        except WatchError:
            return False
        except (RedisError, OperationalError, OSError) as error:
            raise MonitorUnavailable from error
