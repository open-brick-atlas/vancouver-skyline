#!/usr/bin/env bash
# Aus dem Projektstamm nach varianten.py aufrufen.
set -euo pipefail
ziel="${1:?Verzeichnis mit dem 1×-Modell angeben}"

pruefe() {
  local ordner="$ziel/modell/$1"
  local plan="$ordner/plan.json"
  python3 -m skyline massstab --plan "$plan"
  python3 -m skyline pruefen --plan "$plan" --ldraw "$ordner/vancouver.ldr"
  python3 -m skyline abgleich --plan "$plan" "$ordner"/pick-a-brick*.csv
  python3 -m skyline verbund --plan "$plan" --katalog region/daten/katalog.json --streng
  python3 -m skyline kosten --plan "$plan" --katalog region/daten/kosten.json --streng --json "$ordner/kosten.json"
  python3 -m skyline stabilitaet --plan "$plan" --bis 3 --zusammenhaengend --volle-auflage \
    --max-fugen "$2" --max-engstellen "$3" --max-abtrennbar "$4" --json "$ordner/bis3.json"
  python3 -m skyline stabilitaet --plan "$plan" --gesamt --zusammenhaengend --volle-auflage \
    --max-fugen "$5" --max-engstellen "$6" --max-abtrennbar "$7" --json "$ordner/gesamt.json"
}

# Jeweils maximal deckungsgleiche Abschnitte, kritische Kontakte und
# abtrennbare Teile. Erst Lagen 1–3, dann das vollständige Modell.
pruefe 1x   989 979 1  7648 2022 3

# Zweilagensockel. Keine deckungsgleiche Fuge,
# kein einzelner Kontakt, dessen Verlust den Sockel trennt.
python3 -m skyline stabilitaet --plan "$ziel/modell/1x/plan.json" --zusammenhaengend \
  --volle-auflage --max-fugen 0 --max-engstellen 0 --max-abtrennbar 0 \
  --biegung --json "$ziel/stabilitaet.json"
cp "$ziel/stabilitaet.json" "$ziel/modell/1x/"
