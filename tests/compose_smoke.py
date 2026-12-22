"""Run with docker compose run --rm smoke after startup."""

import base64
import hashlib
import html
from http.cookiejar import CookieJar
import json
import os
import re
import secrets
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, HTTPCookieProcessor, Request, build_opener
from uuid import uuid4

site = "http://127.0.0.1:3000"
issuer = "http://127.0.0.1:8080/realms/prompt-manager"
oidc = issuer + "/protocol/openid-connect"
api = "http://web:8000"


class ManualRedirects(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def browser():
    return build_opener(ManualRedirects(), HTTPCookieProcessor(CookieJar()))


def send(client, url, *, data=None, headers=None, method=None, status=200):
    internal = url.replace(site, "http://frontend:3000").replace(
        "http://127.0.0.1:8080", "http://keycloak:8080"
    )
    if isinstance(data, dict):
        data = urlencode(data).encode()
    request = Request(internal, data=data, headers=headers or {}, method=method)
    try:
        response = client.open(request, timeout=10)
    except HTTPError as error:
        response = error
    with response:
        assert response.status == status, (urlsplit(url).path, response.status, status)
        if 300 <= status < 400:
            return response.headers["Location"]
        return response.read().decode()


def login(client, url, role):
    assert url.startswith(oidc + "/auth?")
    form = send(client, url)
    action = html.unescape(re.search(r'<form[^>]*action="([^"]+)"', form)[1])
    assert action.startswith(issuer + "/login-actions/")
    location = send(client, action, data={
        "username": "demo-" + role,
        "password": os.environ[f"DEMO_{role.upper()}_PASSWORD"],
    }, status=302)
    assert location.startswith(site + "/auth/callback?")
    return location


def token(role):
    client = browser()
    verifier = secrets.token_urlsafe(48)
    digest = hashlib.sha256(verifier.encode()).digest()
    params = {"client_id": "prompt-web", "redirect_uri": site + "/auth/callback"}
    query = urlencode(dict(params, scope="openid", response_type="code",
                           code_challenge_method="S256",
                           code_challenge=base64.urlsafe_b64encode(digest).decode().rstrip("=")))
    location = login(client, oidc + "/auth?" + query, role)
    code = parse_qs(urlsplit(location).query)["code"][0]
    result = send(client, oidc + "/token", data=dict(
        params, code=code, code_verifier=verifier, grant_type="authorization_code"
    ))
    return {"Authorization": "Bearer " + json.loads(result)["access_token"]}


client = browser()
tasks = api + "/tasks"
assert "Log in" in send(client, site + "/")
signup = browser()
assert 'href="/auth/login?signup=1">Sign up' in send(signup, site + "/")
signup_url = send(signup, site + "/auth/login?signup=1", status=307)
assert signup_url.startswith(oidc + "/auth?")
assert parse_qs(urlsplit(signup_url).query)["prompt"] == ["create"]
registration = send(signup, signup_url)
assert 'name="password-confirm"' in registration and 'name="email"' in registration
send(client, tasks, status=401)
send(client, tasks, headers={"Authorization": "Bearer invalid"}, status=401)
user, admin = token("user"), token("admin")
assert not json.loads(send(client, api + "/me", headers=user))["admin"]
assert json.loads(send(client, api + "/me", headers=admin))["admin"]
title = f"compose-test-{uuid4()}"
task = json.loads(send(client, tasks, data=json.dumps({"title": title}).encode(),
                       headers={**user, "Content-Type": "application/json"}, status=201))
item = f"{tasks}/{task['id']}"
try:
    send(client, item, headers=user, method="DELETE", status=403)
    assert task in json.loads(send(client, tasks, headers=user))
    auth_url = send(client, site + "/auth/login", status=307)
    callback = login(client, auth_url, "user")
    assert send(client, callback, status=307) == "/"
    page = send(client, site + "/")
    assert title in page and "Sign out" in page and "Delete " + title not in page
    assert send(client, callback, status=307) == "/?login=failed"
    action = re.search(r'name="(\$ACTION_ID_[^"]+)"', page)[1]
    body = f'--test\r\nContent-Disposition: form-data; name="{action}"\r\n\r\n\r\n--test--\r\n'
    logout = send(client, site + "/", data=body.encode(), status=303,
                  headers={"Origin": site, "Host": "127.0.0.1:3000",
                           "Content-Type": "multipart/form-data; boundary=test"})
    assert logout.startswith(oidc + "/logout?")
    assert "Log in" in send(client, site + "/")
    confirmation = send(client, logout)
    confirm_url = html.unescape(re.search(r'<form[^>]*action="([^"]+)"', confirmation)[1])
    if confirm_url.startswith("/realms/"):
        confirm_url = "http://127.0.0.1:8080" + confirm_url
    assert confirm_url.startswith(oidc + "/logout/logout-confirm")
    session_code = re.search(r'name="session_code"[^>]*value="([^"]+)"', confirmation)[1]
    assert send(client, confirm_url, data={"session_code": session_code, "confirmLogout": "Logout"},
                status=302) == site + "/"
    assert "password" in send(client, send(client, site + "/auth/login", status=307))
finally:
    send(client, item, headers=admin, method="DELETE", status=204)
assert task not in json.loads(send(client, tasks, headers=user))
assert json.loads(send(client, "http://grafana:3000/api/health"))["database"] == "ok"
assert json.loads(send(client, "http://elasticsearch:9200/_cluster/health"))["status"] in {"yellow", "green"}
assert json.loads(send(client, issuer + "/.well-known/openid-configuration"))["issuer"] == issuer
print("Keycloak registration form, PKCE, roles, task CRUD, authenticated UI and service checks passed.")
