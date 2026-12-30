"""Erzeugt Vancouver ohne Netzzugriff aus den versionierten Noppenrastern."""

import argparse
import json
import math
import re
import sys
from pathlib import Path

from bauwerke import BAUTEN
from belegung import belegen
from kueste import FLIESEN, NAME, grundlagen, schild, sockelflaeche
from steg import streifen

HIER = Path(__file__).resolve().parent
DATEN = HIER / "daten"
if (HIER.parents[1] / "skyline-toolset" / "skyline").is_dir():
    sys.path.append(str(HIER.parents[1] / "skyline-toolset"))
import skyline
from skyline import massstab, baufolge, bestand, entwurf, kosten, stabilitaet, verbund

CREDIT = (
    "Contains information licensed under the Open Government Licence – British Columbia. · "
    "Standorte u. a. via Mapcarta · © OpenStreetMap-Mitwirkende, "
    "https://www.openstreetmap.org/copyright · "
    "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence "
    "and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. · "
    "© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) "
    "processed by ESA WorldCover consortium · CC BY 4.0 · DOI 10.5281/zenodo.7254221"
)
PALETTE = {
    "A": "Light Bluish Grey",
    "M": "Dark Blue",
    "T": "Tan",
    "F": "Dark Tan",
    "S": "Sand Blue",
    "G": "Green",
    "D": "Dark Green",
    "O": "Sand Green",
    "H": "Dark Bluish Grey",
    "R": "Dark Red",
    "W": "White",
    "B": "Black",
    "L": "Yellow",
}


def lade(name):
    return bestand.lesen(DATEN / f"{name}.json")


GRENZE = lade("grenze")
GEBIET = {(x, y) for y, row in enumerate(GRENZE["maske"])
          for x, c in enumerate(row) if c == "1"}
GEO = lade("geo")
META = GEO["meta"]
B, T = META["breite"], META["tiefe"] + 8
KATALOG = lade("katalog") | FLIESEN
FARBEN = bestand.lesen(Path(skyline.__file__).with_name("ldrawfarben.json"))
FORMEN = {
    k: [
        (eid, *map(int, name.split(" ")[1::2]))
        for eid, (name, f, _, _) in KATALOG.items()
        if f == farbe and name.startswith("Plate ")
    ]
    for k, farbe in PALETTE.items()
}
MOSAIK = {
    k: [
        (eid, 1, int(name.split()[3]))
        for eid, (name, f, _, _) in FLIESEN.items()
        if f == PALETTE[k]
    ]
    for k in ("W", "M")
}
ZELLEN = [(x, y) for y in range(T) for x in range(B)]
BASIS = 2
MEER = BASIS + 1
# LDraw: 20 LDU Noppenabstand, 8 LDU je Plattenhöhe.
STUFE = massstab.plattenstufe(META["meter"])
# Feste Slugs für die stabilen URLs. In der Höhe mit ganzen Metern rechnen.
STUFEN = {"1x": STUFE}
PAGES = "https://open-brick-atlas.github.io/vancouver-skyline/"


def faktor_text(stufe):
    return f"{STUFE / stufe:g}×".replace(".", ",")


STEINE = {
    (v[1], *map(int, v[0].split()[1::2])): e
    for e, v in KATALOG.items()
    if v[0].startswith("Brick ")
}
HOEHE = {e: 3 if v[0].startswith("Brick ") else 1 for e, v in KATALOG.items()}


def oberflaeche(x, y):
    return GEO["farbe"][y][x]


def hoehen_dm():
    """Land und hoch gelegene Wasserflächen in dm. Vier Gipfel statt Zellmittel."""
    result = {(x, y): GEO["dm"][y][x]
              for y in range(META["tiefe"]) for x in range(B) if GEO["land"][y][x]}
    for ort in lade("gipfel"):
        x, y = ort["zelle"]
        if (x, y) not in result or oberflaeche(x, y) == "S":
            raise ValueError(f"Gipfelzelle prüfen: {ort['name']}")
        result[x, y] = 10 * ort["meter"]
    return result


def relief(stufe=STUFE):
    """Die erste Landplatte liegt bündig mit dem Wasser. Halbe Stufen aufrunden."""
    if stufe not in STUFEN.values():
        raise ValueError("Unbekannte Plattenhöhe")
    return {p: 1 + massstab.lagen_ueber_meer(h, META["meter"]) for p, h in hoehen_dm().items()}


