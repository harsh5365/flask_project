"""Run inside the web container with docker compose exec -T web python -."""

import json
from urllib.request import Request, urlopen
from uuid import uuid4


def read(url: str) -> bytes:
    with urlopen(url, timeout=10) as response:
        return response.read()


tasks = "http://web:8000/tasks"
title = f"compose-test-{uuid4()}"
create = Request(tasks, data=json.dumps({"title": title}).encode(),
                 headers={"Content-Type": "application/json"})
with urlopen(create, timeout=10) as response:
    task = json.load(response)

try:
    assert task in json.loads(read(tasks))
    assert title.encode() in read("http://frontend:3000/")
finally:
    with urlopen(Request(f"{tasks}/{task['id']}", method="DELETE"), timeout=10) as response:
        assert response.status == 204

assert task not in json.loads(read(tasks))
assert json.loads(read("http://grafana:3000/api/health"))["database"] == "ok"
assert json.loads(read("http://elasticsearch:9200/_cluster/health"))["status"] in {"yellow", "green"}
realm = "http://keycloak:8080/realms/master"
assert json.loads(read(f"{realm}/.well-known/openid-configuration"))["issuer"] == realm
print("Task creation, display, deletion and service connectivity passed.")
