import os
from urllib.parse import parse_qsl, urlparse
import pytest
from playwright.sync_api import sync_playwright
from backend import BASE, PASSWORT, ROOT, Backend, content_json

BROWSERS = os.environ.get("BROWSERS", "chromium").split(",")
ERLAUBT = {"localhost", "script.google.com", "fonts.googleapis.com", "fonts.gstatic.com"}


@pytest.fixture(scope="session")
def pw():
    with sync_playwright() as p:
        yield p


@pytest.fixture(scope="session", params=BROWSERS)
def browser(request, pw):
    b = getattr(pw, request.param).launch()
    yield b
    b.close()


@pytest.fixture
def backend():
    return Backend()


@pytest.fixture
def device(browser, backend):
    """Erzeugt ein „Gerät“ (eigener Speicher). Am Testende: keine JS-Fehler, keine fremden Server."""
    contexts, probleme = [], []

    def handle(route):
        req, u = route.request, urlparse(route.request.url)
        if u.hostname not in ERLAUBT:
            probleme.append("Fremder Server: " + req.url)
            return route.abort()
        if u.hostname == "script.google.com":
            if req.method == "POST":
                if "post" in backend.fail:
                    return route.abort()
                backend.post(dict(parse_qsl(req.post_data or "", keep_blank_values=True)))
                return route.fulfill(json={"ok": True})
            q = dict(parse_qsl(u.query, keep_blank_values=True))
            if ("haken" if "haken" in q else "get") in backend.fail:
                return route.abort()
            return route.fulfill(json=backend.get(q), headers={"access-control-allow-origin": "*"})
        if u.hostname != "localhost":
            return route.fulfill(body="", content_type="text/css")
        if u.path == "/c.json":
            return route.fulfill(json=content_json())
        f = ROOT / (u.path.lstrip("/") or "index.html")
        if f.is_file():
            return route.fulfill(path=str(f))
        if u.path not in ("/x", "/favicon.ico"):
            probleme.append("Datei fehlt: " + u.path)
        route.fulfill(status=404, body="")

    def new(locale="de-DE", width=390, height=844, **kw):
        cx = browser.new_context(locale=locale, viewport={"width": width, "height": height}, **kw)
        cx.set_default_timeout(8000)
        cx.route("**/*", handle)
        cx.on("page", lambda pg: pg.on("pageerror", lambda e: probleme.append(f"JS-Fehler: {e}")))
        contexts.append(cx)
        return cx

    yield new
    for cx in contexts:
        cx.close()
    assert not probleme, probleme


@pytest.fixture
def invite(device):
    """Öffnet eine Einladung; ohne cx auf einem neuen Gerät."""
    def go(code, cx=None, enter=False, **kw):
        pg = (cx or device(**kw)).new_page()
        pg.goto(BASE + code)
        pg.wait_for_selector("#greet:visible")
        if enter:
            pg.click("#enter")
            pg.wait_for_selector("#gate", state="hidden")
        return pg
    return go


@pytest.fixture
def admin(device):
    def go(tab=None, cx=None, pw=PASSWORT, **kw):
        pg = (cx or device(**kw)).new_page()
        pg.goto("http://localhost/admin.html")
        pg.fill("#pw", pw)
        pg.click("#go")
        if pw == PASSWORT:
            pg.wait_for_selector("#app:visible")
            if tab:
                pg.click(f"[data-tab={tab}]")
        return pg
    return go
