"""Shared HTTP and demo account helpers for the Compose stack."""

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

site = "http://127.0.0.1:3000"
issuer = "http://127.0.0.1:8080/realms/prompt-manager"
oidc = issuer + "/protocol/openid-connect"
api = "http://web:8000"
grafana = "http://127.0.0.1:3001"


class ManualRedirects(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def browser():
    return build_opener(ManualRedirects(), HTTPCookieProcessor(CookieJar()))


def send(client, url, *, data=None, headers=None, method=None, status=200):
    internal = url.replace(grafana, "http://grafana:3000").replace(site, "http://frontend:3000").replace(
        "http://127.0.0.1:8080", "http://keycloak:8080"
    )
    if isinstance(data, dict):
        data = urlencode(data).encode()
    # Connect over Docker DNS while preserving the browser-facing host.
    if url.startswith(site + "/"):
        headers = {"Host": urlsplit(site).netloc, **(headers or {})}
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


def login(client, url, role, callback=site + "/auth/callback"):
    assert url.startswith(oidc + "/auth?")
    form = send(client, url)
    if callback == site + "/auth/callback":
        assert "/login/prompthive/css/prompthive-theme.css" in form
    action = html.unescape(re.search(r'<form[^>]*action="([^"]+)"', form)[1])
    assert action.startswith(issuer + "/login-actions/")
    location = send(client, action, data={
        "username": "demo-" + role,
        "password": os.environ[f"DEMO_{role.upper()}_PASSWORD"],
    }, status=302)
    assert location.startswith(callback + "?")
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
