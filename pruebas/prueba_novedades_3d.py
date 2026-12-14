"""Prueba del rediseño del 3D: pantalla de selección (el personaje se ve completo en PC y celular), trajes completos,
opciones de sonido y micrófono (solo con permiso), música del menú y los personajes nuevos Cris y Don Díaz.
Uso: prueba_novedades_3d.py <repo> <capturas>"""
import sys, time, subprocess, os
from playwright.sync_api import sync_playwright

REPO = sys.argv[1]; OUT = sys.argv[2]; PORT = 8786
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT)], cwd=REPO, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
ok = True
def check(name, cond, extra=""):
    global ok
    print(("APROBADO " if cond else "REPROBADO") + " - " + name + (("  [" + str(extra) + "]") if extra != "" else ""))
    ok = ok and bool(cond)

CAJA = """(()=>{const P=SA3D.P,c=SA3D.camera,s=P.hero.scale.x,V=window.THREE_V;let x0=1e9,x1=-1e9,y0=1e9,y1=-1e9;
 for(const [dx,dy] of [[-.4,0],[.4,0],[0,0],[0,1.78*s],[-.4,1.78*s],[.4,1.78*s]]){const v=P.hero.position.clone();v.x+=dx;v.y+=dy;v.project(c);
  const X=(v.x+1)/2*innerWidth,Y=(1-v.y)/2*innerHeight;x0=Math.min(x0,X);x1=Math.max(x1,X);y0=Math.min(y0,Y);y1=Math.max(y1,Y)}
 const r=id=>{const e=document.getElementById(id);if(!e||e.hidden)return null;const b=e.getBoundingClientRect();return[b.left,b.top,b.right,b.bottom]};
 return{hero:[x0,y0,x1,y1],paneles:[r('tleft'),r('tcard'),r('tbar')].filter(Boolean),w:innerWidth,h:innerHeight}})()"""

def cruza(a, b):
    return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]

