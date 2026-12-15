"""Prueba de caminar antes de correr (hoja Dylan4.jpeg, 7 cuadros) y del festejo (hoja Dylan5.jpg, 8 cuadros).
- 3D Plataformas: al arrancar usa los cuadros de caminar y, ya con velocidad, los de correr.
- 2D Plataformas: lo mismo.
- Súper Bombas 2D: camina con sus cuadros de caminar.
- Un personaje sin hoja de caminar (William) sigue corriendo como antes.
Uso: prueba_caminar.py <repo> <capturas>"""
import sys, time, subprocess, os
from playwright.sync_api import sync_playwright

REPO = sys.argv[1]; OUT = sys.argv[2]; PORT = 8801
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
        errs = []
        # ---------- 3D ----------
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)[:300])); pg.set_default_timeout(180000)
        E = pg.evaluate
        pg.goto(f"http://localhost:{PORT}/aventura3d.html"); pg.wait_for_function("window.SA3D && SA3D.state==='title'", timeout=120000)
        pg.click("text=DYLAN"); pg.click("#play"); pg.click("#modePlat")
        E("SA3D.hold=true"); E("SA3D.step(200)")
        pg.wait_for_function("HS3[4] && HS3[4].t.walk2 && HS3[4].t.walk8 && HS3[4].t.run1", timeout=60000)
        E("SA3D.P.inv=999;SA3D.P.vx=0")
        poses = []
        E("SA3D.K.r=true")
        for k in range(75):
            E("SA3D.step(1)"); poses.append(E("SA3D.P.hero.userData.pose"))
        E("SA3D.K.r=false")
        o = orden(poses)
        anda = [x for x in o if x.startswith("walk")]
        corre = [x for x in o if x.startswith("run")]
        check("3D: al arrancar camina con varios cuadros de caminar", len(set(anda)) >= 3, o[:12])
        check("3D: ya con velocidad corre", len(corre) >= 2 and poses.index(next(x for x in poses if x.startswith("run"))) > poses.index(next(x for x in poses if x.startswith("walk"))), o[-8:])
        pg.wait_for_function("HS3[4].t.win1 && HS3[4].t.win8", timeout=60000)
        fest = []
        E("SA3D.P.dance=3")
        for k in range(8):
            E("SA3D.step(12)"); fest.append(E("SA3D.P.hero.userData.pose"))
        check("3D: al festejar usa su hoja de festejo (varios cuadros)", len(set(x for x in fest if x.startswith('win'))) >= 3, fest)
        # ---------- 2D ----------
        p2 = ctx.new_page(); p2.on("pageerror", lambda e: errs.append(str(e)[:300])); p2.set_default_timeout(180000)
        p2.goto(f"http://localhost:{PORT}/index.html?2d"); p2.wait_for_function("window.__game", timeout=60000)
        p2.evaluate("hsLoad(4);hsLoad(6)"); p2.wait_for_function("HSP[4] && HSP[4].im.walk8 && HSP[6] && HSP[6].im.idle", timeout=60000)
        lento = p2.evaluate("[0,1,2,3,4,5,6,7].map(k=>hsPoseOf(4,{walk:true,slow:true,ph:k*1.4,ground:true}))")
        check("2D: caminando despacio usa los cuadros de caminar", len(set(x for x in lento if x.startswith('walk'))) >= 3, lento)
        rapido = p2.evaluate("[0,1,2,3].map(k=>hsPoseOf(4,{walk:true,slow:false,ph:k*1.4,ground:true}))")
        check("2D: rápido usa los de correr", all(x.startswith("run") for x in rapido), rapido)
        bombas = p2.evaluate("[0,1,2,3,4,5].map(k=>hsPoseOf(4,{walk:true,bomb:true,ph:k*1.4,ground:true}))")
        check("Súper Bombas 2D: camina con sus cuadros de caminar", len(set(x for x in bombas if x.startswith('walk'))) >= 3, bombas)
        f2 = p2.evaluate("[10,30,50,70,90].map(d=>hsPoseOf(4,{dance:d,ground:true}))")
        check("2D: al festejar usa su hoja de festejo", len(set(x for x in f2 if x.startswith('win'))) >= 3, f2)
        will = p2.evaluate("[0,1,2,3].map(k=>hsPoseOf(6,{walk:true,slow:true,ph:k*1.4,ground:true}))")
        check("William (sin hoja de caminar) sigue con sus cuadros de correr", all(x.startswith("run") for x in will), will)
        check("Sin errores en las páginas", not errs, errs[:3])
        br.close()
finally:
    srv.terminate()
print("TODO APROBADO" if ok else "HAY FALLAS")
