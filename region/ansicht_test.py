"""Optionaler Browser-Test für den fertigen HTML-Export, lokal oder in CI."""

import json
import os
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright


def deutsch(n):
    return f"{n:,}".replace(",", ".")


def bauwerke(p, seiten):
    orte = p.evaluate("M.orte")
    assert p.locator("#chapter option").count() == len(orte) + 1
    assert {s for ort in orte for s in range(ort["start"], ort["ende"] + 1)} == set(
        range(min(o["start"] for o in orte), len(seiten) + 1)
    )
    # Auch in Downtown muss der Mittelpunkt jeder Marke anklickbar sein.
    p.wait_for_function("""() => [...document.querySelectorAll('#pins button')].every(b=>{
        const r=b.getBoundingClientRect();
        return !b.hidden && b.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
    })""")
    pier, turm = [
        next(i for i, o in enumerate(orte) if o["id"] == name)
        for name in ("canada-place", "harbour-centre")
    ]
    for i in [turm, pier]:
        p.locator("#pins button").nth(i).click()
        assert p.inner_text("#heading") == orte[i]["name"]
        if i == turm:
            p.click("#home")
    p.click("#solo")
    p.wait_for_selector("#pins button", state="hidden")
    assert p.locator("#scale").is_hidden() and p.locator("#coast").is_hidden()
    assert p.locator("#layers").is_hidden() and p.locator("#backToMap").is_visible()
    p.click("#top")
    p.click("#out")
    # Nach dem Klick ist view.zoom bereits geändert, projection gehört
    # bis zum nächsten requestAnimationFrame noch zur vorigen Ansicht.
    p.wait_for_function("""() => !request && !motion && isolated && projection.u===1 &&
        view.zoom<1 && Math.abs(projection.k - project().k)<1e-8""")
    # Prüfe die freie Fläche unmittelbar neben dem Bauwerk. Der sichtbare
    # Rand muss keine komplette halbe Noppe breit sein.
    probe = p.evaluate("""() => {
        let leer=0, dach=0;
        for(const [x,y,z,w,d] of parts){
            if(z!==0)continue;
            for(let j=y;j<y+d;j++)for(let i=x;i<x+w;i++){
                const [u,v]=projection.at(i+.5,j+.5,0);
                const r=projection.k*.4;
                if(u+r<=0 || v+r<=0 || u-r>=projection.w || v-r>=projection.h)continue;
                const hit=surface[j*W+i]!==-1;
                const px=(Math.max(0,u-r)+Math.min(projection.w,u+r))/2;
                const py=(Math.max(0,v-r)+Math.min(projection.h,v+r))/2;
                inspect(px,py);
                if(!$('detail').hidden !== hit)return {fehler:[i,j,px,py,hit]};
                if(hit)dach++;else leer++;
            }
        }
        $('detail').hidden=true;
        return {leer,dach};
    }""")
    assert probe.get("leer", 0) > 0 and probe.get("dach", 0) > 0, probe
    p.click("#backToMap")
    assert p.locator("#solo").get_attribute("aria-pressed") == "false"
    assert p.locator("#scale").is_visible()
    # Alle Einzelansichten prüfen, auch bei seitlich versetzten Fundamenten.
    assert p.evaluate("""() => places.every((place,i)=>{
        select(i);soloMode(true);
        const wanted=M.schritte.flatMap((s,k)=>s>=place.start&&s<=place.ende?[k]:[]);
        const v=project();
        return visible.length===wanted.length && visible.every((k,n)=>k===wanted[n]) &&
          surface.every(k=>k===-1||wanted.includes(k)) && wanted.every(k=>{
            const [x,y,z,w,d,h]=parts[k];
            for(const a of [x,x+w])for(const b of [y,y+d])
              for(const c of [z*elevation,(z+h)*elevation+.22]){
                const [u,t]=v.at(a,b,c);
                if(u<0||u>v.w||t<0||t>v.h)return false;
              }
            return true;
          });
    })""")
    p.click("#joints summary")
    p.wait_for_selector("#risks")
    assert p.locator("#backToMap").is_hidden()
    p.click("#home")
    p.locator("#places button").nth(pier).click()
    p.click("#solo")
    p.click("#begin")
    p.wait_for_selector("#materials button")
    assert p.locator("#step").input_value() == str(orte[pier]["start"])
    assert orte[pier]["name"] in p.inner_text("#buildhint")
    assert p.locator("#backToMap").is_hidden() and p.locator("#coast").is_hidden()
    # Das Dach des Canada Place ist bereits fertig, wenn der Turmbau beginnt.
    s = orte[turm]["start"]
    p.select_option("#chapter", str(s))
    assert orte[turm]["name"] in p.inner_text("#buildhint")
    assert p.locator("#step").input_value() == str(s)
    assert p.evaluate("visible.length") == sum(
        len(seite["items"]) for seite in seiten if seite["s"] <= s
    )
    assert p.evaluate("""() => visible.some(i=>parts[i][2]+parts[i][5]>levels[layer.value-1])""")
    assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
    p.click("#backward")
    assert orte[pier]["name"] in p.inner_text("#buildhint")
    p.select_option("#chapter", "1")
    p.click("#build summary")
    p.wait_for_selector("#layer")
    assert p.locator("#coast").is_visible()


