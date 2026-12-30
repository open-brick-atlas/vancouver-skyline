"""Prüft die Gipfelzellen und projiziert die WGS-84-Referenzpunkte der Bauwerke."""

import argparse
import json
from pathlib import Path
from math import dist

from pyproj import Transformer

DATEN = Path(__file__).resolve().parent / "daten"


def berechne():
    def lese(name):
        return json.loads((DATEN / (name + ".json")).read_bytes())

    meta = lese("geo")["meta"]
    utm = Transformer.from_crs(4326, meta["crs"], always_xy=True).transform

    def punkt(ort):
        x, y = utm(ort["lon"], ort["lat"], errcheck=True)
        u, v = (x - meta["x0"]) / meta["meter"], (meta["y0"] - y) / meta["meter"]
        if not (0 <= u < meta["breite"] and 0 <= v < meta["tiefe"]):
            raise ValueError(f"{ort['name']} liegt außerhalb des Ausschnitts")
        return [u, v]

    for berg in lese("gipfel"):
        if [int(a) for a in punkt(berg)] != berg["zelle"]:
            raise ValueError(f"Falsche Gipfelzelle für {berg['name']}")
    orte = lese("orte")
    pos = {ort["id"]: punkt(ort) for ort in orte}
    if len(pos) != len(orte):
        raise ValueError("Doppelte Ortskennung")
    return pos


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Nur prüfen, nichts schreiben")
    args = parser.parse_args()
    ziel = DATEN / "positionen.json"
    daten = berechne()
    if args.check:
        alt = json.loads(ziel.read_bytes())
        if set(alt) != set(daten) or any(dist(v, alt[k]) > 1e-7 for k, v in daten.items()):
            parser.error("Positionen veraltet. Neu erzeugen mit python3 region/projektion.py")
    else:
        ziel.write_text(json.dumps(daten, indent=2) + "\n", encoding="utf-8")
    print(f"{len(daten)} Standorte und alle Gipfel in WGS 84 / UTM 10N")
