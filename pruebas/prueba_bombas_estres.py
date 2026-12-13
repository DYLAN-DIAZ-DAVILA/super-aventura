"""Superbombas (2D): bots juegan muchas rondas en las 5 arenas y la aventura; registra errores,
fases trabadas y crecimiento de efectos. Uso: python pruebas/prueba_bombas_estres.py [cuadros]"""
import sys, time, subprocess, json, pathlib
from playwright.sync_api import sync_playwright
REPO = pathlib.Path(__file__).resolve().parent.parent; PORT = 8793
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT)], cwd=REPO, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
JS = r"""([mode,ar,df,frames])=>{const out={mx:{},slow:0,worst:0,errs:[],phases:{},stuck:0,rounds:0,stages:0};
 const G0=window.__game;G0.setSel(3);G0.bcfg.ar=ar;G0.bcfg.df=df;G0.bomb(mode);
 const G=window.__game;let lastPh='',same=0,lastSt=-1;
 for(const pl of G.B.P){pl.cpu=true}
 for(let f=0;f<frames;f++){
  const t0=performance.now();try{G.steps(1);if(f%3==0)G.draw()}catch(e){out.errs.push(String(e)+' @ '+(e.stack||'').split('\n').slice(0,3).join(' | '));if(out.errs.length>5)break;}
  const B=G.B;if(!B)break;const dt=performance.now()-t0;if(dt>out.worst)out.worst=Math.round(dt);if(dt>16)out.slow++;for(const k of ['fx','fl','bombs','en','brk','drop','fly'])out.mx[k]=Math.max(out.mx[k]||0,(B[k]||[]).length);
  if(B.ph!==lastPh){out.phases[B.ph]=(out.phases[B.ph]||0)+1;lastPh=B.ph;same=0}else same++;
  if(B.stage!==lastSt){out.stages++;lastSt=B.stage}
  /* fases de espera: tocar "acción" para seguir */
  if(['round','champ','over','win','intro'].includes(B.ph)&&B.pt<=0){window.dispatchEvent(new KeyboardEvent('keydown',{code:'Enter'}));window.dispatchEvent(new KeyboardEvent('keyup',{code:'Enter'}))}
  if(B.ph==='play'&&same>60*60*4){out.stuck++;break}
  if(B.mode==='adv'){for(const pl of B.P)pl.cpu=true}else for(const pl of B.P)pl.cpu=true;
 }
 out.final={ph:G.B.ph,stage:G.B.stage,round:G.B.round,state:G.state};return out}"""
try:
    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome"); pg = br.new_page(viewport={"width": 900, "height": 600})
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"http://localhost:{PORT}/index.html?2d"); pg.wait_for_function("window.__game", timeout=60000); pg.wait_for_timeout(800)
        n_ar = pg.evaluate("__game.nAr")
        print("arenas", n_ar)
        casos = [("bat", a, d) for a in range(n_ar) for d in (0, 2)] + [("adv", 0, 1)]
        bad = False
        for (m, a, d) in casos:
            r = pg.evaluate(JS, [m, a, d, int(sys.argv[1]) if len(sys.argv) > 1 else 6000])
            print(m, a, d, json.dumps(r, ensure_ascii=False)[:900]); bad = bad or bool(r["errs"]) or r["stuck"] > 0
        print("pageerrors", errs[:5]); bad = bad or bool(errs)
        print("RESULTADO:", "TODO BIEN" if not bad else "HAY FALLAS")
        br.close()
finally:
    srv.terminate()
sys.exit(1 if bad else 0)
