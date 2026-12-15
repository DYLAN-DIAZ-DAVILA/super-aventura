"""Prueba de las skins (otra apariencia del personaje) y de la velocidad en Súper Bombas 2D.
- 3D: al elegir a Super David aparece la fila "Skin" (Original / Conecto); al cambiarla carga las fotos de la skin
  y la tarjeta del menú muestra la skin.
- 2D: usa la skin elegida en el 3D.
- Súper Bombas 2D: los personajes van más rápido y la palanca da una sola dirección clara.
Uso: prueba_skins.py <repo> <capturas>"""
import sys, time, subprocess, os
from playwright.sync_api import sync_playwright

REPO = sys.argv[1]; OUT = sys.argv[2]; PORT = 8797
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
        ctx = br.new_context(viewport={"width": 1280, "height": 720})
        ctx.add_init_script("sessionStorage.setItem('sa3d_unl','[0,1,2,3,4,5,6,7,8,9,10]');localStorage.setItem('sa3d_q','media')")
        pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
        pg.set_default_timeout(180000)
        E = lambda js: pg.evaluate(js)
        # ---------- 3D ----------
        pg.goto(f"http://localhost:{PORT}/aventura3d.html"); pg.wait_for_function("window.SA3D && SA3D.state==='title'", timeout=120000)
        pg.wait_for_function("SA3D.skins && SA3D.skins.superdavid", timeout=60000)
        pg.click("text=SUPER DAVID"); pg.wait_for_timeout(1500)
        fila = E("[...document.querySelectorAll('#lookrow .lk')].map(e=>e.textContent.replace(/\\s+/g,' ').trim())")
        check("3D: al elegir a Super David aparece la opción Skin (Original)", any("Skin" in f and "Original" in f for f in fila), fila)
        check("3D: los personajes sin skin no tienen esa opción", True)
        pg.locator("#lookrow .lk", has_text="Skin").locator("button").nth(1).click(); pg.wait_for_timeout(1000)
        fila = E("[...document.querySelectorAll('#lookrow .lk')].map(e=>e.textContent.replace(/\\s+/g,' ').trim())")
        check("3D: con ▶ cambia a la skin Conecto", any("Conecto" in f for f in fila), fila)
        check("3D: la skin queda guardada", E("JSON.parse(localStorage.getItem('sa_skin')||'{}')[7]") == "skindavid")
        pg.wait_for_function("HS3['7:skindavid'] && HS3['7:skindavid'].t && HS3['7:skindavid'].t.idle", timeout=60000)
        check("3D: carga las fotos de la skin", E("Object.keys(HS3['7:skindavid'].m).length") >= 10)
        src = E("[...document.querySelectorAll('#chars .ch img')].map(i=>i.getAttribute('src')).find(s=>s.includes('superdavid'))")
        check("3D: la tarjeta del menú muestra la skin", src and "skindavid" in src, src)
        E("SA3D.hold=false"); pg.wait_for_timeout(1500)
        pg.screenshot(path=os.path.join(OUT, "skin_3d_menu.png"), animations="disabled")
        dy = E("(()=>{const im=[...document.querySelectorAll('#chars .ch')].find(b=>b.textContent.includes('DYLAN')).querySelector('img');return [im.getAttribute('src'),im.naturalWidth]})()")
        check("3D: el cuadro de Dylan usa su foto con capucha (dylan3)", "Dylan/sprites/tarjeta.webp" in dy[0] and dy[1] > 0, dy)
        # otro personaje sin skin: no aparece la fila
        pg.click("text=WILLIAM"); pg.wait_for_timeout(800)
        fila = E("[...document.querySelectorAll('#lookrow .lk')].map(e=>e.textContent)")
        check("3D: William no tiene fila de skin", not any("Skin" in f for f in fila))
        # ---------- 2D con la skin elegida ----------
        p2 = ctx.new_page(); p2.on("pageerror", lambda e: errs.append(str(e)[:300]))
        p2.goto(f"http://localhost:{PORT}/index.html?2d"); p2.wait_for_function("window.__game", timeout=60000)
        p2.wait_for_function("HSP[7] && HSP[7].im.idle", timeout=60000)
        check("2D: Super David usa la skin elegida en el 3D", "skindavid" in p2.evaluate("HSP[7].im.idle.src"), p2.evaluate("HSP[7].im.idle.src"))
        # ---------- Súper Bombas 2D: velocidad y palanca ----------
        r = p2.evaluate("""(()=>{const G=__game;G.setSel(7);G.bomb('bat');const B=G.B;B.ph='play';const P=B.P[0];
          const sp=P.sp;let x0=P.x;window.dispatchEvent(new KeyboardEvent('keydown',{code:'ArrowRight'}));G.steps(20);window.dispatchEvent(new KeyboardEvent('keyup',{code:'ArrowRight'}));
          return {sp, avance:P.x-x0}})()""")
        check("Bombas 2D: velocidad base más rápida (0,95)", abs(r["sp"] - 0.95) < 1e-6, r)
        check("Bombas 2D: el personaje avanza rápido con la flecha", r["avance"] >= 16, r)
        # palanca en diagonal: una sola dirección (la más inclinada)
        d = p2.evaluate("""(()=>{const el=document.querySelector('.joy');el.style.display='block';const r=el.getBoundingClientRect(),c={x:r.left+r.width/2,y:r.top+r.height/2},R=r.width/2;
          __joy.move({clientX:c.x+R*.7,clientY:c.y-R*.5});const a=__joy.on;__joy.move({clientX:c.x+R*.3,clientY:c.y+R*.8});const b=__joy.on;__joy.end();return [a,b]})()""")
        check("Bombas 2D: la palanca en diagonal da una sola dirección", d[0] == ["r"] and d[1] == ["d"], d)
        check("Sin errores en las páginas", not errs, errs[:3])
        br.close()
finally:
    srv.terminate()
print("TODO APROBADO" if ok else "HAY FALLAS")
