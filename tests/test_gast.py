"""Was Gäste sehen und tun."""
import json
import pytest
from playwright.sync_api import expect
from backend import BASE

sprache = lambda pg: pg.get_attribute("#lang button[aria-pressed=true]", "data-l")
name = lambda pg: pg.inner_text("#names")
flagge = lambda pg, l: pg.click(f"#lang [data-l={l}]")
waehle = lambda pg, i, v: pg.check(f"#people input[name=p{i}][value={v}]", force=True)


# ---------- Link öffnen ----------
@pytest.mark.parametrize("code,anrede", [
    ("kimkim0002", "Liebe Kim,"), ("retoreto04", "Liebe Reto,"),
    ("annatom001", "Liebe Anna, lieber Tom, liebe Mia,"),
    ("johnjane03", "Dear John & Jane,"), ("eltern0005", "Liebe Mama, lieber Papa,")])
def test_persoenliche_anrede(invite, code, anrede):
    assert name(invite(code)) == anrede


def test_du_und_ihr(invite):
    expect(invite("kimkim0002").locator(".big")).to_contain_text("dass du")
    expect(invite("annatom001").locator(".big")).to_contain_text("dass Ihr")


@pytest.mark.parametrize("hash_,hinweis", [("", "gNote"), ("gibtsnicht1", "gBad"), ("%%%", "gNote"), ("<script>", "gBad")])
def test_ungueltiger_link_zeigt_nur_hinweis(device, hash_, hinweis):
    pg = device().new_page()
    pg.goto(BASE + hash_)
    expect(pg.locator("#nocode")).to_be_visible()
    assert pg.get_attribute("#gnote", "data-t") == hinweis
    assert pg.locator("#rform").count() == 0 and pg.inner_text("#gDate") == ""


def test_script_nicht_erreichbar(device, backend):
    backend.fail.add("get")
    pg = device().new_page()
    pg.goto(BASE + "kimkim0002")
    expect(pg.locator("#nocode")).to_be_visible()


def test_name_wird_nicht_als_code_ausgefuehrt(invite):
    pg = invite("frech00006", enter=True)
    assert pg.evaluate("window.XSS") is None and "<img" in pg.inner_text("#names") + pg.text_content("#names")


# ---------- Sprachen ----------
@pytest.mark.parametrize("locale", ["de-DE", "de-CH", "en-GB"])
@pytest.mark.parametrize("code,soll", [("annatom001", "de"), ("johnjane03", "en"), ("retoreto04", "ch")])
def test_startsprache_der_einladung_gewinnt(invite, code, soll, locale):
    assert sprache(invite(code, locale=locale)) == soll


def test_flagge_gilt_nur_fuer_diese_einladung(invite, device):
    cx = device()
    flagge(invite("johnjane03", cx), "ch")
    assert sprache(invite("annatom001", cx)) == "de"
    assert sprache(invite("retoreto04", cx)) == "ch"
    assert sprache(invite("johnjane03", cx)) == "ch", "eigene Wahl muss gemerkt bleiben"


def test_alte_gemerkte_sprache_wird_ignoriert(invite, device):
    cx = device()
    cx.add_init_script("try{localStorage.setItem('lp-lang','ch')}catch(e){}")
    assert sprache(invite("johnjane03", cx)) == "en"


def test_umschalten_uebersetzt_und_behaelt_auswahl(invite):
    pg = invite("annatom001", enter=True)
    waehle(pg, 0, "ja")
    for l in ("en", "ch", "de"):
        flagge(pg, l)
        assert pg.inner_text("#send") == f"send[{l}]"
        assert pg.is_checked("#people input[name=p0][value=ja]")


def test_anderer_link_im_selben_tab_uebernimmt_nichts(invite):
    pg = invite("annatom001", enter=True)
    waehle(pg, 0, "ja")
    pg.fill("[name=anmerkungen]", "geheim")
    pg.evaluate("location.hash='johnjane03'")
    expect(pg.locator("#names")).to_have_text("Dear John & Jane,")
    assert sprache(pg) == "en"
    assert pg.locator("#people input:checked").count() == 0
    assert pg.input_value("[name=anmerkungen]") == ""


# ---------- Zu- und Absage ----------
def test_jede_person_einzeln(invite):
    pg = invite("annatom001", enter=True)
    assert pg.locator(".pname").all_inner_texts() == ["Anna", "Tom", "Mia"]
    assert invite("kimkim0002", enter=True).locator(".pname").count() == 0


