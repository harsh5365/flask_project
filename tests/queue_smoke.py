"""Run inside web. Temporarily pause only the reserved email queue."""

from time import monotonic, sleep

from redis import Redis

from app.worker import app

broker = Redis.from_url(app.conf.broker_url)
queues = app.control.inspect(timeout=2).active_queues()
consumers = {
    queue["name"]: node for node, bindings in queues.items() for queue in bindings
}
assert len(queues) == 3, queues
assert len({consumers[q] for q in ("execution", "maintenance", "indexing")}) == 3
execution = app.control.inspect(destination=[consumers["execution"]], timeout=3)
destination = [consumers["email"]]


def completed() -> int:
    return next(iter(execution.stats().values()))["total"].get("celery.accumulate", 0)


try:
    assert app.control.cancel_consumer("email", destination=destination, reply=True)
    before = completed()
    for name in ("email", "execution"):
        app.send_task("celery.accumulate", args=[1], queue=name)
    deadline = monotonic() + 10
    while completed() == before:
        assert monotonic() < deadline, "Execution did not consume its task"
        sleep(0.25)
    assert broker.llen("email") > 0
    print("Execution consumed its task while email remained queued.")
finally:
    assert app.control.add_consumer("email", destination=destination, reply=True)
