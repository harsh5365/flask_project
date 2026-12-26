"""Run with docker compose run --rm smoke after startup."""

import html
import json
import re
import time
from urllib.parse import parse_qs, urlencode, urljoin, urlsplit
from urllib.request import HTTPCookieProcessor
from uuid import uuid4

from compose_client import api, browser, grafana, issuer, login, oidc, send, site, token

client = browser()
welcome = send(client, site + "/")
assert "<title>PromptHive</title>" in welcome and "Prompt<span>Hive</span>" in welcome
assert "Log in" in welcome and "theme-toggle" in welcome
for path in ("/auth/login", "/auth/login?signup=1"):
    alias = browser()
    assert send(alias, site + path, headers={"Host": "localhost:3000"}, status=307) == site + path
    assert not any(handler.cookiejar for handler in alias.handlers if isinstance(handler, HTTPCookieProcessor))
signup = browser()
assert 'href="/auth/login?signup=1">Sign up' in send(signup, site + "/")
signup_url = send(signup, site + "/auth/login?signup=1", status=307)
assert signup_url.startswith(oidc + "/auth?")
assert parse_qs(urlsplit(signup_url).query)["prompt"] == ["create"]
registration = send(signup, signup_url)
theme = re.search(r'href="([^"]*/login/prompthive/css/prompthive-theme\.css)"', registration)
assert theme, "Keycloak did not select the PromptHive client theme"
stylesheet = send(signup, urljoin(issuer, html.unescape(theme[1])))
assert 'html.login-pf[data-theme="dark"]' in stylesheet and "#70dfc2" in stylesheet
script = re.search(r'src="([^"]*/login/prompthive/js/theme\.js)"', registration)
assert script, "Keycloak did not load the theme preference script"
assert "prompthive-theme=" in send(signup, urljoin(issuer, html.unescape(script[1])))
assert 'name="password-confirm"' in registration and 'name="email"' in registration
send(client, api + "/prompts/mine", status=401)
send(client, api + "/prompts/mine", headers={"Authorization": "Bearer invalid"}, status=401)
user, admin = token("user"), token("admin")
assert not json.loads(send(client, api + "/me", headers=user))["admin"]
assert json.loads(send(client, api + "/me", headers=admin))["admin"]
assert json.loads(send(client, api + "/me", headers=user))["verified"] is True
for route in ("/admin/credits", "/admin/analytics", "/admin/models", "/admin/users", "/admin/logs", "/admin/queues"):
    send(client, api + route, status=401)
    send(client, api + route, headers=user, status=403)
    send(client, api + route, headers=admin)
snapshot = json.loads(send(client, api + "/admin/queues", headers=admin))
assert {q["name"]: q["worker"] for q in snapshot["queues"]} == {
    "execution": "execution", "maintenance": "maintenance", "indexing": "indexing",
    "analytics": "maintenance", "email": "maintenance",
}
control = api + "/admin/queues/email/consumption/"
for headers, status in [(None, 401), (user, 403)]:
    send(client, control + "pause", method="POST", headers=headers, status=status)
send(client, control + "purge", method="POST", headers=admin, status=422)
send(client, api + "/admin/queues/unknown/consumption/pause", method="POST", headers=admin, status=422)


def email_paused() -> bool:
    status = json.loads(send(client, api + "/admin/queues", headers=admin))
    return next(q["paused"] for q in status["queues"] if q["name"] == "email")


# Exercise the reserved queue only and preserve an existing admin pause.
if not next(q["paused"] for q in snapshot["queues"] if q["name"] == "email"):
    try:
        send(client, control + "pause", method="POST", headers=admin, status=202)
        assert email_paused()
    finally:
        send(client, control + "resume", method="POST", headers=admin, status=202)
    assert not email_paused()

retry = api + f"/admin/queues/{uuid4()}/retry"
for headers, status in [(None, 401), (user, 403), (admin, 409)]:
    send(client, retry, method="POST", headers=headers, status=status)
directory = json.loads(send(client, api + "/admin/users?limit=1", headers=admin))
assert directory["total"] >= 2 and len(directory["users"]) == 1
assert set(directory["users"][0]) == {"id", "username", "email", "enabled"}
assert json.loads(send(client, api + "/admin/users?limit=0", headers=admin)) == {
    "total": directory["total"], "users": []
}
events = json.loads(send(client, api + "/admin/logs?limit=5", headers=admin))
assert len(events) <= 5
assert all(set(row) == {"occurred_at", "event_type", "actor", "category"} for row in events)
admin_browser = browser()
auth = send(admin_browser, site + "/auth/login", status=307)
assert send(admin_browser, login(admin_browser, auth, "admin"), status=307) == "/"
assert send(admin_browser, site + "/", status=307) == "/admin"
assert send(admin_browser, site + "/prompts?view=explore", status=307) == "/admin"
overview = send(admin_browser, site + "/admin")
assert "Admin panel" in overview and "Total users" in overview and "Events by type" in overview
assert "My prompts" not in overview and "Explore" not in overview and 'href="/prompts' not in overview
assert f'href="{grafana}"' in overview and "Sign out" in overview
assert directory["users"][0]["username"] in html.unescape(send(admin_browser, site + "/admin?view=users"))
assert "Credit policy" in send(admin_browser, site + "/admin?view=credits")
assert "Platform model settings" in send(admin_browser, site + "/admin?view=models")
queue_page = send(admin_browser, site + "/admin?view=queues")
assert "Worker status" in queue_page and "Recent failures" in queue_page
assert "Recent jobs" in queue_page and "Flower · Latest" in queue_page and "Search jobs" in queue_page
assert "Hide scheduled tasks" in queue_page and "Automatic refresh" in queue_page
assert "Pause email" in queue_page or "Resume email" in queue_page
assert "maintenance" in queue_page and "indexing" in queue_page
assert "Recent activity" in send(admin_browser, site + "/admin?view=logs")
for route in ("/credits", "/runs", "/runs/settings", "/prompts/discover", "/prompts/explore", "/prompts/saved", "/prompts/collections"):
    send(client, api + route, status=401)
    send(client, api + route, headers=user)
