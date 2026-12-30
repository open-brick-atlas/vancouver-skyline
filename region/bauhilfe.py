"""Aus dem unveränderten Bauplan kompakte Seiten mit je einem oder zwei Schritten bilden."""

import json
from html import escape
from pathlib import Path

HIER = Path(__file__).resolve().parent


def seiten(plan):
    """Sockel gleich verriegeln, kleine Nachbarschritte nebeneinander zeigen."""
    schritte = plan["pages"]
    if any(s["s"] != i or not s["items"] for i, s in enumerate(schritte, 1)):
        raise ValueError("Für die Bauhilfe fortlaufende, nicht leere Schritte verwenden")

    # Bei mehreren möglichen Nachbarn die kleinste gemeinsame Teilezahl
    # bevorzugen. Bei Gleichstand die spätere Paarung zuerst berücksichtigen.
    kandidaten = []
    for a, b in zip(schritte, schritte[1:]):
        namen = a["name"], b["name"]
        x, y = a["items"], b["items"]
        if x[0][-1] == 1 and y[0][-1] == 2:
            kandidaten.append((0, -a["s"]))
        elif min(len(x), len(y)) == 1 and (
            namen[0] == namen[1]
            or (
                all(n.startswith("Relief · ") for n in namen)
                and len(x) == len(y) == 1
                and x[0][1:5] == y[0][1:5]
            )
        ):
            kandidaten.append((len(x) + len(y), -a["s"]))
    paare = set()
    for _, negativ in sorted(kandidaten):
        s = -negativ
        if s - 1 not in paare and s + 1 not in paare:
            paare.add(s)
    return [
        [s, s + 1] if s in paare else [s]
        for s in range(1, len(schritte) + 1)
        if s - 1 not in paare
    ]


def _engstelle(plan, variante):
    """Erstes Teil über einem Einzelkontakt mit maximaler abtrennbarer Gruppe."""
    punkte = variante.get("punkte")
    if punkte is None:
        from skyline import stabilitaet

        punkte = stabilitaet.analysiere(plan, bis=None)["engstellen"]
    punkt = max(punkte, key=lambda p: p["teile"], default=None)
    if (punkt["teile"] if punkt else 0) != variante["max_abtrennbar"]:
        raise ValueError("Noppenprüfung und Bauplan stimmen nicht überein")
    if not punkt:
        return None
    gipfel = variante.get("gipfel")
    if gipfel is None:
        gipfel = json.loads((HIER / "daten/gipfel.json").read_text(encoding="utf-8"))
    ort = next((g["name"] for g in gipfel if g.get("zelle") == [punkt["x"], punkt["y"]]), None)
    for schritt in plan["pages"]:
        for i, (eid, x, y, b, t, z) in enumerate(schritt["items"]):
            unten = z - 2 if plan["parts"][eid][0].startswith("Brick ") else z
            if (unten == punkt["lage"] + 1 and x <= punkt["x"] < x + b
                    and y <= punkt["y"] < y + t):
                return {"s": schritt["s"], "index": i, "ort": ort or schritt["name"]}
    raise ValueError("Kein Teil über der größten Engstelle gefunden")


def html_erstellen(plan, slug, variante):
    """Bauhilfe mit eigenen Daten und relativen Links für GitHub Pages erzeugen."""
    mass = plan["massstab"]
    stelle = _engstelle(plan, variante)
    hinweis = ""
    if stelle:
        hinweis = (
            f'An einem einzelnen Noppenkontakt hängen bis zu {variante["max_abtrennbar"]} Teile. '
            f'<a href="#schritt-{stelle["s"]}" id="risk">'
            f'{escape(stelle["ort"])} · Schritt {stelle["s"]}</a>'
        )
    daten = json.dumps(
        {"pages": seiten(plan), "plan": plan, "risk": stelle},
        ensure_ascii=False, separators=(",", ":"), allow_nan=False,
    )
    vorlage = (HIER / "bauhilfe.html").read_text(encoding="utf-8")
    return (
        vorlage.replace("__SLUG__", escape(slug))
        .replace("__LABEL__", escape(variante["label"]))
        .replace("__NOPPE__", f'{mass["meter_pro_noppe"]:g}')
        .replace("__PLATTE__", f'{mass["meter_pro_platte"]:g}')
        .replace("__REVISION__", escape(variante.get("revision") or "main"))
        .replace("__HINWEIS__", hinweis)
        .replace("__LIZENZ__", escape((HIER.parent / "LICENSE").read_text(encoding="utf-8")))
        .replace("__DATEN__", daten.replace("<", r"\u003c"))
    )
