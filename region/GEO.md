# Vancouver vom Satellitenraster zum Bauplan

Der Kartenausschnitt reicht in WGS 84 / UTM Zone 10 Nord (EPSG:32610) von 475.200 bis 507.200 m Ost und von 5.444.000 bis 5.476.000 m Nord. Oben ist Gitternord. Die Karte umfasst 32 × 32 km auf 80 × 80 Noppen. Ein Noppenabstand von 8 mm entspricht 400 m im Projektionsraster. Die Fläche der Karte im Modell beträgt 64 × 64 cm. Die Beschriftung liegt außerhalb des Kartenrasters.

## Küstenlinie, Flussufer und Seen

[geo.py](geo.py) setzt die beiden ESA-WorldCover-Kacheln N48W126 und N48W123 vor der Projektion zusammen und ordnet jeder 10-m-Zelle der Karte die nächstgelegene Landbedeckungsklasse zu. Die Klasse 80 kennzeichnet dauerhaftes Wasser einschließlich Flüssen und Seen. Dies ist eine satellitengestützte Klassifikation für 2021. Tidenstand und kleinräumige Veränderungen der Häfen sind darin nur bedingt erfasst.

Jede Noppe fasst 40 × 40 Zellen zusammen. Mindestens 800 Landzellen ergeben eine Landnoppe. Für die Flächenprüfung zählen die folgenden Werte vor dem Einsetzen der Bauwerke.

| Größe | Wert |
|---|---:|
| Landfläche im 10-m-Raster | 692,6166 km² |
| Landfläche aus 4.343 Noppen | 694,8800 km² |
| Schnittfläche | 679,5295 km² |
| Vereinigungsfläche | 707,9671 km² |
| Schnittfläche geteilt durch Vereinigungsfläche (IoU) | 95,9832 % |

Diese Quote beschreibt den Flächenerhalt beim Vergröbern derselben Daten. Sie misst weder die Lagegenauigkeit einzelner Ufer noch die Übereinstimmung mit einer unabhängigen Küstenvermessung. Engstellen und schmale Flussarme können sich im Modell schließen. Bei Ibiza beruht der Vergleich auf einem OSM-Polygon der Hauptinsel. Die beiden Kennzahlen haben daher unterschiedliche Bezugsmengen.

**Stichprobe False Creek.** Im Ausschnitt mit den Spalten 37–43 und Zeilen 44–46 (ab null, Grenzen eingeschlossen) zeigt die 10-m-Maske 0,7391 km² Wasser. Schon hier sind das mittlere und das östliche Becken auch bei diagonaler Nachbarschaft getrennt. Im Modell bleiben drei Wassernoppen in zwei Gruppen mit zusammen 0,48 km². In der Zelle `[y=46][x=40]` belegt Wasser 780 von 1.600 Pixeln und verfehlt damit knapp die Mehrheit. Der Verlauf der Bucht ist an den eingeblendeten Uferlinien besser zu erkennen.

Die eingeblendeten Linien stammen aus den Grenzen der Wasserflächen im 10-m-Raster. Der Kartenrand fällt weg, offene Ufer bleiben offen. Für die Darstellung werden Linien kürzer als 200 m weggelassen und die verbleibenden Linien mit 20 m Toleranz vereinfacht. Die Flächenprüfung nutzt das unvereinfachte Raster.

## Höhe und Farbe

Beide GeoTIFFs N49W124 und N49W123 des Copernicus GLO-30 enthalten je 3.600 × 3.600 Messpunkte mit einem Abstand von einer Bogensekunde in beiden Richtungen. Bei 49,3° Nord entspricht das auf dem WGS-84-Ellipsoid rund 20,20 m in Ost-West-Richtung und 30,89 m in Nord-Süd-Richtung. Die Höhen beschreiben die Oberfläche einschließlich Bäumen und Gebäuden. Bilineare Interpolation bringt die Daten auf dasselbe quadratische 10-m-UTM-Raster wie WorldCover. Die tatsächliche Auflösung der Höhendaten bleibt durch das Ausgangsraster begrenzt.