def grenzlinien(p, terrain):
    # Die Bezirksgrenze enthält Wasser und ist unabhängig vom vereinfachten Ufer schaltbar.
    assert p.locator("#coastline").is_hidden() and p.locator("#districtLine").is_hidden()
    p.click("#district")
    assert p.locator("#districtLine").is_visible() and p.locator("#coastline").is_hidden()
    p.click("#coast")
    p.wait_for_selector("#coastline")
    p.locator("#model").press("ArrowLeft")
    p.locator("#model").press("ArrowDown")
    p.wait_for_function("""() => {
        if(request || motion || !district || !coast || projection.u===1)return false;
        return [[M.kueste,'outline'],[M.grenze,'districtOutline']].every(([lines,id])=>{
            const transform=$(id).transform.baseVal;
            if(!transform.numberOfItems)return false;
            const m=transform.consolidate().matrix;
            return lines.every(path=>path.every(([x,y])=>{
                const [a,b]=projection.at(x,y,terrain?0:M.meer*elevation);
                const q=new DOMPoint(x,y).matrixTransform(m);
                return Math.hypot(a-q.x,b-q.y)<.001;
            }));
        });
    }""")
    assert p.evaluate("terrain") == terrain
    assert p.evaluate("""() => {
        const d=$('outline').firstElementChild.getAttribute('d');
        const b=$('districtOutline').firstElementChild.getAttribute('d');
        return M.grenze.length>0 && M.grenze.every(ring=>ring.length>3 &&
            ring[0].every((v,i)=>v===ring.at(-1)[i]) &&
            ring.every(([x,y])=>0<=x && x<=240 && 0<=y && y<=160)) &&
            b.split('M').length===M.grenze.length+1 && b!==d &&
            M.kueste.length>0 && !/[zZ]/.test(d) && d.split('M').length===M.kueste.length+1;
    }""")
    p.click("#district")
    assert p.locator("#districtLine").is_hidden() and p.locator("#coastline").is_visible()
    p.click("#in")
    assert p.locator("#coastline").is_visible()
    p.click("#home")
    assert p.locator("#coastline").is_hidden()