def unterbau(boden):
    if not boden.keys() <= sockelflaeche(boden):
        raise ValueError("Karte größer als Sockel")
    return grundlagen(FORMEN)


def architektur(boden):
    """Ermittle die Fundamente und voneinander getrennten Bauabschnitte."""
    pos = lade("positionen")
    orte = lade("orte")
    sockel = set()
    for ort in orte:
        k = ort["id"]
        u, v = pos[k]
        dx, dy, stapel = BAUTEN[k]
        x, y = ort["anker"]
        delta = math.hypot(x + 0.5 - u, y + 0.5 - v)
        if delta > 1.5:
            raise ValueError(f"Zu großer Versatz bei {k}")
        ort["versatz_m"] = round(delta * META["meter"])
        ort["hinweis"] = (ort.get("hinweis", "") +
                          f" Abstand zwischen Ankernoppe und Standort rund {ort['versatz_m']} m.").strip()
        ox, oy = x + dx, y + dy
        formen = []
        for n, raster in stapel:
            zellen = {
                (ox + i, oy + j): c
                for j, row in enumerate(raster.split())
                for i, c in enumerate(row)
                if c != "."
            }
            if n < 1 or not zellen or (formen and not zellen.keys() <= formen[-1].keys()):
                raise ValueError(f"Auskragung an {k} in Schicht {len(formen) + 1}")
            formen.extend([zellen] * n)
        punkte = set(formen[0])
        if (x, y) not in punkte or not punkte <= boden.keys() or punkte & sockel or any(oberflaeche(*p) == "S" for p in punkte):
            raise ValueError(
                f"Fundament {k} prüfen, Konflikt bei {(punkte - boden.keys()) | (punkte & sockel)}"
            )
        sockel.update(punkte)
        hoch = max(boden[p] for p in punkte)

        ort.update(
            x=x + 0.5,
            y=y + 0.5,
            z=BASIS + hoch + len(formen),
            sockel=BASIS + hoch,
            grundflaeche=len(punkte),
        )
        yield ort, formen


def gestalte(stufe=STUFE):
    boden = relief(stufe)
    farbcode = {name: k for k, name in PALETTE.items()}
    lagen = []
    for z, teile in enumerate(unterbau(boden), 1):
        punkte = {
            (i, j): farbcode[KATALOG[eid][1]]
            for eid, x, y, b, t in teile
            for i in range(x, x + b)
            for j in range(y, y + t)
        }
        lagen.append(("Sockeldecke" if z == BASIS else "Küstensockel", punkte))
    for z in range(1, max(boden.values()) + 1):
        feld = {p: (oberflaeche(*p) if h == z else "A") for p, h in boden.items() if h >= z}
        lagen.append((f"Relief · {(z - 1) * stufe} m", feld))

    # Dieselbe physische Bezugsebene auch für Land unterhalb der ersten halben Stufe.
    lagen[BASIS][1].update(dict.fromkeys(GEBIET - boden.keys(), "M"))
    lagen[BASIS][1].update(schild())
    orte = []
    for ort, formen in architektur(boden):
        orte.append(ort)
        punkte = set(formen[0])
        hoch = ort["sockel"] - BASIS

        def ergaenze(z, feld, k=ort["id"]):
            while len(lagen) < BASIS + z:
                lagen.append(("Bauwerke · Lage " + str(len(lagen) + 1), {}))
            ziel = lagen[BASIS + z - 1][1]
            if feld.keys() & ziel.keys():
                raise ValueError(f"Kollision bei {k}")
            ziel.update(feld)

        for z in range(min(boden[p] for p in punkte) + 1, hoch + 1):
            ergaenze(z, {p: "A" for p in punkte if boden[p] < z})
        for i, f in enumerate(formen, 1):
            ergaenze(hoch + i, f)
    return lagen, orte


