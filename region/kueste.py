"""Rechteckiger Kartensockel mit versetzten Stößen und separatem Namensfeld."""

import json
from itertools import accumulate
from pathlib import Path

FLIESEN = json.loads((Path(__file__).parent / "daten/fliesen.json").read_text())
NAME = "VANCOUVER"
SCHRIFT = {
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
    tafel = {(x, y): "M" for y in range(80, 88) for x in range(80)}
    for j in range(5):
        row = "..".join(SCHRIFT[c][j] for c in NAME)
        for i, c in enumerate(row):
            if c == "W":
                tafel[(80 - len(row)) // 2 + i, 81 + j] = c
    return tafel


def sockelflaeche(boden):
    return {(x, y) for y in range(88) for x in range(80)}


def grundlagen(formen):
    """4×8 und 6×8 kreuzweise. In beiden Richtungen liegen sämtliche
    inneren Teilungspunkte mindestens zwei Noppen vom 8er-Raster entfernt.
    """
    ids = {(u, v): e for e, b, t in formen["M"] for u, v in ((b, t), (t, b))}
    quer = [6, 6, 6, 4, 6, 6, 4, 6, 6, 4, 6, 6, 4, 6, 4]
    tief = [6, 6, 6, 4, 6, 6, 4, 6, 6, 4, 6, 6, 4, 6, 6, 6]
    return [
        [(ids[b, t], x, y, b, t)
         for y, t in zip(accumulate(hoehen, initial=0), hoehen)
         for x, b in zip(accumulate(breiten, initial=0), breiten)]
        for breiten, hoehen in ((quer, [8] * 11), ([8] * 10, tief))
    ]
