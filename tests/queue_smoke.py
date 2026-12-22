"""Run inside web while the email worker is paused. Only send harmless built-in tasks."""

from time import monotonic, sleep

from redis import Redis

from app.worker import app

broker = Redis.from_url(app.conf.broker_url)
queues = app.control.inspect(timeout=2).active_queues()
consumers = {
    queue["name"]: node for node, bindings in queues.items() for queue in bindings
}
assert "email" not in consumers and "execution" in consumers, consumers
execution = app.control.inspect(destination=[consumers["execution"]], timeout=3)


def completed() -> int:
    return next(iter(execution.stats().values()))["total"].get("celery.accumulate", 0)


before = completed()
for name in ("email", "execution"):
    app.send_task("celery.accumulate", args=[1], queue=name)
deadline = monotonic() + 10
while completed() == before:
    assert monotonic() < deadline, "Execution did not consume its task"
    sleep(0.25)
assert broker.llen("email") > 0
print("Execution consumed its task while email remained queued.")
