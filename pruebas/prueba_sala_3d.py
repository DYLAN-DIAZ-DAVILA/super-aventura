"""Prueba de los equipos y de las salas del 3D: dos jugadores entran a la misma sala, cada uno ve al otro
en el nivel y el micrófono llega al compañero. Necesita internet (servidor público de salas).
Uso: prueba_sala_3d.py <repo> <capturas>"""
import sys, time, subprocess, os
from playwright.sync_api import sync_playwright

REPO = sys.argv[1]; OUT = sys.argv[2]; PORT = 8769
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT)], cwd=REPO, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
URL = f"http://localhost:{PORT}/aventura3d.html"
ok = True
def check(name, cond, extra=""):
    global ok
    print(("APROBADO " if cond else "REPROBADO") + " - " + name + (("  [" + str(extra) + "]") if extra != "" else ""))
    ok = ok and bool(cond)
def pagina(br, unl, nombre):
    ctx = br.new_context(viewport={"width": 1100, "height": 650}, permissions=["microphone"])
    pg = ctx.new_page(); pg.errs = []
    pg.on("pageerror", lambda e: pg.errs.append(str(e)))
    pg.add_init_script("localStorage.setItem('sa3d_q','baja');localStorage.setItem('sa_nick','" + nombre + "');" + ("sessionStorage.setItem('sa3d_unl','" + unl + "');" if unl else ""))
    pg.set_default_timeout(120000)
    return pg
def esperar(pg, cond, seg=40):
    for _ in range(seg * 2):
        if pg.evaluate(cond): return True
        pg.wait_for_timeout(500)
    return False
try:
    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome", headless=True, args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required"])
        # 1) sin clave: solo se ven los equipos con candado y ningún personaje
        pg = pagina(br, None, "Ana")
        pg.goto(URL); pg.wait_for_function("window.SA3D && SA3D.state==='title'", timeout=60000); pg.wait_for_timeout(800)
        n_eq = pg.locator("#chars .ch.team").count(); n_pj = pg.locator("#chars .ch:not(.team)").count()
        check("Sin clave se ven los 2 equipos con candado y ningún personaje", n_eq == 2 and n_pj == 0, f"equipos={n_eq} personajes={n_pj}")
        check("Sin clave no aparece ningún muñeco en el menú", pg.evaluate("SA3D.P.hero.visible") is False)
        pg.screenshot(path=os.path.join(OUT, "sala_1_equipos.png"))
        pg.context.close()
        # 2) con la clave de un solo personaje (WILLIAM): aparece él y los equipos siguen con candado
        pg = pagina(br, "[6]", "Ana")
        pg.goto(URL); pg.wait_for_function("window.SA3D && SA3D.state==='title'", timeout=60000); pg.wait_for_timeout(800)
        nombres = pg.locator("#chars .ch:not(.team) b").all_inner_texts()
        check("Con su clave aparece el personaje y su muñeco", nombres == ["WILLIAM"] and pg.evaluate("SA3D.P.hero.visible") is True, nombres)
        pg.context.close()
        # 3) sala con dos jugadores
        A = pagina(br, "[0,1,2,3,4,5,6,7,8]", "Ana"); B = pagina(br, "[0,1,2,3,4,5,6,7,8]", "Beto")
        A.goto(URL); A.wait_for_function("window.SA3D && SA3D.state==='title'", timeout=60000)
        A.click("text=DYLAN"); A.click("#salaBtn")
        check("El botón Sala abre el panel", A.is_visible("#sala"))
        listo = esperar(A, "!document.getElementById('mkRoom').disabled", 30)
        check("Se conecta con el servidor de salas", listo, A.inner_text("#rstat"))
        A.click("#mkRoom")
        check("Se crea la sala", esperar(A, "!!SA3D.room", 30), A.inner_text("#rstat"))
        code = A.inner_text("#codeBig")
        link = A.input_value("#invLink")
        check("La invitación trae el enlace del 3D con el código", "aventura3d.html#" + code in link, link)
        A.screenshot(path=os.path.join(OUT, "sala_2_panel.png"))
        A.click("#salaClose"); A.click("#play"); A.click("#modePlat")
        B.goto(URL + "#" + code, wait_until="domcontentloaded"); B.wait_for_function("window.SA3D && SA3D.state==='title'", timeout=60000)
        check("Con el enlace, el compañero entra solo a la sala", esperar(B, "!!SA3D.room", 30), B.inner_text("#rstat"))
        B.click("#salaClose"); B.click("text=ADRIANA"); B.click("#play"); B.click("#modePlat")
        check("Los dos se ven en la lista de jugadores", esperar(A, "document.querySelectorAll('#plist li').length===2", 30) and esperar(B, "document.querySelectorAll('#plist li').length===2", 30), A.inner_text("#plist").replace("\n", " | "))
        vio_a = esperar(A, "SA3D.ghosts().size===1 && [...SA3D.ghosts().values()][0].h.userData.ci===0", 40)
        vio_b = esperar(B, "SA3D.ghosts().size===1 && [...SA3D.ghosts().values()][0].h.userData.ci===4", 40)
        check("Cada uno ve al compañero con su personaje en el nivel", vio_a and vio_b, "; ".join((A.errs + B.errs)[:3]))
        if not (vio_a and vio_b): raise SystemExit(1)
        # B camina: A lo ve moverse
        x0 = A.evaluate("[...SA3D.ghosts().values()][0].x")
        esperar(B, "SA3D.state==='play'", 30); B.evaluate("SA3D.P.inv=999;SA3D.K.r=true"); B.wait_for_timeout(4000); B.evaluate("SA3D.K.r=false")
        movio = esperar(A, f"[...SA3D.ghosts().values()][0].x > {x0}+2", 20)
        check("Cuando el compañero camina, se ve moverse", movio, f"{x0:.1f} -> {A.evaluate('[...SA3D.ghosts().values()][0].x'):.1f}")
        A.wait_for_timeout(1000); A.screenshot(path=os.path.join(OUT, "sala_3_companero.png"))
        # micrófono: A lo enciende y a B le llega la voz (llamada directa o respaldo)
        A.click("#micFab")
        check("El botón 🎙️ del juego enciende el micrófono", esperar(A, "SA3D.VOX.on", 15))
        llega = esperar(B, "Object.keys(SA3D.VOX.talk).length>0 || [...window.RTC.ok].length>0", 40)
        check("La voz llega al compañero", llega, B.evaluate("({talk:Object.keys(SA3D.VOX.talk),rtc:[...window.RTC.ok]})"))
        check("El compañero ve el 🎤 de quien tiene el micrófono", esperar(B, "document.getElementById('plist').textContent.includes('🎤')||document.getElementById('plist').textContent.includes('🔊')", 20), B.inner_text("#plist").replace("\n", " | "))
        B.wait_for_timeout(800); B.screenshot(path=os.path.join(OUT, "sala_4_voz.png"))
        A.click("#micFab")
        check("Se puede apagar el micrófono", esperar(A, "!SA3D.VOX.on", 10))
        errs = A.errs + B.errs
        check("Sin errores de JavaScript", not errs, "; ".join(errs[:3]))
        br.close()
finally:
    srv.terminate()
print("RESULTADO:", "TODO APROBADO" if ok else "HAY FALLAS")
sys.exit(0 if ok else 1)
