"""Veröffentlichung gegen Geometrie, Baufolge, Stückliste und Prüfberichte abgleichen."""

from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import sys

import bauen as b


def pruefe(ziel):
    daten = json.loads((ziel / "varianten.json").read_bytes())
    assert [v["slug"] for v in daten] == list(b.STUFEN)
    manifest = json.loads((b.HIER / "bilder" / "stand.json").read_bytes())
    sockel = None
    for v in daten:
        slug = v["slug"]
        ordner = ziel / "modell" / slug

        def lese(name):
            return json.loads((ordner / (name + ".json")).read_bytes())

        plan, stufe = lese("plan"), b.STUFEN[slug]
        assert v["stufe"] == stufe == plan["massstab"]["meter_pro_platte"]
        assert v["schritte"] == len(plan["pages"])
        basis = [s for s in plan["pages"] if s["items"][0][-1] <= b.BASIS]
        if sockel is None:
            sockel = basis
        assert basis == sockel
        blick = [item for seite in plan["pages"] for item in seite["items"]]
        assert len(blick) == v["teile"]
        mit_nummern = Counter(item[0] for item in blick)
        pakete = sorted(ort.name for ort in ordner.glob("pick-a-brick*.csv"))
        assert pakete == v["csv"] and len(pakete) == 2
        bestellt = Counter()
        for name in pakete:
            with (ordner / name).open(newline="", encoding="utf-8") as f:
                liste = list(csv.DictReader(f))
            ids = {row["elementId"]: int(row["quantity"]) for row in liste}
            assert 0 < len(liste) == len(ids) <= 200
            assert all(1 <= n <= 999 for n in ids.values())
            bestellt.update(ids)
        assert bestellt == mit_nummern
        # Die äußeren Farben und jede belegte Zelle unabhängig vom Verlegeplan prüfen.
        lagen, _ = b.gestalte(stufe)
        ist = [{} for _ in lagen]
        gewebe = []
        for e, x, y, w, h, z in blick:
            _, c, rgb, _ = plan["parts"][e]
            a = z - b.HOEHE[e]
            gewebe.append([x, y, a, w, h, z - a, rgb, e])
            for i in range(x, x+w):
                for j in range(y, y+h):
                    p = (i, j)
                    assert 0 <= a < z <= len(lagen) and (a == 0 or p in ist[a-1]), (slug, a, p)
                    for k in range(a, z):
                        assert p not in ist[k] and p in lagen[k][1], (slug, k, p)
                        ist[k][p] = c
        for k, (_, feld) in enumerate(lagen):
            assert feld.keys() == ist[k].keys(), (slug, k)
            oben = ist[k+1] if k+1 < len(ist) else {}
            for p in feld.keys() - oben.keys():
                assert b.PALETTE[feld[p]] == ist[k][p], (slug, k, p)
        # Renderreferenz nur nach Sichtprüfung beider neuen Bilder aktualisieren.
        def sha(d):
            return hashlib.sha256(d).hexdigest()

        assert sha(b.kompakt(gewebe).encode()) == manifest[slug]["teile"], slug
        for motiv in ("insel", "detail"):
            bild = ziel / "bilder" / f"{slug}-{motiv}.jpg"
            assert sha(bild.read_bytes()) == manifest[slug][motiv], bild
        kosten, gesamt = lese("kosten"), lese("gesamt")
        for key in ("teile", "masse_mg", "preis_cent", "stand"):
            assert v[key] == kosten[key], key
        assert v["teile"] == gesamt["teile"]
        assert v["engstellen"] == len(gesamt["engstellen"])
        assert v["max_abtrennbar"] == gesamt["max_abtrennbar"]
        assert not lese("stabilitaet")["engstellen"]
        assert (ziel / "bauhilfe" / slug / "index.html").is_file()
        print(f"{slug} · Geometrie, Baufolge, CSV, Bilder und Prüfberichte stimmen überein")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Die Abnahme erfordert aktive Assertions")
    pruefe(Path(sys.argv[1]))
