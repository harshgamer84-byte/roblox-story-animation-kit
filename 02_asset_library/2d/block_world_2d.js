// Procedural 2D Canvas Block-World Character, Parallax Environment, Weapons & Viral Caption Library
// Drop-in reusable ES module for 2D Shorts, Longform, HTML5 interactive apps, and ai-video-editor motion graphics.

export const PALETTES_2D = {
  sunnyTown: { skyTop: '#2D7DD2', skyBot: '#D8F3FF', sun: '#FFF3B0', mtnFar: '#7C98B3', mtnNear: '#587894', ground: '#4CA652', road: '#2D333E' },
  goldenSunset: { skyTop: '#28235C', skyBot: '#FF9E53', sun: '#FFD17A', mtnFar: '#5D3A6A', mtnNear: '#3E2549', ground: '#3B6E42', road: '#23202B' },
  stormRain: { skyTop: '#16202E', skyBot: '#4E657D', sun: '#94A3B8', mtnFar: '#2B3A4C', mtnNear: '#1E293B', ground: '#2C4D36', road: '#1B2029' },
  worldOnFire: { skyTop: '#1E0806', skyBot: '#FF6A1A', sun: '#FFCC33', mtnFar: '#6E2214', mtnNear: '#42120A', ground: '#3B2318', road: '#1C1414' },
  nightNeon: { skyTop: '#050814', skyBot: '#1B2D5E', sun: '#E0F2FE', mtnFar: '#121D3D', mtnNear: '#0B1228', ground: '#1A362C', road: '#131724' },
};

