"""Prueba de la secuencia de recoger y lanzar bombas (con el guante) en Súper Bombas 2D y 3D.
Secuencia: se agacha (la bomba sigue en el piso), la sube a las manos, la sostiene, se prepara, la lanza y la bomba
sale desde las manos. Si la foto "sostener" del personaje ya trae la bomba en las manos, no se dibuja otra encima.
Uso: prueba_recoger_bomba.py <repo> <capturas>"""
import sys, time, subprocess, os
from playwright.sync_api import sync_playwright

REPO = sys.argv[1]; OUT = sys.argv[2]; PORT = 8799
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT)], cwd=REPO, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
ok = True
def check(name, cond, extra=""):
    global ok
    print(("APROBADO " if cond else "REPROBADO") + " - " + name + (("  [" + str(extra) + "]") if extra != "" else ""))
    ok = ok and bool(cond)

ESPACIO = "window.dispatchEvent(new KeyboardEvent('keydown',{code:'Space'}));G.steps(1);window.dispatchEvent(new KeyboardEvent('keyup',{code:'Space'}));"
try:
    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome", args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        ctx = br.new_context(viewport={"width": 1280, "height": 720})
        ctx.add_init_script("sessionStorage.setItem('sa3d_unl','[0,1,2,3,4,5,6,7,8,9,10]');localStorage.setItem('sa3d_q','media')")
        errs = []
        # ---------- 2D ----------
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)[:300])); pg.set_default_timeout(180000)
        pg.goto(f"http://localhost:{PORT}/index.html?2d"); pg.wait_for_function("window.__game", timeout=60000)
        E = pg.evaluate
        E("for(const i of [0,9])hsLoad(i)"); pg.wait_for_function("hsOk(0)&&hsOk(9)", timeout=60000)
        for ci, nom in ((9, "Cris"), (0, "Adriana")):
            E(f"__game.setSel({ci});__game.bomb('bat')"); E("__game.B.ph='play'")
            r = E("""(()=>{const G=__game,B=G.B,P=B.P[0];P.glove=true;P.inv=9999;B.P.slice(1).forEach(q=>{q.inv=9999});P.dir='r';
              const pose=()=>hsPoseOf(P.i,{pick:P.pk>0,toss:P.toss>0?P.toss/12:0,lift:!!P.carry,ground:true});
              placeBomb(P);bombAction(P);
              const sec=[];for(let k=0;k<14;k++){sec.push(pose());G.steps(1)}
              const lleva=!!P.carry,n0=B.fly.length;bombAction(P);const f=B.fly.find(q=>q.b&&q.b.own===P)||B.fly[B.fly.length-1];sec.push(pose());
              return {sec,lleva,vuela:!!f,desde:f?[f.sx,f.sy]:null}})()""")
            orden = []
            for x in r["sec"]:
                if not orden or orden[-1] != x:
                    orden.append(x)
            check(f"2D {nom}: se agacha, sostiene y lanza", orden[0] in ("pickup", "prep", "land") and "hold" in orden and orden[-1] in ("throw", "windup", "takeoff"), orden)
            check(f"2D {nom}: la bomba queda en sus manos y luego vuela", r["lleva"] and r["vuela"], r)
        # ---------- 3D ----------
        p3 = ctx.new_page(); p3.on("pageerror", lambda e: errs.append(str(e)[:300])); p3.set_default_timeout(180000)
        p3.goto(f"http://localhost:{PORT}/aventura3d.html"); p3.wait_for_function("window.SA3D && SA3D.state==='title'", timeout=120000)
        p3.click("text=DON DÍAZ"); p3.click("#play"); p3.click("#modeBomb"); p3.click("#bmBat")
        p3.wait_for_function("SA3D.bm.w && SA3D.bm.w.B && SA3D.bm.w.B.ph==='play'", timeout=120000)
        p3.wait_for_function("SA3D.bm.heroes[0] && SA3D.bm.heroes[0].h.userData.sprOn===1", timeout=60000)
        E3 = p3.evaluate
        E3("(()=>{const B=SA3D.bm.w.B,P=B.P[0];B.pause=true;P.inv=0;P.vest=0;P.carry={tx:1,ty:1,t:150,own:P,rng:2};P.pk=8;P.toss=0})()")
        p3.wait_for_timeout(4000)
        a = E3("SA3D.bm.heroes[0].h.userData.pose")
        p3.screenshot(path=os.path.join(OUT, "recoger3d_agacha.png"))
        E3("SA3D.bm.w.B.P[0].pk=0"); p3.wait_for_timeout(4000)
        b = E3("SA3D.bm.heroes[0].h.userData.pose")
        p3.screenshot(path=os.path.join(OUT, "recoger3d_sostiene.png"))
        E3("(()=>{const P=SA3D.bm.w.B.P[0];P.carry=null;P.toss=6})()"); p3.wait_for_timeout(4000)
        c = E3("SA3D.bm.heroes[0].h.userData.pose")
        p3.screenshot(path=os.path.join(OUT, "recoger3d_lanza.png"))
        check("3D Don Díaz: se agacha, sostiene y lanza", a in ("pickup", "prep", "land") and b == "hold" and c in ("throw", "windup"), [a, b, c])
        E3("SA3D.bm.w.B.pause=false")
        check("Sin errores en las páginas", not errs, errs[:3])
        br.close()
finally:
    srv.terminate()
print("TODO APROBADO" if ok else "HAY FALLAS")
