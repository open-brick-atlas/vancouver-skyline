# Vancouver · Open Brick Atlas

[Vancouver in drei Höhen vergleichen](https://open-brick-atlas.github.io/vancouver-skyline/) · [Geländeprofil](https://open-brick-atlas.github.io/vancouver-skyline/#schnitt) · [Geodaten](region/GEO.md) · [Prüfläufe](https://github.com/open-brick-atlas/vancouver-skyline/actions)

Zwischen dem Fraser River und den North Shore Mountains liegen nur wenige Zentimeter Modellhöhe, wenn auch die Höhen im Maßstab 1 ∶ 50.000 bleiben. Wie stark verändert eine Überhöhung die Wirkung der Berge hinter Downtown? Alle drei Baupläne verwenden denselben Ausschnitt, dieselben elf Miniaturen und denselben Sockel. Auf der [Vergleichsseite](https://open-brick-atlas.github.io/vancouver-skyline/) stehen die Renderbilder aus identischer Perspektive nebeneinander.

[![Vancouver mit 2,5-fach überhöhten Bergen und der Mündung des Fraser River im Vordergrund](region/bilder/2-5x-insel.jpg)](https://open-brick-atlas.github.io/vancouver-skyline/)

## Drei Baupläne

| Modell | Vertikal | m je Platte | Crown Mountain über Wasser | Teile | Bauhilfe | Dateien |
|:---|---:|---:|---:|---:|---:|---|
| [1×](https://open-brick-atlas.github.io/vancouver-skyline/modell/1x/) | 1 ∶ 50.000 | 160 | 9 Platten · 28,8 mm | 3.127 | [476 Schritte](https://open-brick-atlas.github.io/vancouver-skyline/bauhilfe/1x/) | [CSV](https://open-brick-atlas.github.io/vancouver-skyline/modell/1x/pick-a-brick.csv) · [LDraw](https://open-brick-atlas.github.io/vancouver-skyline/modell/1x/vancouver.ldr) |
| [2,5×](https://open-brick-atlas.github.io/vancouver-skyline/modell/2-5x/) | 1 ∶ 20.000 | 64 | 24 Platten · 76,8 mm | 4.491 | [570 Schritte](https://open-brick-atlas.github.io/vancouver-skyline/bauhilfe/2-5x/) | [CSV](https://open-brick-atlas.github.io/vancouver-skyline/modell/2-5x/pick-a-brick.csv) · [LDraw](https://open-brick-atlas.github.io/vancouver-skyline/modell/2-5x/vancouver.ldr) |
| [5×](https://open-brick-atlas.github.io/vancouver-skyline/modell/5x/) | 1 ∶ 10.000 | 32 | 47 Platten · 150,4 mm | 6.675 | [717 Schritte](https://open-brick-atlas.github.io/vancouver-skyline/bauhilfe/5x/) | [CSV](https://open-brick-atlas.github.io/vancouver-skyline/modell/5x/pick-a-brick.csv) · [LDraw](https://open-brick-atlas.github.io/vancouver-skyline/modell/5x/vancouver.ldr) |

**Der horizontale Maßstab bleibt 1 ∶ 50.000.** Eine Noppe mit 8 mm Rasterabstand steht für 400 m. Die Karte von 32 × 32 km belegt 80 × 80 Noppen. Mit acht zusätzlichen Reihen für VANCOUVER misst das Modell 64 × 70,4 cm. Die Wasseroberfläche ist die Oberkante der dritten Lage. Flache Landzellen können mit dem Wasser bündig liegen.

- „Gelände“ zeigt die Zellhöhen vor der Rundung und ohne Gebäude. Bei den überhöhten Modellen lässt sich auf 1× zurückschalten. An drei Gipfeln ersetzen publizierte Punkthöhen den Mittelwert der 400-m-Zelle. Dadurch wird besonders Crown Mountain bei 5× spitz. Der mittlere absolute Rundungsfehler sinkt von 36,4 m über 14,2 m auf 7,3 m. Er sagt nichts über Fehler im Ausgangsraster aus.
- „Küstenlinie“ legt die vereinfachten Ufer aus ESA WorldCover 2021 über das Modell. Die [Flächenüberlappung](region/GEO.md) der Landmasken beträgt 95,98 % der Vereinigungsfläche. Schmale Gewässer wie False Creek können sich im Raster in getrennte Becken auflösen.
- Elf [Bauwerke](region/daten/orte.json) vom Point Atkinson Lighthouse bis zur Simon Fraser University sind als vergrößerte Symbole gestaltet. Ihre Größe bleibt in allen drei Varianten gleich. Ihre Fundamente folgen dem gerundeten Relief. Den größten Versatz zwischen Bezugspunkt und Ankernoppe hat Brockton Point mit 584 m.
- Die Höhenfaktoren entsprechen der [Studie zu Ibiza](https://open-brick-atlas.github.io/ibiza-skyline/). Das ermöglicht den Vergleich von Rundung, Teilebedarf und optischer Wirkung bei gleichem Horizontalmaßstab.

## Was die Prüfung absichert

Das [Skyline Toolset](https://github.com/open-brick-atlas/skyline-toolset) vergleicht LDraw je Schritt, Element und Farbe mit dem Plan und prüft die CSV gegen den Gesamtbedarf. Jede Liste umfasst **ein vollständiges Modell**. Bestand und Lieferbarkeit müssen vor einer Bestellung geprüft werden. Der Katalogabgleich sucht mögliche Zusammenlegungen unter den vorhandenen Standardteilen. Fliesen sind dabei ausgenommen. Ein globales Minimum der Teilezahl ist damit nicht nachgewiesen.

Der [Sockel](https://open-brick-atlas.github.io/vancouver-skyline/stabilitaet.json) besteht aus 325 kreuzweise verlegten 4×8- und 6×8-Platten. Die obere Lage überbrückt alle 2.032 unteren Fugenabschnitte. Umgekehrt sind alle 1.992 oberen Fugenabschnitte abgedeckt. Im Sockel trennt kein einzelner Noppenkontakt eine Baugruppe ab.

| Vollständiges Modell | Kritische Einzelkontakte | Größte abtrennbare Gruppe | Bauhilfe |
|---|---:|---:|---|
| [1×](https://open-brick-atlas.github.io/vancouver-skyline/modell/1x/gesamt.json) | 501 | 3 Teile | [Stelle prüfen](https://open-brick-atlas.github.io/vancouver-skyline/bauhilfe/1x/#risiko) |
| [2,5×](https://open-brick-atlas.github.io/vancouver-skyline/modell/2-5x/gesamt.json) | 745 | 3 Teile | [Stelle prüfen](https://open-brick-atlas.github.io/vancouver-skyline/bauhilfe/2-5x/#risiko) |
| [5×](https://open-brick-atlas.github.io/vancouver-skyline/modell/5x/gesamt.json) | 989 | 6 Teile | [Crown Mountain prüfen](https://open-brick-atlas.github.io/vancouver-skyline/bauhilfe/5x/#risiko) |

In jedem Gesamtmodell bilden alle Teile eine einzige zusammenhängende Gruppe mit vollständiger Auflage. Kritisch heißt, dass beim Ausfall eines einzelnen Kontakts eine Gruppe vom Rest getrennt wird. Die Analyse erfasst keine realen Klemmkräfte, Alterung oder Bruchlasten. Ein Probebau steht aus.

## Lokal nachbauen und prüfen

Python 3.12 oder 3.13, ein leeres Zielverzeichnis und die in der [CI](.github/workflows/modell.yml) festgelegte Version des Toolsets verwenden. Die vier GeoTIFFs werden nur zur [Rekonstruktion des Rasters](region/GEO.md) gebraucht.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install "skyline-toolset[mechanik] @ git+https://github.com/open-brick-atlas/skyline-toolset.git@d2cce7979455be92cc698fb4b0c79d7282f5e848" pyproj==3.8.0
python3 region/projektion.py --check
python3 -m unittest discover -s region -v
python3 region/varianten.py _site --revision "$(git rev-parse HEAD)"
bash region/pruefen.sh _site
python3 region/abnahme.py _site
python3 -m http.server 8000 --directory _site
```

[Lokale Seite](http://localhost:8000/) öffnen. Zum Test der Bedienung und beider Downloads in derselben Umgebung ausführen.

```sh
python3 -m pip install playwright==1.62.0
python3 -m playwright install --only-shell chromium
python3 region/auswahl_test.py _site
python3 region/ansicht_test.py _site/modell/*/index.html
```

[render.py](region/render.py) enthält die Blender-Befehle für beide Ansichten. [stand.json](region/bilder/stand.json) hält die Prüfsummen der sechs geprüften JPEGs und der geordneten Teile je Variante fest. Nach einer Änderung der Geometrie die Bilder neu rendern, prüfen und die Prüfsummen aktualisieren. Die Prüfläufe auf `main` veröffentlichen nur die geprüfte Ausgabe auf GitHub Pages.

## Quellen

[Methodik](region/GEO.md) · [Bauwerke und Ortsquellen](region/daten/orte.json) · [Gipfel](region/daten/gipfel.json) · [Lizenzen](LICENSES.md). Entwurf und Renderbilder © 2026 Open Brick Atlas / uwarring82, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Programmcode [MIT](LICENSE). Standorte u. a. via Mapcarta und [© OpenStreetMap-Mitwirkende](https://www.openstreetmap.org/copyright).

© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [DOI 10.5281/zenodo.7254221](https://doi.org/10.5281/zenodo.7254221).

produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.

The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.
