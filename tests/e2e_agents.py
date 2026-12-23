"""Real browser against real Django and PostgreSQL. No mocked responses."""
import json
import urllib.request
from playwright.sync_api import sync_playwright

BASE, PASSWORD = "http://127.0.0.1:8000", "Str0ng-pass-99x"

def api(path, token=None, body=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Token " + token
    req = urllib.request.Request(f"{BASE}/api/v1/{path}", json.dumps(body).encode() if body else None, headers)
    with urllib.request.urlopen(req) as res:
        return json.load(res)

def login(name):
    return api("login", body={"username": name, "password": PASSWORD})["token"]

def open_page(browser, token, errors):
    page = browser.new_context(viewport={"width": 360, "height": 740}).new_page()
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("dialog", lambda d: d.accept("e2e"))
    page.add_init_script(f"sessionStorage.setItem('token', {json.dumps(token)})")
    page.goto(BASE + "/agents")
    page.get_by_role("heading", name="سجل الوكلاء").wait_for()
    return page

def card(page, name):
    return page.locator("article").filter(has=page.get_by_role("heading", name=name, exact=True))

def press(page, scope, label, path):
    with page.expect_response(lambda r: r.url.endswith(path)) as info:
        scope.get_by_role("button", name=label, exact=True).click()
    assert info.value.status == 200, (path, info.value.status)
    return info.value

with sync_playwright() as p:
    browser, errors = p.chromium.launch(), []
    rev, admin, ben = login("e2e-rev"), login("e2e-admin"), login("e2e-ben")
    status = lambda: api("requests", rev)[0]["status"]

    page = open_page(browser, rev, errors)
    out = press(page, card(page, "تحليل الطلبات"), "تشغيل", "agents/run").text()
    assert "private-phone" not in out
    assert status() == "submitted", "an agent must not decide"
    page.get_by_role("button", name="أوافق", exact=True).wait_for()
    press(page, page, "أوافق", "agents/decide")
    assert status() == "approved"

    page = open_page(browser, admin, errors)
    target = "التقارير"
    press(page, card(page, target), "إيقاف", "agents/state")
    card(page, target).get_by_text("متوقف").wait_for()
    press(page, card(page, target), "عزل", "agents/state")
    card(page, target).get_by_text("معزول").wait_for()
    press(page, card(page, target), "تفعيل", "agents/state")
    saved = {a["name"]: a["state"] for a in api("agents", admin)["agents"]}
    assert saved[target] == "enabled"

    page = open_page(browser, ben, errors)
    assert card(page, "المخزون").count() == 0
    assert page.get_by_role("button", name="عزل").count() == 0
    assert not errors, errors
    browser.close()
    print("E2E OK")
