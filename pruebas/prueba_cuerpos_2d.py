"""Prueba del 2D con los personajes de cuerpo completo (fotos de assets/personajes).
Revisa que cada personaje cargue sus poses, que al correr cambie de cuadro, que el salto pase por
preparación, despegue, aire y aterrizaje, y que se pueda saltar mientras se avanza.
Uso: prueba_cuerpos_2d.py <repo> <capturas>"""
import sys, time, subprocess, os
from playwright.sync_api import sync_playwright

REPO = sys.argv[1]; OUT = sys.argv[2]; PORT = 8795
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT)], cwd=REPO, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
ok = True
def check(name, cond, extra=""):
    global ok
    print(("APROBADO " if cond else "REPROBADO") + " - " + name + (("  [" + str(extra) + "]") if extra != "" else ""))
    ok = ok and bool(cond)

PJ = {0: "ADRIANA", 1: "ALEXANDER", 2: "HOLMAN", 3: "GENESIS", 4: "DYLAN", 5: "FONCHIS", 6: "WILLIAM", 7: "SUPER DAVID", 8: "YEFREED", 9: "CRIS", 10: "DON DÍAZ"}
try:
    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome")
        pg = br.new_page(viewport={"width": 1152, "height": 672}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
        pg.goto(f"http://localhost:{PORT}/index.html?2d"); pg.wait_for_function("window.__game", timeout=60000)
        pg.wait_for_timeout(1000)
        E = lambda js: pg.evaluate(js)
        def foto(n):  # sin parpadeo de invencible, para que se vea el personaje
            E("__game.p.inv=0;__game.draw()"); pg.screenshot(path=os.path.join(OUT, n)); E("__game.p.inv=99999")
        E("for(const i of [0,1,2,3,4,5,6,7,8,9,10])hsLoad(i)")
        pg.wait_for_function("[0,1,2,3,4,5,6,7,8,9,10].every(i=>hsOk(i)&&Object.keys(HSP[i].im).length===Object.keys(HSP[i].m).length)", timeout=30000)
        for i, nom in PJ.items():
            n = E(f"Object.keys(HSP[{i}].im).length")
            check(f"{nom}: cargó sus poses de cuerpo completo", n >= 10, n)

        # recorrido de cada personaje: quieto, corriendo y saltando
        for i, nom in PJ.items():
            E(f"__game.setSel({i});__game.go(0)"); E("__game.steps(160)")
            if E("__game.p.sleep>0"):
                E("__game.steps(200)")
            E("__game.p.inv=99999")
            pg.wait_for_timeout(150); foto(f"cuerpo2d_{i}_quieto.png")
            poses = set()
            pg.keyboard.down("ArrowRight")
            for _ in range(24):
                E("__game.steps(2)")
                poses.add(E("hsPoseOf(__game.sel,{walk:__game.p.onG&&Math.abs(__game.p.vx)>.2,ph:__game.p.anim,ground:__game.p.onG,dir:1})"))
            pg.wait_for_timeout(100); foto(f"cuerpo2d_{i}_corre.png")
            corre = [x for x in poses if x.startswith("run")]
            check(f"{nom}: al correr alterna cuadros de carrera", len(corre) >= 2, sorted(poses))
            # salto mientras avanza
            x0 = E("__game.p.x")
            fases = []
            pg.keyboard.down("Space"); E("__game.steps(1)")
            for k in range(70):
                E("__game.steps(1)")
                if k == 20:
                    pg.keyboard.up("Space")
                ps = E("(()=>{const p=__game.p;return hsPoseOf(__game.sel,{air:!p.onG,vy:p.vy,jt:p.jT,land:p.landT,walk:p.onG&&Math.abs(p.vx)>.2,ph:p.anim,ground:p.onG})})()")
                if not fases or fases[-1] != ps:
                    fases.append(ps)
                if k == 12:
                    foto(f"cuerpo2d_{i}_salto.png")
            pg.keyboard.up("ArrowRight")
            x1 = E("__game.p.x")
            check(f"{nom}: salta y avanza a la vez", x1 - x0 > 20, round(x1 - x0))
            quiero = ["prep", "takeoff", "air", "land"]
            check(f"{nom}: el salto pasa por sus fases", all(q in fases for q in quiero), fases)

        # Súper Bombas: lanzar y sostener con el cuerpo nuevo
        E("__game.setSel(10)")
        check("Sin errores en la página", not errs, errs[:3])
        br.close()
finally:
    srv.terminate()
print("TODO APROBADO" if ok else "HAY FALLAS")
