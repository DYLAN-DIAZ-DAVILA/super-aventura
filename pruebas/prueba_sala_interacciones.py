"""Sala con dos jugadores en el 2D y en el 3D (sin internet, sala local de prueba):
mascotas, bailes, chat, estado LISTO, personaje elegido en vivo, TOP de todos los mundos y la perrita de Cris.
Uso: python pruebas/prueba_sala_interacciones.py [carpeta-capturas]"""
import sys, time, subprocess, pathlib, os
from playwright.sync_api import sync_playwright

RAIZ = pathlib.Path(__file__).resolve().parent.parent
OUT = sys.argv[1] if len(sys.argv) > 1 else None
PORT = 8796
ok = True
def check(n, c, extra=""):
    global ok
    ok &= bool(c); print(("OK   " if c else "FALLA"), n, ("[" + str(extra) + "]") if extra != "" else "")
def esperar(pg, cond, seg=20):
    for _ in range(seg * 4):
        if pg.evaluate(cond): return True
        pg.wait_for_timeout(250)
    return False
def foto(pg, n):
    if OUT: pg.screenshot(path=os.path.join(OUT, n))

srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT)], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
try:
    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome", args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--autoplay-policy=no-user-gesture-required"])
        # ---------------- 2D ----------------
        ctx = br.new_context(viewport={"width": 1000, "height": 620}); errs = []
        def abrir2(nombre):
            pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append("2D " + nombre + ": " + str(e)))
            pg.on("console", lambda m: m.type == "error" and "Failed to load resource" not in m.text and errs.append("2D " + nombre + ": " + m.text))
            pg.goto(f"http://localhost:{PORT}/index.html?2d"); pg.wait_for_function("window.__game", timeout=60000); return pg
        A, B = abrir2("A"), abrir2("B")
        A.evaluate("__game.setSel(9);__game.testRooms();__game.set('title')"); B.evaluate("__game.setSel(7);__game.testRooms();__game.set('title')")
        A.evaluate("__game.join('sala2d',true)"); B.evaluate("__game.join('sala2d',false)")
        check("2D: los dos se ven en la sala", esperar(B, "__game.room.peers().length===2"))
        A.evaluate("__game.set('lobby');__game.setSel(9)"); B.evaluate("__game.set('lobby');__game.setSel(7)")
        check("2D: B ve que A eligió a Cris", esperar(B, "__game.room.peers().some(q=>!q.isMe&&q.presence.g&&q.presence.g.c===9)"))
        A.evaluate("__game.setSel(3)")
        check("2D: el cambio de personaje se ve en vivo", esperar(B, "__game.room.peers().some(q=>!q.isMe&&q.presence.g&&q.presence.g.c===3)"))
        A.evaluate("__game.setSel(9)")
        check("2D: estado LISTO visible para el otro", esperar(B, "__game.room.peers().some(q=>!q.isMe&&q.presence.g&&q.presence.g.rd===1)"))
        A.keyboard.press("e")
        check("2D: el baile de A se ve en la sala", esperar(B, "__game.room.peers().some(q=>!q.isMe&&q.presence.g&&q.presence.g.dn===1)"))
        A.evaluate("document.getElementById('room').hidden=false"); A.fill("#chatIn", "Hola equipo"); A.press("#chatIn", "Enter")
        check("2D: el chat llega al otro jugador", esperar(B, "__game.chat.log.some(m=>m.t==='Hola equipo'&&!m.me)"))
        check("2D: el mensaje aparece en el panel del chat", "Hola equipo" in B.evaluate("document.getElementById('chatLog').textContent"))
        B.wait_for_timeout(400); foto(B, "sala2d_espera.png")
        A.evaluate("__game.score=4321")
        check("2D: TOP ordena por puntaje", esperar(B, "(r=>r.length===2&&r[0].sc===4321&&!r[0].me)(__game.topRows())"))
        check("2D: TOP en la lista de la sala", esperar(B, "document.getElementById('topList').textContent.includes('4321')"))
        A.evaluate("__game.go(0)"); B.evaluate("__game.go(0)")
        check("2D: en el nivel se ve la mascota del compañero (perrita de Cris)", esperar(B, "__game.gpets.size>=1", 20))
        A.evaluate("__game.chatSend('¡Vamos!')"); B.wait_for_timeout(1500); foto(B, "sala2d_nivel.png")
        check("2D: sin errores", not errs, errs[:3])
        ctx.close()
        # ---------------- 3D ----------------
        ctx = br.new_context(viewport={"width": 1100, "height": 650}); errs = []
        ctx.add_init_script("localStorage.setItem('sa3d_q','baja');sessionStorage.setItem('sa3d_unl','[0,1,2,3,4,5,6,7,8,9,10]');")
        def abrir3(nombre):
            pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append("3D " + nombre + ": " + str(e)))
            pg.on("console", lambda m: m.type == "error" and "Failed to load resource" not in m.text and errs.append("3D " + nombre + ": " + m.text))
            pg.set_default_timeout(120000)
            pg.goto(f"http://localhost:{PORT}/aventura3d.html"); pg.wait_for_function("window.SA3D && SA3D.state==='title'", timeout=90000)
            pg.evaluate(f"(()=>{{const n=document.getElementById('nick');n.value='{nombre}';n.dispatchEvent(new Event('input'))}})()")
            pg.evaluate("SA3D.testRooms()"); return pg
        A, B = abrir3("Ana"), abrir3("Beto")
        A.click("text=CRIS"); B.click("text=DAVID")
        A.evaluate("SA3D.join('sala3d')"); B.evaluate("SA3D.join('sala3d')")
        check("3D: los dos están en la sala", esperar(A, "SA3D.room&&SA3D.room.peers().length===2") and esperar(B, "SA3D.room&&SA3D.room.peers().length===2"))
        check("3D: B ve en vivo que A eligió a Cris", esperar(B, "SA3D.room.peers().some(q=>!q.isMe&&q.presence.g&&q.presence.g.c===9)"))
        A.click("#salaBtn"); A.click("#readyBtn")
        check("3D: estado LISTO visible para el otro", esperar(B, "SA3D.room.peers().some(q=>!q.isMe&&q.presence.g&&q.presence.g.rd===1)"))
        B.click("#salaBtn")
        check("3D: la lista muestra personaje, mascota y LISTO", esperar(B, "document.getElementById('plist').textContent.includes('Perrita negra')&&document.getElementById('plist').textContent.includes('LISTO')"), B.inner_text("#plist").replace("\n", " | "))
        A.fill("#chatIn", "Hola desde el 3D"); A.press("#chatIn", "Enter")
        check("3D: el chat llega al otro jugador", esperar(B, "SA3D.chat.log.some(m=>m.t==='Hola desde el 3D'&&!m.me)"))
        A.evaluate("SA3D.score=777")
        check("3D: TOP global ordena por puntaje", esperar(B, "(r=>r.length===2&&r[0].sc===777)(SA3D.topRows())"))
        foto(B, "sala3d_panel.png")
        A.click("#salaClose"); B.click("#salaClose")
        A.click("#play"); A.click("#modePlat"); B.click("#play"); B.click("#modePlat")
        check("3D: cada uno ve al compañero en el nivel", esperar(A, "SA3D.GH.size===1", 60) and esperar(B, "SA3D.GH.size===1", 60))
        check("3D: B ve la perrita negra de Cris junto a A", esperar(B, "[...SA3D.GH.values()][0].pet&&[...SA3D.GH.values()][0].pet.c===9&&[...SA3D.GH.values()][0].pet.m.visible", 30))
        check("3D: A ve el shih tzu de David junto a B", esperar(A, "[...SA3D.GH.values()][0].pet&&[...SA3D.GH.values()][0].pet.c===7", 30))
        check("3D: mi propia mascota (perrita) se ve", esperar(A, "SA3D.pet().vis===true&&SA3D.pet().ci===9", 20), A.evaluate("JSON.stringify(SA3D.pet())"))
        A.evaluate("SA3D.P.dance=2")
        check("3D: el baile de A le llega a B", esperar(B, "SA3D.room.peers().some(q=>!q.isMe&&q.presence.g&&q.presence.g.dn===1)", 20))
        A.evaluate("SA3D.chatSend('¡Bailemos!')")
        check("3D: la burbuja de chat aparece sobre el compañero", esperar(B, "SA3D.chat.bub.size>=1", 20))
        check("3D: el mensaje se ve en pantalla", esperar(B, "document.getElementById('chatOv').textContent.includes('Bailemos')", 20))
        B.wait_for_timeout(600); foto(B, "sala3d_nivel.png")
        check("3D: sin errores", not errs, errs[:3])
        br.close()
finally:
    srv.terminate()
print("RESULTADO:", "TODO BIEN" if ok else "HAY FALLAS")
sys.exit(0 if ok else 1)
