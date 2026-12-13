"""Súper Bombas 2D: solo salen los 7 símbolos (guante, bomba, llama, patín, zapatos, calavera, estrella)
y cada uno hace lo que debe. Uso: python pruebas/prueba_bombas_objetos.py [carpeta-capturas]"""
import sys, time, subprocess, pathlib, os
from playwright.sync_api import sync_playwright
RAIZ = pathlib.Path(__file__).resolve().parent.parent; OUT = sys.argv[1] if len(sys.argv) > 1 else None; PORT = 8797
ok = True
def check(n, c, extra=""):
    global ok
    ok &= bool(c); print(("OK   " if c else "FALLA"), n, ("[" + str(extra) + "]") if extra != "" else "")
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT)], cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
try:
    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome"); pg = br.new_page(viewport={"width": 1000, "height": 600}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"http://localhost:{PORT}/index.html?2d"); pg.wait_for_function("window.__game", timeout=60000)
        tipos = pg.evaluate("""(()=>{const G=__game,s=new Set();G.setSel(3);for(const m of ['bat','adv'])for(let k=0;k<25;k++){G.bomb(m);for(const v of Object.values(G.B.items))if(v!=='x')s.add(m+':'+v)}return [...s].sort()})()""")
        sueltos = sorted({t.split(':')[1] for t in tipos})
        check("solo salen los 7 símbolos", set(sueltos) <= set("GBFKSCI") and len(set(sueltos)) == 7, sueltos)
        check("la calavera no sale en la aventura (no hay a quién pasarla)", "adv:C" not in tipos)
        r = pg.evaluate("""(()=>{const G=__game;G.bomb('bat');const B=G.B;B.ph='play';const P=B.P[0],TS=16;const out={};
          const dar=(t)=>{const tx=Math.floor(P.x/TS),ty=Math.floor(P.y/TS);B.g[ty][tx]=0;B.items[ty*15+tx]=t;G.steps(1)};
          for(const q of B.P.slice(1)){q.cpu=false;q.x=200;q.y=24}
          const m0=P.max;dar('B');out.bomba=P.max===m0+1;const r0=P.rng;dar('F');out.llama=P.rng===r0+1;const s0=P.sp;dar('S');out.zapato=P.sp>s0;
          dar('G');out.guante=!!P.glove;dar('K');out.patin=!!P.kick;dar('I');out.estrella10s=P.inv===600-1||P.inv===600;
          P.inv=0;dar('C');out.calavera=!!(P.curse&&P.curse.k==='calavera');
          const x0=P.x;window.dispatchEvent(new KeyboardEvent('keydown',{code:'ArrowRight'}));G.steps(30);window.dispatchEvent(new KeyboardEvent('keyup',{code:'ArrowRight'}));out.lento=(P.x-x0)<30*.6;
          let puso=0;for(let k=0;k<600&&P.curse;k++){P.act=0;B.bombs=[];G.steps(1);if(B.bombs.length)puso++;B.bombs=[]}out.bombasAzar=puso>0;
          out.sigue=!!P.curse;G.steps(120);const q=B.P[1];q.x=P.x;q.y=P.y;G.steps(2);out.pasa=!P.curse&&!!(q.curse&&q.curse.k==='calavera');return out})()""")
        for k, v in r.items(): check("efecto: " + k, v)
        if OUT:
            pg.evaluate("""(()=>{const G=__game;G.bomb('bat');const B=G.B;B.ph='play';B.pause=true;const L='GBFKSCI';let k=0;for(let y=1;y<12;y++)for(let x=1;x<14;x++)if(B.g[y][x]===0&&k<7&&!(x<3&&y<3)){B.items[y*15+x]=L[k++]}for(let y=1;y<12;y++)for(let x=1;x<14;x++)if(B.g[y][x]===2)B.g[y][x]=0})()""")
            pg.wait_for_timeout(500); pg.screenshot(path=os.path.join(OUT, "bombas_simbolos.png"))
        check("se usan los dibujos de assets/iconos", pg.evaluate("[...document.scripts].some(x=>x.text.includes('BICO'))"))
        check("sin errores", not errs, errs[:3])
        br.close()
finally: srv.terminate()
print("RESULTADO:", "TODO BIEN" if ok else "HAY FALLAS"); sys.exit(0 if ok else 1)
