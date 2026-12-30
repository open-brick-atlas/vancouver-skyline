# Wie Metro Vancouver abgegrenzt ist

Die Karte folgt dem **Metro Vancouver Regional District** (MVRD), einschließlich seiner Gewässer und der nördlichen Berggebiete. Die Stadt Vancouver ist eine von mehreren Gemeinden darin. Die Küste ergibt sich separat aus dem Wasserraster. Die Grenze kann deshalb über Meer, durch einen See oder mitten durch Land führen.

Die statistische Metropolregion und der Regionalbezirk haben unterschiedliche Aufgaben. Im Zensus 2021 enthalten die [Census Metropolitan Area Vancouver, Code 933](https://www23.statcan.gc.ca/imdb/p3VD.pl?CLV=2&CPV=933&CST=01012021&CVD=1348199&Function=getVD&MLV=3&TVD=1348193&db=IMDB) und die [Census Division Greater Vancouver, Code 5915](https://www23.statcan.gc.ca/imdb/p3VD.pl?CLV=1&CPV=5915&CST=01012021&CVD=1346800&Function=getVD&MLV=5&TVD=1346772) dieselben 38 Census-Subdivision-Codes. Für die geometrische Grenze verwenden wir durchgehend den Datensatz der Provinz British Columbia. Die Übereinstimmung der Codes allein belegt keine identischen Grenzlinien verschiedener Veröffentlichungen und Jahrgänge.

## Vom Polygon zur Noppenkarte

[Regional Districts – Legally Defined Administrative Areas of BC](https://catalogue.data.gov.bc.ca/dataset/d1aff64e-dbfe-45a6-af97-582b7f6418b9) · Province of British Columbia · WFS-Abruf am 30.12.2026 · [Layer und Attribute](https://delivery.maps.gov.bc.ca/arcgis/rest/services/mpcm/bcgwpub/MapServer/474). Die Verwaltungskarte dient der Modellierung. Für rechtliche Grenzfragen sind die Beschreibungen in den Letters Patent maßgeblich.

1. Das [eingebettete Feature](daten/metro.geojson) enthält die vollständige WGS-84-Geometrie der WFS-Abfrage für `Metro Vancouver Regional District`, Kennung `LGL_ADMIN_AREA_ID=104`, Typ `LGL`. Die Abfrage und SHA-256-Prüfsumme der kanonisch serialisierten Geometrie stehen in [grenze.py](grenze.py). Der Abrufzeitstempel und die veränderliche `OBJECTID` bleiben bei diesem Vergleich außen vor.
2. Alle 1.905 Punkte des geschlossenen Rings werden nach WGS 84 / UTM Zone 10 Nord (EPSG:32610) projiziert. Der Nordwestursprung liegt bei 447.600 m Ost und 5.491.200 m Nord. Die Karte umfasst 240 × 160 Noppen, entsprechend 96 × 64 km. Bei 1 ∶ 50.000 sind das 192 × 128 cm ohne Namensstreifen. Die frühere 32-km-Karte beginnt auf diesem Raster bei Spalte 69, Zeile 38, jeweils ab null.
3. In [grenze.json](daten/grenze.json) ist `maske[y][x]` genau dann `"1"`, wenn der Mittelpunkt der 400-m-Zelle innerhalb des vollständigen Polygons oder auf dessen Rand liegt. Eine Zelle bei (78, 24) berührt den Rest nur diagonal. Die Linien in `linie` sind geschlossene Ringe in Noppenkoordinaten, x nach Osten und y nach Süden. Nur für die Anzeige wird der Grenzverlauf mit 25 m Toleranz auf 158 Punkte vereinfacht.
4. Zum Vergleich der Flächen wird die Vereinigung der gewählten 400-m-Quadrate mit dem unvereinfachten Polygon im selben UTM-Raster geschnitten. Das Verhältnis von Schnitt- zu Vereinigungsfläche beträgt 99,24 %. Diese Prüfung umfasst Wasser und Land zusammen und bewertet ausschließlich die Rasterung der Bezirksgrenze. Einzelne grenznahe Zellen können schon bei kleinen Verschiebungen des Rasters die Zuordnung wechseln.

| Fläche einschließlich Wasser | km² |
|---|---:|
| Attribut FEATURE_AREA_SQM der Provinz | 4.051,03 |
| Polygon in UTM 10 Nord | 4.047,83 |
| 25.337 Bezirkszellen in UTM 10 Nord | 4.053,92 |

Die UTM-Projektion ist winkeltreu und lokal längenverzerrt. Für die Rasterprüfung werden alle Flächen in derselben Projektion berechnet.

## Reproduktion

Vom Projektstamm mit Python 3.12 ausführen. Die erste Prüfung rechnet die Maske offline neu und vergleicht sie bytegenau. Die zweite bezieht zusätzlich die heutige Geometrie der Provinz ein und meldet jede Änderung. Ohne `--check` wird die Ausgabedatei aus dem archivierten Feature neu geschrieben.

```sh
python3 -m pip install pyproj==3.8.0 shapely==2.2.0
python3 region/grenze.py --check
python3 region/grenze.py --check --online
```

[Contains information licensed under the Open Government Licence – British Columbia.](https://www2.gov.bc.ca/gov/content/data/policy-standards/data-policies/open-data/open-government-licence-bc)
