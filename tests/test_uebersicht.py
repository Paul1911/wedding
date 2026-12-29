"""Die Übersicht (admin.html) für Leonie & Paul."""
import csv, io
from urllib.parse import parse_qs, urlparse
import pytest
from playwright.sync_api import expect
from backend import BASE

karte = lambda pg, titel: pg.locator(".inv", has=pg.locator("h2", has_text=titel))
box = lambda pg, code: pg.locator(f"[data-sent={code}]")


# ---------- Zugang ----------
def test_falsches_passwort(admin):
    pg = admin(pw="falsch")
    expect(pg.locator("#err")).to_have_text("Das Passwort stimmt nicht.")
    assert pg.locator("#app").is_hidden() and pg.locator(".inv").count() == 0


def test_keine_verbindung(admin, backend):
    backend.fail.add("get")
    pg = admin(pw="egal")
    expect(pg.locator("#err")).to_contain_text("Keine Verbindung")


# ---------- Zahlen und Listen ----------
def test_ueberblick_zaehlt_richtig(admin, backend):
    for i, a in enumerate(["ja", "nein", "ja", "nein"]):
        backend.rows[i]["answer"] = a
    pg = admin()
    assert pg.locator(".stats b").all_inner_texts() == ["2", "2", "7", "1 / 1", "2 / 7"]


@pytest.mark.parametrize("tab,titel", [("ja", ["1. Anna & Tom"]), ("nein", ["1. Anna & Tom", "2. Kim"])])
def test_zu_und_absagen_listen(admin, backend, tab, titel):
    for i, a in enumerate(["ja", "nein", "ja", "nein"]):
        backend.rows[i]["answer"] = a
    assert admin(tab).locator(".inv h2").all_inner_texts() == titel


def test_offen_nur_unvollstaendige(admin, backend):
    backend.rows[3]["answer"] = "ja"
    assert "2. Kim" not in admin("offen").locator(".inv h2").all_inner_texts()


def test_brautpaar_steht_oben(admin):
    assert admin("links").locator(".inv h2").first.inner_text() == "9. Brautpaar"


def test_antwort_eines_gastes_erscheint(admin, invite):
    g = invite("kimkim0002", enter=True)
    g.check("#people input[value=ja]", force=True)
    g.fill("[name=anmerkungen]", "Juhu")
    g.click("#send")
    expect(g.locator("#done")).to_be_visible()
    expect(karte(admin("ja"), "Kim").locator("q")).to_have_text("Juhu")


# ---------- Links ----------
def test_link_sprache_und_whatsapp(admin):
    pg = admin("links")
    k = karte(pg, "John & Jane")
    expect(k.locator("code")).to_have_text(BASE + "johnjane03")
    expect(k.locator(".grp")).to_contain_text("Englisch")
    text = parse_qs(urlparse(k.get_by_text("WhatsApp").get_attribute("href")).query)["text"][0]
    assert text.startswith("Hallo John und Jane!") and "Eure" in text and BASE + "johnjane03" in text
    text = parse_qs(urlparse(karte(pg, "Kim").get_by_text("WhatsApp").get_attribute("href")).query)["text"][0]
    assert text.startswith("Hallo Kim!") and "deine" in text


@pytest.mark.parametrize("tab,knopf,teil", [("links", "Link kopieren", ""), ("links", "Nachricht kopieren", "Einladung"), ("offen", "Erinnerung kopieren", "Erinnerung")])
def test_kopieren(admin, tab, knopf, teil):
    pg = admin(tab)
    pg.evaluate("Object.defineProperty(navigator,'clipboard',{value:{writeText:async t=>{window.KOPIE=t}}})")
    karte(pg, "Kim").get_by_text(knopf).click()
    expect(pg.locator("#toast")).to_contain_text("kopiert")
    kopie = pg.evaluate("window.KOPIE")
    assert teil in kopie and BASE + "kimkim0002" in kopie


def test_suche(admin):
    pg = admin("links")
    pg.locator("#q").press_sequentially("jane")
    assert pg.locator(".inv h2").all_inner_texts() == ["3. John & Jane"]
    expect(pg.locator("#q")).to_be_focused()


