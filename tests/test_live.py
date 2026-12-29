"""Kurzer Blick auf die echte Website nach dem Hochladen. Nur lesend, ohne Gästedaten."""
import json, os, re, time, urllib.request
import pytest
from backend import ROOT

pytestmark = pytest.mark.live
URL = "https://leonie-und-paul.ch/"


def hole(url):
    req = urllib.request.Request(url, headers={"User-Agent": "wedding-tests", "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read()


@pytest.mark.parametrize("f", ["index.html", "admin.html", "c.json", "confetti.js", "hero.webp"])
def test_erreichbar_und_aktuell(f):
    soll = (ROOT / f).read_bytes()
    vergleichen = os.environ.get("GITHUB_REF") == "refs/heads/main"
    for _ in range(20 if vergleichen else 1):
        ist = hole(f"{URL}{f}?t={time.time()}")
        if ist == soll or not vergleichen:
            break
        time.sleep(15)
    assert ist and (ist == soll or not vergleichen), f"{f} ist online nicht auf dem neuen Stand"


def test_script_antwortet_und_schuetzt_daten():
    ep = re.search(r'const ENDPOINT = "([^"]+)"', (ROOT / "index.html").read_text("utf-8")).group(1)
    for q in ("?code=gibtsnicht1", "?admin=falsch"):
        assert json.loads(hole(ep + q)) == {"ok": False}
