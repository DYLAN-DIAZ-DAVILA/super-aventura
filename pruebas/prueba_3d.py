"""Prueba del juego 3D: avanza el juego cuadro por cuadro (1/60 s), así el resultado no depende de la velocidad del equipo."""
import sys, time, subprocess, os
from playwright.sync_api import sync_playwright

REPO = sys.argv[1]; OUT = sys.argv[2]; PORT = 8766
CALIDAD = sys.argv[3] if len(sys.argv) > 3 else "media"   # la calidad Alta es muy lenta sin tarjeta gráfica
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT)], cwd=REPO, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
ok = True
def check(name, cond, extra=""):
    global ok
    print(("APROBADO " if cond else "REPROBADO") + " - " + name + (("  [" + str(extra) + "]") if extra != "" else ""))
    ok = ok and bool(cond)
try:
    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome", headless=True, args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        pg = br.new_page(viewport={"width": 1280, "height": 720})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: m.type == "error" and errs.append("console: " + m.text))
        pg.add_init_script("sessionStorage.setItem('sa3d_unl', JSON.stringify([0,1,2,3,4,5,6,7,8])); localStorage.setItem('sa3d_q', '" + CALIDAD + "')")
        pg.set_default_timeout(180000)
        pg.goto(f"http://localhost:{PORT}/aventura3d.html")
        pg.wait_for_function("window.SA3D && window.SA3D.state==='title'", timeout=60000)
        pg.wait_for_timeout(1500)
        pg.screenshot(path=os.path.join(OUT, "3d_1_menu.png"))
        check("El menú carga sin errores", not errs, "; ".join(errs[:3]))
        fps = pg.evaluate("""new Promise(r=>{let n=0,t0=performance.now();function f(){n++;if(performance.now()-t0<2000)requestAnimationFrame(f);else r(n/2)}requestAnimationFrame(f)})""")
        print("Cuadros por segundo en este Chrome sin tarjeta gráfica (solo referencia):", fps)
        pg.click("text=DYLAN"); pg.click("#play"); pg.click("#modePlat")
        pg.evaluate("SA3D.hold=true;SA3D.step(120)")
        check("Empieza el nivel", pg.evaluate("SA3D.state") == "play")
        S = lambda n: pg.evaluate(f"SA3D.step({n})")
        pg.evaluate("SA3D.P.inv=999")
        x0 = pg.evaluate("SA3D.P.x")
        pg.evaluate("SA3D.K.r=true"); S(60); pg.evaluate("SA3D.K.r=false")
        x1 = pg.evaluate("SA3D.P.x")
        check("Camina hacia la derecha (D) unos 5 metros por segundo", 4 < x1 - x0 < 7, f"{x1 - x0:.1f} m en 1 s")
        pg.evaluate("SA3D.K.r=true;SA3D.K.run=true"); S(60); pg.evaluate("SA3D.K.r=false;SA3D.K.run=false")
        x2 = pg.evaluate("SA3D.P.x")
        check("Corre más rápido con Shift", x2 - x1 > 7, f"{x2 - x1:.1f} m en 1 s")
        S(30)
        pg.screenshot(path=os.path.join(OUT, "3d_2_pradera.png"))
        # salto: altura máxima con el botón mantenido
        pg.evaluate("SA3D.P.x=8.5;SA3D.P.z=0;SA3D.P.y=0;SA3D.P.vx=SA3D.P.vz=0"); S(10)
        pg.evaluate("SA3D.KP.j=true;SA3D.K.j=true")
        hmax = pg.evaluate("(()=>{let m=0;for(let i=0;i<70;i++){SA3D.step(1);m=Math.max(m,SA3D.P.y)}return m})()")
        pg.evaluate("SA3D.K.j=false"); S(60)
        check("Salto alto: alcanza a subirse a los bloques (más de 4 m)", hmax > 4.0, f"{hmax:.2f} m")
        check("Vuelve al piso después del salto", abs(pg.evaluate("SA3D.P.y")) < .05)
        pg.evaluate("SA3D.KP.j=true;SA3D.K.j=true"); S(3); pg.evaluate("SA3D.K.j=false")
        hs = pg.evaluate("(()=>{let m=0;for(let i=0;i<60;i++){SA3D.step(1);m=Math.max(m,SA3D.P.y)}return m})()")
        check("Salto corto si se suelta rápido el botón", hs < hmax - 1, f"{hs:.2f} m")
        # bloque dorado de la columna 16
        pg.evaluate("SA3D.P.x=16.5;SA3D.P.z=0;SA3D.P.y=0;SA3D.P.vx=SA3D.P.vz=0"); S(10)
        c0 = int(pg.evaluate("document.getElementById('hCoins').textContent"))
        pg.evaluate("SA3D.KP.j=true;SA3D.K.j=true"); S(40); pg.evaluate("SA3D.K.j=false"); S(40)
        c1 = int(pg.evaluate("document.getElementById('hCoins').textContent"))
        check("Golpear el bloque dorado desde abajo da una moneda", c1 == c0 + 1, f"{c0} -> {c1}")
        # bloque de poder (columna 21): sale la arepa y el personaje crece
        pg.evaluate("SA3D.P.x=21.5;SA3D.P.z=0;SA3D.P.y=0;SA3D.P.vx=SA3D.P.vz=0"); S(10)
        pg.evaluate("SA3D.KP.j=true;SA3D.K.j=true"); S(40); pg.evaluate("SA3D.K.j=false"); S(50)
        n_items = pg.evaluate("SA3D.items().length")
        check("Del bloque de poder sale una arepa", n_items == 1)
        pg.evaluate("(()=>{const it=SA3D.items()[0];SA3D.P.x=it.x;SA3D.P.z=it.z;SA3D.P.y=it.y;SA3D.P.vy=0})()"); S(10)
        check("Del bloque de poder sale la arepa y el personaje crece", pg.evaluate("SA3D.P.size") >= 1, f"tamaño {pg.evaluate('SA3D.P.size')}")
        pg.evaluate("SA3D.P.inv=0")
        # pisar un enemigo
        pg.evaluate("(()=>{const e=SA3D.enemies().find(e=>e.t==='slime'&&!e.dead);e.awake=true;SA3D.P.x=e.x;SA3D.P.z=e.z;SA3D.P.y=e.y+2.5;SA3D.P.vy=0;SA3D.P.vx=SA3D.P.vz=0;window._e=e})()")
        S(40)
        check("Caerle encima a un enemigo lo derrota", pg.evaluate("!!_e.dead"))
        # chocar de lado con un enemigo quita el poder
        size0 = pg.evaluate("SA3D.P.size")
        pg.evaluate("(()=>{const e=SA3D.enemies().find(e=>e.t==='slime'&&!e.dead&&e!==_e);e.awake=true;SA3D.P.x=e.x-1.2;SA3D.P.z=e.z;SA3D.P.y=e.y;SA3D.P.vy=0;SA3D.P.inv=0;window._e2=e})()")
        pg.evaluate("SA3D.K.r=true"); S(30); pg.evaluate("SA3D.K.r=false")
        check("Chocar de lado con un enemigo quita el poder (sin morir)", pg.evaluate("SA3D.P.size") < size0 and pg.evaluate("SA3D.state") == "play", f"{size0} -> {pg.evaluate('SA3D.P.size')}")
        # lanzar derrota enemigos
        pg.evaluate("(()=>{const e=SA3D.enemies().find(e=>e.t==='slime'&&!e.dead&&e.x>60);e.awake=true;SA3D.P.x=e.x-5;SA3D.P.z=e.z;SA3D.P.y=0;SA3D.P.face=0;SA3D.P.inv=3;SA3D.P.vx=SA3D.P.vz=0;window._e3=e;e.vx=0})()")
        S(5); pg.evaluate("SA3D.KP.t=true"); S(4)
        pg.screenshot(path=os.path.join(OUT, "3d_4_lanzar.png"))
        S(40)
        check("Lo que lanza el personaje derrota enemigos", pg.evaluate("!!_e3.dead"))
        # cámara girada junto a los tubos
        pg.evaluate("SA3D.P.x=35;SA3D.P.z=2;SA3D.P.y=0;SA3D.P.inv=999;SA3D.CAM.yaw=.7;SA3D.CAM.manual=5"); S(30)
        pg.screenshot(path=os.path.join(OUT, "3d_5_tubos.png"))
        # cámara detrás de las escaleras: no debe quedar tapada
        pg.evaluate("SA3D.P.x=183.5;SA3D.P.z=0;SA3D.P.y=2;SA3D.CAM.yaw=0;SA3D.CAM.manual=0;SA3D.CAM.x=183.5"); S(60)
        pg.screenshot(path=os.path.join(OUT, "3d_6_escalera.png"))
        # tubo secreto
        pg.evaluate("SA3D.P.x=58;SA3D.P.z=0;SA3D.P.y=4.2;SA3D.P.vy=0"); S(20)
        pg.evaluate("SA3D.K.b=true"); S(3); pg.evaluate("SA3D.K.b=false"); S(110); pg.evaluate("SA3D.P.inv=999")
        enb = pg.evaluate("SA3D.inBonus")
        check("El tubo con flecha lleva al mundo secreto", enb is True, pg.evaluate("SA3D.LV.title"))
        pg.screenshot(path=os.path.join(OUT, "3d_6b_secreto.png"))
        pg.evaluate("SA3D.P.x=21;SA3D.P.z=0;SA3D.P.y=2.2;SA3D.P.vy=0"); S(20)
        pg.evaluate("SA3D.K.b=true"); S(3); pg.evaluate("SA3D.K.b=false"); S(110); pg.evaluate("SA3D.P.inv=999")
        xw = pg.evaluate("SA3D.P.x")
        check("El tubo del mundo secreto devuelve al nivel, más adelante", 163 < xw < 165.5 and not pg.evaluate("SA3D.inBonus"), f"x = {xw:.1f}")
        S(100); print("   estado tras el tubo:", pg.evaluate("SA3D.state"))
        # bandera
        pg.evaluate("SA3D.P.inv=0;SA3D.P.x=195;SA3D.P.z=0;SA3D.P.y=0;SA3D.P.vy=0;SA3D.CAM.x=195"); S(5)
        pg.evaluate("SA3D.K.r=true"); S(50); pg.evaluate("SA3D.K.r=false")
        check("Al llegar a la bandera empieza el final del nivel", pg.evaluate("SA3D.state") in ("flag", "clear"), pg.evaluate("SA3D.state+' x='+SA3D.P.x.toFixed(1)+' y='+SA3D.P.y.toFixed(1)+' z='+SA3D.P.z.toFixed(1)"))
        S(40); pg.screenshot(path=os.path.join(OUT, "3d_7_bandera.png"))
        t0 = time.time()
        while pg.evaluate("SA3D.state") != "clear" and time.time() - t0 < 200:
            S(10); pg.wait_for_timeout(80)   # la escena del personaje (la del 2D) corre con el reloj real
        check("Se completa el nivel (con la escena del personaje y el baile)", pg.evaluate("SA3D.state") == "clear")
        pg.screenshot(path=os.path.join(OUT, "3d_8_completado.png"))
        # caer a un hueco quita una vida
        pg.evaluate("document.getElementById('clear').hidden=true;SA3D.startLevel(0)"); S(120); v0 = int(pg.evaluate("document.getElementById('hLives').textContent")[1:])
        pg.evaluate("SA3D.P.x=69.5;SA3D.P.z=0;SA3D.P.y=0.5;SA3D.P.vx=0"); S(260)
        check("Caer a un hueco quita una vida y se vuelve a empezar", int(pg.evaluate("document.getElementById('hLives').textContent")[1:]) == v0 - 1 and pg.evaluate("SA3D.state") in ("card", "play"))
        # niveles 2 y 3
        for i, n in ((1, "cueva"), (2, "cielo")):
            pg.evaluate(f"SA3D.startLevel({i})"); S(120)
            pg.evaluate("SA3D.K.r=true"); S(70); pg.evaluate("SA3D.K.r=false"); S(20)
            pg.screenshot(path=os.path.join(OUT, f"3d_9_{n}.png"))
            check(f"El nivel de la {n} carga y se puede jugar", pg.evaluate("SA3D.P.x") > 6 and pg.evaluate("SA3D.state") == "play")
        # plataforma móvil del cielo: el personaje viaja encima
        pg.evaluate("(()=>{SA3D.startLevel(2)})()"); S(120)
        r = pg.evaluate("""(()=>{SA3D.step(1);const P=SA3D.P;const mv=SA3D.movers()[0];P.inv=999;P.x=mv.x0+1.5;P.z=0;P.y=mv.y1+1;P.vy=0;P.vx=P.vz=0;let mx=99,Mx=-99;for(let i=0;i<240;i++){SA3D.step(1);if(SA3D.P.ground&&SA3D.P.ground.t==='mover'){mx=Math.min(mx,P.x);Mx=Math.max(Mx,P.x)}}return [mx,Mx,SA3D.state]})()""")
        check("La plataforma móvil lleva al personaje", 3 < r[1] - r[0] < 7, f"recorrió {r[1]-r[0]:.1f} m")
        check("Sin errores de JavaScript durante toda la prueba", not errs, "; ".join(errs[:3]))
        br.close()
finally:
    srv.terminate()
print("RESULTADO:", "TODO APROBADO" if ok else "HAY FALLAS")
