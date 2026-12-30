"""Öffentliche 1×-Fassung aus Küste und Geländehöhen erzeugen."""

import argparse
import re
from pathlib import Path
from shutil import copyfile

import bauen as b
from bauhilfe import html_erstellen, seiten


def kennzahlen(plan, modell):
    """Höhentreue vor dem Ausgleich unter den vergrößerten Bauwerken."""
    dm = b.hoehen_dm()
    stufe = plan["massstab"]["meter_pro_platte"]
    platten = {(x, y): z - b.MEER for x, y, z, _, _ in modell["relief"]}
    kueste = {
        (x, y) for x, y in dm if b.oberflaeche(x, y) != "S"
        and any(0 <= u < b.B and 0 <= v < b.META["tiefe"]
                and b.oberflaeche(u, v) in ("M", "S")
                for u, v in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)))
    }
    gipfel = {g["name"]: tuple(g["zelle"]) for g in modell["gipfel"]}
    x, y = gipfel["Crown Mountain"]
    return {
        "label": b.faktor_text(stufe),
        "stufe": stufe,
        "teile": len(modell["teile"]),
        "schritte": len(plan["pages"]),
        "seiten": len(seiten(plan)),
        "gipfel1_name": "Crown Mountain", "gipfel1": platten[x, y],
        "gipfel2_name": "Mount Seymour", "gipfel2": platten[gipfel["Mount Seymour"]],
        "profil_gipfel": 77-y,
        "orte": len(modell["orte"]),
        "iou": b.META["iou"],
        "kueste": len(kueste),
        "buendig": sum(platten[p] == 0 for p in kueste),
        "mae": sum(abs(h - platten[p] * stufe * 10) for p, h in dm.items()) / (10 * len(dm)),
        "profil_dm": [dm.get((x, i)) for i in range(77, 37, -1)],
        "engstellen": len(modell["gesamt"]["punkte"]),
        "max_abtrennbar": modell["gesamt"]["max_abtrennbar"],
        **modell["kosten"],
    }


def schreiben(ziel, text):
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_bytes(text.encode("utf-8"))


def erzeugen(ziel, revision=None):
    if revision and not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise ValueError("Vollständige Git-SHA erforderlich")
    ziel.mkdir(exist_ok=False, parents=True)
    varianten = []
    for slug, stufe in b.STUFEN.items():
        lagen, orte = b.gestalte(stufe)
        plan = b.baue(lagen, stufe=stufe)
        modell = b.vorschau(plan, orte)
        info = {"slug": slug, **kennzahlen(plan, modell),
                "csv": sorted(k for k in b.export(plan) if k.endswith(".csv")),
                "sockel": modell["sockel"]["unten"]["ueberbrueckt"]}
        varianten.append(info)
        ordner = ziel / "modell" / slug
        for name, inhalt in b.export(plan).items():
            schreiben(ordner / name, inhalt)
        schreiben(ordner / "index.html", b.ansicht(modell, slug, revision, web=True))
        hilfe = html_erstellen(plan, slug, {
            **info, "gipfel": modell["gipfel"], "punkte": modell["gesamt"]["punkte"], "revision": revision,
        })
        schreiben(ziel / "bauhilfe" / slug / "index.html", hilfe)
        print(f'{slug} · {info["teile"]} Teile · {info["schritte"]} Schritte · {info["seiten"]} Seiten')

    vorlage = (b.HIER / "vergleich.html").read_text(encoding="utf-8")
    if vorlage.count("__VARIANTEN__") != 1:
        raise ValueError("Vergleichsvorlage prüfen")
    daten = b.kompakt(varianten).replace("<", r"\u003c")
    schreiben(ziel / "index.html", vorlage.replace("__VARIANTEN__", daten))
    schreiben(ziel / "varianten.json", daten)
    if revision:
        schreiben(ziel / "version.txt", revision + "\n")
    (ziel / "bilder").mkdir()
    for bild in (b.HIER / "bilder").glob("1x-*.jpg"):
        copyfile(bild, ziel / "bilder" / bild.name)
    # Früher verteilte Bauhilfen nicht stillschweigend einem anderen Plan zuordnen.
    for alt in ("2-5x", "5x"):
        for art in ("modell", "bauhilfe"):
            schreiben(ziel / art / alt / "index.html",
                      '<!doctype html><html lang="de"><meta charset="utf-8">'
                      '<meta name="viewport" content="width=device-width, initial-scale=1">'
                      '<title>Archiv · Open Brick Atlas</title><main style="font:18px/1.6 system-ui;max-width:38em;margin:8% auto;padding:1em">'
                      '<h1>Früherer Entwurf</h1><p>Diese Bauhöhe ist archiviert. '
                      'Teilelisten und Bauschritte lassen sich nicht mit dem aktuellen Modell kombinieren.</p>'
                      '<a href="../../">Zum Modell mit Höhenfaktor 1×</a> · '
                      '<a href="https://github.com/open-brick-atlas/vancouver-skyline/tree/ae6609e39d11deea6d575934f98cda7ecb7ec0cb">Früherer Projektstand</a></main></html>')
    for datei in ("LICENSE", "LICENSES.md"):
        copyfile(b.HIER.parent / datei, ziel / datei)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ziel", type=Path, help="Neues Verzeichnis für GitHub Pages")
    parser.add_argument("--revision", help="Commit für Quellenlinks und version.txt")
    args = parser.parse_args()
    erzeugen(args.ziel, args.revision)