try:
    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome", args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                                                       "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required"])
        ctx = br.new_context(viewport={"width": 1280, "height": 720}); pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e) + " @ " + str(e.stack)[:300]))
        pg.add_init_script("""sessionStorage.setItem('sa3d_unl','[0,1,2,3,4,5,6,7,8]');localStorage.setItem('sa3d_q','baja');
          window.__gum=0;const md=navigator.mediaDevices;if(md&&md.getUserMedia){const o=md.getUserMedia.bind(md);md.getUserMedia=c=>{window.__gum++;return o(c)}}""")
        pg.set_default_timeout(180000)
        pg.goto(f"http://localhost:{PORT}/aventura3d.html"); pg.wait_for_function("window.SA3D && SA3D.state==='title'", timeout=60000)
        E = lambda js: pg.evaluate(js)
        S = lambda n: E(f"SA3D.step({n})")

        # clave fonchis: aparecen Cris y Don Díaz
        pg.fill("#ukey", "fonchis"); pg.click("#ubtn")
        check("La clave fonchis desbloquea a Cris y a Don Díaz", pg.is_visible("#chars button:has-text('CRIS')") and pg.is_visible("#chars button:has-text('DON DÍAZ')"), pg.inner_text("#umsg"))
        check("Al abrir suena la música del menú", E("SA3D.song") == "title")

        # pantalla de selección: el personaje se ve completo en PC, celular acostado y celular parado
        for (w, hh, nom) in [(1280, 720, "pc"), (853, 394, "cel_horizontal"), (390, 844, "cel_vertical")]:
            pg.set_viewport_size({"width": w, "height": hh}); pg.wait_for_timeout(400)
            pg.click("#chars button:has-text('DYLAN')"); pg.wait_for_timeout(3500)
            c = E(CAJA); hb = c["hero"]
            dentro = hb[0] >= 0 and hb[1] >= 0 and hb[2] <= w and hb[3] <= hh
            libre = not any(cruza(hb, q) for q in c["paneles"])
            check(f"Selección {w}x{hh}: el personaje se ve de la cabeza a los pies sin que lo tape el menú", dentro and libre, [round(v) for v in hb])
            pg.screenshot(path=os.path.join(OUT, f"nov_seleccion_{nom}.png"))
        pg.set_viewport_size({"width": 1280, "height": 720}); pg.wait_for_timeout(400)
        check("La tarjeta del personaje muestra nombre y habilidad", "DYLAN" in pg.inner_text("#tcard") and "pesas" in pg.inner_text("#tcard").lower())

        # trajes completos
        look0 = E("localStorage.getItem('sa_look')")
        pg.click("#lookrow button[aria-label='Siguiente traje']"); pg.wait_for_timeout(300)
        check("Siguiente traje: cambia a DEPORTIVO con animación", E("SA3D.trajeOf(SA3D.P.ci)") == 1 and "DEPORTIVO" in pg.inner_text("#lookrow") and E("SA3D.P.swap") > -1)
        check("El traje se guarda aparte y no cambia la ropa del 2D", E("JSON.parse(localStorage.getItem('sa3d_traje'))[4]") == 1 and E("localStorage.getItem('sa_look')") == look0)
        fotos = {3: "futurista", 6: "superheroe", 7: "cafetero"}
        for i in range(len(E("SA3D.TRAJES"))):
            E(f"SA3D.setTraje({i})"); pg.wait_for_timeout(250)
            if i in fotos:
                pg.wait_for_timeout(800); pg.screenshot(path=os.path.join(OUT, f"nov_traje_{fotos[i]}.png"))
        check("Los 9 trajes se pueden poner sin errores", not errs, errs[:2])
        check("El superhéroe tiene capa", E("SA3D.setTraje(6),!!SA3D.P.hero.userData.cape"))
        E("SA3D.setTraje(0)")

        # opciones: sonido, micrófono y gráficos
        check("Sin pedirlo, el micrófono no se enciende", E("window.__gum") == 0)
        pg.click("#optBtn"); pg.wait_for_selector("#opts:not([hidden])")
        check("Opciones: 5 volúmenes", pg.locator("#sndrow input[type=range]").count() == 5)
        pg.locator("#sndrow input").nth(0).fill("50")
        check("El volumen general se guarda", E("JSON.parse(localStorage.getItem('sa_vol')).g") == 50)
        pg.click("#musrow button:has-text('Pausar')"); check("Botón para pausar la música", E("SA3D.P && !document.querySelector('#musrow').innerText.includes('Pausar')"))
        pg.click("#musrow button:has-text('Reproducir')")
        pg.click("#musrow button:has-text('Silenciar')"); check("Botón para silenciar todo", E("SA3D.muted") is True)
        pg.click("#musrow button:has-text('silenciado')")
        pg.click("#otabs button[data-t='mic']")
        check("Pestaña del micrófono: permiso, dispositivo y volumen de entrada", pg.is_visible("#mperm") and pg.is_visible("#mdev") and pg.is_visible("#mgain"))
        pg.click("#mtog"); check("Sin sala, el micrófono de la sala explica qué hacer", "sala" in pg.inner_text("#mmsg").lower() and E("window.__gum") == 0)
        pg.click("#mtest"); pg.wait_for_function("window.__gum===1", timeout=20000)
        pg.wait_for_timeout(1200); nivelmic = E("parseFloat(document.getElementById('mmeter').style.width)||0")
        pg.screenshot(path=os.path.join(OUT, "nov_opciones_micro.png"))
        pg.wait_for_function("document.getElementById('mmsg').innerText.includes('Así suena')", timeout=30000)
        check("Probar micrófono: pide permiso, mide, graba y reproduce", True, f"medidor {nivelmic:.0f}%")
        pg.click("#otabs button[data-t='gfx']"); check("Pestaña de gráficos con vista y calidad", pg.is_visible("#qrow") and pg.is_visible("#vrow"))
        pg.click("#optClose")

        # Cris: despierta en su cama, lanza sándwiches y batidos, y al final se acuesta a dormir
        pg.click("#chars button:has-text('CRIS')"); pg.wait_for_timeout(1500)
        pg.screenshot(path=os.path.join(OUT, "nov_cris_seleccion.png"))
        pg.click("#play"); pg.click("#modePlat"); E("SA3D.hold=true"); S(30)
        sl = E("SA3D.sleep"); check("Cris empieza el mundo dormido en su cama", sl["bed"] and sl["lie"] > .9 and sl["sleep"] > 0, sl)
        S(60); check("Mientras duerme salen las Zzz", E("SA3D.sleep.z") > 0)
        E("SA3D.hold=false"); pg.wait_for_timeout(700); pg.screenshot(path=os.path.join(OUT, "nov_cris_cama.png")); E("SA3D.hold=true")
        S(200); sl = E("SA3D.sleep"); check("Después se levanta a jugar", E("SA3D.state") == "play" and sl["sleep"] == 0 and sl["lie"] == 0, sl)
        E("SA3D.P.inv=999;SA3D.KP.t=true"); S(2); a1 = E("SA3D.P.alt"); S(30); E("SA3D.KP.t=true"); S(2); a2 = E("SA3D.P.alt")
        check("Lanza sándwiches y batidos, uno y uno", a1 != a2 and len(E("SA3D.shots().map(s=>1)")) >= 1)
        check("Durante el juego el menú de selección no se ve", not pg.is_visible("#tleft") and not pg.is_visible("#tbar"))
        E("SA3D.startLevel(0);SA3D.step(400);SA3D.P.inv=999;SA3D.P.x=195;SA3D.P.y=0;SA3D.P.vx=0;SA3D.K.r=true")
        bed = False; zz = False; foto = False; t0 = time.time()
        while time.time() - t0 < 150:
            S(5); pg.wait_for_timeout(40); sl = E("SA3D.sleep")
            if E("SA3D.state") == "flag" and sl["phase"] == 6 and sl["lie"] > .9: bed = True
            if bed and sl["z"] > 0: zz = True
            if zz and not foto:
                E("SA3D.hold=false"); pg.wait_for_timeout(800); pg.screenshot(path=os.path.join(OUT, "nov_cris_final.png")); E("SA3D.hold=true"); foto = True
            if E("SA3D.state") == "clear": break
        E("SA3D.K.r=false")
        check("Al pasar el mundo Cris se acuesta a dormir con Zzz", bed and zz)
        check("Y sale la pantalla de nivel superado", E("SA3D.state") == "clear")

        # Don Díaz: pistola, carro de la mafia y disparos a sus rivales
        E("document.getElementById('clear').hidden=true;SA3D.setHero(10);SA3D.startLevel(0);SA3D.step(200);SA3D.P.inv=999")
        check("Don Díaz lleva su traje de mafia a rayas", E("SA3D.P.hero.userData.tj===0 && SA3D.P.hero.userData.gun!==null"))
        E("SA3D.KP.t=true"); S(2)
        check("Al lanzar saca la pistola", E("SA3D.sleep.gun"))
        pg.wait_for_timeout(400)
        n = E("SA3D.shots().filter(s=>s.nog).length")
        check("Dispara una ráfaga de balas", n >= 2, n)
        E("SA3D.hold=false"); pg.wait_for_timeout(250); pg.screenshot(path=os.path.join(OUT, "nov_don_pistola.png")); E("SA3D.hold=true")
        cut0 = E("SA3D.cut().n")
        E("SA3D.P.x=195;SA3D.P.y=0;SA3D.P.vx=0;SA3D.K.r=true")
        car = False; seat = False; foto = 0; t0 = time.time()
        while time.time() - t0 < 150:
            S(5); pg.wait_for_timeout(40); sl = E("SA3D.sleep")
            if sl["car"] and sl["phase"] == 7: car = True
            if sl["seat"]: seat = True
            if car and foto == 0 and seat and E("SA3D.P.wt") > 1.2:
                E("SA3D.hold=false"); pg.wait_for_timeout(500); pg.screenshot(path=os.path.join(OUT, "nov_don_carro.png")); E("SA3D.hold=true"); foto = 1
            if car and foto == 1 and sl["gun"]:
                E("SA3D.hold=false"); pg.wait_for_timeout(500); pg.screenshot(path=os.path.join(OUT, "nov_don_disparos.png")); E("SA3D.hold=true"); foto = 2
            if E("SA3D.state") == "clear": break
        E("SA3D.K.r=false")
        check("Al pasar el mundo Don Díaz llega en su carro de la mafia", car and seat)
        check("Se baja, les dispara a sus rivales y pasa el nivel", foto == 2 and E("SA3D.state") == "clear")
        check("Los personajes nuevos no abren la escena del 2D", E("SA3D.cut().n") == cut0)
        check("Sin errores en la página", not errs, errs[:3])
        br.close()
finally:
    srv.terminate()
print("RESULTADO:", "TODO APROBADO" if ok else "HAY FALLAS")
sys.exit(0 if ok else 1)
