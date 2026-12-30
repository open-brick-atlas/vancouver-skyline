# Metro Vancouver · Open Brick Atlas

[Übersicht und Höhenprofil](https://open-brick-atlas.github.io/vancouver-skyline/) · [3D-Modell](https://open-brick-atlas.github.io/vancouver-skyline/modell/1x/) · [Bauhilfe](https://open-brick-atlas.github.io/vancouver-skyline/bauhilfe/1x/) · [Prüfläufe](https://github.com/open-brick-atlas/vancouver-skyline/actions)

Die Karte reicht vom Fraser-Delta über Downtown bis in die Berge nördlich des Burrard Inlet. Die [amtliche Grenze des Metro Vancouver Regional District](region/GRENZE.md) bestimmt, welche Rasterzellen zum Modell gehören. Außerhalb bleibt die graue Sockeldecke sichtbar. In der 3D-Ansicht lassen sich mit „Grenze“ und „Ufer“ der Bezirksumriss und die Gewässer getrennt einblenden.

[![Die Region Metro Vancouver mit dem Fraser-Delta im Süden und den North Shore Mountains im Norden](region/bilder/1x-insel.jpg)](https://open-brick-atlas.github.io/vancouver-skyline/modell/1x/)

## Ein Maßstab für alle Achsen

**1 ∶ 50.000** ergibt 400 m je Noppe und 160 m je Platte. Die Karte von 96 × 64 km belegt 240 × 160 Noppen. Mit acht zusätzlichen Reihen für METRO VANCOUVER misst das Modell 192 × 134,4 cm. Seine 12.857 Teile verteilen sich auf 1.551 Bauschritte und 1.158 Seiten der Bauhilfe. Die geschätzte Masse beträgt rund 21,05 kg.

- Die 25.337 Bezirkszellen einschließlich Wasser stimmen mit dem Verwaltungsgebiet zu 99,24 % überein, gemessen als Schnittfläche geteilt durch Vereinigungsfläche. Die [Landmaske](region/GEO.md) erreicht gegenüber ESA WorldCover 96,41 %. Schmale Wasserläufe können im 400-m-Raster unterbrochen sein.
- Die dritte Lage markiert den Meeresspiegel. „Gelände“ zeigt die Höhen vor der Rundung. An vier Gipfeln ersetzen publizierte Punkthöhen den Mittelwert der Zelle. Aus 1.504 m am Crown Mountain werden neun Platten über dem Wasser (28,8 mm), aus 1.890 m am Middle Finger zwölf (38,4 mm).
- Die elf [Bauwerke](region/daten/orte.json) sind vergrößerte Symbole. Ihre Fundamente folgen dem Relief. Der größte Abstand zwischen Referenzpunkt und Ankernoppe beträgt 584 m. [Eivissa](https://open-brick-atlas.github.io/ibiza-skyline/) verwendet denselben Maßstab.

## Bauplan und Bestellung

[CSV 1 von 2](https://open-brick-atlas.github.io/vancouver-skyline/modell/1x/pick-a-brick-001.csv) · [CSV 2 von 2](https://open-brick-atlas.github.io/vancouver-skyline/modell/1x/pick-a-brick-002.csv) · [LDraw](https://open-brick-atlas.github.io/vancouver-skyline/modell/1x/vancouver.ldr)

**Beide CSV-Dateien werden je einmal benötigt.** Der Bedarf einzelner Elemente übersteigt 999 Stück. Das [Skyline Toolset](https://github.com/open-brick-atlas/skyline-toolset) gleicht die Summe beider Dateien mit dem Plan ab und prüft das LDraw-Modell je Schritt, Element und Farbe. Die Katalogprüfung findet keine weitere Zusammenlegung benachbarter Standardteile. Fliesen sind ausgenommen. Ein globales Minimum der Teilezahl ist damit nicht nachgewiesen. Vor dem Bestellen Verfügbarkeit und Bestand prüfen.

## Verbund

Die 1.335 Platten des [Sockels](https://open-brick-atlas.github.io/vancouver-skyline/stabilitaet.json) überbrücken gegenseitig alle 12.192 unteren und 7.752 oberen Fugenabschnitte. Im Sockel trennt kein einzelner Noppenkontakt eine Baugruppe ab. An der Grenze zum Relief bleiben 989 deckungsgleiche Fugenabschnitte.

Das [Gesamtmodell](https://open-brick-atlas.github.io/vancouver-skyline/modell/1x/gesamt.json) bildet eine zusammenhängende Gruppe mit vollständiger Auflage. Bei 2.022 einzelnen Noppenkontakten würde ein Ausfall jeweils bis zu drei Teile abtrennen. [Stelle in der Bauhilfe ansehen](https://open-brick-atlas.github.io/vancouver-skyline/bauhilfe/1x/#risiko). Die Analyse erfasst keine realen Klemmkräfte, Alterung oder Bruchlasten. Ein Probebau steht aus. Wegen Größe und Masse ist eine durchgehend tragende Unterlage sinnvoll.

## Lokal nachbauen und prüfen

Python 3.12 oder 3.13, ein noch nicht vorhandenes Zielverzeichnis `_site` und die in der [CI](.github/workflows/modell.yml) festgelegte Version des Toolsets verwenden. Die sechs GeoTIFFs werden nur zur [Rekonstruktion des Rasters](region/GEO.md) gebraucht.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install "skyline-toolset[mechanik] @ git+https://github.com/open-brick-atlas/skyline-toolset.git@10bf923bfba0f1caafb5c3788b31eb5302546de5" pyproj==3.8.0 shapely==2.2.0
python3 region/grenze.py --check
python3 region/projektion.py --check
python3 -m unittest discover -s region -v
python3 region/varianten.py _site --revision "$(git rev-parse HEAD)"
bash region/pruefen.sh _site
python3 region/abnahme.py _site
python3 -m http.server 8000 --directory _site
```

[Lokale Seite](http://localhost:8000/) öffnen. Zum Test der Bedienung und aller Downloads in derselben Umgebung ausführen.

```sh
python3 -m pip install playwright==1.62.0
python3 -m playwright install --only-shell chromium
python3 region/auswahl_test.py _site
python3 region/ansicht_test.py _site/modell/1x/index.html
```

[render.py](region/render.py) enthält die Blender-Befehle für beide Ansichten. [stand.json](region/bilder/stand.json) hält die Prüfsummen beider geprüfter JPEGs und der geordneten Teile fest. Nach einer Änderung der Geometrie die Bilder neu rendern, prüfen und die Prüfsummen aktualisieren. Die Prüfläufe auf `main` veröffentlichen nur die geprüfte Ausgabe auf GitHub Pages.

## Quellen

[Gebietsgrenze der Provinz British Columbia](region/GRENZE.md) · [Open Government Licence – British Columbia](https://www2.gov.bc.ca/gov/content?id=A519A56BC2BF44E4A008B33FCF527F61)

Contains information licensed under the Open Government Licence – British Columbia.

[Methodik](region/GEO.md) · [Bauwerke und Ortsquellen](region/daten/orte.json) · [Gipfel](region/daten/gipfel.json) · [Lizenzen](LICENSES.md). Entwurf und Renderbilder © 2026 Open Brick Atlas / uwarring82, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Programmcode [MIT](LICENSE). Standorte u. a. via Mapcarta und [© OpenStreetMap-Mitwirkende](https://www.openstreetmap.org/copyright).

© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [DOI 10.5281/zenodo.7254221](https://doi.org/10.5281/zenodo.7254221).

produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.

The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.
