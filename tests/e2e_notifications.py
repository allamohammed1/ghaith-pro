"""Bell in a real browser. Run after e2e_seed.py, with the server on port 8000."""
import json, sys, urllib.request
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8000"
body = json.dumps({"username": "e2e-rev", "password": "Str0ng-pass-99x"}).encode()
req = urllib.request.Request(BASE + "/api/v1/login", body, {"Content-Type": "application/json"})
token = json.load(urllib.request.urlopen(req))["token"]

with sync_playwright() as p:
    browser, errors = p.chromium.launch(), []
    page = browser.new_context(viewport={"width": 360, "height": 740}).new_page()
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.add_init_script(f"sessionStorage.setItem('token', {json.dumps(token)})")
    page.goto(BASE + "/")
    page.locator("#bell b:not(:empty)").wait_for()
    page.locator("#bell").click()
    dialog = page.get_by_role("dialog", name="التنبيهات")
    dialog.get_by_text("استلام مخزون").wait_for()
    assert "private-phone" not in dialog.inner_text()
    if len(sys.argv) > 1:
        page.screenshot(path=sys.argv[1])
    dialog.get_by_role("button", name="إغلاق").click()
    assert page.locator("#bell b").inner_text() == "", "opening marks events as read"
    errors = [e for e in errors if e != "Cesium is not defined"]  # map library comes from a CDN
    assert not errors, errors
    browser.close()
print("ok")
