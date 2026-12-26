"""Run inside web. Use isolated monitor keys and never publish real tasks."""

from unittest.mock import Mock
from uuid import uuid4

from app.broker import app
from app.modules.queues.repositories import celery_queue_repository as monitor

prefix = f"test:{uuid4()}"
monitor.HISTORY = prefix + ":history"
monitor.COUNTS = prefix + ":counts"
client = Mock(conf=app.conf)
inspector = client.control.inspect.return_value
inspector.active.return_value = inspector.active_queues.return_value = {}
repository = monitor.CeleryQueueRepository(client)
job = str(uuid4())
keys = [monitor.HISTORY, monitor.COUNTS]
try:
    for name in ("indexing.process", "analytics.process", "execution.process"):
        keys.append(f"monitor:retry:{name}:{job}")
        first, second = uuid4(), uuid4()
        for key in (first, second):
            repository.record(name, str(key), (job,), "FAILURE", ValueError("private"))
        recent, old = repository.snapshot().failures[:2]
        assert recent.error == "ValueError" and not old.retryable
        assert not repository.retry(first)
        if name == "execution.process":
            assert not recent.retryable and not repository.retry(second)
            client.send_task.assert_not_called()
            continue
        assert recent.retryable and repository.retry(second)
        assert not repository.retry(second)
        client.send_task.assert_called_once_with(name, args=[job], retry=False)
        client.send_task.reset_mock()
        third = uuid4()
        repository.record(name, str(third), (job,), "FAILURE", TimeoutError())
        repository.record(name, str(uuid4()), (job,), "SUCCESS", None)
        assert not repository.retry(third)
    assert "private" not in str(repository.redis.lrange(monitor.HISTORY, 0, -1))
    print("Retry eligibility, duplicate prevention, recovery and redaction passed.")
finally:
    repository.redis.delete(*keys)