# ---------- Häkchen „Weitergeleitet“ ----------
def test_haekchen_auf_beiden_geraeten_und_wieder_weg(admin):
    a = admin("links")
    expect(a.locator("#sentnote")).to_have_text("0 von 7 Einladungen weitergeleitet")
    box(a, "kimkim0002").click()
    expect(a.locator("#sentnote")).to_have_text("1 von 7 Einladungen weitergeleitet")
    b = admin("links")
    expect(box(b, "kimkim0002")).to_be_checked()
    expect(box(b, "annatom001")).not_to_be_checked()
    box(b, "kimkim0002").click()
    expect(b.locator("#sentnote")).to_have_text("0 von 7 Einladungen weitergeleitet")
    a.click("#reload")
    expect(box(a, "kimkim0002")).not_to_be_checked()


def test_haekchen_fehler_wird_zurueckgenommen(admin, backend):
    pg = admin("links")
    expect(box(pg, "kimkim0002")).to_be_enabled()
    backend.fail.add("haken")
    box(pg, "kimkim0002").click()
    expect(pg.locator("#toast")).to_contain_text("Nicht gespeichert")
    expect(box(pg, "kimkim0002")).not_to_be_checked()


def test_ohne_script_update_laeuft_der_rest(admin, backend):
    backend.old_script = True
    pg = admin("links")
    expect(pg.locator("#sentnote")).to_contain_text("Script-Update")
    expect(box(pg, "kimkim0002")).to_be_disabled()
    assert pg.locator(".inv").count() == 7


# ---------- Gäste verwalten ----------
def test_neue_einladung(admin, invite):
    pg = admin("manage")
    pg.fill("[name=person]", "Nora")
    pg.select_option("[name=start]", "en")
    pg.click("#addbtn")
    expect(pg.locator("#toast")).to_have_text("Nora hinzugefügt")
    pg.click("[data-tab=links]")
    expect(karte(pg, "10. Nora")).to_be_visible()
    assert invite("neuneu0010").inner_text("#names") == "Dear Nora,"


def test_person_zu_bestehender_einladung(admin, invite):
    pg = admin("manage")
    pg.fill("[name=person]", "Ben")
    pg.select_option("[name=g]", "m")
    pg.select_option("#addnr", "2")
    expect(pg.locator("#newinv")).to_be_hidden()
    pg.click("#addbtn")
    expect(pg.locator("#toast")).to_contain_text("Ben")
    assert invite("kimkim0002").inner_text("#names") == "Liebe Kim, lieber Ben,"


def test_entfernen_erst_nach_nachfrage(admin, backend):
    pg = admin("manage")
    x = pg.locator("[data-rm=Tom]")
    x.click()
    expect(x).to_have_text("wirklich?")
    assert backend.posts == []
    x.click()
    expect(pg.locator("#toast")).to_contain_text("Tom entfernt")
    assert "Tom" not in [r["person"] for r in backend.rows]


# ---------- Export und Sicherheit ----------
def test_csv_export(admin, backend):
    backend.rows[3].update(answer="ja", notes='Kein; "Fisch"')
    pg = admin("links")
    box(pg, "kimkim0002").click()
    expect(pg.locator("#sentnote")).to_contain_text("1 von")
    with pg.expect_download() as d:
        pg.click("#csv")
    raw = open(d.value.path(), encoding="utf-8", newline="").read()
    assert raw[0] == "\ufeff"
    rows = list(csv.DictReader(io.StringIO(raw[1:]), delimiter=";"))
    kim = next(r for r in rows if r["Person"] == "Kim")
    assert len(rows) == 11 and kim["Antwort"] == "ja" and kim["Anmerkungen"] == 'Kein; "Fisch"' and kim["Weitergeleitet"]


@pytest.mark.parametrize("tab", ["offen", "links", "manage"])
def test_namen_werden_nicht_als_code_ausgefuehrt(admin, tab):
    pg = admin(tab)
    expect(pg.locator(".inv", has_text="<b>Frech</b>")).to_have_count(1)
    assert pg.evaluate("window.XSS") is None


@pytest.mark.parametrize("breite", [320, 390, 1280])
@pytest.mark.parametrize("tab", ["overview", "links", "manage"])
def test_nichts_ragt_seitlich_raus(admin, tab, breite):
    pg = admin(tab, width=breite)
    assert pg.evaluate("document.documentElement.scrollWidth") <= breite + 1  # WebKit rundet auf