def fusion(teile):
    """Vollständige Rechtecke zusammenfassen, solange sich die Stückzahl reduziert."""
    while True:
        plan = {
            "parts": KATALOG,
            "pages": [{"s": 1, "name": "Lage", "items": [[*t, 1] for t in teile]}],
        }
        r = verbund.analysiere(plan)
        if not r["auswahl"]:
            return teile
        entfernen, neu = set(), []
        for i in r["auswahl"]:
            k = r["kandidaten"][i]
            entfernen.update(a["position"] - 1 for a in k["teile"])
            neu.append((k["ersatz"], k["x"], k["y"], k["breite"], k["tiefe"]))
        teile = [t for j, t in enumerate(teile) if j not in entfernen] + neu


def raster(feld):
    return ["".join(feld.get((x, y), ".") for x in range(B)) for y in range(T)]


def architekturplatten(schichten, steine):
    """Ersetze deckungsgleiche Dreiergruppen. Unterstützende Platten bleiben davor.

    Füge den Stein beim frühesten Schritt ein. Keine drei unterschiedlichen
    Farben oder versetzten Fugen zusammenziehen. Der Verlegeplan der anderen
    Lagen ändert sich dabei nicht.
    """
    folgt = [set(lage) for lage in schichten]
    for i, lage in enumerate(schichten):
        gruppe = []
        for teil in lage:
            if teil not in folgt[i]:
                continue
            eid, x, y, w, h = teil
            ersatz = STEINE.get((KATALOG[eid][1], min(w, h), max(w, h)))
            if (
                steine
                and ersatz
                and i + 2 < len(folgt)
                and teil in folgt[i + 1]
                and teil in folgt[i + 2]
            ):
                folgt[i + 1].remove(teil)
                folgt[i + 2].remove(teil)
                gruppe.append((ersatz, x, y, w, h))
            else:
                gruppe.append(teil)
        if gruppe:
            yield i, gruppe


