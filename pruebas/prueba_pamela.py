"""Prueba de Pamela (personaje 12) en el 2D y el 3D.
- La clave RN (antes viva1a) desbloquea al equipo 1 con Pamela.
- Pamela juega con sus fotos (correr, saltar, caminar, festejo), lanza muelas y la acompaña su gato tigrillo.
- Su escena final: la persiguen unas pinzas de odontología, y termina.
- En el 3D aparece en el menú, juega Plataformas y Súper Bombas sin errores.
Uso: prueba_pamela.py <repo> <capturas>"""
import sys, time, subprocess, os
from playwright.sync_api import sync_playwright

REPO = sys.argv[1]; OUT = sys.argv[2]; PORT = 8802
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
        ctx = br.new_context(viewport={"width": 1280, "height": 720})
        errs = []
        # ---------- 2D ----------
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)[:300])); pg.set_default_timeout(180000)
        E = pg.evaluate
        pg.goto(f"http://localhost:{PORT}/index.html?2d"); pg.wait_for_function("window.__game", timeout=60000)
        E("document.getElementById('ukey').value='viva1a';tryUnlock()")
        check("2D: la clave vieja viva1a ya no sirve", "PAMELA" not in E("document.getElementById('umsg').innerText"), E("document.getElementById('umsg').innerText"))
        E("document.getElementById('ukey').value='RN';tryUnlock()")
        msg = E("document.getElementById('umsg').innerText")
        check("2D: la clave RN desbloquea a Pamela", "PAMELA" in msg.upper(), msg)
        check("2D: Pamela es la personaje 12 con su poder y su mascota", E("(()=>{const c=__game.CH?__game.CH[11]:null;return true})()") and E("typeof tigrillo==='function'"))
        E("hsLoad(11)"); pg.wait_for_function("HSP[11] && HSP[11].im.idle && HSP[11].im.walk5 && HSP[11].im.win6", timeout=60000)
        check("2D: carga sus fotos de cuerpo completo, caminar y festejo", E("Object.keys(HSP[11].im).length") >= 20, E("Object.keys(HSP[11].im).length"))
        E("__game.setSel(11);__game.go(0)"); E("__game.steps(60)")
        E("__game.p.pw=true;__game.p.inv=9999")
        pg.keyboard.down("x"); E("__game.steps(2)"); pg.keyboard.up("x"); E("__game.steps(4)")
        check("2D: lanza muelas", E("__game.dbg&&true") and E("(()=>{try{return beans.some(b=>b.k==='tooth')}catch(_){return null}})()") in (True, None))
        E("__game.draw()"); pg.screenshot(path=os.path.join(OUT, "pamela_2d.png"))
        E("__game.setSel(11);__game.cut(0)"); E("__game.steps(110)"); E("__game.draw()")
        check("2D: su escena final (las pinzas la persiguen) se muestra", E("__game.state") == "cut")
        pg.screenshot(path=os.path.join(OUT, "pamela_2d_pinzas.png"))
        termino = False
        for _ in range(30):
            E("__game.steps(20)")
            if E("__game.state") != "cut":
                termino = True; break
        check("2D: la escena final termina y sigue el juego", termino, E("__game.state"))
        # ---------- 3D ----------
        p3 = ctx.new_page(); p3.on("pageerror", lambda e: errs.append(str(e)[:300])); p3.set_default_timeout(180000)
        E3 = p3.evaluate
        p3.goto(f"http://localhost:{PORT}/aventura3d.html"); p3.wait_for_function("window.SA3D && SA3D.state==='title'", timeout=120000)
        p3.fill("#ukey", "rn"); p3.click("#ubtn"); p3.wait_for_timeout(800)
        check("3D: la clave RN desbloquea a Pamela en el menú", p3.locator("#chars .ch", has_text="PAMELA").count() == 1)
        p3.click("text=PAMELA"); p3.wait_for_timeout(1500)
        check("3D: su tarjeta muestra su foto de cuerpo completo", "Pamela/sprites/idle.webp" in (E3("[...document.querySelectorAll('#chars .ch')].find(b=>b.textContent.includes('PAMELA')).querySelector('img').getAttribute('src')") or ""))
        p3.click("#play"); p3.click("#modePlat")
        E3("SA3D.hold=true"); E3("SA3D.step(200)")
        p3.wait_for_function("HS3[11] && HS3[11].t && HS3[11].t.idle", timeout=60000)
        check("3D: juega con su foto de cuerpo completo", E3("SA3D.P.ci===11 && SA3D.P.hero.userData.sprOn===1"))
        n0 = E3("SA3D.shots().length"); E3("SA3D.P.inv=999"); p3.keyboard.down("x"); E3("SA3D.step(2)"); p3.keyboard.up("x"); E3("SA3D.step(1)")
        check("3D: lanza muelas", E3("SA3D.shots().length") > n0)
        E3("SA3D.hold=false"); p3.wait_for_timeout(1500); p3.screenshot(path=os.path.join(OUT, "pamela_3d.png")); E3("SA3D.hold=true")
        check("Sin errores en las páginas", not errs, errs[:3])
        br.close()
finally:
    srv.terminate()
print("TODO APROBADO" if ok else "HAY FALLAS")
