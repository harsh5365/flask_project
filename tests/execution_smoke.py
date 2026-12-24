"""Run after seeding demo-user and starting the Compose stack."""

import json
import re
from time import monotonic

from compose_client import api, browser, login, send, site, token

client = browser()
user = token("user")
mine = json.loads(send(client, api + "/prompts/mine", headers=user))
prompt = next(item for item in mine if "sample" in item["tags"] and not item["public"])
settings = json.loads(
    send(client, api + "/runs/settings?prompt=" + prompt["id"], headers=user)
)["settings"]
assert settings["provider"] == "ollama", (
    "Select Ollama on the sample prompt before running the local test"
)
names = re.findall(r"{{\s*(\w+)\s*}}", prompt["body"])
body = dict(
    prompt_id=prompt["id"],
    version=prompt["version"],
    inputs={name: "Reply with one word." for name in names},
    settings=settings,
)
auth = send(client, site + "/auth/login", status=307)
send(client, login(client, auth, "user"), status=307)
result = send(
    client,
    api + "/runs",
    data=json.dumps(body).encode(),
    status=202,
    headers={**user, "Content-Type": "application/json"},
)
key = json.loads(result)["id"]
path = api + "/runs/" + key
deadline = monotonic() + 180
statuses = []
with client.open("http://frontend:3000/prompts/runs/" + key, timeout=15) as stream:
    assert stream.headers.get_content_type() == "text/event-stream"
    for line in stream:
        assert monotonic() < deadline, statuses
        if line.startswith(b"data: "):
            run = json.loads(line[6:])
            if not statuses or run["status"] != statuses[-1]:
                statuses.append(run["status"])
run = json.loads(send(client, path, headers=user))
try:
    assert run["status"] == "completed", run["error"]
    assert run["output"] and run["output_tokens"] and run["estimated_usd"] == 0
    send(client, path, headers=token("admin"), status=404)
    assert statuses[-1] == "completed" and "running" in statuses
    print("Local Qwen through Celery and authenticated stream", statuses)
finally:
    send(client, path, method="DELETE", headers=user, status=204)
