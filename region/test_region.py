"""Metro Vancouver im unverzerrten Maßstab prüfen, offline ohne die sechs GeoTIFFs."""

import math
import unittest
from collections import Counter
from itertools import pairwise

import bauen as b


KARTE = {(x, y) for y in range(160) for x in range(240)}
SOCKEL = {(x, y) for y in range(168) for x in range(240)}


class Region(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.boden = b.relief()
        cls.lagen, cls.orte = b.gestalte()

    def test_bezirk(self):
        m = b.GRENZE["meta"]
        self.assertEqual((m["name"], m["id"]), ("Metro Vancouver Regional District", 104))
        for key in ("crs", "x0", "y0", "breite", "tiefe", "meter"):
            self.assertEqual(m[key], b.META[key], key)
        maske = b.GRENZE["maske"]
        self.assertEqual([len(row) for row in maske], [240] * 160)
        self.assertEqual(set("".join(maske)), {"0", "1"})
        self.assertEqual({(x, y) for x, y in KARTE if maske[y][x] == "1"}, b.GEBIET)
        self.assertEqual(m["zellen"], 25337)
        self.assertEqual(len(b.GEBIET), m["zellen"])
        self.assertEqual(b.GEBIET, {(x, y) for x, y in KARTE if b.oberflaeche(x, y) != "."})
        self.assertEqual(len(b.GRENZE["linie"]), 1)
        ring = b.GRENZE["linie"][0]
        self.assertEqual(ring[0], ring[-1])
        self.assertTrue(all(0 < x < 240 and 0 < y < 160 for x, y in ring))
        self.assertLess(abs(m["zellen"] * m["meter"] ** 2 / m["flaeche_utm_m2"] - 1), .002)
        self.assertIn(m["credit"], b.CREDIT)

    def test_geografie(self):
        m = b.META
        self.assertEqual((m["crs"], m["x0"], m["y0"]), ("EPSG:32610", 447600, 5491200))
        self.assertEqual((m["breite"], m["tiefe"], m["meter"], m["pixel_m"]), (240, 160, 400, 10))
        self.assertEqual(len(m["quellen"]), 6)
        for key in ("land", "dm", "farbe"):
            self.assertEqual([len(row) for row in b.GEO[key]], [240] * 160, key)
        seen = Counter()
        for x, y in KARTE:
            farbe = b.GEO["farbe"][y][x]
            dm = b.GEO["dm"][y][x]
            if farbe != ".":
                self.assertIn(farbe, b.PALETTE)
            self.assertEqual(b.GEO["land"][y][x], int(farbe not in ".M"), (x, y))
            self.assertIs(type(dm), int)
            self.assertGreaterEqual(dm, 0)
            if farbe in ".M":
                self.assertEqual(dm, 0)
            if farbe == "S":
                self.assertGreaterEqual(dm, 160)
                seen[dm] += 1
        # Sandblaue Gewässer haben einen Höhenwert, zählen jedoch zur Wasserfläche.
        self.assertEqual(seen.total(), 230)
        self.assertEqual(seen.total(), m["seezellen"])
        self.assertEqual(sum(n for dm, n in seen.items() if dm < 800), 8)
        land = sum(map(sum, b.GEO["land"])) - seen.total()
        self.assertEqual(land, 18033)
        self.assertEqual(m["landzellen"], land)
        self.assertEqual(m["land_m2"], 2873250100)
        union = land * m["meter"] ** 2 + m["land_m2"] - m["schnitt_m2"]
        self.assertEqual(union, m["vereinigung_m2"])
        self.assertAlmostEqual(m["iou"], m["schnitt_m2"] / union)
        self.assertGreater(m["iou"], 0.96)

    def test_ufer(self):
        linien = b.GEO["kueste"]
        self.assertEqual(len(linien), 797)
        self.assertEqual(sum(linie[0] != linie[-1] for linie in linien), 9)
        for linie in linien:
            self.assertGreaterEqual(len(linie), 2)
            self.assertTrue(all(0 < x < 240 and 0 < y < 160 for x, y in linie))
            # Der Schnitt mit dem amtlichen Polygon darf die Endpunkte verschieben.
            for x, y in linie[1:-1]:
                for v in (x, y):
                    self.assertAlmostEqual(40 * v, round(40 * v))
            self.assertTrue(all(a != c for a, c in pairwise(linie)))
            self.assertGreaterEqual(sum(math.dist(a, c) for a, c in pairwise(linie)), .5 - 1e-5)
        # Gegenprobe am False Creek, in dem das Raster nur drei Wassernoppen erhält.
        self.assertEqual({(x, y) for x in range(106, 113) for y in range(82, 85)
                          if b.oberflaeche(x, y) == "M"}, {(111, 83), (107, 84), (108, 84)})

    def test_nur_ein_massstab(self):
        self.assertEqual(b.STUFEN, {"1x": 160})
        self.assertEqual(b.STUFE, 160)
        self.assertEqual((b.BASIS, b.MEER), (2, 3))
        self.assertEqual(b.STUFE * 20, b.META["meter"] * 8)
        for ungueltig in (0, 32, 64, 159, 161):
            with self.subTest(stufe=ungueltig), self.assertRaises(ValueError):
                b.relief(ungueltig)

    def test_gipfel_und_rundung(self):
        gipfel = {tuple(g["zelle"]): (g["name"], g["meter"]) for g in b.lade("gipfel")}
        self.assertEqual(gipfel, {
            (114, 45): ("Crown Mountain", 1504),
            (117, 52): ("Grouse Mountain", 1231),
            (141, 50): ("Mount Seymour", 1449),
            (184, 15): ("Middle Finger", 1890),
        })
        dm = {(x, y): b.GEO["dm"][y][x] for x, y in KARTE if b.GEO["land"][y][x]}
        self.assertEqual((max(dm, key=dm.get), max(dm.values())), ((166, 1), 17579))
        self.assertTrue(gipfel.keys() <= dm.keys())
        dm.update({p: meter * 10 for p, (_, meter) in gipfel.items()})
        self.assertEqual(b.hoehen_dm(), dm)
        self.assertEqual(self.boden.keys(), dm.keys())
        self.assertEqual([self.boden[p] - 1 for p in gipfel], [9, 8, 9, 12])
        self.assertEqual(max(self.boden, key=self.boden.get), (184, 15))
        for p, h in self.boden.items():
            self.assertIs(type(h), int)
            # Oberkante der ersten Landplatte ist das Meeresniveau.
            fehler = (b.BASIS + h - b.MEER) * 1600 - dm[p]
            self.assertTrue(-800 < fehler <= 800, (p, fehler))

    def test_sockel_und_schriftzug(self):
        self.assertEqual((b.B, b.T), (240, 168))
        self.assertEqual(b.NAME, "METRO VANCOUVER")
        tafel = b.schild()
        self.assertEqual(tafel.keys(), {(x, y) for y in range(160, 168) for x in range(60, 180)})
        self.assertEqual(Counter(tafel.values()), {"M": 793, "W": 167})
        self.assertTrue(tafel.keys().isdisjoint(KARTE))
        basis = b.unterbau(self.boden)
        self.assertEqual(len(basis), 2)
        fugen = []
        for teile, farbe in zip(basis, ("M", "A"), strict=True):
            belegung = {}
            for nr, (eid, x, y, w, t) in enumerate(teile):
                self.assertEqual(b.KATALOG[eid][0], f"Plate {min(w, t)} × {max(w, t)}")
                self.assertEqual(b.KATALOG[eid][1], b.PALETTE[farbe])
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
        for (_, feld), farbe in zip(self.lagen[:b.BASIS], ("M", "A"), strict=True):
            self.assertEqual(feld.keys(), SOCKEL)
            self.assertEqual(set(feld.values()), {farbe})
        # Nur Bezirk und Schriftzug belegen die dritte Lage. Außerhalb bleibt
        # die neutrale hellgraue Sockeldecke sichtbar.
        meer = self.lagen[b.MEER - 1][1]
        self.assertEqual(meer.keys(), b.GEBIET | tafel.keys())
        self.assertEqual({p: meer[p] for p in tafel}, tafel)
        self.assertTrue(all(meer[p] == "M" for p in b.GEBIET - self.boden.keys()))
        for (_, unten), (_, oben) in pairwise(self.lagen[b.MEER - 1:]):
            self.assertTrue(oben.keys() <= self.boden.keys())
            self.assertTrue(oben.keys() <= unten.keys())

    def test_fundamente_und_anker(self):
        positionen = b.lade("positionen")
        anker = {ort["id"]: tuple(ort["anker"]) for ort in b.lade("orte")}
        self.assertEqual(len(anker), 11)
        self.assertEqual(anker.keys(), b.BAUTEN.keys())
        self.assertEqual(anker.keys(), positionen.keys())
        self.assertCountEqual([ort["id"] for ort in self.orte], anker.keys())
        belegt = set()
        for ort, (plan, formen) in zip(self.orte, b.architektur(self.boden), strict=True):
            k = ort["id"]
            with self.subTest(ort=k):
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
                self.assertTrue(punkte <= self.boden.keys())
                self.assertTrue(all(b.oberflaeche(*p) not in ".MS" for p in punkte))
                niveau = b.BASIS + max(self.boden[p] for p in punkte)
                self.assertEqual(ort["sockel"], niveau)
                self.assertEqual(ort["z"], niveau + len(formen))
                self.assertTrue(punkte <= self.lagen[niveau - 1][1].keys())
                for i, form in enumerate(formen, niveau):
                    self.assertEqual({p: self.lagen[i][1][p] for p in form}, form)


if __name__ == "__main__":
    unittest.main()
