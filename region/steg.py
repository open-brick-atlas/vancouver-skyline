"""Verdeckte Streifen nutzen. Form und Farbe jeder sichtbaren Deckfläche bleiben fest."""


def streifen(teile, fix, darunter, formen):
    """Eindimensionale dynamische Programmierung in beiden Achsen.

    Schmale Platten im selben Streifen dürfen über Farbgrenzen hinweg neu
    zusammengesetzt werden, falls die darüberliegenden Platten die Änderung
    verdecken. Eine sichtbare Noppe legt die Farbe ihrer ganzen Platte fest.
    """
    alt = {
        (i, j): k
        for k, (_, x, y, b, t) in enumerate(darunter)
        for i in range(x, x + b)
        for j in range(y, y + t)
    }
    lang = {c: {max(b, t): e for e, b, t in ids if min(b, t) == 1} for c, ids in formen.items()}

    def lauf(teile, quer):
        reihen, gross = {}, []
        for e, x, y, b, t in sorted(teile):
            if not quer:
                x, y, b, t = y, x, t, b
            if t != 1:
                gross.append((e, x, y, b, t) if quer else (e, y, x, t, b))
            else:
                reihen.setdefault(y, []).append((x, b, e))
        for y, bloc in sorted(reihen.items()):

            def xy(x, y=y):
                return (x, y) if quer else (y, x)

            def teil(e, x, n, y=y):
                return (e, x, y, n, 1) if quer else (e, y, x, 1, n)

            bloc.sort()
            i = 0
            while i < len(bloc):
                j = i + 1
                while j < len(bloc) and sum(bloc[j - 1][:2]) == bloc[j][0]:
                    j += 1
                a, b = bloc[i][0], sum(bloc[j - 1][:2])
                if j == i + 1:
                    gross.append(teil(bloc[i][2], a, b - a))
                else:

                    def kosten(x, a=a):
                        return 8 + (3 if x > a and alt[xy(x - 1)] != alt[xy(x)] else 0)

                    dp = {a: (0, 0, [])}
                    for x in range(a, b):
                        farbe = None
                        for q in range(x + 1, min(x + 10, b) + 1):
                            sichtbar = fix.get(xy(q - 1))
                            if sichtbar and farbe and sichtbar != farbe:
                                break
                            farbe = sichtbar or farbe
                            eid = lang[farbe or "A"].get(q - x)
                            if eid:
                                cost, count, gruppe = dp[x]
                                option = (
                                    cost + kosten(x),
                                    count + 1,
                                    gruppe + [teil(eid, x, q - x)],
                                )
                                if q not in dp or dp[q][:2] > option[:2]:
                                    dp[q] = option
                    if dp[b][0] < sum(kosten(x) for x, _, _ in bloc[i:j]) and dp[b][1] <= j - i:
                        gross.extend(dp[b][2])
                    else:
                        gross.extend(teil(e, x, n) for x, n, e in bloc[i:j])
                i = j
        return gross

    for _ in range(2):
        for quer in (True, False):
            teile = lauf(teile, quer)
    return teile