send(client, api + "/tasks", headers=user, status=404)
assert not any(path.startswith("/tasks") for path in json.loads(send(client, api + "/openapi.json"))["paths"])
auth_url = send(client, site + "/auth/login", status=307)
callback = login(client, auth_url, "user")
assert send(client, callback, status=307) == "/"
jar = next(handler.cookiejar for handler in client.handlers if isinstance(handler, HTTPCookieProcessor))
session = next(cookie for cookie in jar if cookie.name == "prompt-session")
assert session.has_nonstandard_attr("HttpOnly")
assert re.fullmatch(r"[A-Za-z0-9_-]{43}", session.value)
assert not any(cookie.name == "prompt-login" for cookie in jar)
assert send(client, site + "/", status=307) == "/prompts"
assert send(client, site + "/admin?view=queues", status=307) == "/prompts"
assert send(client, site + "/admin?view=users", status=307) == "/prompts"
page = send(client, site + "/prompts")
assert "Sign out" in page and "Shared tasks" not in page
assert "theme-toggle" in page and "Explore" in page and "Bookmarks" in page
assert "My prompts" in page and "New prompt" in page and "Search your prompts and public prompts" in page
sidebar = re.search(r"<aside.*?</aside>", page, re.S)[0]
assert sidebar.count("<a ") == 4 and "Credits" in sidebar and "Run settings" in sidebar and "Explore" not in sidebar and "<input" not in sidebar
assert "Credit history" in send(client, site + "/prompts?view=credits")
wallet = json.loads(send(client, api + "/credits", headers=user))
assert float(wallet["balance"]) >= 0 and float(wallet["reserved"]) >= 0
settings = send(client, site + "/prompts?view=settings")
run_options = json.loads(send(client, api + "/runs/settings", headers=user))
assert run_options["settings"]["funding"] == "personal"
assert "ollama" in run_options["thinking_providers"]
assert isinstance(run_options["settings"]["thinking"], bool)
assert run_options["balance"] >= 0 and isinstance(run_options["platform_models"], list)
providers = run_options["models"]
assert all(names and len(names) == len(set(names)) for names in providers.values())
assert run_options["catalog"].keys() <= providers.keys()
assert "Local Ollama" in settings and 'aria-controls="openai-key"' in settings
assert "Personal API keys" in settings and "Max output tokens" not in settings
assert {"openai", "anthropic", "gemini", "openrouter", "qwen", "deepseek", "zai"} <= providers.keys()
for provider in providers.keys() - {"ollama"}:
    assert f'id="{provider}"' in settings
assert "Template preview" in send(client, site + "/prompts?view=new")
explore = send(client, site + "/prompts?view=explore")
for label in ("All public categories", "Trending", "Recently published", "Most starred", "Most executed", "Featured"):
    assert label in explore
for rank in ("trending", "starred", "executed", "recent", "featured"):
    cards = json.loads(send(client, api + "/prompts/discover?rank=" + rank, headers=user))["items"]
    assert all(card["public"] and "owner_id" not in card for card in cards)
assert "Personal collections" in send(client, site + "/prompts?view=saved")
public = json.loads(send(client, api + "/prompts/explore", headers=user))
if public:
    key = public[0]["id"]
    state = json.loads(send(client, api + f"/prompts/{key}/library", headers=user))
    assert "stars" in state and "saved_in" in state
    results = send(client, site + "/prompts?view=search&q=")
    link = f"/prompts?view=search&id={key}"
    assert link in html.unescape(results) and "Open &amp; run" in results
    detail = send(client, site + link)
    assert detail.index("Provider") < detail.index("Run in background") < detail.index("Template preview")
    assert "Available credits" in detail
    if "Run live" in detail:
        assert "Personal API key" in detail and "Platform credits" in detail
    prefs = json.loads(send(client, api + f"/runs/settings?prompt={key}", headers=user))
    supports_thinking = prefs["settings"]["provider"] in prefs["thinking_providers"]
    assert ('aria-label="Thinking mode"' in detail) == supports_thinking
    assert "Save prompt settings" in detail and "Temperature" in detail
    for provider in providers:
        assert f'value="{provider}"' in detail
    assert "Run locally" in detail or "Run live" in detail
    assert 'aria-haspopup="dialog"' in detail and "Run history" in detail
    assert '<dialog class="run-history"' in detail and "Private run history" in detail
    assert "Collections" in detail and "star" in detail.lower() and "Fork" in detail
    assert "Report version" in detail or "reported." in detail
