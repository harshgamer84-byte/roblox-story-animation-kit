// Modular Procedural PBR Material & Texture Library for Block World 3D (Browser + Node GLB compatible)
import * as THREE from 'three';

const HAS_DOM = typeof document !== 'undefined' && typeof document.createElement === 'function';
const TEX_CACHE = new Map();

function seededRand(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

function makeCanvasTex(key, w, h, drawFn, repeat = [1, 1], isColor = true) {
  const fullKey = `${key}_${repeat[0]}_${repeat[1]}`;
  if (TEX_CACHE.has(fullKey)) return TEX_CACHE.get(fullKey);
  if (!HAS_DOM) return null;
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  drawFn(c.getContext('2d'), w, h);
  const tex = new THREE.CanvasTexture(c);
  if (isColor) tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeat[0], repeat[1]);
  tex.anisotropy = 8;
  TEX_CACHE.set(fullKey, tex);
  return tex;
}

export const MATERIALS = {
  /** Classic Roblox circular stud plastic (top surface / baseplate / bricks) */
  studPlastic(color = '#4CAF50', repeat = [2, 2], roughness = 0.42) {
    const map = makeCanvasTex(`stud_${color}`, 256, 256, (g, w, h) => {
      g.fillStyle = color;
      g.fillRect(0, 0, w, h);
      const cells = 4;
      const step = w / cells;
      for (let y = 0; y < cells; y++) {
        for (let x = 0; x < cells; x++) {
          const cx = (x + 0.5) * step;
          const cy = (y + 0.5) * step;
          const r = step * 0.28;
          g.fillStyle = 'rgba(0,0,0,0.16)';
          g.beginPath();
          g.arc(cx + 2, cy + 3, r, 0, Math.PI * 2);
          g.fill();
          const grad = g.createRadialGradient(cx - r * 0.3, cy - r * 0.3, r * 0.1, cx, cy, r);
          grad.addColorStop(0, 'rgba(255,255,255,0.28)');
          grad.addColorStop(0.7, 'rgba(255,255,255,0.03)');
          grad.addColorStop(1, 'rgba(0,0,0,0.15)');
          g.fillStyle = grad;
          g.beginPath();
          g.arc(cx, cy, r, 0, Math.PI * 2);
          g.fill();
          g.strokeStyle = 'rgba(255,255,255,0.18)';
          g.lineWidth = 1.5;
          g.stroke();
        }
      }
      g.strokeStyle = 'rgba(0,0,0,0.06)';
      g.lineWidth = 2;
      g.strokeRect(1, 1, w - 2, h - 2);
    }, repeat);
    return new THREE.MeshStandardMaterial({ color: map ? '#ffffff' : color, map, roughness, metalness: 0.04 });
  },

  /** Clean stylized Roblox smooth plastic (characters, modern houses, props) */
  smoothPlastic(color = '#3B82F6', roughness = 0.36, metalness = 0.05) {
    return new THREE.MeshStandardMaterial({ color, roughness, metalness });
  },

  /** Warm wood planks for cabins, fences, town roofs, interiors */
  woodPlank(color = '#9C6B3B', repeat = [2, 2]) {
    const map = makeCanvasTex(`wood_${color}`, 512, 512, (g, w, h) => {
      const rnd = seededRand(42);
      g.fillStyle = color;
      g.fillRect(0, 0, w, h);
      const planks = 8;
      const ph = h / planks;
      for (let i = 0; i < planks; i++) {
        const shade = (rnd() - 0.5) * 28;
        g.fillStyle = shade > 0 ? `rgba(255,235,200,${shade / 255})` : `rgba(20,10,0,${-shade / 255})`;
        g.fillRect(0, i * ph, w, ph);
        g.fillStyle = 'rgba(30,15,5,0.42)';
        g.fillRect(0, i * ph, w, 3);
        for (let k = 0; k < 24; k++) {
          g.fillStyle = 'rgba(40,20,5,0.10)';
          g.fillRect(rnd() * w, i * ph + rnd() * ph, 40 + rnd() * 140, 2);
        }
      }
    }, repeat);
    return new THREE.MeshStandardMaterial({ color: map ? '#ffffff' : color, map, roughness: 0.68, metalness: 0.02 });
  },

  /** Running-bond brick wall for houses, clock tower, town buildings */
  brick(color = '#A84838', mortar = '#D9D2C5', repeat = [2, 2]) {
    const map = makeCanvasTex(`brick_${color}_${mortar}`, 512, 512, (g, w, h) => {
      const rnd = seededRand(101);
      g.fillStyle = mortar;
      g.fillRect(0, 0, w, h);
      const rows = 12, cols = 6;
      const bh = h / rows, bw = w / cols;
      for (let r = 0; r < rows; r++) {
        const off = (r % 2) * (bw * 0.5);
        for (let c = -1; c <= cols; c++) {
          g.fillStyle = color;
          g.fillRect(c * bw + off + 3, r * bh + 3, bw - 6, bh - 6);
          const v = (rnd() - 0.5) * 32;
          g.fillStyle = v > 0 ? `rgba(255,240,220,${v / 255})` : `rgba(0,0,0,${-v / 255})`;
          g.fillRect(c * bw + off + 3, r * bh + 3, bw - 6, bh - 6);
        }
      }
    }, repeat);
    return new THREE.MeshStandardMaterial({ color: map ? '#ffffff' : color, map, roughness: 0.82 });
  },

  /** Ashlar stone masonry for clock towers, castles, statues, burden well */
  stone(color = '#8D959E', repeat = [2, 2]) {
    const map = makeCanvasTex(`stone_${color}`, 512, 512, (g, w, h) => {
      const rnd = seededRand(77);
      g.fillStyle = '#525860';
      g.fillRect(0, 0, w, h);
      const rows = 8, cols = 4;
      const bh = h / rows, bw = w / cols;
      for (let r = 0; r < rows; r++) {
        const off = (r % 2) * (bw * 0.5);
        for (let c = -1; c <= cols; c++) {
          g.fillStyle = color;
          g.fillRect(c * bw + off + 3, r * bh + 3, bw - 6, bh - 6);
          const d = (rnd() - 0.5) * 36;
          g.fillStyle = d > 0 ? `rgba(255,255,255,${d / 255})` : `rgba(0,0,0,${-d / 255})`;
          g.fillRect(c * bw + off + 3, r * bh + 3, bw - 6, bh - 6);
        }
      }
      for (let i = 0; i < 600; i++) {
        g.fillStyle = rnd() > 0.5 ? 'rgba(255,255,255,0.06)' : 'rgba(0,0,0,0.08)';
        g.fillRect(rnd() * w, rnd() * h, 4, 4);
      }
    }, repeat);
    return new THREE.MeshStandardMaterial({ color: map ? '#ffffff' : color, map, roughness: 0.86 });
  },

  /** Town square cobblestone */
  cobble(color = '#7C828C', repeat = [4, 4]) {
    const map = makeCanvasTex(`cobble_${color}`, 512, 512, (g, w, h) => {
      const rnd = seededRand(314);
      g.fillStyle = '#474B52';
      g.fillRect(0, 0, w, h);
      const n = 8, sz = w / n;
      for (let y = 0; y < n; y++) {
        for (let x = 0; x < n; x++) {
          const ox = (y % 2) * (sz * 0.35);
          const px = (x * sz + ox) % w;
          g.fillStyle = color;
          g.beginPath();
          g.roundRect(px + 3, y * sz + 3, sz - 6, sz - 6, 8);
          g.fill();
          const d = (rnd() - 0.5) * 34;
          g.fillStyle = d > 0 ? `rgba(255,255,255,${d / 255})` : `rgba(0,0,0,${-d / 255})`;
          g.fill();
        }
      }
    }, repeat);
    return new THREE.MeshStandardMaterial({ color: map ? '#ffffff' : color, map, roughness: 0.85 });
  },

  /** Asphalt street with dashed center line */
  asphalt(wet = false, repeat = [1, 4]) {
    const map = makeCanvasTex(`asphalt_${wet}`, 512, 512, (g, w, h) => {
      const rnd = seededRand(909);
      g.fillStyle = wet ? '#1F232B' : '#2C313A';
      g.fillRect(0, 0, w, h);
      for (let i = 0; i < 4000; i++) {
        const v = rnd() > 0.5 ? 255 : 0;
        g.fillStyle = `rgba(${v},${v},${v},0.045)`;
        g.fillRect(rnd() * w, rnd() * h, 3, 3);
      }
      // Subtle edge lines
      g.fillStyle = 'rgba(235,235,235,0.75)';
      g.fillRect(24, 0, 10, h);
      g.fillRect(w - 34, 0, 10, h);
      // Dashed yellow center line
      g.fillStyle = '#F6C945';
      for (let y = 20; y < h; y += 128) {
        g.fillRect(w / 2 - 7, y, 14, 72);
      }
    }, repeat);
    return new THREE.MeshStandardMaterial({
      color: map ? '#ffffff' : '#2C313A',
      map,
      roughness: wet ? 0.24 : 0.82,
      metalness: wet ? 0.15 : 0.02,
    });
  },

  /** Stylized grass with subtle blade speckles */
  grass(color = '#4DA656', repeat = [8, 8]) {
    const map = makeCanvasTex(`grass_${color}`, 512, 512, (g, w, h) => {
      const rnd = seededRand(55);
      g.fillStyle = color;
      g.fillRect(0, 0, w, h);
      for (let i = 0; i < 2500; i++) {
        g.fillStyle = rnd() > 0.5 ? 'rgba(255,255,180,0.09)' : 'rgba(10,50,15,0.11)';
        g.fillRect(rnd() * w, rnd() * h, 4 + rnd() * 6, 4 + rnd() * 6);
      }
    }, repeat);
    return new THREE.MeshStandardMaterial({ color: map ? '#ffffff' : color, map, roughness: 0.88 });
  },

  /** Roof shingles */
  roofShingle(color = '#6B342E', repeat = [3, 3]) {
    const map = makeCanvasTex(`roof_${color}`, 256, 256, (g, w, h) => {
      g.fillStyle = color;
      g.fillRect(0, 0, w, h);
      const rows = 8;
      const rh = h / rows;
      for (let r = 0; r < rows; r++) {
        g.fillStyle = 'rgba(0,0,0,0.22)';
        g.fillRect(0, r * rh, w, 3);
        const off = (r % 2) * 16;
        for (let x = off; x < w; x += 32) {
          g.fillStyle = 'rgba(0,0,0,0.16)';
          g.fillRect(x, r * rh, 2, rh);
        }
      }
    }, repeat);
    return new THREE.MeshStandardMaterial({ color: map ? '#ffffff' : color, map, roughness: 0.72 });
  },

  /** Reflective or warm glowing window glass */
  windowGlass(lit = false, tint = '#8CD3FF') {
    if (lit) {
      return new THREE.MeshStandardMaterial({
        color: '#FFE599',
        emissive: '#FFB833',
        emissiveIntensity: 1.4,
        roughness: 0.15,
      });
    }
    return new THREE.MeshPhysicalMaterial({
      color: tint,
      roughness: 0.1,
      metalness: 0.15,
      clearcoat: 1.0,
      transparent: true,
      opacity: 0.82,
    });
  },

  /** Emissive neon / spirit weapon / aura material */
  neon(color = '#00E5FF', intensity = 2.4) {
    return new THREE.MeshStandardMaterial({
      color,
      emissive: color,
      emissiveIntensity: intensity,
      roughness: 0.2,
      metalness: 0.1,
    });
  },

  /** Brushed metal / armor / weapons */
  metal(color = '#D4DCE6', roughness = 0.26, metalness = 0.88) {
    return new THREE.MeshStandardMaterial({ color, roughness, metalness });
  },

  /** Translucent stylized ice / frost */
  ice(color = '#A5F3FC') {
    return new THREE.MeshPhysicalMaterial({
      color,
      emissive: '#22D3EE',
      emissiveIntensity: 0.25,
      roughness: 0.12,
      clearcoat: 1.0,
      transparent: true,
      opacity: 0.78,
    });
  },

  /** Glowing molten lava */
  lava() {
    const map = makeCanvasTex('lava_tex', 256, 256, (g, w, h) => {
      const rnd = seededRand(666);
      g.fillStyle = '#3B0A08';
      g.fillRect(0, 0, w, h);
      for (let i = 0; i < 40; i++) {
        g.strokeStyle = i % 2 === 0 ? '#FF5500' : '#FFCC00';
        g.lineWidth = 4 + rnd() * 8;
        g.beginPath();
        const x = rnd() * w, y = rnd() * h;
        g.moveTo(x, y);
        g.lineTo(x + (rnd() - 0.5) * 140, y + (rnd() - 0.5) * 140);
        g.stroke();
      }
    }, [2, 2]);
    return new THREE.MeshStandardMaterial({
      color: '#FF4500',
      map,
      emissive: '#FF3D00',
      emissiveIntensity: 1.8,
      roughness: 0.45,
    });
  },

  /** Stylized water */
  water(color = '#2B9DF4') {
    return new THREE.MeshPhysicalMaterial({
      color,
      roughness: 0.12,
      metalness: 0.08,
      clearcoat: 1.0,
      transparent: true,
      opacity: 0.84,
    });
  },

  /** Polished marble for courtrooms, chess arenas, statues */
  marble(color = '#F3F0EA') {
    return new THREE.MeshPhysicalMaterial({ color, roughness: 0.22, clearcoat: 0.5 });
  },

  /** Inverted-hull anime/comic black outline material for combat emphasis */
  outline(color = '#0B0D12') {
    return new THREE.MeshBasicMaterial({ color, side: THREE.BackSide });
  },
};
