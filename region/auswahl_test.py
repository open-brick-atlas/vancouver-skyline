"""Navigation wie unter dem GitHub-Pages-Unterpfad, mit den echten erzeugten Dateien."""

import json
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


def teste(browser, ziel, breite):
    p = browser.new_page(viewport={"width": breite, "height": 870}, reduced_motion="reduce")
    basis = "https://example.test/vancouver-skyline/"
    fehler = []
    p.on("pageerror", lambda e: fehler.append(str(e)))

    def lokal(route):
        url = route.request.url
        if url.startswith(basis):
            datei = ziel / urlsplit(url[len(basis):]).path
            if datei.is_dir():
                datei /= "index.html"
            if datei.resolve().is_relative_to(ziel) and datei.is_file():
                route.fulfill(path=datei)
                return
        fehler.append(url)
        route.abort()

    p.route("**/*", lokal)
    infos = json.loads((ziel / "varianten.json").read_bytes())
    p.goto(basis)
    assert len(infos) == 1
    v = infos[0]
    assert (v["slug"], v["stufe"], v["label"]) == ("1x", 160, "1×")
    assert p.get_attribute("#openGuide", "href") == "bauhilfe/1x/"
    assert p.get_attribute("#openModel", "href") == "modell/1x/"
    assert p.locator("#teile a[download]").count() == len(v["csv"])+1
    for name in v["csv"]:
        assert (ziel / "modell/1x" / name).is_file()
    for button in ("#detail", "#full"):
        p.click(button)
        p.wait_for_function("document.querySelector('#photo').naturalWidth>0")
        assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
    p.click("#openModel")
    p.wait_for_selector("#facts")
    assert p.url == basis + "modell/1x/"
    assert p.evaluate("M.stufe===160 && M.faktor===1 && M.meter===400")
    assert p.evaluate("M.teile.length") == v["teile"]
    p.click("#weakest")
    p.wait_for_selector('[data-weak="true"][aria-pressed="true"]')
    assert p.url.startswith(basis + "bauhilfe/1x/#schritt-")
    assert p.evaluate("pages.length") == v["seiten"]
    assert p.evaluate("plan") == json.loads((ziel / "modell/1x/plan.json").read_bytes())
    assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
    p.click("#next")
    assert not p.locator("[data-weak]").count()
    p.click("#risk")
    p.wait_for_selector('[data-weak="true"][aria-pressed="true"]')
    p.get_by_role("link", name="Übersicht", exact=True).click()
    p.wait_for_selector("#photo")
    for alt in ("modell/2-5x", "bauhilfe/5x"):
        p.goto(basis+alt+"/")
        assert p.inner_text("h1") == "Früherer Entwurf"
    assert not fehler, fehler
    print("Navigation · Breite", breite, "Pixel · OK")
    p.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"), args=["--disable-webgl"])
        for breite in [320, 390, 1360]:
            teste(browser, Path(sys.argv[1]).resolve(), breite)
        browser.close()