def test_ohne_antwort_wird_nichts_gesendet(invite, backend):
    pg = invite("annatom001", enter=True)
    waehle(pg, 0, "ja")
    pg.click("#send")
    expect(pg.locator("#ferr")).to_have_text("eCome[de]")
    assert backend.posts == []


def test_gemischte_antwort_kommt_vollstaendig_an(invite, backend):
    pg = invite("annatom001", enter=True)
    for i, v in enumerate(["ja", "nein", "ja"]):
        waehle(pg, i, v)
    pg.fill("[name=anmerkungen]", "Grüße & bis bald")
    pg.click("#send")
    expect(pg.locator("#dt")).to_have_text("dYes[de]")
    p, = backend.posts
    assert json.loads(p["answers"]) == {"Anna": "ja", "Tom": "nein", "Mia": "ja"}
    assert (p["code"], p["lang"], p["notes"]) == ("annatom001", "de", "Grüße & bis bald")
    assert pg.locator("#bigHeart").is_visible() or not pg.eval_on_selector("#bigHeart", "e=>e.hasAttribute('hidden')")
    flagge(pg, "en")
    expect(pg.locator("#dt")).to_have_text("dYes[en]")


def test_absage_zeigt_wolke_und_laesst_sich_aendern(invite, backend):
    pg = invite("kimkim0002", enter=True)
    waehle(pg, 0, "nein")
    pg.click("#send")
    expect(pg.locator("#dt")).to_have_text("dNo[de]")
    assert pg.locator("#cloudBox svg.cloud").count() == 1
    pg.click("#again", force=True)
    expect(pg.locator("#rform")).to_be_visible()
    waehle(pg, 0, "ja")
    pg.click("#send")
    expect(pg.locator("#dt")).to_have_text("dYes[de]")
    assert backend.rows[3]["answer"] == "ja"


def test_effekte_regen_und_konfetti(invite):
    pg = invite("kimkim0002", enter=True)
    waehle(pg, 0, "nein")
    expect(pg.locator("#rain")).to_have_count(1)
    expect(pg.locator("#rsvp .flower")).to_have_class("flower wilt")
    waehle(pg, 0, "ja")
    expect(pg.locator("#rain")).to_have_count(0)
    expect(pg.locator("#rsvp .flower")).to_have_class("flower")


def test_reduzierte_bewegung_ohne_regen(invite):
    pg = invite("kimkim0002", enter=True, reduced_motion="reduce")
    waehle(pg, 0, "nein")
    assert pg.locator("#rain").count() == 0


def test_fehler_beim_senden_behaelt_eingaben(invite, backend):
    backend.fail.add("post")
    pg = invite("kimkim0002", enter=True)
    waehle(pg, 0, "ja")
    pg.click("#send")
    expect(pg.locator("#ferr")).to_have_text("eNet[de]")
    expect(pg.locator("#send")).to_be_enabled()
    assert pg.is_checked("#people input[value=ja]") and pg.locator("#done").is_hidden()


def test_antwort_ist_beim_naechsten_oeffnen_vorausgefuellt(invite):
    pg = invite("annatom001", enter=True)
    for i, v in enumerate(["ja", "nein", "ja"]):
        waehle(pg, i, v)
    pg.fill("[name=anmerkungen]", "Hallo")
    pg.click("#send")
    expect(pg.locator("#done")).to_be_visible()
    neu = invite("annatom001", enter=True)
    assert neu.eval_on_selector_all("#people input:checked", "a=>a.map(x=>x.value)") == ["ja", "nein", "ja"]
    assert neu.input_value("[name=anmerkungen]") == "Hallo"


# ---------- Darstellung ----------
def test_countdown_laeuft(invite):
    pg = invite("kimkim0002", enter=True)
    assert int(pg.inner_text("#cdD")) > 0
    alt = pg.inner_text("#cdS")
    expect(pg.locator("#cdS")).not_to_have_text(alt)


def test_bleibt_hell_im_dark_mode(invite):
    pg = invite("kimkim0002", color_scheme="dark")
    assert pg.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(244, 241, 234)"
    assert pg.get_attribute("meta[name=color-scheme]", "content") == "light only"


@pytest.mark.parametrize("breite", [320, 390, 768, 1280])
def test_nichts_ragt_seitlich_raus(invite, breite):
    pg = invite("annatom001", width=breite)
    for sel in ("#names", "#enter", "#lang", ".gbox"):
        b = pg.locator(sel).bounding_box()
        assert b["x"] >= 0 and b["x"] + b["width"] <= breite + 1, sel
