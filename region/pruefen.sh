#!/usr/bin/env bash
# Aus dem Projektstamm nach varianten.py aufrufen.
set -euo pipefail
ziel="${1:?Verzeichnis mit den drei Modellen angeben}"

pruefe() {
  local ordner="$ziel/modell/$1"
  local plan="$ordner/plan.json"
  python3 -m skyline pruefen --plan "$plan" --ldraw "$ordner/vancouver.ldr"
  python3 -m skyline abgleich --plan "$plan" "$ordner/pick-a-brick.csv"
  python3 -m skyline verbund --plan "$plan" --katalog region/daten/katalog.json --streng
  python3 -m skyline kosten --plan "$plan" --katalog region/daten/kosten.json --streng --json "$ordner/kosten.json"
  python3 -m skyline stabilitaet --plan "$plan" --bis 3 --zusammenhaengend --volle-auflage \
    --max-fugen "$2" --max-engstellen "$3" --max-abtrennbar "$4" --json "$ordner/bis3.json"
  python3 -m skyline stabilitaet --plan "$plan" --gesamt --zusammenhaengend --volle-auflage \
    --max-fugen "$5" --max-engstellen "$6" --max-abtrennbar "$7" --json "$ordner/gesamt.json"
}

# Jeweils maximal deckungsgleiche Abschnitte, kritische Kontakte und
# abtrennbare Teile. Erst Lagen 1–3, dann das vollständige Modell.
pruefe 1x   392 302 1  1740 501 3
pruefe 2-5x 339 247 1  3008 745 3
pruefe 5x   307 204 1  4920 989 6

# Derselbe Sockel für alle Modelle. Keine deckungsgleiche Fuge,
# kein einzelner Kontakt, dessen Verlust den Sockel trennt.
python3 -m skyline stabilitaet --plan "$ziel/modell/1x/plan.json" --zusammenhaengend \
  --volle-auflage --max-fugen 0 --max-engstellen 0 --max-abtrennbar 0 \
  --biegung --json "$ziel/stabilitaet.json"
for slug in 1x 2-5x 5x; do
  cp "$ziel/stabilitaet.json" "$ziel/modell/$slug/"
done
