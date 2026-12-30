"""Vancouver ohne Netzzugriff in allen drei Höhenmaßstäben prüfen."""

import math
import unittest
from collections import Counter
from itertools import pairwise

import bauen as b


KARTE = {(x, y) for y in range(80) for x in range(80)}
SOCKEL = {(x, y) for y in range(88) for x in range(80)}
STUFEN = {"1x": 160, "2-5x": 64, "5x": 32}


class Region(unittest.TestCase):
    def test_geografie(self):
        m = b.META
        self.assertEqual((m["crs"], m["x0"], m["y0"]), ("EPSG:32610", 475200, 5476000))
        self.assertEqual((m["breite"], m["tiefe"], m["meter"], m["pixel_m"]), (80, 80, 400, 10))
        for key in ("land", "dm", "farbe"):
            self.assertEqual([len(row) for row in b.GEO[key]], [80] * 80, key)
        seen = Counter()
        for x, y in KARTE:
            farbe = b.GEO["farbe"][y][x]
            dm = b.GEO["dm"][y][x]
            self.assertIn(farbe, b.PALETTE)
            self.assertEqual(b.GEO["land"][y][x], int(farbe != "M"), (x, y))
            self.assertIs(type(dm), int)
            self.assertGreaterEqual(dm, 0)
            if farbe == "M":
                self.assertEqual(dm, 0)
            if farbe == "S":
                seen[dm] += 1
        # 20 erhöhte Wasserzellen zählen beim Relief mit, bei der Landfläche nicht.
        self.assertEqual(seen, {190: 2, 1400: 16, 7570: 2})
        self.assertEqual(seen.total(), m["seezellen"])
        land = sum(map(sum, b.GEO["land"])) - seen.total()
        self.assertEqual(land, 4343)
        self.assertEqual(m["landzellen"], land)
        union = land * m["meter"] ** 2 + m["land_m2"] - m["schnitt_m2"]
        self.assertEqual(union, m["vereinigung_m2"])
        self.assertAlmostEqual(m["iou"], m["schnitt_m2"] / union)
        self.assertGreater(m["iou"], 0.95)

    def test_ufer(self):
        linien = b.GEO["kueste"]
        self.assertEqual(len(linien), 262)
        self.assertTrue(any(linie[0] != linie[-1] for linie in linien))
        for linie in linien:
            self.assertGreaterEqual(len(linie), 2)
            for x, y in linie:
                for v in (x, y):
                    self.assertTrue(0 <= v <= 80)
                    self.assertAlmostEqual(40 * v, round(40 * v))
            # Das Zuschneiden darf keine künstliche Küste entlang des Kartenrands erzeugen.
            for a, c in pairwise(linie):
                self.assertNotEqual(a, c)
                self.assertFalse(any(u == v and u in (0, 80) for u, v in zip(a, c)))

    def test_gipfel_und_rundung(self):
        self.assertEqual(b.STUFEN, STUFEN)
        self.assertEqual((b.BASIS, b.MEER), (2, 3))
        self.assertEqual(b.STUFEN["1x"] * 20, b.META["meter"] * 8)
        gipfel = {tuple(g["zelle"]): (g["name"], g["meter"]) for g in b.lade("gipfel")}
        self.assertEqual(gipfel, {
            (45, 7): ("Crown Mountain", 1504),
            (48, 14): ("Grouse Mountain", 1231),
            (72, 12): ("Mount Seymour", 1449),
        })
        dm = {(x, y): b.GEO["dm"][y][x] for x, y in KARTE if b.GEO["land"][y][x]}
        self.assertTrue(gipfel.keys() <= dm.keys())
        dm.update({p: meter * 10 for p, (_, meter) in gipfel.items()})
        self.assertEqual(b.hoehen_dm(), dm)
        for stufe in STUFEN.values():
            with self.subTest(stufe=stufe):
                boden = b.relief(stufe)
                self.assertEqual(boden.keys(), dm.keys())
                for p, h in boden.items():
                    self.assertIs(type(h), int)
                    fehler = (b.BASIS + h - b.MEER) * 10 * stufe - dm[p]
                    # Genau halbe Stufen werden immer aufgerundet.
                    self.assertTrue(-5 * stufe < fehler <= 5 * stufe, (p, fehler))
        with self.assertRaises(ValueError):
            b.relief(0)

    def test_sockel_und_schriftzug(self):
        self.assertEqual((b.B, b.T), (80, 88))
        self.assertEqual(b.NAME, "VANCOUVER")
        tafel = b.schild()
        self.assertEqual(tafel.keys(), SOCKEL - KARTE)
        self.assertEqual(set(tafel.values()), {"M", "W"})
        basis = b.unterbau(b.relief(160))
        self.assertEqual(len(basis), 2)
        fugen = []
        for teile in basis:
            belegung = {}
            for nr, (eid, x, y, w, t) in enumerate(teile):
                self.assertEqual(b.KATALOG[eid][0], f"Plate {min(w, t)} × {max(w, t)}")
                for i in range(x, x + w):
                    for j in range(y, y + t):
                        self.assertNotIn((i, j), belegung)
                        belegung[i, j] = nr
            self.assertEqual(set(belegung), SOCKEL)
            fugen.append({
                ((x, y), q) for x, y in SOCKEL for q in ((x+1, y), (x, y+1))
                if q in SOCKEL and belegung[x, y] != belegung[q]
            })
        self.assertFalse(fugen[0] & fugen[1], "Durchgehende Sockelfugen")
        for stufe in STUFEN.values():
            with self.subTest(stufe=stufe):
                self.assertEqual(b.unterbau(b.relief(stufe)), basis)
                lagen, _ = b.gestalte(stufe)
                for _, feld in lagen[:b.MEER]:
                    self.assertEqual(feld.keys(), SOCKEL)
                self.assertEqual({p: lagen[b.MEER - 1][1][p] for p in tafel}, tafel)
                for (_, unten), (_, oben) in pairwise(lagen[b.MEER - 1:]):
                    self.assertTrue(oben.keys() <= KARTE)
                    self.assertTrue(oben.keys() <= unten.keys())

    def test_fundamente_und_anker(self):
        positionen = b.lade("positionen")
        anker = {ort["id"]: tuple(ort["anker"]) for ort in b.lade("orte")}
        self.assertEqual(len(anker), 11)
        self.assertEqual(anker.keys(), b.BAUTEN.keys())
        self.assertEqual(anker.keys(), positionen.keys())
        for stufe in STUFEN.values():
            boden = b.relief(stufe)
            lagen, orte = b.gestalte(stufe)
            self.assertCountEqual([ort["id"] for ort in orte], anker.keys())
            belegt = set()
            for ort, (plan, formen) in zip(orte, b.architektur(boden), strict=True):
                k = ort["id"]
                with self.subTest(stufe=stufe, ort=k):
                    self.assertEqual(ort, plan)
                    x, y = anker[k]
                    self.assertEqual((ort["x"], ort["y"]), (x + 0.5, y + 0.5))
                    versatz = math.dist((ort["x"], ort["y"]), positionen[k])
                    self.assertLessEqual(versatz, 1.5)
                    self.assertEqual(ort["versatz_m"], round(versatz * 400))
                    punkte = formen[0].keys()
                    self.assertIn((x, y), punkte)
                    self.assertTrue(punkte.isdisjoint(belegt))
                    belegt.update(punkte)
                    self.assertTrue(punkte <= boden.keys())
                    self.assertTrue(all(b.GEO["farbe"][j][i] not in "MS" for i, j in punkte))
                    niveau = b.BASIS + max(boden[p] for p in punkte)
                    self.assertEqual(ort["sockel"], niveau)
                    self.assertEqual(ort["z"], niveau + len(formen))
                    self.assertTrue(punkte <= lagen[niveau - 1][1].keys())
                    for i, form in enumerate(formen, niveau):
                        self.assertEqual({p: lagen[i][1][p] for p in form}, form)


if __name__ == "__main__":
    unittest.main()
