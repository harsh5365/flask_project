"""Run from the repository root with python3 tests/session_smoke.py on a dev stack.

Restarts the frontend. Only the test account's newly created session is modified.
"""

import re
import subprocess
import sys


def browser_check() -> None:
    from concurrent.futures import ThreadPoolExecutor
    from hashlib import sha256
    from urllib.request import HTTPCookieProcessor

    from compose_client import browser, login, send, site

    client = browser()
    auth = send(client, site + "/auth/login", status=307)
    assert send(client, login(client, auth, "user"), status=307) == "/"
    jar = next(handler.cookiejar for handler in client.handlers if isinstance(handler, HTTPCookieProcessor))
    session = next(cookie for cookie in jar if cookie.name == "prompt-session")
    print(sha256(session.value.encode()).hexdigest(), flush=True)
    input()
    assert send(client, site + "/", status=307) == "/prompts"
    print("survived", flush=True)
    input()

    def load_workspace(_: int) -> None:
        assert send(client, site + "/", status=307) == "/prompts"

    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(load_workspace, range(5)))
    print("renewed", flush=True)
    input()
    assert "Log in" in send(client, site + "/")


def verify() -> None:
    compose = ["docker", "compose"]
    command = compose + ["run", "--rm", "-T", "smoke", "python", "/tests/session_smoke.py", "browser"]
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as process:
        assert process.stdout and process.stdin
        digest = process.stdout.readline().strip()
        assert re.fullmatch("[a-f0-9]{64}", digest)
        key = "prompt:session:" + digest

        def evaluate(script: str) -> str:
            args = compose + ["exec", "-T", "sessions", "redis-cli", "--raw", "EVAL", script, "1", key]
            return subprocess.check_output(args, text=True).strip()

        def resume() -> None:
            process.stdin.write("\n")
            process.stdin.flush()

        subprocess.run(compose + ["restart", "frontend"], check=True)
        subprocess.run(compose + ["up", "-d", "--no-deps", "--wait", "frontend"], check=True)
        resume()
        assert process.stdout.readline().strip() == "survived"
        change = """
          local session = cjson.decode(redis.call('GET', KEYS[1]))
          session.expiresAt = 0
          %s
          redis.call('SET', KEYS[1], cjson.encode(session), 'KEEPTTL')
          return redis.call('PEXPIRETIME', KEYS[1])
        """
        expiry = int(evaluate(change % "session.access = 'expired'"))
        assert expiry > 0
        resume()
        assert process.stdout.readline().strip() == "renewed"
        assert int(evaluate(change % "session.refresh = 'revoked'")) == expiry
        resume()
        assert process.wait(timeout=20) == 0
        assert evaluate("return redis.call('EXISTS', KEYS[1])") == "0"
    print("Frontend restart, concurrent refresh, absolute expiry and invalid grant passed.")


if __name__ == "__main__":
    if sys.argv[1:] == ["browser"]:
        browser_check()
    else:
        verify()
