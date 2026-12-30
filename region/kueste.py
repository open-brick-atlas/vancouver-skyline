"""Rechteckiger Kartensockel mit versetzten Stößen und separatem Namensfeld."""

import json
from itertools import accumulate
from pathlib import Path

FLIESEN = json.loads((Path(__file__).parent / "daten/fliesen.json").read_text())
NAME = "METRO VANCOUVER"
SCHRIFT = {
    "M": ("W...W", "WW.WW", "W.W.W", "W...W", "W...W"),
    "T": ("WWWWW", "..W..", "..W..", "..W..", "..W.."),
    " ": ("..",) * 5,
    "V": ("W...W", "W...W", "W...W", ".W.W.", "..W.."),
    "A": (".WWW.", "W...W", "WWWWW", "W...W", "W...W"),
    "N": ("W...W", "WW..W", "W.W.W", "W..WW", "W...W"),
    "C": (".WWWW", "W....", "W....", "W....", ".WWWW"),
    "O": (".WWW.", "W...W", "W...W", "W...W", ".WWW."),
    "U": ("W...W", "W...W", "W...W", "W...W", ".WWW."),
    "E": ("WWWW", "W...", "WWW.", "W...", "WWWW"),
    "R": ("WWWW.", "W...W", "WWWW.", "W..W.", "W...W"),
}


def schild():
    tafel = {(x, y): "M" for y in range(160, 168) for x in range(60, 180)}
    for j in range(5):
        row = "..".join(SCHRIFT[c][j] for c in NAME)
        for i, c in enumerate(row):
            if c == "W":
                tafel[(240 - len(row)) // 2 + i, 161 + j] = c
    return tafel


def sockelflaeche(boden):
    return {(x, y) for y in range(168) for x in range(240)}


def grundlagen(formen):
    """4×8 und 6×8 unter 8×6 und 8×16. In beiden Richtungen liegen sämtliche
    inneren Teilungspunkte mindestens zwei Noppen vom 8er-Raster entfernt.
    """
    ids = {(c, u, v): e for c in ("M", "A") for e, b, t in formen[c]
           for u, v in ((b, t), (t, b))}
    quer = [6] * 3 + [4, 6, 6] * 13 + [4, 6, 4]
    tief = [6] * 3 + [16] * 9 + [6]
    return [
        [(ids[farbe, b, t], x, y, b, t)
         for y, t in zip(accumulate(hoehen, initial=0), hoehen)
         for x, b in zip(accumulate(breiten, initial=0), breiten)]
        for farbe, breiten, hoehen in (("M", quer, [8]*21), ("A", [8]*30, tief))
    ]
