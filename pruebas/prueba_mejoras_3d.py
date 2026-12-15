"""Prueba de las mejoras del 3D: castillo 1-4 con barras de fuego y cangrejo rey, armadillo e iguana,
granos de café de oro, empujón, pelo dorado con el ki, baile de victoria y sonidos de ambiente.
Uso: prueba_mejoras_3d.py <repo> <capturas>"""
import sys, time, subprocess, os
from playwright.sync_api import sync_playwright

REPO = sys.argv[1]; OUT = sys.argv[2]; PORT = 8781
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
        pg.on("pageerror", lambda e: errs.append(str(e)+" @ "+str(e.stack)[:300]))
        pg.add_init_script("sessionStorage.setItem('sa3d_unl','[0,1,2,3,4,5,6,7,8]');localStorage.setItem('sa3d_q','media')")
        pg.set_default_timeout(180000)
        pg.goto(f"http://localhost:{PORT}/aventura3d.html"); pg.wait_for_function("window.SA3D && SA3D.state==='title'", timeout=60000)
        pg.click("text=DYLAN"); pg.click("#play"); pg.click("#modePlat"); pg.evaluate("SA3D.hold=true;SA3D.step(120)")
        E = lambda js: pg.evaluate(js)
        S = lambda n: E(f"SA3D.step({n})")
        def nivel(i):
            E(f"SA3D.hold=true;SA3D.startLevel({i});SA3D.step(120)")
        def foto(nombre):
            E("SA3D.hold=false"); pg.wait_for_timeout(900); pg.screenshot(path=os.path.join(OUT, nombre)); E("SA3D.hold=true")

        # sonidos de ambiente (necesitan el reloj real)
        E("SA3D.hold=false")
        for _ in range(40):  # en un Chrome sin tarjeta gráfica van muy pocos cuadros por segundo
            pg.wait_for_timeout(500)
            if E("SA3D.amb()") > 0: break
        check("Suenan los pájaros del cafetal (sonidos de ambiente)", E("SA3D.amb()") > 0, E("SA3D.amb()"))
        E("SA3D.hold=true")

        # granos de café de oro
        check("Las monedas son granos de café de oro con su rayita", E("SA3D.coins().length>0 && SA3D.coins()[0].m.children.length===2"))

        # empujón
        nivel(0); E("SA3D.P.inv=0;SA3D.P.x=10;SA3D.P.y=0;SA3D.P.vx=0;SA3D.step(5);SA3D.BUMPX.push({x:SA3D.P.x+.3,y:SA3D.P.y,z:SA3D.P.z})"); S(1)
        st = E("({s:SA3D.P.stumble,vx:SA3D.P.vx})"); E("SA3D.BUMPX.length=0")
        check("Al tropezar con otro jugador hay empujón (sale hacia atrás y se tambalea)", st["s"] > 0 and st["vx"] < -5, st)
        S(60)

        # armadillo que rueda
        r = E("(()=>{const e=SA3D.enemies().find(e=>e.t==='armadillo');SA3D.P.inv=999;SA3D.P.x=e.x+4.5;SA3D.P.y=0;SA3D.P.vx=0;e.awake=true;SA3D.step(6);return {roll:!!e.roll,vx:e.vx}})()")
        check("El armadillo se enrolla y rueda hacia el jugador", r["roll"] and abs(r["vx"]) > 5, r)
        foto("mej_armadillo.png")
        # iguana que salta
        r = E("(()=>{const e=SA3D.enemies().find(e=>e.t==='iguana');SA3D.P.x=e.x-8;SA3D.P.y=0;e.awake=true;const y0=e.y;let m=0;for(let i=0;i<150;i++){SA3D.step(1);m=Math.max(m,e.y-y0)}return m})()")
        check("La iguana da saltos", r > .5, f"{r:.2f} m")
        foto("mej_iguana.png")

        # pelo dorado con el ki
        E("SA3D.P.inv=0;SA3D.startKi();SA3D.hold=false"); pg.wait_for_timeout(1200)
        check("Con el ki el pelo se pone dorado (o sale su foto de súper poder)", E("SA3D.headKey()") or E("SA3D.P.hero.userData.pose==='aura'"), E("SA3D.P.hero.userData.pose"))
        pg.screenshot(path=os.path.join(OUT, "mej_pelo_dorado.png")); E("SA3D.hold=true;SA3D.P.ki=0")

        # escena del personaje (la misma del 2D) y baile de victoria en la bandera
        nivel(0); E("SA3D.P.inv=999;SA3D.P.x=195;SA3D.P.y=0;SA3D.P.vx=0;SA3D.K.r=true")
        danced = False; win = False; cut = False; t0 = time.time()
        while time.time() - t0 < 200:
            S(5); pg.wait_for_timeout(60)
            if E("SA3D.cut().on") and not cut:
                cut = True; pg.wait_for_timeout(1500); pg.screenshot(path=os.path.join(OUT, "mej_escena_2d.png"))
            if E("SA3D.P.dance>0 && SA3D.state==='flag'"): danced = True
            if danced and not win:
                E("SA3D.hold=false"); pg.wait_for_timeout(700); pg.screenshot(path=os.path.join(OUT, "mej_baile_victoria.png")); E("SA3D.hold=true"); win = True
            if E("SA3D.state") == "clear": break
        E("SA3D.K.r=false")
        check("Al pasar la bandera sale la escena del personaje, igual que en el 2D", cut and E("SA3D.cut().n") >= 1)
        check("La celebración no se repite: después de la escena no vuelve a bailar", not danced and E("SA3D.winC") == 0, E("SA3D.winC"))
        check("La escena sale una sola vez y el nivel termina una sola vez", E("SA3D.cutN") == 1 and E("SA3D.clrC") == 1, [E("SA3D.cutN"), E("SA3D.clrC")])
        check("Y sale la pantalla de nivel superado", E("SA3D.state") == "clear")

        # castillo 1-4
        check("Hay 4 niveles (se agregó el castillo 1-4)", E("SA3D.levels()") == 4)
        E("document.getElementById('clear').hidden=true"); nivel(3)
        check("El castillo tiene sus 5 barras de fuego", len(E("SA3D.BARS().map(b=>b.n)")) == 5)
        E("SA3D.P.inv=0;SA3D.P.size=1"); S(1)
        hit = E("(()=>{const b=SA3D.BARS()[0];SA3D.P.x=b.x+Math.cos(b.a)*2;SA3D.P.y=b.y+Math.sin(b.a)*2-SA3D.P.h/2;SA3D.P.z=0;SA3D.P.vy=0;SA3D.step(1);return SA3D.P.inv>0})()")
        check("Las barras de fuego hacen daño", hit)
        E("SA3D.P.inv=999;SA3D.P.x=24;SA3D.P.y=0"); foto("mej_castillo.png")
        # el cangrejo rey
        E("SA3D.P.x=120;SA3D.P.y=0;SA3D.P.vx=0;SA3D.step(30)")
        foto("mej_cangrejo_rey.png")
        hp = E("""(()=>{const e=SA3D.enemies().find(e=>e.t==='boss');e.awake=true;const out=[e.hp];for(let k=0;k<3;k++){e.inv=0;SA3D.P.inv=999;SA3D.P.x=e.x;SA3D.P.z=0;SA3D.P.y=e.y+e.h*.7;SA3D.P.vy=-6;SA3D.step(1);out.push(e.hp);SA3D.step(20)}return out})()""")
        check("El cangrejo rey tiene vida y pierde 2 por cada pisotón", hp[0] == 6 and hp[1] == 4 and hp[-1] <= 0, hp)
        pg.wait_for_function("SA3D.state==='flag'", timeout=8000)
        check("Al vencer al cangrejo rey el personaje baila", E("SA3D.P.dance>0"))
        S(260)
        check("Y se termina el nivel", E("SA3D.state") == "clear")
        check("Sin errores en la página", not errs, errs[:2])
        br.close()
finally:
    srv.terminate()
print("TODO APROBADO" if ok else "HAY FALLAS")
sys.exit(0 if ok else 1)
