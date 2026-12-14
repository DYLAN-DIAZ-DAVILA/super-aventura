"""Prueba de los controles del 3D en un celular simulado: botones ◀ ▼ ▶, agacharse, correr con LANZAR,
objetos que caen en curva, bailes, nubes que se mueven y ajustes de sonido. Uso: prueba_controles_3d.py <repo> <capturas>"""
import sys, time, subprocess, os
from playwright.sync_api import sync_playwright

REPO = sys.argv[1]; OUT = sys.argv[2]; PORT = 8772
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
        ctx = br.new_context(**p.devices["Pixel 7"]); pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.add_init_script("sessionStorage.setItem('sa3d_unl','[0,1,2,3,4,5,6,7,8]');localStorage.setItem('sa3d_q','baja')")
        pg.set_default_timeout(120000)
        pg.goto(f"http://localhost:{PORT}/aventura3d.html"); pg.wait_for_function("window.SA3D && SA3D.state==='title'", timeout=60000)
        check("No se escoge nivel: los mundos se pasan en orden", not pg.is_visible("#lvls"))
        pg.click("#optBtn"); pg.wait_for_selector("#opts:not([hidden])")
        check("Opciones: 5 volúmenes (general, música, efectos, acciones, interfaz)", pg.locator("#sndrow input[type=range]").count() == 5)
        pg.locator("#sndrow input").nth(1).fill("40"); pg.click("#optClose")
        check("El volumen de la música se guarda (compartido con el 2D)", pg.evaluate("JSON.parse(localStorage.getItem('sa_vol')).m") == 40)
        pg.tap("text=FONCHIS"); pg.wait_for_function("SA3D.P.dance>0", timeout=20000)
        check("Al elegir el personaje hace su baile", pg.evaluate("SA3D.P.dance") > 0)
        pg.wait_for_timeout(600); pg.screenshot(path=os.path.join(OUT, "ctl_1_baile.png"))
        c0 = pg.evaluate("SA3D.cloudX"); c1 = c0
        for _ in range(30):  # las nubes van en vaivén: cerca del extremo se mueven despacio
            pg.wait_for_timeout(500); c1 = pg.evaluate("SA3D.cloudX")
            if c0 is not None and abs(c1 - c0) > .05: break
        check("Las nubes se mueven", c0 is not None and abs(c1 - c0) > .05, f"{c0} -> {c1}")
        pg.tap("#play"); pg.tap("#modePlat"); pg.wait_for_function("SA3D.state==='play'", timeout=60000)
        pg.evaluate("SA3D.hold=true;SA3D.P.inv=999")
        check("En el celular está la palanca táctil", pg.is_visible("#joy") and not pg.is_visible("#dpad"))
        cdp = ctx.new_cdp_session(pg)
        x0 = pg.evaluate("SA3D.P.x")
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": 90, "y": 700, "id": 1}]})
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": 160, "y": 700, "id": 1}]})
        pg.wait_for_timeout(700); pg.evaluate("SA3D.step(60)")
        x1 = pg.evaluate("SA3D.P.x")
        check("Palanca a la derecha: camina a la derecha", x1 - x0 > 3, f"{x1 - x0:.1f} m")
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": 20, "y": 700, "id": 1}]})
        pg.wait_for_timeout(700); pg.evaluate("SA3D.step(60)")
        x2 = pg.evaluate("SA3D.P.x")
        check("Palanca a la izquierda: cambia de dirección", x2 < x1 - 2, f"{x1:.1f} -> {x2:.1f}")
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": 90, "y": 770, "id": 1}]})
        pg.wait_for_timeout(700); pg.evaluate("SA3D.step(10)")
        hc = pg.evaluate("SA3D.P.h")
        check("Palanca hacia abajo: se agacha", hc < 1.3, f"altura {hc:.2f}")
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        pg.evaluate("SA3D.step(30)")
        check("Al soltar se queda quieto y de pie", abs(pg.evaluate("SA3D.P.vx")) < .5 and pg.evaluate("SA3D.P.h") > 1.6)
        # correr con LANZAR sostenido
        pg.evaluate("SA3D.P.x=8.5;SA3D.P.vx=0;SA3D.step(5)")
        xa = pg.evaluate("SA3D.P.x"); pg.evaluate("SA3D.K.r=true;SA3D.step(60)"); xb = pg.evaluate("SA3D.P.x")
        pg.evaluate("SA3D.K.t=true;SA3D.step(60)"); xc = pg.evaluate("SA3D.P.x"); pg.evaluate("SA3D.K.r=false;SA3D.K.t=false;SA3D.step(40)")
        check("Mantener LANZAR también hace correr", (xc - xb) > (xb - xa) * 1.3, f"camina {xb - xa:.1f} m/s, con LANZAR {xc - xb:.1f} m/s")
        # agacharse
        h0 = pg.evaluate("SA3D.P.h"); pg.evaluate("SA3D.K.b=true;SA3D.step(10)"); h1 = pg.evaluate("SA3D.P.h"); pg.screenshot(path=os.path.join(OUT, "ctl_2_agachado.png"))
        pg.evaluate("SA3D.K.b=false;SA3D.step(10)"); h2 = pg.evaluate("SA3D.P.h")
        check("Con ▼ se agacha y al soltar se levanta", h1 < h0 - .4 and abs(h2 - h0) < .01, f"{h0:.2f} -> {h1:.2f} -> {h2:.2f}")
        # lanzar: el objeto sube un poco y cae en curva al piso
        pg.evaluate("SA3D.P.x=8.5;SA3D.P.vx=0;SA3D.step(5);SA3D.KP.t=true;SA3D.step(1)")
        tray = pg.evaluate("(()=>{const s=SA3D.shots()[0];if(!s)return null;const y0=s.y,x0=s.x;let ymax=y0,land=null;for(let i=0;i<80;i++){SA3D.step(1);const t=SA3D.shots()[0];if(!t)break;ymax=Math.max(ymax,t.y);if(land===null&&t.y<0.35)land=t.x-x0}return{y0,ymax,land}})()")
        check("El objeto lanzado hace una curva y cae al piso", tray and tray["ymax"] > tray["y0"] + .4 and tray["land"] is not None and 2 < tray["land"] < 8, tray)
        # bailar con el botón 💃
        pg.tap("#bD"); pg.evaluate("SA3D.step(2)")
        check("El botón 💃 hace bailar", pg.evaluate("SA3D.P.dance") > 0)
        check("Sin errores de JavaScript", not errs, "; ".join(errs[:3]))
        br.close()
finally:
    srv.terminate()
print("RESULTADO:", "TODO APROBADO" if ok else "HAY FALLAS")
sys.exit(0 if ok else 1)
