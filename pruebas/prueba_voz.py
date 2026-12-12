"""Prueba de la voz en sala: 3 jugadores en Chrome con micrófono simulado.
A crea la sala y habla. B entra (llamada directa). C entra sin WebRTC (debe recibir por el respaldo)."""
import sys, time, subprocess, os
from playwright.sync_api import sync_playwright

REPO = sys.argv[1]
PORT = 8765
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT)], cwd=REPO,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
URL = f"http://localhost:{PORT}/index.html?2d"
ARGS = ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream",
        "--autoplay-policy=no-user-gesture-required"]
ok = True
def check(name, cond, extra=""):
    global ok
    print(("APROBADO " if cond else "REPROBADO") + " - " + name + (("  [" + extra + "]") if extra else ""))
    ok = ok and bool(cond)

try:
    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome", headless=True, args=ARGS)
        def page(no_rtc=False):
            ctx = br.new_context(permissions=["microphone"])
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            if no_rtc:
                pg.add_init_script("delete window.RTCPeerConnection; delete window.webkitRTCPeerConnection;")
            pg.goto(URL)
            pg.wait_for_timeout(2500)
            return pg, errs
        A, eA = page(); B, eB = page(); C, eC = page(no_rtc=True)
        A.evaluate("document.getElementById('mkRoom').click()")
        A.wait_for_function("document.getElementById('codeBig') && document.getElementById('codeBig').textContent.trim().length>3", timeout=30000)
        code = A.evaluate("document.getElementById('codeBig').textContent.trim()")
        print("Sala creada:", code)
        for pg in (B, C):
            pg.evaluate(f"document.getElementById('code').value={code!r}; document.getElementById('joinRoom').click()")
        B.wait_for_function("document.getElementById('codeBig').textContent.trim().length>3", timeout=30000)
        C.wait_for_function("document.getElementById('codeBig').textContent.trim().length>3", timeout=30000)
        A.evaluate("document.getElementById('micBtn').click()")
        A.wait_for_timeout(20000)
        sa = A.evaluate("({id:RTC.id, ok:[...RTC.ok], dead:RTC.dead, on:VOX.on, lvl:VOX.lvl, talkMe:!!VOX.talk.me})")
        sb = B.evaluate("({id:RTC.id, ok:[...RTC.ok], media:[...RTC.media.values()].map(m=>!!(m.el.srcObject&&m.el.srcObject.getAudioTracks().some(t=>t.readyState==='live'))), talk:Object.keys(VOX.talk), relay:Object.keys(VOX.next)})")
        sc = C.evaluate("({id:RTC.id, rx:performance.now()-VOX.rx, talk:Object.keys(VOX.talk), relay:Object.keys(VOX.next)})")
        print("A:", sa); print("B:", sb); print("C:", sc)
        check("A tiene el micrófono encendido y capta sonido", sa["on"] and sa["talkMe"])
        check("A logró llamada directa con B", len(sa["ok"]) >= 1)
        check("B recibe la voz de A por llamada directa (pista de audio viva)", len(sb["ok"]) >= 1 and any(sb["media"]))
        check("B detecta que A está hablando", len(sb["talk"]) >= 1)
        n1 = B.evaluate("JSON.stringify(VOX.next)"); A.wait_for_timeout(3000); n2 = B.evaluate("JSON.stringify(VOX.next)")
        check("Con la llamada directa conectada, B deja de usar el respaldo (sin voz duplicada)", n1 == n2)
        check("C (sin llamada directa) recibe la voz por el respaldo", sc["rx"] < 3000 and len(sc["relay"]) >= 1, f"último paquete hace {sc['rx']:.0f} ms")
        # apagar micrófono: la llamada sigue, pero con silencio
        A.evaluate("document.getElementById('micBtn').click()")
        A.wait_for_timeout(1500)
        sa2 = A.evaluate("({on:VOX.on, calls:RTC.calls.size})")
        check("Al apagar el micrófono la llamada se mantiene (para volver a hablar sin esperar)", (not sa2["on"]) and sa2["calls"] >= 1)
        for n, e in (("A", eA), ("B", eB), ("C", eC)):
            check(f"Sin errores de JavaScript en {n}", not e, "; ".join(e[:3]))
        br.close()
finally:
    srv.terminate()
print("RESULTADO:", "TODO APROBADO" if ok else "HAY FALLAS")
sys.exit(0 if ok else 1)
