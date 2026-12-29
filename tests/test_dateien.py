"""Dateien, Datenschutz und Texte – ohne Browser."""
import base64, json, os, re, subprocess
import pytest
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from backend import KEYS, LANGS, ROOT, TOKEN, Backend

read = lambda f: (ROOT / f).read_text("utf-8")
SEITEN = ["index.html", "admin.html"]


def test_domain_und_pflichtdateien():
    assert read("CNAME").strip() == "leonie-und-paul.ch"
    assert (ROOT / ".nojekyll").exists()


@pytest.mark.parametrize("seite", SEITEN)
def test_verlinkte_dateien_existieren(seite):
    for f in re.findall(r'(?:src|href)="([\w./-]+\.\w+)"', read(seite)):
        assert (ROOT / f).is_file(), f


@pytest.mark.parametrize("seite", SEITEN)
def test_nicht_in_suchmaschinen(seite):
    assert 'name="robots" content="noindex, nofollow"' in read(seite)


def test_beide_seiten_nutzen_dasselbe_script():
    urls = [re.search(r'const ENDPOINT = "([^"]+)"', read(s)).group(1) for s in SEITEN]
    assert urls[0] == urls[1] and urls[0].endswith("/exec")


def test_nichts_privates_im_oeffentlichen_repo():
    c = json.loads(read("c.json"))
    assert set(c) == {"v", "d"}, "c.json darf nur verschlüsselten Inhalt haben"
    muster = {
        "Hochzeitsjahr als Datum": r"\b\d{1,2}\.\s?(?:\d{1,2}\.|September)\s?2027|2027-0[2-9]-\d\d",
        "E-Mail-Adresse": r"[\w.+-]+@(?!anthropic\.com)[\w-]+\.(?:com|de|ch|net)\b",
        "Einladungslink": r"leonie-und-paul\.ch/#[a-z0-9]{6,20}\b",
        "Schlüssel": r"(?:SITE_KEY|ADMIN)\s*=\s*['\"][A-Za-z0-9+/=]{20,}",
    }
    files = subprocess.check_output(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, text=True).split("\n")
    for f in filter(None, files):
        assert not re.search(r"(?i)g(ä|ae)steliste|config\.json$|\.xlsx$|Code\.gs$", f), f
        if f == "c.json" or not re.search(r"\.(html|js|gs|json|md|txt|py|yml|svg)$", f) or not (ROOT / f).exists():
            continue
        for was, m in muster.items():
            assert not re.search(m, read(f)), f"{was} in {f}"


def test_startseite_in_allen_sprachen_vollstaendig():
    block = re.search(r"const T = (\{.*?\n  \});", read("index.html"), re.S).group(1)
    T = json.loads(block)
    assert set(T) == set(LANGS)
    assert T["de"].keys() == T["en"].keys() == T["ch"].keys()
    assert all(v.strip() for l in T.values() for v in l.values())


@pytest.mark.skipif(not os.environ.get("SITE_KEY"), reason="SITE_KEY (GitHub-Secret) nicht gesetzt")
def test_echter_inhalt_vollstaendig():
    """Prüft die echten, verschlüsselten Texte, ohne Inhalte auszugeben."""
    raw = base64.b64decode(json.loads(read("c.json"))["d"])
    C = json.loads(AESGCM(base64.b64decode(os.environ["SITE_KEY"])).decrypt(raw[:12], raw[12:], None))
    fehlt = []
    start = json.loads(re.search(r"const T = (\{.*?\n  \});", read("index.html"), re.S).group(1))
    alle = set().union(*(C["T"][l] for l in LANGS))
    for l in LANGS:
        T = {**start[l], **C["T"][l]}
        noetig = alle | set(KEYS) | set(re.findall(r'data-tp?="([^"]+)"', C["html"]))
        fehlt += [f"{l}:{k}" for k in noetig if not (T.get(k) or T.get(k + "_du") and T.get(k + "_ihr"))]
    ids = "dim cdD cdH cdM cdS people rform send ferr done bigHeart cloudBox dt ds dp again".split()
    fehlt += [f"id {i}" for i in ids if f'id="{i}"' not in C["html"]]
    if fehlt:
        pytest.fail("Es fehlt: " + ", ".join(fehlt), pytrace=False)


# ---------- Script-Baustein für die Häkchen ----------
def test_haken_script_schuetzt_und_speichert():
    b = Backend()
    b.props = {"ANDERES": "bleibt"}
    assert b.haken({"admin": "falsch", "code": "kimkim0002", "an": "1"}) == {"ok": False}
    assert b.haken({"admin": TOKEN, "code": "../böse", "an": "1"}) == {"ok": False}
    assert b.props == {"ANDERES": "bleibt"}
    assert list(b.haken({"admin": TOKEN, "code": "KIMKIM0002", "an": "1"})["haken"]) == ["kimkim0002"]
    assert b.haken({"admin": TOKEN, "code": "kimkim0002", "an": "0"}) == {"ok": True, "haken": {}}
    assert b.props == {"ANDERES": "bleibt"}