def baue(lagen, *, stufe=STUFE):
    darunter, seiten, teile = [], [], {}
    boden = relief(stufe)
    sockel = unterbau(boden)
    if len(sockel) != BASIS:
        raise ValueError("Falsche Lagenzahl des Verlegeplans")
    tafel = schild()

    def schritte(gruppe, name, z):
        for offset in range(0, len(gruppe), 16):
            charge = gruppe[offset : offset + 16]
            for eid, *_ in charge:
                teile[eid] = KATALOG[eid]
            seiten.append(
                {
                    "s": len(seiten) + 1,
                    "name": name,
                    "items": [[*p, z + HOEHE[p[0]] - 1] for p in charge],
                }
            )

    # Erst wenige lose Platten, dann sofort durch eine Deckplatte klemmen.
    # Aufeinanderfolgende Deckplatten können einen Schritt teilen.
    stapel = []
    for grund, deck in baufolge.verriegeln(*sockel, lose=6):
        if grund:
            schritte(stapel, "Sockeldecke", 2)
            stapel = []
            schritte(grund, "Küstensockel", 1)
        stapel.append(deck)
    schritte(stapel, "Sockeldecke", 2)

    # Das Relief einschließlich des Höhenausgleichs bleibt ein eigener Bauabschnitt.
    landschaft = [(name, feld.copy()) for name, feld in lagen]
    bauten = list(architektur(boden))
    for ort, formen in bauten:
        for i, form in enumerate(formen, ort["sockel"]):
            for p, farbe in form.items():
                if landschaft[i][1].pop(p) != farbe:
                    raise ValueError(f"Falsche Farbe bei {ort['name']}")
    unterlagen = {}
    for z, (name, feld) in enumerate(landschaft, 1):
        if not feld:
            continue
        if z == BASIS + 1:
            # Glatte Fliesen bilden eine eigene Gruppe auf Höhe der ersten Landplatte.
            mosaik = belegen(raster(tafel), MOSAIK, darunter)
            schritte(mosaik, NAME, z)
            feld = {p: c for p, c in feld.items() if p not in tafel}
        if z <= BASIS:
            platten = sockel[z - 1]
            belegung = [
                (i, j)
                for e, x, y, b, t in platten
                for i in range(x, x + b)
                for j in range(y, y + t)
            ]
            if (
                len(belegung) != len(feld)
                or set(belegung) != feld.keys()
                or any((e, min(b, t), max(b, t)) not in FORMEN["M" if z == 1 else "A"] for e, x, y, b, t in platten)
            ):
                raise ValueError(f"Sockel für Lage {z} neu prüfen")
        else:
            platten = fusion(belegen(raster(feld), FORMEN, darunter))
            fix = {p: c for p, c in feld.items()
                   if c != "A" or p not in boden or z >= BASIS + boden[p]}
            platten = fusion(streifen(platten, fix, darunter, FORMEN))
        darunter = sorted(platten, key=lambda a: (a[2] // 12, a[1] // 16, a[2], a[1]))
        if z > BASIS:
            schritte(darunter, name, z)
        unterlagen[z] = darunter
    # Keine Höhenlage zweier Bauwerke in einem Bauschritt vermischen.
    # Auch am Übergang vom Relief die tatsächlichen Fugen berücksichtigen.
    for ort, formen in bauten:
        darunter = unterlagen[ort["sockel"]]
        schichten = []
        for form in formen:
            darunter = fusion(belegen(raster(form), FORMEN, darunter))
            schichten.append(darunter)
        for i, gruppe in architekturplatten(schichten, True):
            schritte(gruppe, ort["name"], ort["sockel"] + 1 + i)
    return {
        "pages": seiten,
        "parts": teile,
        "credit": CREDIT,
        "lizenz": "Design CC BY 4.0 · WorldCover CC BY 4.0 · siehe LICENSES.md",
        "massstab": {"meter_pro_noppe": META["meter"], "meter_pro_platte": stufe, "meer": MEER},
    }


def vorschau(plan, orte):
    stufe = plan["massstab"]["meter_pro_platte"]
    dateien = export(plan)
    basis = stabilitaet.analysiere(plan)
    fugen = basis["fugen"][0]
    gesamt = stabilitaet.analysiere(plan, bis=None)
    boden = relief(stufe)
    farben = {v[1]: v[2] for v in KATALOG.values()}
    preise = kosten.analysiere(plan, lade("kosten"))
    if not preise["vollstaendig"]:
        raise ValueError("Kostenprofil ergänzen")
    orte = [o.copy() for o in orte]
    for ort in orte:
        sequenz = [s["s"] for s in plan["pages"] if s["name"] == ort["name"]]
        ort.update(start=sequenz[0], ende=sequenz[-1])
    return {
        "kosten": {k: preise[k] for k in ("masse_mg", "preis_cent", "stand")},
        "meer": MEER,
        "gipfel": lade("gipfel"),
        "relief": [
            [x, y, BASIS + boden[x, y], farben[PALETTE[oberflaeche(x, y)]], dm / 10]
            for (x, y), dm in hoehen_dm().items()
        ],
        "gesamt": {
            "punkte": gesamt["engstellen"],
            "teile": gesamt["teile"],
            "max_abtrennbar": gesamt["max_abtrennbar"],
        },
        "sockel": {
            "unten": fugen["unten"],
            "oben": fugen["oben"],
            "teile": basis["teile"],
            "punkte": basis["engstellen"],
        },
        "name": "Metro Vancouver",
        "mass": [max(v) - min(v) + 1 for v in zip(*sockelflaeche(boden))],
        "basis": BASIS,
        "fliesen": list(FLIESEN),
        "breite": B,
        "tiefe": T,
        "meter": META["meter"],
        "stufe": stufe,
        "faktor": STUFE / stufe,
        "ldr": dateien["vancouver.ldr"],
        "pakete": {k: v for k, v in dateien.items() if k.endswith(".csv")},
        "schritte": [s["s"] for s in plan["pages"] for _ in s["items"]],
        "teile": [
            [x, y, z - HOEHE[eid], b, t, HOEHE[eid], KATALOG[eid][2], eid]
            for s in plan["pages"]
            for eid, x, y, b, t, z in s["items"]
        ],
        "orte": orte,
        "quelle": CREDIT,
        "kueste": GEO["kueste"],
        "grenze": GRENZE["linie"],
        "note": f"96 × 64 km bei 1 ∶ 50.000. Höhenfaktor {faktor_text(stufe)}. "
        f"Eine Platte entspricht {stufe} m. Die Höhen sind auf die nächste Platte gerundet. "
        "Die vergrößerten Bauwerke stehen auf nahen Landnoppen. Blaugrau markiert höher "
        "gelegene Wasserflächen, Dunkelgrün Wald und Hellgrau Siedlungen sowie Felskörper.",
    }


def kompakt(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n"


def export(plan):
    """Der kompakte Plan braucht keine wiederholten Listen der Standardnoppen."""
    massstab.pruefe(plan)
    gesamt = bestand.summen(bestand.bedarf(plan))
    stufe = plan["massstab"]["meter_pro_platte"]
    skala = "1:50000"
    if stufe != STUFE:
        skala += f" horizontal, {STUFE / stufe:g}x vertical"
    kopf = (
        "0 Metro Vancouver - Open Brick Atlas\n0 Name: vancouver.ldr\n0 Author: Open Brick Atlas\n0 !LDRAW_ORG Unofficial_Model\n0 !LICENSE Design CC BY 4.0, WorldCover CC BY 4.0 - see LICENSES.md\n"
        f"0 // 400 m/stud, {stufe} m/plate above layer 3, {skala}, overscale landmarks\n0 // "
        + CREDIT
        + "\n"
    )
    # Das Toolset kennt für die Koordinaten nur rechteckige Platten und Steine.
    # Die sieben flachen Fliesen haben dieselben Außenmaße und denselben Ursprung.
    # Nur die Maßbezeichnung anpassen. LDraw-Dateiname und Farbe bleiben erhalten.
    masse = dict(plan["parts"])
    for eid in FLIESEN.keys() & masse.keys():
        name, *rest = masse[eid]
        masse[eid] = [
            name.replace("Tile ", "Plate ").removesuffix(" with Groove"),
            *rest,
        ]
    ldr = kopf + entwurf.ldraw({**plan, "parts": masse}, FARBEN).split("\n", 1)[1]
    return {
        "plan.json": kompakt(plan),
        "vancouver.ldr": ldr,
        **bestand.bestellungen(gesamt),
    }


def ansicht(modell, slug, revision=None, *, web=False):
    """Dasselbe eigenständige 3D-Modell für Downloads und relative Projektseiten."""
    stufe = STUFEN[slug]
    if modell["stufe"] != stufe:
        raise ValueError("Modell und URL haben unterschiedliche Höhenmaßstäbe")
    basis = "../../" if web else PAGES
    wahl = '<span class="massinfo">1× · 1 ∶ 50.000</span>'
    html = (HIER / "ansicht.html").read_text(encoding="utf-8")
    if revision:
        repo = "https://github.com/open-brick-atlas/vancouver-skyline"
        for link in ("tree", "blob"):
            html = html.replace(f"{repo}/{link}/main/", f"{repo}/{link}/{revision}/")
    for marker, wert in {
        "__BASIS__": basis, "__SLUG__": slug, "__FAKTOR__": faktor_text(stufe),
        "__WAHL__": wahl, "__STUFE__": str(stufe),
    }.items():
        if marker not in html:
            raise ValueError(f"Platzhalter fehlt: {marker}")
        html = html.replace(marker, wert)
    if html.count("__MODELL__") != 1:
        raise ValueError("Vorlage prüfen")
    return html.replace("__MODELL__", kompakt(modell).replace("<", r"\u003c"))


def ausgabe():
    parser = argparse.ArgumentParser(description="Vancouver aus dem geografischen Raster bauen")
    parser.add_argument("ziel", type=Path, help="neuer Zielordner")
    parser.add_argument(
        "--revision", help="Git-SHA für unveränderliche Quellenlinks der HTML-Datei"
    )
    parser.add_argument("--variante", choices=STUFEN, default="1x", help="Höhenfaktor des Bauplans")
    args = parser.parse_args()
    if args.revision and not re.fullmatch(r"[a-f0-9]{40}", args.revision):
        parser.error("--revision erwartet eine vollständige Git-SHA")
    stufe = STUFEN[args.variante]
    lagen, orte = gestalte(stufe)
    plan = baue(lagen, stufe=stufe)
    modell = vorschau(plan, orte)
    dateien = {
        **export(plan),
        "Vancouver-Skyline.html": ansicht(modell, args.variante, args.revision),
        "ansicht.json": kompakt(modell),
    }
    args.ziel.mkdir(exist_ok=False, parents=True)
    for name, inhalt in dateien.items():
        (args.ziel / name).write_bytes(inhalt.encode("utf-8"))
    print(
        f"{len(lagen)} Lagen · {len(plan['pages'])} Schritte · "
        f"{sum(len(s['items']) for s in plan['pages'])} Teile"
    )


if __name__ == "__main__":
    ausgabe()
