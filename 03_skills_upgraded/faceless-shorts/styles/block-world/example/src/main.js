// Block World 3D main player & capture bridge (supports 9:16 Shorts and 16:9 Longform)
import { W, H, IS_LONGFORM } from './core/engine.js';
import { initTiming, duration as getDuration, lines, words } from './core/timing.js';
import { buildShots } from './shots.js';

const cv = document.getElementById('cv');
const gl = document.getElementById('gl');
cv.width = W; cv.height = H;
const ctx = cv.getContext('2d');

const OP = (window.OP = { ready: false, bootError: null });

function drawSafeCaptions(t) {
  const wds = words();
  if (!wds || !wds.length) return;
  // Find active 1-3 word chunk
  const idx = wds.findIndex((w) => t >= w.s && t <= w.e + 0.15);
  if (idx < 0) return;
  const chunkStart = Math.floor(idx / 3) * 3;
  const chunk = wds.slice(chunkStart, chunkStart + 3);
  const activeInChunk = idx - chunkStart;

  const y = IS_LONGFORM ? H * 0.86 : H * 0.70; // calibrated mobile safe-zone (y=70%)
  let fontSize = IS_LONGFORM ? 56 : 78;
  ctx.save();
  ctx.font = `900 ${fontSize}px Inter, "Arial Black", system-ui, sans-serif`;
  ctx.textBaseline = 'middle';
  let gap = fontSize * 0.26;
  let widths = chunk.map((w) => ctx.measureText(w.w.toUpperCase()).width);
  let totalW = widths.reduce((a, b) => a + b, 0) + gap * Math.max(0, chunk.length - 1);
  const maxW = W * 0.84;
  if (totalW > maxW) {
    const scaleFit = maxW / totalW;
    fontSize = Math.max(36, Math.floor(fontSize * scaleFit));
    ctx.font = `900 ${fontSize}px Inter, "Arial Black", system-ui, sans-serif`;
    gap = fontSize * 0.26;
    widths = chunk.map((w) => ctx.measureText(w.w.toUpperCase()).width);
    totalW = widths.reduce((a, b) => a + b, 0) + gap * Math.max(0, chunk.length - 1);
  }
  let x = (W - totalW) / 2;
  chunk.forEach((w, i) => {
    const txt = w.w.toUpperCase();
    const isAct = i === activeInChunk;
    const pop = isAct ? 1.0 + 0.10 * Math.exp(-Math.max(0, t - w.s) * 14) : 1.0;
    ctx.save();
    ctx.translate(x + widths[i] / 2, y);
    ctx.scale(pop, pop);
    ctx.lineJoin = 'round';
    ctx.lineWidth = Math.round(fontSize * 0.22);
    ctx.strokeStyle = '#07090F';
    ctx.strokeText(txt, -widths[i] / 2, 0);
    ctx.fillStyle = isAct ? '#FFE03D' : '#FFFFFF';
    ctx.fillText(txt, -widths[i] / 2, 0);
    ctx.restore();
    x += widths[i] + gap;
  });
  ctx.restore();
}

async function boot() {
  try {
    await initTiming();
    const { shots, cues } = buildShots(gl, ctx);
    const dur = getDuration();

    const draw = (t) => {
      const clamped = Math.max(0, Math.min(dur - 0.001, t));
      let cur = shots[0];
      for (const s of shots) {
        if (clamped >= s.at) cur = s;
      }
      const next = shots[shots.indexOf(cur) + 1];
      const end = next ? next.at : dur;
      const d = Math.max(0.05, end - cur.at);
      const lt = clamped - cur.at;
      const blit = () => ctx.drawImage(gl, 0, 0, W, H);
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.clearRect(0, 0, W, H);
      cur.draw(lt, d, clamped, blit);
      drawSafeCaptions(clamped);
    };

    OP.duration = () => dur;
    OP.shots = () => shots.map((s, i) => ({ id: s.id, at: s.at, end: shots[i + 1]?.at ?? dur, note: s.note }));
    OP.captions = () => words().map((w) => ({ s: w.s, e: w.e, text: w.w }));
    OP.cues = () => cues;
    OP.draw = draw;
    OP.frame = (t, q = 0.92) => { draw(t); return cv.toDataURL('image/jpeg', q); };
    OP.ready = true;
    draw(0);

    // Interactive browser preview mode
    if (!location.search.includes('capture')) {
      const btn = document.getElementById('play');
      btn.hidden = false;
      btn.onclick = () => {
        btn.hidden = true;
        const t0 = performance.now();
        const loop = (now) => {
          const el = ((now - t0) / 1000) % dur;
          draw(el);
          requestAnimationFrame(loop);
        };
        requestAnimationFrame(loop);
      };
    }
  } catch (err) {
    OP.bootError = String(err?.stack || err);
    console.error(err);
  }
}

boot();
