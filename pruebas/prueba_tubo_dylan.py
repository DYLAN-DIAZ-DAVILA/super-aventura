"""Prueba de la entrada al tubo de Dylan en Plataformas (cuadros de la hoja Dylan1: se agarra del borde, se mete y desaparece).
- 3D: en el tubo secreto del nivel 1, Dylan pasa por los 4 cuadros del tubo al bajar, llega al mundo secreto y al salir
  por el otro tubo los cuadros van al revés.
- 2D: lo mismo en el tubo secreto del 2D.
- Un personaje sin esos cuadros (William) sigue bajando por el tubo como antes.
Uso: prueba_tubo_dylan.py <repo> <capturas>"""
import sys, time, subprocess, os
from playwright.sync_api import sync_playwright

REPO = sys.argv[1]; OUT = sys.argv[2]; PORT = 8798
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT)], cwd=REPO, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
ok = True
def check(name, cond, extra=""):
    global ok
    print(("APROBADO " if cond else "REPROBADO") + " - " + name + (("  [" + str(extra) + "]") if extra != "" else ""))
    ok = ok and bool(cond)

def orden(lista):
    out = []
    for x in lista:
        if x and (not out or out[-1] != x):
            out.append(x)
    return out

try:
    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome", args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        ctx = br.new_context(viewport={"width": 1280, "height": 720})
        ctx.add_init_script("sessionStorage.setItem('sa3d_unl','[0,1,2,3,4,5,6,7,8,9,10]');localStorage.setItem('sa3d_q','media')")
        pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
        pg.set_default_timeout(180000)
        E = lambda js: pg.evaluate(js)
        S = lambda n: E(f"SA3D.step({n})")
        # ---------- 3D ----------
        pg.goto(f"http://localhost:{PORT}/aventura3d.html"); pg.wait_for_function("window.SA3D && SA3D.state==='title'", timeout=120000)
        pg.click("text=DYLAN"); pg.click("#play"); pg.click("#modePlat")
        E("SA3D.hold=true"); S(200)
        pg.wait_for_function("HS3[4] && HS3[4].t && HS3[4].t.tube4", timeout=60000)
        E("SA3D.P.inv=999;SA3D.P.x=58;SA3D.P.z=0;SA3D.P.y=4.2;SA3D.P.vy=0"); S(20)
        E("SA3D.K.b=true"); S(3); E("SA3D.K.b=false")
        baja, foto = [], False
        for k in range(60):
            S(2)
            baja.append(E("SA3D.state==='warp'?SA3D.P.hero.userData.pose:null"))
            if not foto and baja[-1] == "tube2":
                E("SA3D.P.inv=0;SA3D.P.hero.visible=true"); pg.wait_for_timeout(1500); pg.screenshot(path=os.path.join(OUT, "tubo_dylan_3d.png")); E("SA3D.P.inv=999"); foto = True
        baja = orden(baja)
        check("3D: Dylan se mete al tubo con sus 4 cuadros", baja[:4] == ["tube1", "tube2", "tube3", "tube4"], baja)
        S(60)
        check("3D: llega al mundo secreto", E("SA3D.inBonus") is True)
        E("SA3D.P.x=21;SA3D.P.z=0;SA3D.P.y=2.2;SA3D.P.vy=0"); S(20)
        E("SA3D.K.b=true"); S(3); E("SA3D.K.b=false")
        sale = []
        for k in range(80):
            S(2)
            sale.append(E("SA3D.state==='warp'?SA3D.P.hero.userData.pose:null"))
        sale = orden(sale); E("SA3D.P.inv=999")
        check("3D: al salir por el otro tubo los cuadros van al revés", sale[-4:] == ["tube4", "tube3", "tube2", "tube1"], sale)
        S(60)
        check("3D: después del tubo sigue jugando", E("SA3D.state") == "play" and not E("SA3D.inBonus"), E("SA3D.state"))
        # William: sin cuadros de tubo, baja como antes
        E("SA3D.setHero(6);SA3D.startLevel(0)"); S(200)
        E("SA3D.P.inv=999;SA3D.P.x=58;SA3D.P.z=0;SA3D.P.y=4.2;SA3D.P.vy=0"); S(20)
        y0 = E("SA3D.P.y"); E("SA3D.K.b=true"); S(3); E("SA3D.K.b=false"); S(20)
        check("3D: un personaje sin cuadros de tubo sigue bajando por el tubo", E("SA3D.state") == "warp" and E("SA3D.P.y") < y0 - .3, [y0, E("SA3D.P.y")])
        # ---------- 2D ----------
        p2 = ctx.new_page(); p2.on("pageerror", lambda e: errs.append(str(e)[:300]))
        p2.goto(f"http://localhost:{PORT}/index.html?2d"); p2.wait_for_function("window.__game", timeout=60000)
        p2.evaluate("hsLoad(4)"); p2.wait_for_function("HSP[4] && HSP[4].im.tube4", timeout=60000)
        p2.evaluate("__game.setSel(4);__game.go(0)"); p2.evaluate("__game.steps(160)")
        p2.evaluate("(()=>{const p=__game.p;p.inv=99999;p.x=57*16+16-p.w/2;p.y=pipeTop(57)*16-p.h;p.vy=0;p.onG=true;return tryWarp()})()")
        baja2 = []
        for k in range(30):
            p2.evaluate("__game.steps(2)"); baja2.append(p2.evaluate("tubeFrame()"))
        baja2 = orden(baja2)
        p2.evaluate("__game.go(0)"); p2.evaluate("__game.steps(160)"); p2.evaluate("(()=>{const p=__game.p;p.x=57*16+16-p.w/2;p.y=pipeTop(57)*16-p.h;p.onG=true;p.inv=0;tryWarp()})()"); p2.evaluate("__game.steps(14);__game.draw()")
        p2.screenshot(path=os.path.join(OUT, "tubo_dylan_2d.png"))
        check("2D: Dylan se mete al tubo con sus 4 cuadros", baja2[:4] == ["tube1", "tube2", "tube3", "tube4"], baja2)
        check("Sin errores en las páginas", not errs, errs[:3])
        br.close()
finally:
    srv.terminate()
print("TODO APROBADO" if ok else "HAY FALLAS")
