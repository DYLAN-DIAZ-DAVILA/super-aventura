/* ============================================================================
   Música de Súper Aventura (2D y 3D) · motor propio, sin archivos de audio
   ----------------------------------------------------------------------------
   Todo se toca con la Web Audio API en el navegador:
   - batería moderna (bombo con "respiración" sobre el bajo, caja con palmas, platillos),
   - bajo de sintetizador con filtro, colchón de acordes (pad), arpegio con eco y melodía,
   - cada canción tiene partes (intro, A, B, quiebre y subida) para que no suene siempre igual.
   Las melodías se componen con una semilla (cada nivel tiene la suya), así que son propias.
   Uso:
     const m = SAMusica.crear(audioContext, nodoDeSalida);
     m.tocar({tono:57, escala:'min', bpm:124, prog:[0,5,3,4], estilo:'aventura', semilla:7}, 'clave');
     setInterval(() => m.tick(), 60);   // programa las notas que vienen
     m.parar();
   ========================================================================== */
(function () {
  'use strict';
  const ESCALAS = {
    maj: [0, 2, 4, 5, 7, 9, 11], min: [0, 2, 3, 5, 7, 8, 10], dor: [0, 2, 3, 5, 7, 9, 10],
    phr: [0, 1, 3, 5, 7, 8, 10], lyd: [0, 2, 4, 6, 7, 9, 11], mix: [0, 2, 4, 5, 7, 9, 10], pen: [0, 2, 4, 7, 9]
  };
  /* estilos: qué tocan la batería, el bajo, el arpegio y la melodía */
  const ESTILOS = {
    aventura: { bat: 'pop', bajo: 'octavas', arp: 'sube', mel: 'pluck', pad: 1, brillo: 1 },
    batalla: { bat: 'break', bajo: 'rodante', arp: 'rapido', mel: 'sierra', pad: 1, brillo: 1.15 },
    jefe: { bat: 'pesada', bajo: 'pulso', arp: 'oscuro', mel: 'sierra', pad: 1, brillo: .8 },
    calma: { bat: 'suave', bajo: 'largo', arp: 'lento', mel: 'campana', pad: 1, brillo: .8 },
    menu: { bat: 'pop', bajo: 'sincopa', arp: 'sube', mel: 'campana', pad: 1, brillo: 1 },
    cueva: { bat: 'escasa', bajo: 'largo', arp: 'lento', mel: 'campana', pad: 1, brillo: .6 },
    poder: { bat: 'carrera', bajo: 'rodante', arp: 'rapido', mel: 'sierra', pad: 1, brillo: 1.25 }
  };
  /* patrones de batería en 16 pasos: B bombo, C caja, P palmas, H platillo cerrado, A platillo abierto */
  const BATERIA = {
    pop:     { B: 'x...x...x...x...', C: '....x.......x...', P: '', H: '..x...x...x...x.', A: '..............x.' },
    break:   { B: 'x.....x...x.....', C: '....x.......x..x', P: '....x.......x...', H: 'x.xxx.xxx.xxx.xx', A: '' },
    pesada:  { B: 'x..x..x.x..x..x.', C: '....x.......x...', P: '', H: 'x.x.x.x.x.x.x.x.', A: '......x.......x.' },
    suave:   { B: 'x.......x.......', C: '........x.......', P: '', H: '....x.......x...', A: '' },
    escasa:  { B: 'x...........x...', C: '', P: '', H: '..x.......x.....', A: '' },
    carrera: { B: 'x...x...x...x...', C: '....x.......x...', P: '....x.......x...', H: 'xxxxxxxxxxxxxxxx', A: '..x...x...x...x.' }
  };
  function azar(semilla) {
    let a = semilla >>> 0 || 1;
    return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  }
  const hz = m => 440 * Math.pow(2, (m - 69) / 12);

  /* compone 32 compases (16 pasos cada uno): intro 4, A 8, B 8, A' 8, quiebre 2 y subida 2 */
  function componer(c) {
    const rn = azar(c.semilla || 1), esc = ESCALAS[c.escala] || ESCALAS.min, n = esc.length;
    const grado = g => c.tono + esc[((g % n) + n) % n] + 12 * Math.floor(g / n);
    const prog = c.prog && c.prog.length ? c.prog : [0, 5, 3, 4];
    const acorde = g => [grado(g), grado(g + 2), grado(g + 4)];
    /* motivo de 2 compases con notas del acorde y pasos de escala, y su respuesta */
    function motivo(semi) {
      const r2 = azar(semi), notas = [];
      const ritmos = ['x..x..x.x...x.x.', 'x.x...x.x.x...x.', 'x...x.x...x.xx..', 'x..x.x..x..x.x..'];
      const rit = ritmos[Math.floor(r2() * ritmos.length)] + ritmos[Math.floor(r2() * ritmos.length)];
      let g = [0, 2, 4][Math.floor(r2() * 3)];
      for (let s = 0; s < 32; s++) {
        if (rit[s] !== 'x') { notas.push(null); continue; }
        if (s % 8 === 0) g = [0, 2, 4, 7][Math.floor(r2() * 4)];
        else g += [-2, -1, 1, 1, 2, 3][Math.floor(r2() * 6)];
        g = Math.max(-1, Math.min(9, g));
        const largo = rit.slice(s + 1).search('x');
        notas.push({ g, d: Math.max(1, Math.min(4, largo < 0 ? 2 : largo)) });
      }
      return notas;
    }
    const mA = motivo(rn() * 1e9), mB = motivo(rn() * 1e9), mC = motivo(rn() * 1e9);
    const compases = [];
    const parte = b => b < 4 ? 'intro' : b < 12 ? 'A' : b < 20 ? 'B' : b < 28 ? 'A2' : b < 30 ? 'quiebre' : 'subida';
    for (let b = 0; b < 32; b++) {
      const p = parte(b), ch = prog[Math.floor(b / 2) % prog.length];
      const mot = p === 'B' ? mB : p === 'A2' && b >= 24 ? mC : mA;
      const mel = [];
      for (let s = 0; s < 16; s++) {
        const nn = mot[(b % 2) * 16 + s];
        mel.push(nn && (p === 'A' || p === 'B' || p === 'A2') ? { m: grado(nn.g + (p === 'B' ? 0 : ch % 2)) + 12, d: nn.d } : null);
      }
      compases.push({ p, ch, acorde: acorde(ch), raiz: grado(ch) - 12, mel });
    }
    return compases;
  }

  function crear(AC, salida) {
    const M = AC.createGain(), CMP = AC.createDynamicsCompressor(); M.gain.value = .9; CMP.threshold.value = -16; CMP.ratio.value = 4; CMP.attack.value = .004; CMP.release.value = .2; M.connect(CMP); CMP.connect(salida); /* compresor: que nada sature */
    /* "respiración": el bajo y los acordes bajan un poco con cada bombo, como en la música electrónica */
    const duck = AC.createGain(); duck.connect(M);
    /* eco (3/16) y reverberación generada */
    const eco = AC.createDelay(1.5), ecoFb = AC.createGain(), ecoF = AC.createBiquadFilter(), ecoOut = AC.createGain();
    ecoF.type = 'lowpass'; ecoF.frequency.value = 2600; ecoFb.gain.value = .32; ecoOut.gain.value = .5;
    eco.connect(ecoF); ecoF.connect(ecoFb); ecoFb.connect(eco); ecoF.connect(ecoOut); ecoOut.connect(M);
    const rev = AC.createConvolver(), revOut = AC.createGain(); revOut.gain.value = .35;
    { const len = Math.floor(AC.sampleRate * 2.2), b = AC.createBuffer(2, len, AC.sampleRate);
      for (let ch = 0; ch < 2; ch++) { const d = b.getChannelData(ch); for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, 3); }
      rev.buffer = b; }
    rev.connect(revOut); revOut.connect(M);
    let RUIDO = null;
    function ruido() {
      if (!RUIDO) { RUIDO = AC.createBuffer(1, Math.floor(AC.sampleRate * .5), AC.sampleRate); const d = RUIDO.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; }
      return RUIDO;
    }
    function env(g, t, at, v, dec) { g.gain.setValueAtTime(.0001, t); g.gain.linearRampToValueAtTime(v, t + at); g.gain.exponentialRampToValueAtTime(.0001, t + at + dec); }
    function enviar(nodo, aEco, aRev) {
      if (aEco) { const s = AC.createGain(); s.gain.value = aEco; nodo.connect(s); s.connect(eco); }
      if (aRev) { const s = AC.createGain(); s.gain.value = aRev; nodo.connect(s); s.connect(rev); }
    }
    /* ---------- instrumentos ---------- */
    function bombo(t, v) { if (window.SAMusica && SAMusica.solo && SAMusica.solo !== 'bombo') return;
      const o = AC.createOscillator(), g = AC.createGain();
      o.type = 'sine'; o.frequency.setValueAtTime(150, t); o.frequency.exponentialRampToValueAtTime(42, t + .14);
      env(g, t, .002, .55 * v, .32); o.connect(g); g.connect(M); o.start(t); o.stop(t + .4);
      const c = AC.createBufferSource(), cf = AC.createBiquadFilter(), cg = AC.createGain();
      c.buffer = ruido(); cf.type = 'highpass'; cf.frequency.value = 3000; env(cg, t, .001, .08 * v, .012); c.connect(cf); cf.connect(cg); cg.connect(M); c.start(t); c.stop(t + .03);
      duck.gain.cancelScheduledValues(t); duck.gain.setValueAtTime(.42, t); duck.gain.linearRampToValueAtTime(1, t + .22);
    }
    function caja(t, v, palmas) { if (window.SAMusica && SAMusica.solo && SAMusica.solo !== 'caja') return;
      const s = AC.createBufferSource(), f = AC.createBiquadFilter(), g = AC.createGain();
      s.buffer = ruido(); f.type = 'bandpass'; f.frequency.value = palmas ? 1300 : 2100; f.Q.value = palmas ? 1.6 : .7;
      if (palmas) { g.gain.setValueAtTime(.0001, t); [0, .012, .024].forEach(d => { g.gain.linearRampToValueAtTime(.4 * v, t + d + .001); g.gain.linearRampToValueAtTime(.09 * v, t + d + .01); }); g.gain.exponentialRampToValueAtTime(.0001, t + .2); }
      else env(g, t, .002, .5 * v, .17);
      s.connect(f); f.connect(g); g.connect(M); enviar(g, 0, .25); s.start(t); s.stop(t + .25);
      if (!palmas) { const o = AC.createOscillator(), og = AC.createGain(); o.type = 'triangle'; o.frequency.setValueAtTime(210, t); o.frequency.exponentialRampToValueAtTime(150, t + .07); env(og, t, .001, .12 * v, .09); o.connect(og); og.connect(M); o.start(t); o.stop(t + .12); }
    }
    function platillo(t, v, abierto) { if (window.SAMusica && SAMusica.solo && SAMusica.solo !== 'platillo') return;
      const s = AC.createBufferSource(), f = AC.createBiquadFilter(), g = AC.createGain();
      s.buffer = ruido(); f.type = 'highpass'; f.frequency.value = abierto ? 7000 : 8500;
      env(g, t, .001, (abierto ? .07 : .055) * v, abierto ? .22 : .035); s.connect(f); f.connect(g); g.connect(M); s.start(t); s.stop(t + .3);
    }
    function bajo(m, t, dur, v, brillo) { if (window.SAMusica && SAMusica.solo && SAMusica.solo !== 'bajo') return;
      const f = AC.createBiquadFilter(), g = AC.createGain(), o1 = AC.createOscillator(), o2 = AC.createOscillator();
      o1.type = 'sawtooth'; o2.type = 'square'; o1.frequency.value = hz(m); o2.frequency.value = hz(m - 12); o2.detune.value = 4;
      f.type = 'lowpass'; f.Q.value = 7; f.frequency.setValueAtTime(220, t); f.frequency.linearRampToValueAtTime(260 + 900 * brillo, t + .02); f.frequency.exponentialRampToValueAtTime(240, t + Math.min(.3, dur));
      g.gain.setValueAtTime(.0001, t); g.gain.linearRampToValueAtTime(.055 * v, t + .006); g.gain.setValueAtTime(.05 * v, t + dur * .8); g.gain.exponentialRampToValueAtTime(.0001, t + dur);
      o1.connect(f); o2.connect(f); f.connect(g); g.connect(duck); o1.start(t); o2.start(t); o1.stop(t + dur + .02); o2.stop(t + dur + .02);
    }
    function colchon(ms, t, dur, v, brillo) { if (window.SAMusica && SAMusica.solo && SAMusica.solo !== 'colchon') return;
      const f = AC.createBiquadFilter(), g = AC.createGain();
      f.type = 'lowpass'; f.Q.value = 1; f.frequency.setValueAtTime(500, t); f.frequency.linearRampToValueAtTime(900 + 900 * brillo, t + dur * .5); f.frequency.linearRampToValueAtTime(600, t + dur);
      g.gain.setValueAtTime(.0001, t); g.gain.linearRampToValueAtTime(.018 * v, t + Math.min(.6, dur * .3)); g.gain.setValueAtTime(.018 * v, t + dur * .85); g.gain.linearRampToValueAtTime(.0001, t + dur + .3);
      f.connect(g); g.connect(duck); enviar(g, 0, .6);
      for (const m of ms) for (const dt of [-9, 0, 9]) { const o = AC.createOscillator(); o.type = 'sawtooth'; o.frequency.value = hz(m); o.detune.value = dt; o.connect(f); o.start(t); o.stop(t + dur + .35); }
    }
    function pulsado(m, t, v, brillo, pan) { if (window.SAMusica && SAMusica.solo && SAMusica.solo !== 'pulsado') return;
      const o = AC.createOscillator(), f = AC.createBiquadFilter(), g = AC.createGain();
      o.type = 'square'; o.frequency.value = hz(m); f.type = 'lowpass'; f.Q.value = 3;
      f.frequency.setValueAtTime(800 + 3200 * brillo, t); f.frequency.exponentialRampToValueAtTime(500, t + .14);
      env(g, t, .003, .09 * v, .18); o.connect(f); f.connect(g);
      let out = g; if (AC.createStereoPanner) { const P = AC.createStereoPanner(); P.pan.value = pan; g.connect(P); out = P; }
      out.connect(M); enviar(out, .45, .15); o.start(t); o.stop(t + .25);
    }
    function melodia(m, t, dur, v, tipo, brillo) { if (window.SAMusica && SAMusica.solo && SAMusica.solo !== 'melodia') return;
      const g = AC.createGain(), f = AC.createBiquadFilter(); f.type = 'lowpass'; f.Q.value = 2;
      const os = [];
      if (tipo === 'campana') {
        const a = AC.createOscillator(), b = AC.createOscillator(), bg = AC.createGain();
        a.type = 'sine'; b.type = 'sine'; a.frequency.value = hz(m); b.frequency.value = hz(m) * 2.01; bg.gain.value = .35;
        b.connect(bg); bg.connect(f); a.connect(f); os.push(a, b);
        f.frequency.value = 5000; env(g, t, .004, .12 * v, Math.max(.5, dur));
      } else if (tipo === 'pluck') {
        for (const dt of [-7, 7]) { const o = AC.createOscillator(); o.type = 'sawtooth'; o.frequency.value = hz(m); o.detune.value = dt; o.connect(f); os.push(o); }
        f.frequency.setValueAtTime(900 + 3500 * brillo, t); f.frequency.exponentialRampToValueAtTime(700, t + .3);
        env(g, t, .004, .1 * v, Math.max(.3, dur));
      } else {
        for (const dt of [-12, 0, 12]) { const o = AC.createOscillator(); o.type = 'sawtooth'; o.frequency.value = hz(m); o.detune.value = dt; o.connect(f); os.push(o); }
        const lfo = AC.createOscillator(), lg = AC.createGain(); lfo.frequency.value = 5.5; lg.gain.setValueAtTime(0, t); lg.gain.linearRampToValueAtTime(9, t + .25); lfo.connect(lg);
        for (const o of os) lg.connect(o.detune); lfo.start(t); lfo.stop(t + dur + .1);
        f.frequency.value = 1800 + 1600 * brillo;
        g.gain.setValueAtTime(.0001, t); g.gain.linearRampToValueAtTime(.055 * v, t + .015); g.gain.setValueAtTime(.05 * v, t + dur * .9); g.gain.exponentialRampToValueAtTime(.0001, t + dur + .12);
      }
      f.connect(g); g.connect(M); enviar(g, .35, .3);
      for (const o of os) { o.start(t); o.stop(t + dur + .6); }
    }
    function barrido(t, dur, v) { if (window.SAMusica && SAMusica.solo && SAMusica.solo !== 'barrido') return; /* subida de ruido antes de volver a la parte A */
      const s = AC.createBufferSource(), f = AC.createBiquadFilter(), g = AC.createGain();
      s.buffer = ruido(); s.loop = true; f.type = 'bandpass'; f.Q.value = 2; f.frequency.setValueAtTime(400, t); f.frequency.exponentialRampToValueAtTime(7000, t + dur);
      g.gain.setValueAtTime(.0001, t); g.gain.linearRampToValueAtTime(.06 * v, t + dur); g.gain.linearRampToValueAtTime(.0001, t + dur + .05);
      s.connect(f); f.connect(g); g.connect(M); enviar(g, 0, .4); s.start(t); s.stop(t + dur + .1);
    }

    /* ---------- secuenciador ---------- */
    let tema = null, clave = '', comp = null, paso = 0, prox = 0, vol = 1;
    const CACHE = {};
    function tocar(t, k) {
      if (k === clave && tema) return;
      clave = k; tema = t; paso = 0; prox = AC.currentTime + .08;
      if (!t) return;
      const ck = k + '|' + (t.semilla || 0);
      comp = CACHE[ck] || (CACHE[ck] = componer(t));
    }
    function parar() { tema = null; clave = ''; }
    function tick() {
      if (!tema || !comp || AC.state === 'closed') return;
      const E = ESTILOS[tema.estilo] || ESTILOS.aventura, BT = BATERIA[E.bat], br = E.brillo * (tema.brillo || 1);
      const st = 60 / tema.bpm / 4; /* un paso = semicorchea */
      if (prox < AC.currentTime - .2) prox = AC.currentTime + .05;
      while (prox < AC.currentTime + .2) {
        const b = Math.floor(paso / 16) % comp.length, s = paso % 16, C = comp[b], p = C.p, t = prox;
        const fuerte = p === 'A' || p === 'B' || p === 'A2' || p === 'subida';
        /* batería: en la intro solo platillos y bombo suave; en el quiebre sin bombo */
        if (BT) {
          if (BT.B[s] === 'x' && p !== 'quiebre' && !(p === 'intro' && b < 2)) bombo(t, p === 'intro' ? .7 : 1);
          if (BT.C[s] === 'x' && fuerte) caja(t, 1, false);
          if (BT.P && BT.P[s] === 'x' && (p === 'B' || p === 'A2')) caja(t, .9, true);
          if (BT.H[s] === 'x') platillo(t, (s % 4 === 2 ? 1 : .6) * (p === 'quiebre' ? .5 : 1), false);
          if (BT.A && BT.A[s] === 'x' && fuerte) platillo(t, 1, true);
          if (p === 'subida' && s % 2 === 0) caja(t, .25 + (b % 2) * .35 + s / 40, false);
        }
        if (p === 'subida' && s === 0 && b % 2 === 0) barrido(t, st * 32, 1);
        /* bajo */
        if (p !== 'quiebre') {
          const r = C.raiz, est = E.bajo;
          if (est === 'octavas' && s % 2 === 0) bajo(s % 4 === 2 ? r + 12 : r, t, st * 1.8, 1, br);
          else if (est === 'rodante') bajo(s % 8 === 6 ? r + 7 : r, t, st * .95, .9, br);
          else if (est === 'pulso' && s % 2 === 0) bajo(r, t, st * 1.5, 1.1, br * .8);
          else if (est === 'largo' && s % 8 === 0) bajo(r, t, st * 7.5, .9, br * .6);
          else if (est === 'sincopa' && 'x..x..x.x..x.x..'[s] === 'x') bajo(s === 6 || s === 13 ? r + 12 : r, t, st * 1.6, 1, br);
        }
        /* acordes cada 2 compases */
        if (E.pad && s === 0 && b % 2 === 0) colchon(C.acorde, t, st * 32, p === 'intro' || p === 'quiebre' ? 1.2 : .9, br);
        /* arpegio */
        const ar = E.arp, ac = C.acorde.concat([C.acorde[0] + 12, C.acorde[1] + 12]);
        if (ar && p !== 'intro') {
          const cada = ar === 'lento' ? 4 : ar === 'rapido' ? 1 : 2;
          if (s % cada === 0) {
            const i = Math.floor(s / cada), sec = ar === 'oscuro' ? [0, 0, 3, 0, 1, 0, 3, 2] : ar === 'sube' ? [0, 1, 2, 3, 4, 3, 2, 1] : [0, 2, 1, 3, 2, 4, 3, 1];
            pulsado(ac[sec[i % sec.length]] + 12, t, p === 'quiebre' ? 1.2 : .8, br, i % 2 ? .4 : -.4);
          }
        }
        /* melodía */
        const nm = C.mel[s];
        if (nm) melodia(nm.m, t, st * nm.d * .95, 1, E.mel, br);
        prox += st * (s % 2 === 1 && tema.swing ? 1 - tema.swing : s % 2 === 0 && tema.swing ? 1 + tema.swing : 1);
        paso++;
      }
    }
    return { tocar, parar, tick, salida: M, get clave() { return clave; }, set volumen(v) { vol = v; M.gain.value = .9 * v; } };
  }
  window.SAMusica = { crear, componer, ESTILOS };
})();
