"""Vergrößerte Miniaturen in Noppen und Plattenhöhen, Norden oben.

Jeder Eintrag enthält den gewünschten Versatz der Nordwestecke relativ zur
Ankerzelle und die Schichten von unten nach oben. Der Punkt lässt frei.
Flächige Zwischenlagen verbinden benachbarte Teile über die Farbfugen hinweg.
"""

BAUTEN = {
    # Weiße Dachspitzen über der verglasten Pierhalle.
    "canada-place": (-2, 0, [
        (1, "AAA AAA"),
        (1, "SSS SSS"),
        (1, "WWW WWW"),
        (1, "WWW W.W"),
        (1, "W.W W.W"),
        (1, "W.W ..."),
    ]),
    # Der dunkle Fensterkranz markiert die Aussichtsplattform.
    "harbour-centre": (0, 0, [
        (1, "HH HH"),
        (1, "SS SS"),
        (1, "AA AA"),
        (2, "SH HS"),
        (1, "AA AA"),
        (2, "SH HS"),
        (1, "AA AA"),
        (2, "SH HS"),
        (1, "WW WW"),
        (1, "BB BB"),
        (1, "SS SS"),
        (1, "HH HH"),
        (1, "AA .."),
        (2, ".W .."),
    ]),
    # Offene Dachmitte, heller Rahmen und vier stilisierte Masten.
    "bc-place": (-2, -1, [
        (1, "HHH HHH HHH"),
        (1, "AAA AGA AAA"),
        (1, "RRR R.R RRR"),
        (1, "WWW W.W WWW"),
        (1, "A.A ... A.A"),
    ]),
    # Achteckige Silhouette der Kuppel am östlichen Ende des False Creek.
    "science-world": (0, 0, [
        (1, "AAA AAA AAA"),
        (1, "SSS SSS SSS"),
        (1, ".A. AAA .A."),
        (1, ".W. WAW .W."),
        (1, ".W. WWW .W."),
        (1, "... .A. ..."),
    ]),
    # Durch das rote Band unterscheidet sich Brockton Point vom weißen Turm im Westen.
    "brockton-point": (-1, 0, [
        (1, "AA"),
        (2, "WW"),
        (1, "RR"),
        (1, "WW"),
        (1, "BB"),
        (1, "WL"),
        (1, "RR"),
    ]),
    "point-atkinson": (0, -1, [
        (1, "AAA AA."),
        (1, "WWW WW."),
        (3, "WW. WW."),
        (1, "BB. BB."),
        (1, "... WL."),
        (1, "... RR."),
    ]),
    # Betonrahmen und Glasfront der Great Hall, niedrigerer Nebenflügel.
    "moa": (0, -1, [
        (1, "AAAA AAAA AAAA"),
        (1, "SSSS SSSS SSSS"),
        (1, "AAAA AAAA AAAA"),
        (2, "ASA. ASA. ASA."),
        (1, "AAA. AAA. AAA."),
        (1, "A.A. A.A. A.A."),
    ]),
    "lonsdale-quay": (-2, -1, [
        (1, "AAA AAA"),
        (1, "SSS SSS"),
        (1, "TTT TTT"),
        (1, "RRR RRR"),
        (2, "... HH."),
        (1, "... RR."),
    ]),
    # Das Terminal liegt zwischen zwei parallel angeordneten Bahnen.
    "yvr": (-3, -1, [
        (1, "HHHHHH AAAAAA HHHHHH"),
        (1, "...... WWWSS. ......"),
        (1, "...... AAASS. ......"),
        (2, "...... ...WW. ......"),
        (1, "...... ...BB. ......"),
    ]),
    "city-hall": (-2, 0, [
        (1, "AAAA AAAA"),
        (1, "WWWW WWWW"),
        (1, "SSSS SSSS"),
        (1, "WWWW WWWW"),
        (1, ".AA. .AA."),
        (2, ".WW. .WW."),
        (1, ".SS. .SS."),
        (1, ".WW. .WW."),
        (1, ".AA. .AA."),
        (1, ".LB. .AA."),
        (1, ".WW. .WW."),
    ]),
    # Ring um den offenen Innenhof auf dem Burnaby Mountain.
    "sfu": (-1, 0, [
        (1, "AAA AAA AAA"),
        (1, "HHH HSH HHH"),
        (1, "AAA A.A AAA"),
        (1, "SSS S.S SSS"),
        (1, "AAA A.A AAA"),
    ]),
}
