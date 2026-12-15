"""Prueba de la cara y la ropa del 3D: la cara es la misma foto del 2D, y la ropa y el accesorio
se comparten con el 2D (se guardan en 'sa_look'). Uso: prueba_ropa_3d.py <repo> <capturas>"""
import sys, time, subprocess, os, json
from playwright.sync_api import sync_playwright

REPO = sys.argv[1]; OUT = sys.argv[2]; PORT = 8767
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
        # el 2D ya guardó una ropa para DYLAN (4): ROJO con CORONA
        pg.add_init_script("sessionStorage.setItem('sa3d_unl', JSON.stringify([0,1,2,3,4,5,6,7,8])); localStorage.setItem('sa3d_q','media'); if(!sessionStorage.getItem('ya')){localStorage.setItem('sa_look', JSON.stringify({4:{o:1,a:4}}));sessionStorage.setItem('ya','1')}")
        pg.set_default_timeout(180000)
        pg.goto(f"http://localhost:{PORT}/aventura3d.html")
        pg.wait_for_function("window.SA3D && window.SA3D.state==='title'", timeout=60000)
        pg.click("text=DYLAN")
        pg.wait_for_timeout(800)
        txt = pg.inner_text("#lookrow")
        check("El menú muestra la ropa y el accesorio guardados en el 2D", "ROJO" in txt and "CORONA" in txt, txt.replace("\n", " "))
        h = pg.evaluate("SA3D.head()")
        check("La cabeza es la foto plana del 2D con su corona (o su foto de cuerpo completo)", h["acc"] == 4 and (h["w"] > 150 or pg.evaluate("SA3D.P.hero.userData.sprOn===1")), h)
        check("La ropa ROJO cambia el color de la camiseta", h["torso"] != "#1c1c22" and int(h["torso"][1:3], 16) > int(h["torso"][5:7], 16), h["torso"])
        pg.screenshot(path=os.path.join(OUT, "ropa_1_menu.png"))
        # cambiar con los botones: siguiente ropa y siguiente accesorio
        pg.click("#lookrow button[aria-label='Siguiente ropa']")
        pg.click("#lookrow button[aria-label='Siguiente accesorio']")
        lk = json.loads(pg.evaluate("localStorage.getItem('sa_look')"))
        check("Los botones guardan la ropa para el 2D también", lk.get("4") == {"o": 2, "a": 5}, lk)
        # jugar de lado: la cara mira a la cámara y cambia de lado al caminar
        pg.click("#play"); pg.click("#modePlat")
        pg.evaluate("SA3D.hold=true;SA3D.step(120);SA3D.P.inv=999")
        pg.evaluate("SA3D.K.r=true"); pg.evaluate("SA3D.step(40)"); pg.evaluate("SA3D.K.r=false")
        d1 = pg.evaluate("SA3D.head().dir")
        pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(OUT, "ropa_2_derecha.png"))
        pg.evaluate("SA3D.K.l=true"); pg.evaluate("SA3D.step(40)"); pg.evaluate("SA3D.K.l=false")
        d2 = pg.evaluate("SA3D.head().dir")
        pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(OUT, "ropa_3_izquierda.png"))
        check("La cara mira a la derecha al caminar a la derecha y a la izquierda al volver", d1 == 1 and d2 == -1, (d1, d2))
        # todos los personajes con todos los accesorios se dibujan sin errores
        n = pg.evaluate("(()=>{let n=0;for(let c=0;c<9;c++){SA3D.setHero(c);for(let a=0;a<SA3D.ACCS.length;a++){SA3D.setLook(a%SA3D.OUTF.length,a);SA3D.head();n++}}return n})()")
        check("Los 9 personajes con los 11 accesorios se dibujan", n == 99 and not errs, "; ".join(errs[:3]))
        # una foto de cada personaje con su ropa original, de lado
        for c in range(9):
            pg.evaluate(f"SA3D.setHero({c});SA3D.setLook(0,0);SA3D.P.inv=0;SA3D.step(2)")
            pg.wait_for_timeout(300)
            sx, sy = pg.evaluate("(()=>{const v=SA3D.P.hero.position.clone();v.y+=1;v.project(SA3D.camera);return[(v.x+1)/2*innerWidth,(1-v.y)/2*innerHeight]})()")
            pg.screenshot(path=os.path.join(OUT, f"ropa_p{c}.png"), clip={"x": max(0, sx - 110), "y": max(0, sy - 150), "width": 220, "height": 260})
        check("Sin errores en la consola", not errs, "; ".join(errs[:3]))
        br.close()
finally:
    srv.terminate()
print("RESULTADO:", "TODO APROBADO" if ok else "HAY FALLAS")
sys.exit(0 if ok else 1)
