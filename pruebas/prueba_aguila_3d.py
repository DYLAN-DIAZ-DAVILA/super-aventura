"""Águila del 3D equilibrada: avisa antes de lanzarse, baja más lento, descansa entre ataques
y dos águilas no atacan seguidas. Uso: python pruebas/prueba_aguila_3d.py"""
import sys, time, subprocess, pathlib
from playwright.sync_api import sync_playwright
RAIZ = pathlib.Path(__file__).resolve().parent.parent; PORT = 8798; ok = True
def check(n, c, extra=""):
    global ok
    ok &= bool(c); print(("APROBADO " if c else "REPROBADO") + " - " + n + (("  [" + str(extra) + "]") if extra != "" else ""))
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT)], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
try:
    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome", args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        pg = br.new_page(viewport={"width": 1000, "height": 600}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.add_init_script("sessionStorage.setItem('sa3d_unl','[0,1,2,3,4,5,6,7,8]');localStorage.setItem('sa3d_q','baja')")
        pg.set_default_timeout(180000)
        pg.goto(f"http://localhost:{PORT}/aventura3d.html"); pg.wait_for_function("window.SA3D && SA3D.state==='title'", timeout=90000)
        pg.click("text=DYLAN"); pg.click("#play"); pg.click("#modePlat"); pg.evaluate("SA3D.hold=true;SA3D.startLevel(0);SA3D.step(120)")
        r = pg.evaluate("""(()=>{const hs=SA3D.enemies().filter(e=>e.t==='hawk');const h=hs[0];SA3D.P.inv=999;
          SA3D.P.x=h.x+1;SA3D.P.y=0;SA3D.P.z=0;SA3D.P.vx=0;SA3D.hawkTest();const fases=[];let aviso=0,primera=-1,vuelta=-1,segunda=-1,maxv=0,px=h.x,py=h.y;
          for(let f=0;f<60*12;f++){SA3D.P.x=h.x+1;SA3D.P.vx=0;SA3D.step(1);const v=Math.hypot(h.x-px,h.y-py)*60;px=h.x;py=h.y;if(h.dive===1)maxv=Math.max(maxv,v);
            if(h.dive===3)aviso++;if(h.dive===1&&primera<0)primera=f;if(primera>=0&&h.dive===0&&vuelta<0)vuelta=f;if(vuelta>=0&&h.dive===3&&segunda<0)segunda=f}
          return {aviso:aviso/60,maxv,descanso:segunda<0?99:(segunda-vuelta)/60}})()""")
        check("Avisa antes de lanzarse (casi 1 segundo aleteando y chillando)", r["aviso"] >= 0.8, r)
        check("Baja más lento que antes (antes 8)", 0 < r["maxv"] <= 5.6, r["maxv"])
        check("Descansa al menos 3 segundos entre ataques", r["descanso"] >= 3, r["descanso"])
        r2 = pg.evaluate("""(()=>{SA3D.startLevel(2);SA3D.step(60);const hs=SA3D.enemies().filter(e=>e.t==='hawk');SA3D.hawkTest();for(const h of hs){h.cd=0;h.dive=0}
          let peor=99,ult=-1e9;window.LG=[];for(let f=0;f<60*20;f++){SA3D.P.inv=999;const h=hs[Math.floor(f/120)%hs.length];SA3D.P.x=h.x;SA3D.P.y=0;SA3D.P.vx=0;
           const antes=hs.map(x=>x.dive);SA3D.step(1);let otra=hs.some((x,k)=>(antes[k]===1||antes[k]===3));hs.forEach((x,k)=>{if(x.dive===3&&antes[k]!==3){LG.push([f,k,+SA3D.gclk.toFixed(2),+SA3D.hawkT.toFixed(2),otra]);if(otra)peor=-1;else peor=Math.min(peor,(f-ult)/60);ult=f}})}return peor})()""")
        check("Dos águilas nunca atacan una detrás de otra (mínimo 2,5 s entre avisos y nunca mientras otra ataca)", r2 >= 2.5, [r2, pg.evaluate("JSON.stringify(LG.slice(0,8))")])
        check("Sin errores", not errs, errs[:2])
        br.close()
finally: srv.terminate()
print("TODO APROBADO" if ok else "HAY FALLAS"); sys.exit(0 if ok else 1)
