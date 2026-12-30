# Metro Vancouver vom Satellitenraster zum Bauplan

Die Karte bildet den [Metro Vancouver Regional District](GRENZE.md) im Maßstab **1 ∶ 50.000 auf allen drei Achsen** ab. Ein Noppenabstand von 8 mm entspricht 400 m. Die Plattenhöhe von 3,2 mm steht für 160 m. Das 240 × 160 Noppen große Kartenfeld belegt 192 × 128 cm ohne Beschriftung. Die Bauwerke erscheinen als vergrößerte Miniaturen.

Das Kartenfeld reicht in WGS 84 / UTM Zone 10 Nord (EPSG:32610) von 447.600 bis 543.600 m Ost und von 5.427.200 bis 5.491.200 m Nord. Oben ist Gitternord. Vom gesamten Rechteck mit 96 × 64 km gehören 25.337 von 38.400 Noppen zur Region, einschließlich der Küstengewässer. Für diese Zuordnung zählt der Zellmittelpunkt. In den übrigen 13.063 Zellen endet die Kartendarstellung. Das neutrale Umfeld kennzeichnet die Flächen außerhalb des Bezirks.

## Küstenlinie, Flussufer und Seen

[geo.py](geo.py) setzt die ESA-WorldCover-Kacheln N48W126 und N48W123 vor der Projektion zusammen und ordnet jeder 10-m-Zelle die nächstgelegene Landbedeckungsklasse zu. Klasse 80 kennzeichnet dauerhaftes Wasser einschließlich Flüssen und Seen. Die satellitengestützte Klassifikation für 2021 erfasst Tidenstand und kleinräumige Hafenstrukturen nur bedingt.

Jede Noppe fasst 40 × 40 Zellen zusammen. An der Bezirksgrenze zählt nur der Teil der 10-m-Zellen, deren Mittelpunkt innerhalb des vollständigen amtlichen Polygons liegt. Mindestens 50 % Landanteil unter den so ausgewählten Zellen ergeben eine Landnoppe. Für die Flächenprüfung vor dem Einsetzen der Bauwerke zählt jede Landnoppe als ganzes 400-m-Quadrat. Die Referenz besteht aus allen 10-m-Landzellen im Bezirk, einschließlich kleiner Grenzreste außerhalb der gewählten Noppen.

| Größe | Wert |
|---|---:|
| Landfläche im 10-m-Raster | 2.873,2501 km² |
| Landfläche aus 18.033 Noppen | 2.885,2800 km² |
| Schnittfläche | 2.826,6788 km² |
| Vereinigungsfläche | 2.931,8513 km² |
| Schnittfläche geteilt durch Vereinigungsfläche (IoU) | 96,4128 % |

Die Quote beschreibt den Flächenerhalt beim Vergröbern derselben Daten. Sie misst weder die Lagegenauigkeit einzelner Ufer noch die Übereinstimmung mit einer unabhängigen Küstenvermessung. Die [eigene Prüfung der Bezirksgrenze](GRENZE.md) umfasst auch die Wasserflächen. Bei Ibiza beruht der Vergleich auf einem OSM-Polygon der Hauptinsel. Die Kennzahlen haben daher unterschiedliche Bezugsmengen.

**Stichprobe False Creek.** In den Spalten 106–112 und Zeilen 82–84 (ab null, Grenzen eingeschlossen) zeigt die 10-m-Maske 0,7380 km² Wasser. Im Modell bleiben drei Wassernoppen in zwei Gruppen mit zusammen 0,48 km². In der Zelle `[y=84][x=109]` belegt Wasser 773 von 1.600 Pixeln und verfehlt damit knapp die Mehrheit. Der Verlauf der Bucht ist an den eingeblendeten Uferlinien besser zu erkennen.

Die 797 angezeigten Uferlinien stammen aus den Grenzen der Wasserflächen im 10-m-Raster. Der Algorithmus vereinfacht sie mit 20 m Toleranz, schneidet sie mit dem vollständigen Bezirksumriss und lässt Abschnitte unter 200 m weg. Neun Linien bleiben offen. Das Zuschneiden erzeugt keine künstlichen Ufer an der Bezirksgrenze. Die Flächenprüfung nutzt das unvereinfachte Raster.

## Höhe und Farbe

Die vier GeoTIFFs N48W124, N48W123, N49W124 und N49W123 des Copernicus GLO-30 enthalten je 3.600 × 3.600 Messpunkte mit einem Abstand von einer Bogensekunde in beiden Richtungen. Bei 49,3° Nord entspricht das auf dem WGS-84-Ellipsoid rund 20,20 m in Ost-West-Richtung und 30,89 m in Nord-Süd-Richtung. Die Höhen beschreiben die Oberfläche einschließlich Bäumen und Gebäuden. Bilineare Interpolation bringt die Daten auf dasselbe quadratische 10-m-UTM-Raster wie WorldCover. Die tatsächliche Auflösung der Höhendaten bleibt durch das Ausgangsraster begrenzt.

