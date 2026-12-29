"""Nachgebautes Apps Script mit erfundenen Gästen. Berührt nie das echte Google Sheet."""
import base64, hashlib, json, subprocess
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = Path(__file__).resolve().parent.parent
PASSWORT = "test-passwort"
TOKEN = hashlib.sha256(("lp-admin|" + PASSWORT).encode()).hexdigest()
BASE = "http://localhost/#"
KEY, IV = b"0" * 32, b"1" * 12

LANGS = ("de", "en", "ch")
KEYS = "yes yesS no noS eCome eNet send sending dYes dNo sYes sMiss pYes pNo prev".split()
TEXTE = {l: {k: f"{k}[{l}]" for k in KEYS} for l in LANGS}
TEXTE["de"].update(sal_w="liebe", sal_m="lieber")
TEXTE["en"].update(sal_w="dear", sal_m="dear")
TEXTE["ch"].update(sal_w="liebi", sal_m="liebe")
HTML = """
<div class="nav"><span class="links"><a href="#rsvp">RSVP</a></span></div><div id="dim"></div>
<b id="cdD"></b><b id="cdH"></b><b id="cdM"></b><b id="cdS"></b>
<section id="rsvp"><img class="flower" alt=""><p class="lead">Lead</p>
<form id="rform" novalidate><div id="people"></div><textarea name="anmerkungen"></textarea>
<div id="ferr" role="alert"></div><button class="btn" id="send" data-t="send"></button></form>
<div id="done" hidden><svg id="bigHeart"></svg><div id="cloudBox"></div><h3 id="dt"></h3><p id="ds"></p><p id="dp"></p>
<button id="again" type="button">Nochmal</button></div></section>"""


def content_json():
    plain = json.dumps({"T": TEXTE, "html": HTML, "gateDate": "Testdatum", "date": "2099-01-01T15:00"})
    return {"v": 1, "d": base64.b64encode(IV + AESGCM(KEY).encrypt(IV, plain.encode(), None)).decode()}


def gast(nr, title, person, g, code, start="de", group="Freunde", kid=False, anrede=""):
    return dict(nr=nr, title=title, group=group, person=person, g=g, kid=kid, code=code, start=start,
                anrede=anrede, answer="offen", time="", email="", notes="", lang="")


class Backend:
    def __init__(self):
        self.rows = [
            gast(1, "Anna & Tom", "Anna", "w", "annatom001", group="Familie"),
            gast(1, "Anna & Tom", "Tom", "m", "annatom001", group="Familie"),
            gast(1, "Anna & Tom", "Mia", "w", "annatom001", group="Familie", kid=True),
            gast(2, "Kim", "Kim", "w", "kimkim0002"),
            gast(3, "John & Jane", "John", "m", "johnjane03", "en"),
            gast(3, "John & Jane", "Jane", "w", "johnjane03", "en"),
            gast(4, "Reto", "Reto", "m", "retoreto04", "ch"),
            gast(5, "Eltern", "Eva", "w", "eltern0005", anrede="Liebe Mama, lieber Papa"),
            gast(5, "Eltern", "Udo", "m", "eltern0005", anrede="Liebe Mama, lieber Papa"),
            gast(6, "<b>Frech</b>", "<img src=x onerror=window.XSS=1>", "m", "frech00006"),
            gast(9, "Brautpaar", "Braut", "w", "brautpaar9", group="Brautpaar"),
        ]
        self.props = {}
        self.posts = []
        self.fail = set()          # {"get", "post", "haken"} = Verbindung bricht ab
        self.old_script = False    # Script-Stand ohne Häkchen

    # --- Häkchen laufen durch den echten Code aus apps-script/haken.gs
    def haken(self, p):
        js = """const st=%s;const PropertiesService={getScriptProperties:()=>({setProperty:(k,v)=>{st[k]=v},
        deleteProperty:k=>{delete st[k]},getProperties:()=>({...st})})};
        const isAdmin_=t=>t===%s;const json_=o=>o;%s
        const r=haken_(%s);console.log(JSON.stringify([r,st]))""" % (
            json.dumps(self.props), json.dumps(TOKEN), (ROOT / "apps-script/haken.gs").read_text("utf-8"), json.dumps(p))
        r, self.props = json.loads(subprocess.check_output(["node", "-e", js]))
        return r

    def get(self, p):
        if p.get("haken") and not self.old_script:
            return self.haken(p)
        if "admin" in p:
            if p["admin"] != TOKEN:
                return {"ok": False}
            return {"ok": True, "base": BASE, "rows": self.rows}
        mine = [r for r in self.rows if r["code"] == p.get("code")]
        if not mine:
            return {"ok": False}
        return {"ok": True, "email": "", "notes": mine[0]["notes"],
                "answers": {r["person"]: r["answer"] for r in mine if r["answer"] != "offen"},
                "invite": {"nr": mine[0]["nr"], "t": "du" if len(mine) == 1 else "ihr", "lang": mine[0]["start"],
                           "a": mine[0]["anrede"], "k": base64.b64encode(KEY).decode(),
                           "p": [{"n": r["person"], "g": r["g"], "k": int(r["kid"])} for r in mine]}}

    def post(self, p):
        self.posts.append(p)
        if "admin" in p:
            if p["admin"] != TOKEN:
                return
            if p["action"] == "remove":
                self.rows = [r for r in self.rows if not (str(r["nr"]) == p["nr"] and r["person"] == p["person"])]
            elif p["action"] == "add":
                old = next((r for r in self.rows if str(r["nr"]) == p.get("nr")), None)
                self.rows.append(gast(old["nr"], old["title"], p["person"], p["g"], old["code"], old["start"], old["group"], bool(p.get("kid")))
                                 if old else gast(max(r["nr"] for r in self.rows) + 1, p["title"], p["person"], p["g"], "neuneu0010", p["start"], p["group"], bool(p.get("kid"))))
            return
        for r in self.rows:
            if r["code"] == p["code"]:
                a = json.loads(p["answers"]).get(r["person"])
                if a:
                    r.update(answer=a, notes=p["notes"], lang=p["lang"], time="2027-01-05T10:00:00.000Z")