def gelaende(p, stufe):
    p.click("#terrain")
    p.wait_for_selector("#terrainInfo")
    assert p.locator("#layers").is_hidden()
    assert p.locator("#heading").inner_text() == "Orte entdecken"
    assert stufe == 160
    assert p.locator("#modeToggle,#trueScale,#strongScale").count() == 0
    assert "50.000" in p.inner_text("#ratio")
    assert p.evaluate("M.meter===400 && M.meer===3")
    assert p.evaluate("""() => {
        const footprint = new Set();
        for(const [x,y,z,w,d] of parts){
            if(z!==0)continue;
            for(let j=y;j<y+d;j++)for(let i=x;i<x+w;i++)footprint.add(j*W+i);
        }
        // Drehung und Neigung erhalten die Länge pro horizontaler Einheit.
        // Ein vertikaler Unterschied von 400 m ist genau eine Einheit hoch.
        const v=project(),[a,b]=v.at(0,0,0),[x,y]=v.at(v.c,-v.s,0),[u,t]=v.at(0,0,400/M.meter);
        const cells=new Set(M.relief.map(([i,j])=>j*W+i));
        return footprint.size===240*168 && M.relief.length===cells.size &&
          [...cells].every(c=>footprint.has(c) && c<240*160)
          && Math.abs(x-a-v.k)<1e-8 && Math.abs(y-b)<1e-8 && Math.abs(u-a)<1e-8
          && Math.abs(b-t-v.t*v.k)<1e-8;
    }""")
    grenzlinien(p, True)
    gipfel = p.evaluate("M.gipfel")
    assert {"Crown Mountain", "Mount Seymour", "Grouse Mountain", "Middle Finger"} <= {g["name"] for g in gipfel}
    assert p.locator("#peaks button").count() == len(gipfel)
    for g in gipfel:
        name = g["name"]
        p.locator("#peaks button").filter(has_text=name).click()
        p.wait_for_function("!$('probe').hidden && !motion")
        x, y, z, _, m = p.evaluate("probe")
        assert [x, y] == g["zelle"] and m == g["meter"]
        assert z - 3 == (m + stufe // 2) // stufe
        assert name in p.inner_text("#piece")
        assert f"{deutsch(int(m))} m" in p.inner_text("#piece")
        assert f"{deutsch(int((z - 3) * stufe))} m" in p.inner_text("#dims")
    # Bei der Draufsicht gezielt eine Landzelle unter freiem Bildschirm auswählen.
    # Der Mittelpunkt des Rechtecks kann Wasser sein.
    p.click("#detail")
    p.click("#top")
    p.wait_for_function("!request && projection.u===1 && !motion && hitSurfaces.length>0")
    x, y, a, b = p.evaluate("""() => {
        const v=projection,land=new Set(M.relief.map(([x,y])=>y*W+x));
        for(const [x,y] of M.relief){
            const [u,t]=v.at(x+.5,y+.5,0);
            if(Math.abs(u-v.w/2)>v.w*.15 || Math.abs(t-v.h/2)>v.h*.15)continue;
            if([-1,0,1].every(dx=>[-1,0,1].every(dy=>land.has((y+dy)*W+x+dx))))
                return [Math.floor(u),Math.floor(t),x,y];
        }
    }""")
    # DOM-Ereignisse sind auf ganze CSS-Pixel gerundet. Bei weitem Zoom
    # kann die angetippte Noppe einen Nachbarn treffen.
    p.locator("#model").click(position={"x": x+.5, "y": y+.5})
    assert p.evaluate("probe !== null && probe[4]>=0")
    i, j = p.evaluate("probe.slice(0,2)")
    assert abs(i-a) <= 1 and abs(j-b) <= 1
    p.click("#detail")
    assert p.locator("#probe").is_hidden()
    assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
    p.click("#terrain")
    assert p.locator("#terrainInfo").is_hidden() and p.locator("#layer").is_visible()
    assert p.evaluate("!terrain && !coast && !district && visible.length===M.teile.length")


def gesamtmodell(p, seiten, steine):
    # Die Oberkante des unteren Teils trifft die Unterkante des oberen.
    oben, unten = {}, {}
    for seite in seiten:
        for nr, x, y, b, t, z in seite["items"]:
            h = 3 if nr in steine else 1
            for i in range(x, x + b):
                for j in range(y, y + t):
                    unten[i, j, z] = seite["s"]
                    oben[i, j, z - h] = seite["s"]
    p.select_option("#jointScope", "all")
    assert p.locator("#jointGrid").is_hidden()
    krit = p.evaluate("M.gesamt.punkte")
    maximum = max((q["teile"] for q in krit), default=0)
    assert maximum == p.evaluate("M.gesamt.max_abtrennbar")
    for n in range(1, maximum + 1):
        p.select_option("#jointMin", str(n))
        punkte = [q for q in krit if q["teile"] >= n]
        assert p.locator("#within circle").count() == len(punkte)
        assert p.locator("#jointSelect option").count() == 1 + len(punkte)
        if n == 1:
            paare = p.evaluate("points.map(q=>pairAt(q).map(i=>M.schritte[i]))")
            for q, paar in zip(punkte, paare, strict=True):
                key = q["x"], q["y"], q["lage"]
                assert paar == [unten[key], oben[key]]
        p.select_option("#jointSelect", str(len(punkte) - 1))
        q = punkte[-1]
        key = q["x"], q["y"], q["lage"]
        assert f"{unten[key]} und {oben[key]}" in p.inner_text("#riskSpot")
        assert p.locator("#layer").input_value() == str(q["lage"])
        assert p.evaluate("[view.x,view.y]") == [q["x"] + 0.5, q["y"] + 0.5]
    assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
    # Zwischen allen Modi ohne verbliebene Markierungen wechseln.
    p.click("#terrain")
    p.wait_for_selector("#risks", state="hidden")
    assert p.locator("#terrainInfo").is_visible()
    p.click("#joints summary")
    p.wait_for_selector("#risks")
    assert p.locator("#terrainInfo").is_hidden()
    assert p.locator("#jointScope").input_value() == "base"


def grafik_fallback(p):
    # Einen Kontextverlust auf der laufenden Seite simulieren.
    if not p.evaluate("!!gl"):
        return
    p.evaluate("engine.dispatchEvent(new Event('webglcontextlost',{cancelable:true}))")
    p.wait_for_function("renderer===fallback && !gl && !request")
    assert p.evaluate("pen.getImageData(0,0,canvas.width,canvas.height).data.some(n=>n>0)")
    p.click("#terrain")
    p.click("#terrain")
    assert p.locator("#layers").is_visible()


def teste(browser, pfad, mobil):
    plan = json.loads((pfad.parent / "plan.json").read_text(encoding="utf-8"))
    seiten = plan["pages"]
    teile = [teil for seite in seiten for teil in seite["items"]]
    lagen = max(teil[-1] for teil in teile)
    steine = {nr for nr, daten in plan["parts"].items() if daten[0].startswith("Brick ")}
    breite = max(x + b for _, x, _, b, _, _ in teile) - min(teil[1] for teil in teile)
    tiefe = max(y + t for _, _, y, _, t, _ in teile) - min(teil[2] for teil in teile)
    fliesen = {nr for nr, daten in plan["parts"].items() if daten[0].startswith("Tile ")}
    schritt, fliese = next(
        (seite["s"], teil[0]) for seite in seiten for teil in seite["items"] if teil[0] in fliesen
    )
    fehler = []
    p = browser.new_page(
        viewport={"width": 390 if mobil else 1360, "height": 870}, reduced_motion="reduce"
    )
    # Der Software-Renderer bearbeitet beim Drehen bis zu 12.857 Teile.
    p.set_default_timeout(90000)
    p.on("pageerror", lambda e: fehler.append(str(e)))
    p.on("console", lambda m: fehler.append(m.text) if m.type == "error" else None)
    p.on("request", lambda r: fehler.append(r.url) if r.url.startswith("http") else None)
    p.goto(pfad.as_uri())
    assert p.locator("h1").is_visible() and p.inner_text("h1") == "Metro Vancouver"
    assert (breite, tiefe) == (240, 168)
    assert p.evaluate("W===240 && D===168")
    assert "BRITISH COLUMBIA" in p.inner_text(".eyebrow").upper()
    assert p.locator("#places button").count() == p.evaluate("M.orte.length")
    assert set(p.evaluate("M.fliesen")) == fliesen
    anzahl = deutsch(len(teile))
    assert p.inner_text("#facts") == f"{anzahl} Teile · {breite} × {tiefe} Noppen"
    # Der rechteckige Sockel füllt alle vier Ecken einschließlich der Schriftleiste.
    assert p.eval_on_selector(
        "#shadow",
        """path => [[.5,.5],[239.5,.5],[239.5,167.5],[.5,167.5]].every(
            ([x,y])=>path.isPointInFill(new DOMPoint(x,y))) &&
            !path.isPointInFill(new DOMPoint(240.5,167.5))""",
    )
    assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
    grenzlinien(p, False)
    stufe = plan["massstab"]["meter_pro_platte"]
    assert p.evaluate("M.stufe") == stufe == 160
    assert p.locator(".faktorwahl").count() == 0
    assert "50.000" in p.inner_text(".scaleInfo")
    gelaende(p, stufe)
    bauwerke(p, seiten)
    p.locator("#places button").filter(has_text="Brockton Point").click()
    assert "Brockton Point" in p.inner_text("#heading")
    p.click("#home")
    p.click("#prev")
    assert p.locator("#layer").input_value() == str(lagen - 1)
    p.click("#next")
    p.click("#build summary")
    p.wait_for_function("manual")
    p.wait_for_selector("#materials button")
    assert p.locator("#materials button").count() == len(seiten[0]["items"])
    assert "unten auslegen" in p.inner_text("#buildhint")
    start = p.evaluate("[view.x,view.y,view.zoom]")
    assert start[2] > 1
    p.click("#forward")
    assert "oben verbinden" in p.inner_text("#buildhint")
    assert start == p.evaluate("[view.x,view.y,view.zoom]")
    assert p.inner_text("#stepNo") == f"2 / {len(seiten)}"
    p.locator("#materials button").first.click()
    p.click("#backward")
    # Eine echte Fliese in der Liste auswählen und im Modell antippen.
    p.eval_on_selector(
        "#step", "(el,s)=>{el.value=s;el.dispatchEvent(new Event('input'))}", schritt
    )
    assert "METRO VANCOUVER" in p.inner_text("#buildhint")
    p.locator("#materials button").filter(has_text=fliese).first.click()
    p.wait_for_function("!request && !motion && Math.abs(projection.k - project().k)<1e-8")
    p.click("#model")
    assert "Fliese" in p.inner_text("#piece") and fliese in p.inner_text("#piece")
    assert f"Schritt {schritt}" in p.inner_text("#dims")
    # Für jeden Schritt alle Elementnummern und Teilearten mit dem Bauplan vergleichen.
    if not mobil:
        listen = p.evaluate("""() => {
            const slider=document.getElementById('step');
            const lists=[];
            for(let s=1;s<=Number(slider.max);s++){
                slider.value=s;slider.dispatchEvent(new Event('input'));
                lists.push(Array.from(document.querySelectorAll('#materials button'),
                    b=>b.querySelector('span').firstChild.textContent));
            }
            return lists;
        }""")
        assert listen == [
            [
                f"{'Fliese' if nr in fliesen else 'Stein' if nr in steine else 'Platte'} {b} × {t} · {nr}"
                for nr, _, _, b, t, _ in seite["items"]
            ]
            for seite in seiten
        ]
        assert p.locator("#forward").is_disabled()
    p.click("#build summary")
    p.wait_for_selector("#layer")
    assert p.locator("#layer").input_value() == str(lagen)
    p.click("#joints summary")
    p.wait_for_selector("#risks")
    assert p.locator("#layer").input_value() == "2"
    kritisch = p.evaluate("M.sockel.punkte")
    assert p.locator("#risks circle").count() == len(kritisch) == 0
    assert p.locator("#jointSelect option").count() == 1 + len(kritisch)
    for seite, id in (("unten", "lowerSeams"), ("oben", "upperSeams")):
        pfade = p.get_attribute("#" + id, "d")
        fugen = p.evaluate("M.sockel." + seite)
        assert pfade.count("M") == fugen["gesamt"] == fugen["ueberbrueckt"] > 0
    p.click("#prev")
    p.wait_for_selector("#upperSeams", state="hidden")
    p.click("#next")
    p.wait_for_selector("#upperSeams", state="visible")
    for i, q in enumerate(kritisch):
        schritte = [
            str(seite["s"])
            for seite in seiten
            for _, x, y, b, t, z in seite["items"]
            if z <= 2 and x <= q["x"] < x + b and y <= q["y"] < y + t
        ]
        p.select_option("#jointSelect", str(i))
        assert " und ".join(schritte) in p.inner_text("#riskSpot")
        assert p.evaluate("[view.x,view.y]") == [q["x"] + 0.5, q["y"] + 0.5]
    assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
    gesamtmodell(p, seiten, steine)
    p.click("#home")
    assert p.locator("#risks").is_hidden()
    assert p.locator("#layer").input_value() == str(lagen)
    p.click("#build summary")
    p.wait_for_function("manual")
    p.wait_for_selector("#materials button")
    p.click("#joints summary")
    p.wait_for_selector("#risks")
    assert p.locator("#materials").is_hidden()
    p.click("#joints summary")
    p.wait_for_selector("#risks", state="hidden")
    assert p.locator("#layer").input_value() == str(lagen)
    p.click("#about")
    assert p.locator('#info > p > a[href="https://esa-worldcover.org/en"]').is_visible()
    assert "96 × 64 km" in p.inner_text("#dimensions")
    assert "192 × 134,4 cm" in p.inner_text("#dimensions")
    assert "Open Government Licence" in p.inner_text("#info")
    assert "ESA WorldCover project 2021" in p.inner_text("#source")
    assert "Copernicus WorldDEM-30" in p.inner_text("#source")
    with tempfile.TemporaryDirectory() as d:
        files = sorted(q.name for q in pfad.parent.glob("pick-a-brick*.csv"))
        assert len(files) == 2 and p.locator("#downloads a").count() == len(files)+1
        for id, name in [(f"csv{i}", name) for i, name in enumerate(files)] + [("ldr", "vancouver.ldr")]:
            with p.expect_download() as ev:
                p.click("#" + id)
            ziel = Path(d) / name
            ev.value.save_as(ziel)
            assert ziel.read_bytes() == (pfad.parent / name).read_bytes()
    kosten = p.evaluate("M.kosten || null")
    if kosten:
        assert p.locator("#budget").is_visible()
        assert "kg" in p.inner_text("#budgetData") and "€" in p.inner_text("#budgetData")
        assert kosten["stand"] in p.inner_text("#budgetData")
    assert "LEGO®" in p.inner_text("#info")
    assert p.locator(
        '#info a[href="https://github.com/open-brick-atlas/vancouver-skyline"]'
    ).is_visible()
    p.click("#close")
    webgl = p.evaluate("!!gl")
    grafik_fallback(p)
    assert not fehler, fehler
    print(pfad.parent.name, "· Breite", p.viewport_size["width"], "Pixel · WebGL2", webgl, "· OK")
    p.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        for mobil in [True, False]:
            args = ["--disable-webgl"] if mobil else ["--enable-unsafe-swiftshader"]
            browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"), args=args)
            for datei in sys.argv[1:]:
                teste(browser, Path(datei).resolve(), mobil)
            browser.close()