- Auf dem Land verwendet jede Noppe das Mittel der auf Land liegenden Höhenwerte innerhalb des Bezirks, mindestens 0 m, gerundet auf Dezimeter. Die häufigste Landbedeckungsklasse legt die Farbe fest. Bei Gleichstand hat der kleinere Klassencode Vorrang. Wald erscheint dunkelgrün, Bebauung hellgrau, Grasland grün. Unbewachsene Flächen oberhalb von 500 m erscheinen dunkelgrau, darunter sandfarben.
- Auf Wasserflächen zählt der Median der auf Wasser liegenden Höhenwerte im Bezirk. Die Klassifikation übernimmt die bisherige Schwelle von 16 m, um niedrige Gewässer vom höher gelegenen Binnenwasser zu unterscheiden. Unterhalb davon liegt die Wasseroberfläche auf Meereshöhe. Bei 230 weiteren Wasserzellen bleibt die gemessene Höhe für die Rundung auf ganze Platten erhalten. Acht davon liegen nach der Rundung ebenfalls auf Meereshöhe. Das Capilano Reservoir mit 140 m Referenzhöhe liegt eine Platte über der Bucht.
- In [geo.json](daten/geo.json) bezeichnet `land=1` alle 18.263 Zellen mit eigenem Relief einschließlich der erhöht klassifizierten Gewässer mit Farbcode `S`. Die Flächenprüfung zählt auch diese Gewässer als Wasser. `M` kennzeichnet die übrigen 7.074 Wasserzellen, `.` die Zellen außerhalb der Region. Indizes beginnen in der Nordwestecke bei null. Die Raster stehen in Zeilenfolge `[y][x]`, die Linienpunkte als Koordinatenpaare `[x,y]` in Noppen.

## Gipfel und Höhenrundung

Ein Gipfel ist ein Punkt, das Zellmittel eine Flächengröße. Das höchste unveränderte Zellmittel beträgt 1.757,9 m in Zelle (166, 1) am Nordrand. Für vier markante Gipfel übernimmt der Generator vor dem Runden die [publizierten Einzelhöhen](daten/gipfel.json). Die ursprünglichen Zellmittel bleiben in der Geodatei erhalten. Der Wasserspiegel dient als Nullpunkt. Halbe Stufen werden nach oben gerundet.

| Gipfel | Zelle (x, y) | Zellmittel | Referenz | Platten über Wasser | Bauhöhe über Wasser |
|---|---:|---:|---:|---:|---:|
| Crown Mountain | (114, 45) | 1.386,1 m | 1.504 m | 9 | 28,8 mm |
| Grouse Mountain | (117, 52) | 1.100,8 m | 1.231 m | 8 | 25,6 mm |
| Mount Seymour | (141, 50) | 1.298,5 m | 1.449 m | 9 | 28,8 mm |
| Middle Finger | (184, 15) | 1.732,2 m | 1.890 m | 12 | 38,4 mm |

[Crerar, Ourom und Crerar (2017)](https://www.blg.com/-/media/Legacy-News-And-Publications/Documents/David-Crerar-the-advocate-dec-2017.pdf#page=6) geben für Middle Finger 1.890 m an. [Peakbagger](https://www.peakbagger.com/peak.aspx?pid=79059) verzeichnet den Gipfel als höchsten Punkt von Metro Vancouver mit einer Spanne von 1.880 bis 1.900 m. Alle Werte dieser Spanne ergeben zwölf Platten. Im gesamten Relief beträgt die mittlere absolute Rundungsabweichung über 18.263 Zellen vor dem Höhenausgleich unter den Bauwerken 35,6 m. Die Rundung berücksichtigt keine Unsicherheit im Ausgangsmodell.

## Reproduktion

Die Modellgenerierung verwendet das gespeicherte Raster. Für die unabhängige Rekonstruktion aus sechs GeoTIFFs mit insgesamt rund 257 MB im Projektstamm ausführen, getestet unter Python 3.12.

```sh
python3 -m pip install numpy==2.3.5 rasterio==1.5.2 shapely==2.2.0 pyproj==3.8.0
python3 region/grenze.py --check
python3 region/geo.py --cache /tmp/vancouver-geotiff --check
```

Die beiden Prüfungen vergleichen die erzeugten Bytes mit den gespeicherten Dateien. Ohne `--check` schreibt der letzte Aufruf das Ergebnis nach `region/daten/geo.json` oder an den mit `--out` gewählten Pfad. Die Quell-URLs und SHA-256-Prüfsummen stehen in `meta.quellen`. Bei einem geänderten GeoTIFF bricht das Programm vor der Verarbeitung ab. Referenzlauf mit GDAL 3.12.2, PROJ 9.8.1 und GEOS 3.14.1. Abweichende Versionen und geänderte Ausschnitte können die Pixelzuordnung entlang einzelner Kanten oder die Linienvereinfachung beeinflussen.

## Quellen und Nutzung

[Regional Districts – Legally Defined Administrative Areas of BC](https://catalogue.data.gov.bc.ca/dataset/d1aff64e-dbfe-45a6-af97-582b7f6418b9), Province of British Columbia. [Contains information licensed under the Open Government Licence – British Columbia.](https://www2.gov.bc.ca/gov/content/data/policy-standards/data-policies/open-data/open-government-licence-bc)

Zanaga et al. (2022), [ESA WorldCover 10 m 2021 v200](https://doi.org/10.5281/zenodo.7254221), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Datenzugang](https://registry.opendata.aws/esa-worldcover-vito/) und [Produktbeschreibung](https://worldcover2021.esa.int/data/docs/WorldCover_PUM_V2.0.pdf). Für das Modell zugeschnitten, umprojiziert, zusammengefasst und farblich umgesetzt.

© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium

[Copernicus DEM GLO-30 Public](https://copernicus-dem-30m.s3.amazonaws.com/readme.html). Die Höhen wurden umprojiziert und verdichtet. Für die Weitergabe gelten die [Bedingungen für WorldDEM-30, insbesondere Artikel 6](https://dataspace.copernicus.eu/sites/default/files/media/files/2025-06/copernicus_contributing_mission_data_access_v2_cop_dem_licenses.pdf#page=24).

produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.

The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.
