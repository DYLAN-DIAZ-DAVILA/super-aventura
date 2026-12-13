"""Prueba del 2D con los personajes nuevos: clave fonchis, Cris (cama, sándwiches y batidos, escena de dormir)
y Don Díaz (pistola y escena del carro de la mafia). Uso: prueba_nuevos_2d.py <repo> <capturas>"""
import sys, time, subprocess, os
from playwright.sync_api import sync_playwright

REPO = sys.argv[1]; OUT = sys.argv[2]; PORT = 8791
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT)], cwd=REPO, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
ok = True
def check(name, cond, extra=""):
    global ok
    print(("APROBADO " if cond else "REPROBADO") + " - " + name + (("  [" + str(extra) + "]") if extra != "" else ""))
    ok = ok and bool(cond)
try:
    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome")
        pg = br.new_page(viewport={"width": 1152, "height": 672}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e) + " @ " + str(e.stack)[:300]))
        pg.goto(f"http://localhost:{PORT}/index.html?2d"); pg.wait_for_function("window.__game", timeout=60000)
        pg.wait_for_timeout(1500)
        E = lambda js: pg.evaluate(js)
        foto = lambda n: pg.screenshot(path=os.path.join(OUT, n))

        # clave fonchis
        E("document.getElementById('ukey').value='fonchis';tryUnlock()")
        msg = E("document.getElementById('umsg').innerText")
        check("La clave fonchis desbloquea a Cris y a Don Díaz en el 2D", "CRIS" in msg and "DON" in msg, msg)

        # Cris: empieza dormido en la cama y se levanta
        E("__game.setSel(9);__game.go(0)"); E("__game.steps(10)")
        check("Cris empieza el nivel dormido en su cama", E("__game.p.sleep>0 && __game.p.bedX!=null"))
        pg.wait_for_timeout(400); foto("n2d_cris_cama.png")
        E("__game.steps(130)")
        check("Después se levanta a jugar", E("__game.p.sleep===0 && __game.state==='play'"))
        E("__game.p.pw=true;__game.p.inv=9999")
        for _ in range(4):
            pg.keyboard.down("x"); E("__game.steps(2)"); pg.keyboard.up("x"); E("__game.steps(12)")
        pg.wait_for_timeout(200); foto("n2d_cris_lanza.png")

        # Don Díaz: saca la pistola
        E("__game.setSel(10);__game.go(0);__game.p.pw=true;__game.p.inv=9999"); E("__game.steps(20)")
        check("Don Díaz no duerme en la cama", E("__game.p.sleep===0 && __game.p.bedX==null"))
        pg.keyboard.down("x"); E("__game.steps(2)"); pg.keyboard.up("x")
        check("Al disparar saca la pistola", E("__game.p.gunT>0"))
        pg.wait_for_timeout(100); foto("n2d_don_pistola.png")

        # escenas al pasar el mundo
        for (n, nom, marcas) in [(9, "cris", [(60, "camina"), (150, "duerme")]), (10, "don", [(70, "carro"), (150, "dispara"), (230, "rivales")])]:
            E(f"__game.setSel({n});__game.cut(0)")
            hecho = 0
            for (t, etq) in marcas:
                E(f"__game.steps({t - hecho})"); hecho = t
                pg.wait_for_timeout(150); foto(f"n2d_{nom}_escena_{etq}.png")
            check(f"La escena final de {nom} se está mostrando", E("__game.state") == "cut")
            E("__game.steps(400)")
            check(f"La escena final de {nom} termina y sigue el juego", E("__game.state") != "cut", E("__game.state"))
        check("Sin errores en la página", not errs, errs[:3])
        br.close()
finally:
    srv.terminate()
print("RESULTADO:", "TODO APROBADO" if ok else "HAY FALLAS")
sys.exit(0 if ok else 1)