/** Draw layered 2D parallax town background (sky, sun/moon, clouds, mountains, clock tower, houses, street) */
export function drawTownBackground2D(ctx, w, h, opts = {}) {
  const { mood = 'sunnyTown', t = 0, scrollX = 0, litWindows = false } = opts;
  const P = PALETTES_2D[mood] || PALETTES_2D.sunnyTown;
  const horizon = h * 0.64;

  // Sky gradient
  const grad = ctx.createLinearGradient(0, 0, 0, horizon);
  grad.addColorStop(0, P.skyTop);
  grad.addColorStop(1, P.skyBot);
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, w, horizon);

  // Sun / Moon disc + halo
  const sx = w * 0.76, sy = h * 0.16;
  const halo = ctx.createRadialGradient(sx, sy, 10, sx, sy, w * 0.22);
  halo.addColorStop(0, P.sun);
  halo.addColorStop(1, 'rgba(255,255,255,0)');
  ctx.fillStyle = halo;
  ctx.beginPath(); ctx.arc(sx, sy, w * 0.22, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = P.sun;
  ctx.beginPath(); ctx.arc(sx, sy, Math.min(w, h) * 0.055, 0, Math.PI * 2); ctx.fill();

  // Procedural drifting clouds
  ctx.fillStyle = mood === 'nightNeon' ? 'rgba(80,115,180,0.22)' : 'rgba(255,255,255,0.72)';
  for (let i = 0; i < 6; i++) {
    const cx = (((i * 290 + t * 18 - scrollX * 0.12) % (w + 300)) + (w + 300)) % (w + 300) - 150;
    const cy = h * (0.10 + (i % 3) * 0.08);
    ctx.beginPath();
    ctx.roundRect(cx, cy, 150, 36, 18);
    ctx.roundRect(cx + 30, cy - 20, 86, 36, 18);
    ctx.fill();
  }

  // Far & Near Mountain Ranges (parallax)
  const drawRange = (col, baseH, amp, speed, step) => {
    ctx.fillStyle = col;
    ctx.beginPath();
    ctx.moveTo(0, horizon);
    for (let x = -step; x <= w + step; x += step) {
      const idx = Math.floor((x + scrollX * speed) / step);
      const px = x - ((scrollX * speed) % step);
      const peak = baseH + Math.abs(Math.sin(idx * 1.73)) * amp;
      ctx.lineTo(px, horizon - peak);
    }
    ctx.lineTo(w, horizon);
    ctx.closePath();
    ctx.fill();
  };
  drawRange(P.mtnFar, h * 0.10, h * 0.14, 0.2, 160);
  drawRange(P.mtnNear, h * 0.05, h * 0.10, 0.35, 130);

  // Midground Iconic Clock Tower
  const tx = w * 0.5 - (scrollX * 0.5) % (w * 1.4);
  const tw = Math.min(w, h) * 0.12, th = h * 0.34;
  ctx.fillStyle = '#B59B7D';
  ctx.fillRect(tx - tw / 2, horizon - th, tw, th);
  ctx.fillStyle = '#2C4257';
  ctx.beginPath();
  ctx.moveTo(tx - tw * 0.65, horizon - th);
  ctx.lineTo(tx, horizon - th - tw * 0.9);
  ctx.lineTo(tx + tw * 0.65, horizon - th);
  ctx.closePath(); ctx.fill();
  // Illuminated clock dial
  ctx.fillStyle = '#FFFBEB';
  ctx.strokeStyle = '#FACC15'; ctx.lineWidth = 4;
  ctx.beginPath(); ctx.arc(tx, horizon - th + tw * 0.55, tw * 0.32, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  ctx.strokeStyle = '#1E293B'; ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(tx, horizon - th + tw * 0.55);
  ctx.lineTo(tx + Math.sin(t * 0.4) * tw * 0.22, horizon - th + tw * 0.55 - Math.cos(t * 0.4) * tw * 0.22);
  ctx.stroke();

  // Modular Town Houses along horizon
  const hCols = ['#F2E5D5', '#A84838', '#D9A76A', '#DCEEFF', '#E5D5C5'];
  const rCols = ['#9E3A32', '#374151', '#2F5D50', '#2C4257', '#6B342E'];
  for (let i = -1; i < 6; i++) {
    const hx = i * 240 - ((scrollX * 0.65) % 240);
    if (Math.abs(hx + 80 - tx) < tw * 1.1) continue;
    const bw = 155, bh = 115 + (Math.abs(i) % 2) * 35;
    ctx.fillStyle = hCols[Math.abs(i) % hCols.length];
    ctx.fillRect(hx, horizon - bh, bw, bh);
    ctx.fillStyle = rCols[Math.abs(i) % rCols.length];
    ctx.beginPath();
    ctx.moveTo(hx - 14, horizon - bh);
    ctx.lineTo(hx + bw / 2, horizon - bh - 56);
    ctx.lineTo(hx + bw + 14, horizon - bh);
    ctx.closePath(); ctx.fill();
    // Windows
    ctx.fillStyle = litWindows || mood === 'nightNeon' ? '#FDE047' : '#93C5FD';
    ctx.fillRect(hx + 22, horizon - bh + 26, 36, 36);
    ctx.fillRect(hx + bw - 58, horizon - bh + 26, 36, 36);
    ctx.fillStyle = '#5C3A21';
    ctx.fillRect(hx + bw / 2 - 18, horizon - 52, 36, 52);
  }

  // Grass + Sidewalk + Asphalt Street
  ctx.fillStyle = P.ground;
  ctx.fillRect(0, horizon, w, h - horizon);
  const roadTop = horizon + (h - horizon) * 0.22;
  const roadH = (h - horizon) * 0.52;
  ctx.fillStyle = '#B7BEC7';
  ctx.fillRect(0, roadTop - 16, w, 16);
  ctx.fillStyle = P.road;
  ctx.fillRect(0, roadTop, w, roadH);
  // Dashed yellow lane markings
  ctx.fillStyle = '#F6C945';
  for (let x = -80; x < w + 80; x += 110) {
    ctx.fillRect(x - ((scrollX * 1.1) % 110), roadTop + roadH * 0.47, 58, 8);
  }
}

/** Draw a 2D stylized blocky character with expressive face & weapon */
export function drawBlockCharacter2D(ctx, x, y, scale = 1, opts = {}) {
  const {
    skin = '#F5CD89', shirt = '#2563EB', pants = '#1E293B', hair = '#3B2314',
    emotion = 'determined', anim = 'idle', t = 0, facing = 1, weapon = null, glowColor = '#00E5FF',
  } = opts;
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(scale * facing, scale);

  const bob = anim === 'walk' || anim === 'run' ? Math.abs(Math.sin(t * 9)) * -10 : Math.sin(t * 3) * 3;
  const sw = anim === 'run' ? Math.sin(t * 11) * 0.65 : anim === 'walk' ? Math.sin(t * 6) * 0.42 : 0;

  // Ground drop shadow
  ctx.fillStyle = 'rgba(0,0,0,0.28)';
  ctx.beginPath(); ctx.ellipse(0, 4, 48, 13, 0, 0, Math.PI * 2); ctx.fill();

  ctx.translate(0, bob);
  ctx.lineWidth = 4;
  ctx.strokeStyle = '#111827';

  // Legs
  const drawLimb = (lx, ly, w, h, ang, col) => {
    ctx.save(); ctx.translate(lx, ly); ctx.rotate(ang);
    ctx.fillStyle = col;
    ctx.beginPath(); ctx.roundRect(-w / 2, 0, w, h, 6); ctx.fill(); ctx.stroke();
    ctx.restore();
  };
  drawLimb(-16, -68, 28, 68, sw, pants);
  drawLimb(16, -68, 28, 68, -sw, pants);

  // Back arm
  drawLimb(-38, -142, 24, 68, -sw * 0.9, shirt);

  // Torso
  ctx.fillStyle = shirt;
  ctx.beginPath(); ctx.roundRect(-34, -148, 68, 82, 8); ctx.fill(); ctx.stroke();

  // Head
  ctx.save(); ctx.translate(0, -178);
  ctx.fillStyle = skin;
  ctx.beginPath(); ctx.roundRect(-30, -32, 60, 58, 10); ctx.fill(); ctx.stroke();
  // Spiky hair
  ctx.fillStyle = hair;
  ctx.beginPath();
  ctx.moveTo(-32, -16); ctx.lineTo(-22, -44); ctx.lineTo(-4, -34);
  ctx.lineTo(14, -46); ctx.lineTo(32, -26); ctx.lineTo(32, -12); ctx.lineTo(-32, -12);
  ctx.closePath(); ctx.fill(); ctx.stroke();

  // Eyes & Mouth
  if (emotion === 'glowingEyes') {
    ctx.fillStyle = glowColor; ctx.shadowColor = glowColor; ctx.shadowBlur = 14;
    ctx.fillRect(-16, -8, 12, 8); ctx.fillRect(6, -8, 12, 8);
    ctx.shadowBlur = 0;
  } else {
    ctx.fillStyle = '#111827';
    ctx.beginPath(); ctx.arc(-10, -4, 5, 0, Math.PI * 2); ctx.arc(14, -4, 5, 0, Math.PI * 2); ctx.fill();
  }
  ctx.strokeStyle = '#111827'; ctx.lineWidth = 3.5;
  ctx.beginPath();
  if (emotion === 'shocked') {
    ctx.arc(4, 14, 7, 0, Math.PI * 2);
  } else if (emotion === 'angry' || emotion === 'determined') {
    ctx.moveTo(-8, 14); ctx.lineTo(16, 12);
  } else {
    ctx.arc(4, 10, 9, 0.1 * Math.PI, 0.9 * Math.PI);
  }
  ctx.stroke();
  ctx.restore();

  // Front arm + optional weapon
  const armAng = anim === 'slash' ? -1.4 + Math.sin(t * 10) * 1.1 : anim === 'punch' ? -1.55 : sw * 0.9;
  ctx.save(); ctx.translate(38, -142); ctx.rotate(armAng);
  ctx.fillStyle = shirt;
  ctx.beginPath(); ctx.roundRect(-12, 0, 24, 68, 6); ctx.fill(); ctx.stroke();
  if (weapon === 'spiritSword') {
    ctx.fillStyle = '#FACC15'; ctx.fillRect(-16, 56, 32, 10);
    ctx.fillStyle = glowColor; ctx.shadowColor = glowColor; ctx.shadowBlur = 16;
    ctx.beginPath(); ctx.moveTo(-8, 66); ctx.lineTo(8, 66); ctx.lineTo(0, 152); ctx.closePath(); ctx.fill();
    ctx.shadowBlur = 0;
  }
  ctx.restore();
  ctx.restore();
}

/** Draw Anime Comic Speed Lines around edges for combat & twist hooks */
export function drawSpeedLines2D(ctx, w, h, t = 0, color = 'rgba(255,255,255,0.45)') {
  ctx.save();
  ctx.translate(w / 2, h / 2);
  ctx.strokeStyle = color;
  for (let i = 0; i < 36; i++) {
    const a = (i / 36) * Math.PI * 2 + Math.floor(t * 12) * 0.05;
    const r0 = Math.min(w, h) * (0.34 + (i % 4) * 0.04);
    const r1 = Math.max(w, h) * 0.8;
    ctx.lineWidth = 2 + (i % 3) * 2;
    ctx.beginPath();
    ctx.moveTo(Math.cos(a) * r0, Math.sin(a) * r0);
    ctx.lineTo(Math.cos(a) * r1, Math.sin(a) * r1);
    ctx.stroke();
  }
  ctx.restore();
}

/** Draw Shorts Safe-Zone Bold Pop Caption (calibrated y=70% clear of YouTube UI overlays) */
export function drawViralCaption2D(ctx, w, h, words = [], activeIdx = 0, popScale = 1.08, activeColor = '#FFE03D') {
  const y = h > w ? h * 0.70 : h * 0.84;
  const fontSize = h > w ? 76 : 54;
  ctx.save();
  ctx.font = `900 ${fontSize}px Inter, "Arial Black", sans-serif`;
  ctx.textBaseline = 'middle';
  const gap = fontSize * 0.28;
  const widths = words.map((wd) => ctx.measureText(wd.toUpperCase()).width);
  const totalW = widths.reduce((a, b) => a + b, 0) + gap * Math.max(0, words.length - 1);
  let cx = (w - totalW) / 2;
  words.forEach((wd, i) => {
    const txt = wd.toUpperCase();
    const isAct = i === activeIdx;
    const bw = widths[i];
    ctx.save();
    ctx.translate(cx + bw / 2, y);
    if (isAct) ctx.scale(popScale, popScale);
    ctx.lineJoin = 'round';
    ctx.lineWidth = Math.round(fontSize * 0.22);
    ctx.strokeStyle = '#090B10';
    ctx.strokeText(txt, -bw / 2, 0);
    ctx.fillStyle = isAct ? activeColor : '#FFFFFF';
    ctx.fillText(txt, -bw / 2, 0);
    ctx.restore();
    cx += bw + gap;
  });
  ctx.restore();
}

/** Draw viral comic stickers on spoken accent words ("???", "!!!", "ZZZ", "1 HOUR LATER", "AURA: 97%") */
export function drawComicSticker2D(ctx, text = '???', x = 540, y = 420, scale = 1, t = 0, bg = '#FFE03D', fg = '#111827') {
  ctx.save();
  const pop = scale * (1 + 0.08 * Math.sin(t * 14));
  ctx.translate(x, y);
  ctx.rotate(Math.sin(t * 7) * 0.06 - 0.08);
  ctx.scale(pop, pop);
  ctx.font = '900 44px Inter, "Arial Black", sans-serif';
  const tw = ctx.measureText(text).width;
  const padX = 24, bw = tw + padX * 2, bh = 66;
  ctx.fillStyle = '#0B0D12';
  ctx.beginPath(); ctx.roundRect(-bw / 2 + 6, -bh / 2 + 6, bw, bh, 14); ctx.fill();
  ctx.fillStyle = bg;
  ctx.strokeStyle = '#0B0D12'; ctx.lineWidth = 6;
  ctx.beginPath(); ctx.roundRect(-bw / 2, -bh / 2, bw, bh, 14); ctx.fill(); ctx.stroke();
  ctx.fillStyle = fg; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.fillText(text, 0, 2);
  ctx.restore();
}