- Auf dem Land verwendet jede Noppe das Mittel der auf Land liegenden Höhenwerte ihrer Zelle, mindestens 0 m, gerundet auf Dezimeter. Die häufigste Landbedeckungsklasse legt die Farbe fest. Bei Gleichstand hat der kleinere Klassencode Vorrang. Wald erscheint dunkelgrün, Bebauung hellgrau, Grasland grün. Unbewachsene Flächen oberhalb von 500 m erscheinen dunkelgrau, darunter sandfarben.
- Auf Wasserflächen zählt der Median der auf Wasser liegenden Höhenwerte. Unter 16 m wird Wasser in jeder Variante auf Meereshöhe dargestellt. Diese Schwelle entspricht der halben feinsten Höhenstufe. Bei 20 höher gelegenen Wasserzellen bleibt die gemessene Höhe für die Rundung auf ganze Platten erhalten. So liegt etwa das Capilano Reservoir mit 140 m Referenzhöhe oberhalb der Bucht.
- In [geo.json](daten/geo.json) bezeichnet `land=1` alle 4.363 Zellen mit eigenem Relief einschließlich der erhöht modellierten Gewässer mit Farbcode `S`. Die Flächenprüfung zählt auch diese Gewässer als Wasser. `M` kennzeichnet die übrigen 2.037 Wasserzellen. Indizes beginnen in der Nordwestecke bei null. Die Raster stehen in Zeilenfolge `[y][x]`, die Linienpunkte als Koordinatenpaare `[x,y]` in Noppen.
- Die ergänzenden Referenzhöhen für markante Gipfel stehen separat in [gipfel.json](daten/gipfel.json). Sie verändern die ursprünglichen Zellmittel in der Geodatei nicht. Die 3,2 mm hohen Platten bilden je nach Höhenfaktor 160 m, 64 m oder 32 m ab.

## Reproduktion

Die Modellgenerierung verwendet das gespeicherte Raster. Für die unabhängige Rekonstruktion aus vier GeoTIFFs mit insgesamt rund 199 MB im Projektstamm ausführen, getestet unter Python 3.12.

```sh
python3 -m pip install numpy==2.3.5 rasterio==1.5.2 shapely==2.2.0
python3 region/geo.py --cache /tmp/vancouver-geotiff --check
```

Der zweite Aufruf vergleicht die erzeugten Bytes mit der gespeicherten Datei. Ohne `--check` schreibt er das Ergebnis nach `region/daten/geo.json` oder an den mit `--out` gewählten Pfad. Die Quell-URLs und SHA-256-Prüfsummen stehen in `meta.quellen`. Bei einem geänderten GeoTIFF bricht das Programm vor der Verarbeitung ab. Referenzlauf mit GDAL 3.12.2, PROJ 9.8.1 und GEOS 3.14.1. Abweichende Versionen können die Rasterzuordnung oder Linienvereinfachung beeinflussen.

## Quellen und Nutzung

Zanaga et al. (2022), [ESA WorldCover 10 m 2021 v200](https://doi.org/10.5281/zenodo.7254221), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Datenzugang](https://registry.opendata.aws/esa-worldcover-vito/) und [Produktbeschreibung](https://worldcover2021.esa.int/data/docs/WorldCover_PUM_V2.0.pdf). Für das Modell zugeschnitten, umprojiziert, zusammengefasst und farblich umgesetzt.

© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium

[Copernicus DEM GLO-30 Public](https://copernicus-dem-30m.s3.amazonaws.com/readme.html). Die Höhen wurden umprojiziert und verdichtet. Für die Weitergabe gelten die [Bedingungen für WorldDEM-30, insbesondere Artikel 6](https://dataspace.copernicus.eu/sites/default/files/media/files/2025-06/copernicus_contributing_mission_data_access_v2_cop_dem_licenses.pdf#page=24).

produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.

The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.
