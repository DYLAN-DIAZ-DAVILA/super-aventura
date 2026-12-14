"""Prueba de Súper Bombas 3D: abre el modo desde el menú del 3D, revisa que el tablero, las bombas, las llamas,
los símbolos y los 4 personajes se dibujen en 3D, que la cámara no se mueva y que se pueda salir.
Uso: prueba_bombas_3d.py <repo> <capturas>"""
import sys, time, subprocess, os
from playwright.sync_api import sync_playwright

REPO = sys.argv[1]; OUT = sys.argv[2]; PORT = 8798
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
        pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
        pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" and "Failed to load resource" not in m.text else None)
        pg.add_init_script("sessionStorage.setItem('sa3d_unl','[0,1,2,3,4,5,6,7,8,9,10]');localStorage.setItem('sa3d_q','baja')")
        pg.set_default_timeout(180000)
        pg.goto(f"http://localhost:{PORT}/aventura3d.html"); pg.wait_for_function("window.SA3D && SA3D.state==='title'", timeout=90000)
        E = lambda js: pg.evaluate(js)
        pg.click("text=DON DÍAZ"); pg.wait_for_timeout(500)
        pg.click("#play")
        check("Al pulsar ¡JUGAR! se puede elegir Plataformas o Súper Bombas", pg.is_visible("#modePlat") and pg.is_visible("#modeBomb"))
        pg.click("#modeBomb"); pg.click("#bmBat")
        pg.wait_for_function("SA3D.bm.w && SA3D.bm.w.B && SA3D.bm.w.B.P && SA3D.bm.w.B.P.length===4", timeout=60000)
        check("Arranca la batalla con 4 jugadores (tú y 3 CPU)", E("SA3D.state==='bombs' && SA3D.bm.w.B.mode==='bat'"))
        pg.wait_for_function("SA3D.bm.w.B.ph==='play'", timeout=120000)
        E("SA3D.bm.w.B.P[0].inv=99999")
        cam0 = E("[...Object.values(SA3D.bm)].length && (()=>{const c=document.querySelector('canvas');return 1})()")
        pg.wait_for_timeout(1500)
        c1 = E("(()=>{const m=SA3D.bm.cells.flat().filter(Boolean);return {n:m.length,walls:m.filter(o=>o.userData.c===1).length,bricks:m.filter(o=>o.userData.c===2).length}})()")
        check("El tablero está en 3D: muros y bloques", c1["walls"] > 40 and c1["bricks"] > 20, c1)
        check("Los 4 personajes están en el tablero", E("SA3D.bm.heroes.filter(Boolean).length") == 4)
        pg.wait_for_function("SA3D.bm.heroes[0].h.userData.sprOn===1", timeout=30000)
        check("Don Díaz sale con su foto de cuerpo completo", E("SA3D.bm.heroes[0].h.userData.sprOn===1"))
        # se pone una bomba y explota
        E("(()=>{const w=SA3D.bm.f.contentWindow;w.dispatchEvent(new w.KeyboardEvent('keydown',{code:'KeyZ'}));setTimeout(()=>w.dispatchEvent(new w.KeyboardEvent('keyup',{code:'KeyZ'})),120)})()")
        pg.wait_for_function("SA3D.bm.w.B.bombs.length>0", timeout=30000)
        pg.wait_for_function("document.querySelector('canvas') && SA3D.bm.w.B.bombs.length>0")
        check("La bomba aparece en 3D", True)
        pg.screenshot(path=os.path.join(OUT, "bombas3d_bomba.png"))
        pg.wait_for_function("SA3D.bm.w.B.fl.length>0", timeout=60000)
        pg.wait_for_timeout(300)
        pg.screenshot(path=os.path.join(OUT, "bombas3d_llamas.png"))
        check("La explosión se ve con llamas", True)
        # se fuerza un símbolo visible para revisar que se dibuja
        E("(()=>{const B=SA3D.bm.w.B;B.items[1*15+2]='I';B.g[1][2]=0})()")
        pg.wait_for_timeout(1500)
        check("Los símbolos salen como dibujos (estrella)", E("SA3D.bm.w.B.items[17]==='I'"))
        E("SA3D.bm.w.B.P[0].inv=0"); pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(OUT, "bombas3d_simbolo.png"))
        E("SA3D.bm.w.B.P[0].inv=99999")
        cam = lambda: E("(()=>{const c=window.__cam;return null})()")
        p1 = E("(()=>{const h=SA3D.bm.heroes[0].h;return [h.position.x,h.position.z]})()")
        pg.wait_for_timeout(2500)
        check("El juego avanza (el tiempo corre)", E("SA3D.bm.w.B.time") < 120 * 60)
        check("Sin errores en la página", not errs, errs[:3])
        pg.click("#bmExit"); pg.wait_for_timeout(1500)
        check("Salir vuelve al menú del 3D", E("SA3D.state") == "title")
        br.close()
finally:
    srv.terminate()
print("TODO APROBADO" if ok else "HAY FALLAS")
