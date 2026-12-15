"""Prueba del 3D con los personajes de cuerpo completo (fotos de assets/personajes).
Revisa que cada personaje use la foto de cuerpo completo, que al correr cambie de cuadro, que el salto pase por
preparación, despegue, aire y aterrizaje, y que se pueda saltar mientras avanza.
Uso: prueba_cuerpos_3d.py <repo> <capturas>"""
import sys, time, subprocess, os
from playwright.sync_api import sync_playwright

REPO = sys.argv[1]; OUT = sys.argv[2]; PORT = 8796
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
        br = p.chromium.launch(channel="chrome", args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        pg = br.new_page(viewport={"width": 1280, "height": 720}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
        pg.add_init_script("sessionStorage.setItem('sa3d_unl','[0,1,2,3,4,5,6,7,8,9,10]');localStorage.setItem('sa3d_q','media')")
        pg.set_default_timeout(180000)
        pg.goto(f"http://localhost:{PORT}/aventura3d.html"); pg.wait_for_function("window.SA3D && SA3D.state==='title'", timeout=60000)
        E = lambda js: pg.evaluate(js)
        S = lambda n: E(f"SA3D.step({n})")
        def foto(nombre):
            E("SA3D.hold=false;SA3D.P.inv=0"); pg.wait_for_timeout(700); pg.screenshot(path=os.path.join(OUT, nombre)); E("SA3D.hold=true;SA3D.P.inv=999")
        primero = True
        for i, nom in PJ.items():
            if primero:
                pg.click(f"text={nom}"); pg.click("#play"); pg.click("#modePlat"); primero = False
            else:
                E(f"SA3D.setHero({i})")
                E("SA3D.hold=true;SA3D.startLevel(0)")
            E("SA3D.hold=true;SA3D.step(200)")
            pg.wait_for_function(f"HS3[{i}] && Object.keys(HS3[{i}].t).length===Object.keys(HS3[{i}].m).length", timeout=30000)
            if E("SA3D.P.ci") != i:
                check(f"{nom}: se pudo elegir", False, E("SA3D.P.ci")); continue
            E("SA3D.P.inv=999;SA3D.step(30)")
            check(f"{nom}: usa la foto de cuerpo completo (sin el muñeco armado)", E("SA3D.P.hero.userData.sprOn===1 && SA3D.P.hero.userData.body.visible===false"))
            foto(f"cuerpo3d_{i}_quieto.png")
            poses = set()
            E("SA3D.K.r=true")
            for _ in range(30):
                S(2); poses.add(E("SA3D.P.hero.userData.pose"))
            corre = [x for x in poses if x.startswith("run")]
            check(f"{nom}: al correr alterna cuadros de carrera", len(corre) >= 2, sorted(poses))
            foto(f"cuerpo3d_{i}_corre.png")
            x0 = E("SA3D.P.x"); fases = []
            E("SA3D.KP.j=true;SA3D.K.j=true")
            for k in range(90):
                S(1)
                if k == 15: E("SA3D.K.j=false")
                ps = E("SA3D.P.hero.userData.pose")
                if not fases or fases[-1] != ps: fases.append(ps)
                if k == 10: foto(f"cuerpo3d_{i}_salto.png")
            E("SA3D.K.r=false"); S(30)
            x1 = E("SA3D.P.x")
            check(f"{nom}: salta y avanza a la vez", x1 - x0 > 1.5, round(x1 - x0, 2))
            check(f"{nom}: el salto pasa por sus fases", all(q in fases for q in ["prep", "takeoff", "air", "land"]), fases)
        check("Sin errores en la página", not errs, errs[:3])
        br.close()
finally:
    srv.terminate()
print("TODO APROBADO" if ok else "HAY FALLAS")