matches = json.loads(send(client, site + "/prompts/search?q=sample"))["items"]
mine = json.loads(send(client, api + "/prompts/mine", headers=user))
mine_ids = {item["id"] for item in mine}
assert {item["id"] for item in mine if "sample" in item["tags"]} <= {item["id"] for item in matches}
assert "All results" in send(client, site + "/prompts?view=search&q=sample")
bodies = {item["id"]: item["body"] for item in mine + public}
for match in matches:
    assert match["public"] or match["id"] in mine_ids
    assert "body" not in match and "messages" not in match
    values = [match["title"], *match["tags"], match["category"] or "",
              match["creator"] or "", bodies[match["id"]]]
    assert any("sample" in value.lower() for value in values)
assert send(client, callback, status=307) == "/?login=failed"
action = re.search(r'name="(\$ACTION_ID_[^"]+)"', page)[1]
body = f'--test\r\nContent-Disposition: form-data; name="{action}"\r\n\r\n\r\n--test--\r\n'
logout = send(client, site + "/prompts", data=body.encode(), status=303,
              headers={"Origin": site, "Host": "127.0.0.1:3000",
                       "Content-Type": "multipart/form-data; boundary=test"})
assert logout.startswith(oidc + "/logout?")
assert "Log in" in send(client, site + "/")
# A copy of the old session cookie must also stop working after logout.
assert "Log in" in send(browser(), site + "/", headers={"Cookie": f"prompt-session={session.value}"})
confirmation = send(client, logout)
confirm_url = html.unescape(re.search(r'<form[^>]*action="([^"]+)"', confirmation)[1])
if confirm_url.startswith("/realms/"):
    confirm_url = "http://127.0.0.1:8080" + confirm_url
assert confirm_url.startswith(oidc + "/logout/logout-confirm")
session_code = re.search(r'name="session_code"[^>]*value="([^"]+)"', confirmation)[1]
assert send(client, confirm_url, data={"session_code": session_code, "confirmLogout": "Logout"},
            status=302) == site + "/"
assert "password" in send(client, send(client, site + "/auth/login", status=307))
assert json.loads(send(client, "http://grafana:3000/api/health"))["database"] == "ok"
assert json.loads(send(client, "http://elasticsearch:9200/_cluster/health"))["status"] in {"yellow", "green"}
assert json.loads(send(client, issuer + "/.well-known/openid-configuration"))["issuer"] == issuer
send(client, api + "/prompts?q=test", status=401)
assert isinstance(json.loads(send(client, api + "/prompts/mine", headers=user)), list)
send(client, api + "/prompts/" + str(uuid4()), headers=user, status=404)
send(client, grafana + "/api/search", status=401)
for role in ("user", "admin"):
    session = browser()
    callback = grafana + "/login/generic_oauth"
    auth = send(session, callback, status=302)
    redirect = login(session, auth, role, callback)
    send(session, redirect, status=302)
    if role == "user":
        send(session, grafana + "/api/search", status=401)
        send(session, grafana + "/api/ds/query", data=b"{}", status=401,
             headers={"Content-Type": "application/json"})
        continue
    dashboards = json.loads(send(session, grafana + "/api/search?type=dash-db"))
    assert "pm-server" in {d["uid"] for d in dashboards}
    assert len([d for d in dashboards if d["uid"].startswith("pm-")]) == 10
    dashboard = json.loads(send(session, grafana + "/api/dashboards/uid/pm-server"))["dashboard"]
    proxy = grafana + "/api/datasources/proxy/uid/prometheus/api/v1/query?"
    for panel in dashboard["panels"]:
        for target in panel["targets"]:
            result = json.loads(send(session, proxy + urlencode({"query": target["expr"]})))
            assert result["status"] == "success", panel["title"]
    # Allow the next scrape to pick up the authenticated requests above.
    query = 'ph_active_users > 0 and ph_db_up == 1 and on() up{job="keycloak"} == 1'
    for _ in range(20):
        result = json.loads(send(session, proxy + urlencode({"query": query})))
        if result["data"]["result"]:
            break
        time.sleep(1)
    else:
        raise AssertionError("Missing authenticated activity, database or Keycloak metrics")
    for view in ("balances", "activity"):
        query = {"queries": [{"datasource": {"uid": "reporting", "type": "postgres"},
                              "refId": "A", "format": "table",
                              "rawSql": f"SELECT * FROM analytics.{view} LIMIT 1"}]}
        result = json.loads(send(session, grafana + "/api/ds/query",
                                 data=json.dumps(query).encode(),
                                 headers={"Content-Type": "application/json"}))
        assert "error" not in result["results"]["A"]
print("Keycloak, prompt authorization, UI, Grafana roles and reporting passed.")
