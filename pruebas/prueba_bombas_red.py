"""Superbombas en sala (2D): dos pestañas juegan en red sin congelarse y vuelven juntas a la sala.

Usa una sala local de prueba (BroadcastChannel), sin internet.
Uso: python pruebas/prueba_bombas_red.py
"""
import sys, time, subprocess, pathlib
from playwright.sync_api import sync_playwright

RAIZ = pathlib.Path(__file__).resolve().parent.parent
PORT = 8795
ok_total = True
def check(nombre, cond, extra=""):
    global ok_total
    ok_total &= bool(cond)
    print(("OK   " if cond else "FALLA"), nombre, extra)

srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT)], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
try:
    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome")
        ctx = br.new_context(viewport={"width": 900, "height": 600})
        errs = []
        def abrir(nombre):
            pg = ctx.new_page()
            pg.on("pageerror", lambda e: errs.append(nombre + ": " + str(e)))
            pg.on("console", lambda m: m.type == "error" and "Error en el juego" in m.text and errs.append(nombre + ": " + m.text))
            pg.goto(f"http://localhost:{PORT}/index.html?2d")
            pg.wait_for_function("window.__game", timeout=60000)
            return pg
        A, Bp = abrir("anfitrión"), abrir("invitado")
        A.evaluate("__game.setSel(3);__game.testRooms();__game.game='bat'")
        Bp.evaluate("__game.setSel(4);__game.testRooms();__game.game='bat'")
        A.evaluate("__game.join('prueba1',true)"); Bp.evaluate("__game.join('prueba1',false)")
        A.wait_for_timeout(800)
        A.evaluate("__game.set('lobby')"); Bp.evaluate("__game.set('lobby')")
        A.wait_for_function("__game.room.peers().length===2 && __game.room.peers().some(q=>!q.isMe&&q.presence.g&&q.presence.g.rd)", timeout=15000)
        check("los dos se ven en la sala con estado LISTO", True)

        def iniciar():
            A.keyboard.press("Enter")
            A.wait_for_function("__game.state==='bomb' && __game.B.net==='host'", timeout=20000)
            Bp.wait_for_function("__game.state==='bomb' && __game.B.net==='guest'", timeout=20000)
        A.click("canvas") if A.locator("canvas").count() else None
        iniciar()
        check("la batalla arranca en las dos pestañas", True)
        Bp.wait_for_function("__game.B.P.length===4", timeout=15000)
        nombres = Bp.evaluate("__game.B.P.map(q=>q.i)")
        check("el invitado ve a los 4 jugadores", len(nombres) == 4, str(nombres))
        A.wait_for_function("__game.B.ph==='play'", timeout=30000)
        # el anfitrión presiona ENTER y P en plena partida: ya no se pausa para todos
        A.keyboard.press("Enter"); A.keyboard.press("p")
        A.wait_for_timeout(300)
        check("ENTER/P no congelan la partida en red", not A.evaluate("__game.B.pause"))
        t0 = A.evaluate("__game.B.t"); A.wait_for_timeout(1500); t1 = A.evaluate("__game.B.t")
        check("el juego del anfitrión sigue avanzando", t1 > t0, f"{t0}->{t1}")
        q0 = Bp.evaluate("__game.net.lastSeq"); Bp.wait_for_timeout(1500); q1 = Bp.evaluate("__game.net.lastSeq")
        check("el invitado recibe la partida en vivo", q1 > q0, f"{q0}->{q1}")
        # el invitado se mueve y pone una bomba; el anfitrión lo ve
        x0 = A.evaluate("(()=>{const q=__game.B.P.find(q=>q.net);return q?q.x+','+q.y:''})()")
        Bp.keyboard.down("ArrowLeft"); Bp.keyboard.down("ArrowUp"); Bp.wait_for_timeout(1500); Bp.keyboard.up("ArrowLeft"); Bp.keyboard.up("ArrowUp")
        A.wait_for_timeout(600)
        x1 = A.evaluate("(()=>{const q=__game.B.P.find(q=>q.net);return q?q.x+','+q.y:''})()")
        check("el anfitrión ve moverse al invitado", x0 != x1 or not A.evaluate("__game.B.P.find(q=>q.net).alive"), f"{x0} -> {x1}")
        # el anfitrión sale con el botón Juegos: el invitado vuelve a la sala (antes quedaba congelado)
        A.evaluate("document.getElementById('menu').click()")
        Bp.wait_for_function("__game.state==='lobby'", timeout=15000)
        check("si el anfitrión sale, el invitado vuelve a la sala", True)
        # nueva batalla desde la sala: el aviso viejo de 'fin' no saca al invitado
        A.evaluate("__game.set('lobby')")
        A.wait_for_timeout(500)
        iniciar()
        Bp.wait_for_timeout(2500)
        check("segunda batalla: el invitado sigue dentro", Bp.evaluate("__game.state") == "bomb")
        # fin del campeonato: los dos vuelven a la sala juntos
        A.evaluate("(()=>{const B=__game.B;B.ph='champ';B.pt=0;B.winner={i:B.P[0].i}})()")
        A.wait_for_timeout(300); A.keyboard.press("Enter")
        A.wait_for_function("__game.state==='lobby'", timeout=10000)
        Bp.wait_for_function("__game.state==='lobby'", timeout=15000)
        check("al terminar el campeonato ambos vuelven a la sala", True)
        # tercera batalla también arranca
        iniciar()
        check("después de volver a la sala se puede jugar otra vez", True)
        check("sin errores de JavaScript", not errs, str(errs[:3]))
        br.close()
finally:
    srv.terminate()
print("RESULTADO:", "TODO BIEN" if ok_total else "HAY FALLAS")
sys.exit(0 if ok_total else 1)
