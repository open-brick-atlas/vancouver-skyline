# Lizenzen und Quellen für Vancouver

[Vancouver · Open Brick Atlas / uwarring82](https://github.com/open-brick-atlas/vancouver-skyline) basiert auf dem [Ibiza-Projekt](https://github.com/open-brick-atlas/ibiza-skyline/tree/2e28aeb967c5eed8ea95ee5ba8654bae76360a0b) desselben Projektautors. Der Generator, das Prüfsystem, die Ansichten und der Katalog wurden für Vancouver übernommen und angepasst. Sockel, Relief, Schriftzug und Bauwerke sind eigene Entwürfe für diese Karte.

- Für Programmcode, Webanwendung und Tests gilt die [MIT-Lizenz](LICENSE), © 2026 uwarring82. Bei Weitergabe von Kopien oder wesentlichen Teilen den Urheberrechts- und Lizenzhinweis beilegen.
- Die eigene Gestaltung einschließlich Schichten, Namensfeld, Miniaturen und Renderbilder sowie die eigenen Texte stehen unter [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Bei Weitergabe Autor, Projekt und Lizenz angeben, Änderungen kenntlich machen und die Quellenhinweise der verwendeten Daten bewahren.
- Auch in generierten Bauplänen, LDraw-Dateien, Abbildungen und HTML-Seiten gelten für die einzelnen Bestandteile die jeweils angegebenen Bedingungen.

## Geodaten

[Gebietsgrenze der Provinz British Columbia](https://github.com/open-brick-atlas/vancouver-skyline/blob/main/region/GRENZE.md) · [Open Government Licence – British Columbia](https://www2.gov.bc.ca/gov/content?id=A519A56BC2BF44E4A008B33FCF527F61)

Contains information licensed under the Open Government Licence – British Columbia.

[Methodik und Quellen](https://github.com/open-brick-atlas/vancouver-skyline/blob/main/region/GEO.md) beschreiben die Umprojektion, Mittelung, Vereinfachung der Ufer und Farbzuordnung. Originaladressen und Prüfsummen stehen im [Datenverzeichnis](https://github.com/open-brick-atlas/vancouver-skyline/tree/main/region/daten) unter `geo.json` in `meta.quellen`. Für die vier Gipfel und die elf Bauwerke dokumentieren `gipfel.json` und `orte.json` die Einzelquellen. Die Standortangaben in `positionen.json` sind daraus projiziert.

Einzelne Koordinaten der Bauwerke entstammen Ortsseiten von Mapcarta, unter anderem mit Daten von [© OpenStreetMap-Mitwirkenden](https://www.openstreetmap.org/copyright) ([ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)), GeoNames und Wikidata. Die [Standorte](https://github.com/open-brick-atlas/vancouver-skyline/blob/main/region/daten/orte.json) und [projizierten Punkte](https://github.com/open-brick-atlas/vancouver-skyline/blob/main/region/daten/positionen.json) sind separat abrufbar. Die Küstenmaske stammt aus WorldCover.

[ESA WorldCover 2021 v200, Zanaga et al. (2022)](https://doi.org/10.5281/zenodo.7254221) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Die Karte ist ein bearbeiteter Auszug.

© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium

[Copernicus DEM GLO-30 Public](https://copernicus-dem-30m.s3.amazonaws.com/readme.html) · [WorldDEM-30-Lizenz](https://dataspace.copernicus.eu/sites/default/files/media/files/2025-06/copernicus_contributing_mission_data_access_v2_cop_dem_licenses.pdf#page=24)

produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.

The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.

## Teile, Preise und Gewichte

- Die technischen Teile- und Farbangaben in `katalog.json` und `fliesen.json` stammen aus der Ibiza-Auswahl auf Grundlage des [Juister Bauplans](https://github.com/uwarring82/juist-skyline/blob/9a4cb840a389f5b3b75b27d027a20f4d448fc126/quelle/plan.json). Die LDraw-Modelle verweisen auf Teile der separat erhältlichen [LDraw-Bibliothek](https://www.ldraw.org/).
- [kosten.json](https://github.com/open-brick-atlas/vancouver-skyline/blob/main/region/daten/kosten.json) dokumentiert Katalogmassen von BrickLink und Preise von LEGO Pick a Brick Deutschland mit Einzelquellen. Die Summen sind Schätzungen ohne Versand und Service. CSV-Dateien enthalten nur Elementnummern und Stückzahlen.
- Die Projektlizenzen räumen keine zusätzlichen Rechte an fremden Katalogen, Datenbanken, Bibliotheken oder verlinkten Veröffentlichungen ein.

LEGO® ist eine Marke der LEGO Gruppe. Sie sponsert, autorisiert oder unterstützt dieses unabhängige Projekt nicht.
