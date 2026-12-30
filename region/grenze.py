"""Amtliche Grenze des Metro Vancouver Regional District in das Noppenraster projizieren."""

import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

from pyproj import Transformer
import shapely

DATEN = Path(__file__).resolve().parent / "daten"
QUELLE = DATEN / "metro.geojson"
ZIEL = DATEN / "grenze.json"
X, Y, B, T, METER = 447600, 5491200, 240, 160, 400
CRS = "EPSG:32610"
TOLERANZ = 25
NAME = "Metro Vancouver Regional District"
KATALOG = "https://catalogue.data.gov.bc.ca/dataset/d1aff64e-dbfe-45a6-af97-582b7f6418b9"
LIZENZ = "https://www2.gov.bc.ca/gov/content?id=A519A56BC2BF44E4A008B33FCF527F61"
CREDIT = "Contains information licensed under the Open Government Licence – British Columbia."
WFS = (
    "https://openmaps.gov.bc.ca/geo/pub/ows?service=WFS&version=2.0.0&request=GetFeature"
    "&typeNames=pub:WHSE_LEGAL_ADMIN_BOUNDARIES.ABMS_REGIONAL_DISTRICTS_SP"
    "&outputFormat=application/json&srsName=EPSG:4326"
    "&CQL_FILTER=ADMIN_AREA_NAME%3D%27Metro%20Vancouver%20Regional%20District%27"
)
# Prüfe die Geometrie ohne volatile WFS-Felder wie timeStamp und OBJECTID.
SHA256 = "c13109d45a4fdfe752a6b8cb71fd163725677652e0442ab7ffd756a2de8162ac"


def geojson(feature):
    p = feature["properties"]
    if (p["ADMIN_AREA_NAME"], p["LGL_ADMIN_AREA_ID"], p["ADMIN_AREA_ABBREVIATION"],
            p["ADMIN_AREA_BOUNDARY_TYPE"]) != (NAME, 104, "MVRD", "LGL"):
        raise ValueError("Keine amtliche Metro-Vancouver-Geometrie")
    g = feature["geometry"]
    roh = json.dumps(g, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    if hashlib.sha256(roh).hexdigest() != SHA256:
        raise ValueError("Geänderte Verwaltungsgrenze. Quelle und Modell prüfen.")
    return g


def polygon():
    """Unvereinfachte Originalgeometrie in WGS 84 / UTM Zone 10 Nord."""
    g = geojson(json.loads(QUELLE.read_bytes()))
    proj = Transformer.from_crs("EPSG:4326", CRS, always_xy=True)
    umriss = shapely.transform(shapely.geometry.shape(g), proj.transform, interleaved=False)
    if not umriss.is_valid or umriss.geom_type != "Polygon" or len(umriss.interiors):
        raise ValueError("Polygon prüfen")
    if not shapely.box(X, Y-T*METER, X+B*METER, Y).covers(umriss):
        raise ValueError("Kartenausschnitt deckt den Bezirk nicht ab")
    return umriss


def raster():
    district = polygon()
    shapely.prepare(district)
    # intersects_xy schließt auch einen Zellmittelpunkt auf dem Grenzverlauf ein.
    x = [X+(i+.5)*METER for i in range(B)]
    y = [[Y-(j+.5)*METER] for j in range(T)]
    maske = ["".join("1" if p else "0" for p in row)
             for row in shapely.intersects_xy(district, x, y)]
    klein = district.simplify(TOLERANZ, preserve_topology=True)
    ring = [[round((u-X)/METER, 5), round((Y-v)/METER, 5)] for u, v in klein.exterior.coords]
    meta = {
        "name": NAME, "id": 104, "kuerzel": "MVRD", "abruf": "2026-12-30",
        "quelle": KATALOG, "wfs": WFS, "credit": CREDIT, "lizenz": LIZENZ,
        "geometrie_sha256": SHA256, "crs": CRS, "x0": X, "y0": Y,
        "breite": B, "tiefe": T, "meter": METER, "toleranz_m": TOLERANZ,
        "flaeche_utm_m2": round(district.area),
        "zellen": sum(row.count("1") for row in maske),
    }
    return {"meta": meta, "maske": maske, "linie": [ring]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Nur mit der hinterlegten Maske vergleichen")
    parser.add_argument("--online", action="store_true", help="Zusätzlich die Geometrie beim WFS prüfen")
    args = parser.parse_args()
    if args.online:
        with urlopen(WFS, timeout=90) as quelle:
            feature, = json.load(quelle)["features"]
        geojson(feature)
    daten = raster()
    text = (json.dumps(daten, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
    if args.check:
        if ZIEL.read_bytes() != text:
            parser.error("Maske oder Grenzlinie weicht von den gespeicherten Daten ab")
    else:
        ZIEL.write_bytes(text)
    print(f"{NAME} · {daten['meta']['zellen']} Rasterzellen · {len(daten['linie'][0])} Linienpunkte")


if __name__ == "__main__":
    main()
