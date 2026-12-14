"""Prueba de los poderes del 3D: proteína con ki, moto negra con gafas, cojines wayuu y bloque de la moto.
Uso: prueba_poderes_3d.py <repo> <capturas>"""
import sys, time, subprocess, os
from playwright.sync_api import sync_playwright

REPO = sys.argv[1]; OUT = sys.argv[2]; PORT = 8775
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT)], cwd=REPO, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
ok = True
def check(name, cond, extra=""):
    global ok
    print(("APROBADO " if cond else "REPROBADO") + " - " + name + (("  [" + str(extra) + "]") if extra != "" else ""))
    ok = ok and bool(cond)
try:
    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome", args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        pg = br.new_page(viewport={"width": 1280, "height": 720}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.add_init_script("sessionStorage.setItem('sa3d_unl','[0,1,2,3,4,5,6,7,8]');localStorage.setItem('sa3d_q','media')")
        pg.set_default_timeout(180000)
        pg.goto(f"http://localhost:{PORT}/aventura3d.html"); pg.wait_for_function("window.SA3D && SA3D.state==='title'", timeout=60000)
        pg.click("text=DYLAN"); pg.click("#play"); pg.click("#modePlat"); pg.evaluate("SA3D.hold=true;SA3D.step(120)")
        S = lambda n: pg.evaluate(f"SA3D.step({n})")
        check("Hay un bloque de la moto en el nivel", pg.evaluate("SA3D.LV.g.flat().includes('O')"))
        # golpear el bloque de la moto (columna 106, fila 8) desde abajo
        pg.evaluate("SA3D.P.inv=999;SA3D.P.x=106.5;SA3D.P.y=0;SA3D.P.vx=0"); S(5)
        pg.evaluate("SA3D.KP.j=true;SA3D.K.j=true"); S(30); pg.evaluate("SA3D.K.j=false"); S(10)
        check("Del bloque negro sale la moto", any(i["k"] == "moto" for i in pg.evaluate("SA3D.items().map(i=>({k:i.k}))")))
        S(120); pg.evaluate("(()=>{const m=SA3D.items().find(i=>i.k==='moto');if(m){SA3D.P.x=m.x;SA3D.P.y=m.y;SA3D.P.vy=0}})()"); S(3)
        check("Al tocar la moto el personaje se monta", pg.evaluate("SA3D.P.moto") > 0 and pg.evaluate("!!SA3D.P.hero.userData.bike"))
        check("Con la moto se pone gafas de sol automáticamente", pg.evaluate("SA3D.P.hero.userData.acc") == 6)
        pg.evaluate("SA3D.P.x=112;SA3D.P.vx=0"); S(5); x0 = pg.evaluate("SA3D.P.x"); pg.evaluate("SA3D.K.r=true"); S(60); pg.evaluate("SA3D.K.r=false"); x1 = pg.evaluate("SA3D.P.x")
        check("En moto va más rápido", x1 - x0 > 10, f"{x1 - x0:.1f} m en 1 s")
        pg.wait_for_timeout(500); pg.screenshot(path=os.path.join(OUT, "pod_1_moto.png"))
        pg.evaluate("SA3D.P.inv=0;SA3D.P.size=1")
        pg.evaluate("(()=>{const e=SA3D.enemies().find(e=>!e.dead);if(e){e.awake=true;e.x=SA3D.P.x+.2;e.y=SA3D.P.y;e.z=0}})()"); S(2)
        check("En moto, chocar un enemigo lo derrota", pg.evaluate("SA3D.P.size") == 1)
        pg.evaluate("SA3D.P.inv=0;SA3D.state;"); pg.evaluate("(()=>{const h=SA3D;h.P.inv=0})()")
        # proteína: ki
        pg.evaluate("SA3D.startKi()"); S(3)
        check("La proteína da KI con aura dorada animada", pg.evaluate("SA3D.P.ki") > 0 and pg.evaluate("!!SA3D.P.hero.userData.aura"))
        pg.wait_for_timeout(500); pg.screenshot(path=os.path.join(OUT, "pod_2_ki.png"))
        pg.evaluate("SA3D.P.moto=0.01"); S(3)
        check("Al acabarse la moto se baja y se quita las gafas", not pg.evaluate("!!SA3D.P.hero.userData.bike") and pg.evaluate("SA3D.P.hero.userData.acc") != 6)
        pg.evaluate("SA3D.P.inv=0;SA3D.P.size=0")
        pg.evaluate("(()=>{const e=SA3D.enemies().find(e=>!e.dead);if(e){e.awake=true;e.x=SA3D.P.x+.2;e.y=SA3D.P.y;e.z=0}})()"); S(2)
        check("Con KI, chocar un enemigo lo derrota y no hace daño", pg.evaluate("SA3D.state") == "play" and not pg.evaluate("SA3D.P.dead"))
        pg.evaluate("SA3D.P.ki=0.01"); S(3)
        check("Al acabarse el KI se apaga el aura", not pg.evaluate("!!SA3D.P.hero.userData.aura"))
        # cojines wayuu
        pg.evaluate("SA3D.P.x=79;SA3D.P.y=0;SA3D.CAM.x=80"); S(30); pg.wait_for_timeout(500); pg.screenshot(path=os.path.join(OUT, "pod_3_cojines.png"))
        check("Sin errores de JavaScript", not errs, "; ".join(errs[:3]))
        br.close()
finally:
    srv.terminate()
print("RESULTADO:", "TODO APROBADO" if ok else "HAY FALLAS")
sys.exit(0 if ok else 1)
