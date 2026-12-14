"""Prueba de las mascotas del 3D: cada personaje lleva la misma mascota del 2D y lo sigue.
Uso: prueba_mascotas_3d.py <repo> <capturas>"""
import sys, time, subprocess, os
from playwright.sync_api import sync_playwright

REPO = sys.argv[1]; OUT = sys.argv[2]; PORT = 8776
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT)], cwd=REPO, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
ok = True
def check(name, cond, extra=""):
    global ok
    print(("APROBADO " if cond else "REPROBADO") + " - " + name + (("  [" + str(extra) + "]") if extra != "" else ""))
    ok = ok and bool(cond)
NOMBRES = ["Águila blanca", "Gatico blanco", "Pan francés", "Perrito cocker", "Gato gordito", "Perrito pug", "Mini personita", "Perrito shih tzu"]
try:
    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome", args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        pg = br.new_page(viewport={"width": 1280, "height": 720}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.add_init_script("sessionStorage.setItem('sa3d_unl','[0,1,2,3,4,5,6,7,8]');localStorage.setItem('sa3d_q','media')")
        pg.set_default_timeout(180000)
        pg.goto(f"http://localhost:{PORT}/aventura3d.html"); pg.wait_for_function("window.SA3D && SA3D.state==='title'", timeout=60000)
        pg.click("text=DYLAN"); pg.click("#play"); pg.click("#modePlat"); pg.evaluate("SA3D.hold=true;SA3D.step(120)")
        pg.wait_for_function("SA3D.state==='play'")
        ink = "(()=>{const c=SA3D.petCanvas,d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;for(let i=3;i<d.length;i+=4)if(d[i]>40)n++;return n})()"
        for ci, nom in enumerate(NOMBRES):
            pg.evaluate(f"SA3D.setHero({ci});SA3D.P.inv=0"); pg.wait_for_function(f"SA3D.pet().ci==={ci}"); pg.wait_for_timeout(400)
            st = pg.evaluate("SA3D.pet()")
            n = pg.evaluate(ink)
            if ci == 0:
                check("Adriana lleva su águila blanca (modelo 3D con alas de plumas)", pg.evaluate("SA3D.eaglePet()") and st["ci"] == 0)
            else:
                check(f"Personaje {ci} lleva su mascota ({nom})", st["vis"] and st["ci"] == ci and n > 150, f"{n} px dibujados")
            pg.screenshot(path=os.path.join(OUT, f"mascota_{ci}.png"))
        pg.evaluate("SA3D.setHero(8)"); pg.wait_for_function("!SA3D.pet().vis && !SA3D.eaglePet()", timeout=8000)
        check("Yefreed no lleva mascota (igual que en el 2D: su habilidad es el carro saltarín)", not pg.evaluate("SA3D.pet().vis"))
        # la mascota sigue al personaje cuando camina (con el reloj del juego detenido para que sea exacto)
        pg.evaluate("SA3D.hold=true;SA3D.setHero(5);SA3D.P.inv=0;SA3D.petStep(30)")
        x0 = pg.evaluate("SA3D.P.x"); pg.evaluate("SA3D.K.r=true;SA3D.petStep(90);SA3D.K.r=false;SA3D.petStep(30)")
        st = pg.evaluate("SA3D.pet()"); px = pg.evaluate("SA3D.P.x")
        check("Al caminar, la mascota va detrás del personaje", px - x0 > 2 and st["x"] < px and px - st["x"] < 2.5, f"personaje {px:.1f}, mascota {st['x']:.1f}")
        check("La mascota mira hacia donde camina", st["f"] == 1)
        pg.evaluate("SA3D.hold=false"); pg.wait_for_timeout(800)
        pg.screenshot(path=os.path.join(OUT, "mascota_sigue.png"))
        # el águila vuela cuando el personaje salta
        pg.evaluate("SA3D.hold=true;SA3D.setHero(0);SA3D.P.inv=0;SA3D.petStep(30)")
        fl = pg.evaluate("(()=>{SA3D.KP.j=true;SA3D.K.j=true;let m=0;for(let i=0;i<30;i++){SA3D.petStep(1);m=Math.max(m,SA3D.pet().fl)}SA3D.K.j=false;return m})()")
        check("El águila aletea y vuela cuando el personaje salta", fl > .5, fl)
        pg.evaluate("SA3D.petStep(10);SA3D.hold=false"); pg.wait_for_timeout(500)
        pg.screenshot(path=os.path.join(OUT, "mascota_aguila.png"))
        amb = pg.evaluate("SA3D.ambient()")
        check("Hay rayos de sol y ya no hay hojas al viento ni abejas", amb["rays"] and not amb["leaves"] and not pg.evaluate("SA3D.enemies().some(e=>e.t==='bee')"))
        pg.evaluate("SA3D.hold=true;SA3D.P.inv=0;SA3D.startKi();SA3D.hold=false"); pg.wait_for_timeout(1500)
        check("Con la proteína suena la música movida del ki", pg.evaluate("SA3D.kiMusic()") or not pg.evaluate("!!(window.AudioContext)"))
        check("La onda amarilla del ki aparece alrededor del personaje", pg.evaluate("!!(SA3D.P.hero.userData.aura&&SA3D.P.hero.userData.aura.userData.fl)"))
        check("Sin errores en la página", not errs, errs[:2])
        br.close()
finally:
    srv.terminate()
print("TODO APROBADO" if ok else "HAY FALLAS")
sys.exit(0 if ok else 1)
