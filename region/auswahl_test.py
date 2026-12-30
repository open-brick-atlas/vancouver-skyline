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
    assert p.inner_text("h1") == "Vancouver"
    assert [v["slug"] for v in infos] == ["1x", "2-5x", "5x"]
    assert [v["stufe"] for v in infos] == [160, 64, 32]
    assert p.evaluate("data") == infos
    assert p.evaluate("document.querySelector('.scroll').scrollWidth <= document.querySelector('.scroll').clientWidth")
    assert len({v["iou"] for v in infos}) == 1
    assert all(v["profil_dm"] == infos[0]["profil_dm"] for v in infos)
    assert p.locator("#factors button").all_text_contents() == ["1×", "2,5×", "5×"]
    for v in infos:
        slug = v["slug"]
        p.click(f'#factors [data-slug="{slug}"]')
        assert p.get_attribute("#right", "src") == f"bilder/{slug}-insel.jpg"
        assert p.locator("#comparison").is_hidden() == (slug == "1x")
        assert p.text_content("#peakLabel") == v["gipfel1_name"]
        assert len(v["profil_dm"]) == 40
        assert p.evaluate("!/(NaN|Infinity)/.test($('profil').innerHTML)")
        p.click('#zoom [data-mode="detail"]')
        assert p.get_attribute("#right", "src") == f"bilder/{slug}-detail.jpg"
        assert p.url == basis + "#" + slug + "/detail"
        assert p.get_attribute("#openGuide", "href") == f"bauhilfe/{slug}/"
        assert p.get_attribute("#openModel", "href") == f"modell/{slug}/"
        assert p.inner_text("#peak") == f'{v["gipfel1"]} Platten'
        assert p.inner_text("#rock") == f'{v["gipfel2"]} Platten'
        p.wait_for_function("[...document.querySelectorAll('#pics img')].every(i => i.naturalWidth>0)")
        assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
        p.click("#left" if slug == "1x" else "#right")
        assert p.get_attribute("#zoomed", "src") == basis + f"bilder/{slug}-detail.jpg"
        p.click("#close")
        p.click("#openModel")
        p.wait_for_selector("#facts")
        assert p.url == basis + f"modell/{slug}/"
        assert p.evaluate("M.stufe") == v["stufe"]
        assert p.evaluate("M.orte.length") == v["orte"]
        assert p.evaluate("M.teile.length") == v["teile"]
        x, y = next(g["zelle"] for g in p.evaluate("M.gipfel") if g["name"] == v["gipfel1_name"])
        probe = {(i, j): round(m * 10) for i, j, _, _, m in p.evaluate("M.relief")}
        assert v["profil_dm"] == [
            probe.get((x, y + v["profil_gipfel"] - n)) for n in range(40)
        ]
        p.click("#weakest")
        if v["max_abtrennbar"]:
            p.wait_for_selector('[data-weak="true"][aria-pressed="true"]')
            assert p.url.startswith(basis + f"bauhilfe/{slug}/#schritt-")
        else:
            assert p.url == basis + f"bauhilfe/{slug}/"
        assert p.evaluate("pages.length") == v["seiten"]
        assert p.evaluate("plan") == json.loads((ziel / "modell" / slug / "plan.json").read_bytes())
        assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert p.evaluate("[width,depth]") == [80, 88]
        assert "ESA WorldCover project 2021" in p.inner_text("#source")
        assert "Copernicus WorldDEM-30" in p.inner_text("#source")
        p.click("#prev" if p.locator("#next").is_disabled() else "#next")
        assert not p.locator("[data-weak]").count()
        if v["max_abtrennbar"]:
            p.click("#risk")
            p.wait_for_selector('[data-weak="true"][aria-pressed="true"]')
        p.get_by_role("link", name="Höhenvergleich", exact=True).click()
        p.wait_for_selector("#factors button")
        assert p.url == basis + "#" + slug
        assert p.inner_text('#factors [aria-pressed="true"]') == v["label"]
    assert not fehler, fehler
    print("Navigation · Breite", breite, "Pixel · OK")
    p.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"), args=["--disable-webgl"])
        for breite in [320, 390, 1360]:
            teste(browser, Path(sys.argv[1]).resolve(), breite)
        browser.close()
