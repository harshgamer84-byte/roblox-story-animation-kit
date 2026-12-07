// Modular 3D Environments, Architecture, Clock Tower, Streets, Terrain, Mountains & Story Arenas
import * as THREE from 'three';
import { MATERIALS } from './materials.js';

function box(w, h, d, mat, x = 0, y = 0, z = 0) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
  m.position.set(x, y, z);
  m.castShadow = true;
  m.receiveShadow = true;
  return m;
}

/** 1. Modular Suburban / Town House (varied styles: suburban, cottage, medieval, modern, shop) */
export function buildHouse(opts = {}) {
  const {
    style = 'suburban',
    wallColor = '#E8DFD1',
    roofColor = '#8B3A32',
    trimColor = '#F8FAFC',
    litWindows = false,
    floors = 1,
    width = 5.4,
    depth = 4.8,
  } = opts;

  const g = new THREE.Group();
  g.name = `House_${style}`;
  const wallH = floors * 2.8;
  const wallM = style === 'medieval' ? MATERIALS.stone('#C8C0B4', [2, 2])
    : style === 'cottage' ? MATERIALS.woodPlank(wallColor, [2, 2])
    : style === 'brick' ? MATERIALS.brick(wallColor, '#E5DED0', [2, 2])
    : MATERIALS.smoothPlastic(wallColor, 0.55);
  const trimM = MATERIALS.smoothPlastic(trimColor, 0.45);
  const roofM = MATERIALS.roofShingle(roofColor, [3, 2]);
  const winM = MATERIALS.windowGlass(litWindows);
  const doorM = MATERIALS.woodPlank('#5C3A21', [1, 1]);

  // Foundation plinth
  g.add(box(width + 0.3, 0.35, depth + 0.3, MATERIALS.stone('#7A828C', [2, 1]), 0, 0.175, 0));
  // Main body
  g.add(box(width, wallH, depth, wallM, 0, 0.35 + wallH / 2, 0));

  // Medieval timber framing beams
  if (style === 'medieval') {
    const beamM = MATERIALS.woodPlank('#4A2E1B', [1, 1]);
    for (const sx of [-width / 2, 0, width / 2]) {
      g.add(box(0.22, wallH, 0.22, beamM, sx, 0.35 + wallH / 2, depth / 2 + 0.02));
      g.add(box(0.22, wallH, 0.22, beamM, sx, 0.35 + wallH / 2, -depth / 2 - 0.02));
    }
    g.add(box(width + 0.2, 0.22, depth + 0.2, beamM, 0, 0.35 + wallH * 0.5, 0));
  }

  // Pitched Roof (extruded triangular prism / 4-sided pyramid hip roof)
  const roofH = style === 'modern' ? 0.35 : 2.1;
  if (style === 'modern') {
    g.add(box(width + 0.5, 0.32, depth + 0.5, trimM, 0, 0.35 + wallH + 0.16, 0));
  } else {
    const roofGeo = new THREE.ConeGeometry(Math.max(width, depth) * 0.78, roofH, 4);
    const roof = new THREE.Mesh(roofGeo, roofM);
    roof.rotation.y = Math.PI / 4;
    roof.scale.set(width / Math.max(width, depth) * 1.06, 1, depth / Math.max(width, depth) * 1.06);
    roof.position.y = 0.35 + wallH + roofH / 2;
    roof.castShadow = true;
    roof.receiveShadow = true;
    g.add(roof);
    // Chimney
    g.add(box(0.65, 1.5, 0.65, MATERIALS.brick('#8C3B2B'), width * 0.28, 0.35 + wallH + roofH * 0.55, -depth * 0.18));
  }

  // Front Door + Porch Steps
  g.add(box(1.05, 2.0, 0.12, doorM, 0, 1.35, depth / 2 + 0.02));
  g.add(box(1.22, 2.15, 0.08, trimM, 0, 1.38, depth / 2));
  const knob = new THREE.Mesh(new THREE.SphereGeometry(0.055, 8, 8), MATERIALS.metal('#FACC15', 0.2, 0.9));
  knob.position.set(0.36, 1.3, depth / 2 + 0.10);
  g.add(knob);
  g.add(box(2.0, 0.2, 1.1, MATERIALS.woodPlank('#8A6240'), 0, 0.25, depth / 2 + 0.55));

  // Windows per floor (front + sides)
  for (let fl = 0; fl < floors; fl++) {
    const wy = 1.7 + fl * 2.8;
    for (const sx of [-width * 0.31, width * 0.31]) {
      g.add(box(1.02, 1.02, 0.1, trimM, sx, wy, depth / 2 + 0.01));
      g.add(box(0.86, 0.86, 0.12, winM, sx, wy, depth / 2 + 0.02));
      g.add(box(0.06, 0.86, 0.14, trimM, sx, wy, depth / 2 + 0.03));
      g.add(box(0.86, 0.06, 0.14, trimM, sx, wy, depth / 2 + 0.03));
    }
    if (fl > 0) {
      g.add(box(1.02, 1.02, 0.1, trimM, 0, wy, depth / 2 + 0.01));
      g.add(box(0.86, 0.86, 0.12, winM, 0, wy, depth / 2 + 0.02));
    }
    // Side windows
    for (const side of [-1, 1]) {
      g.add(box(0.1, 1.0, 1.0, trimM, side * (width / 2 + 0.01), wy, 0));
      g.add(box(0.12, 0.84, 0.84, winM, side * (width / 2 + 0.02), wy, 0));
    }
  }
  return g;
}

/** 2. Iconic Town Clock Tower (working animated hour/minute hands + illuminated face + belfry spire) */
export function buildClockTower(opts = {}) {
  const { height = 14.5, bodyColor = '#B59B7D', roofColor = '#2C4257', glowFace = true } = opts;
  const g = new THREE.Group();
  g.name = 'TownClockTower';

  const stoneM = MATERIALS.stone(bodyColor, [2, 4]);
  const trimM = MATERIALS.stone('#D8CFC2', [1, 1]);
  const roofM = MATERIALS.roofShingle(roofColor, [2, 2]);
  const goldM = MATERIALS.metal('#FACC15', 0.22, 0.88);
  const darkM = MATERIALS.metal('#1E293B', 0.3, 0.8);

  // Base pedestal
  g.add(box(4.4, 2.4, 4.4, trimM, 0, 1.2, 0));
  // Archway door
  g.add(box(1.4, 2.1, 0.18, MATERIALS.woodPlank('#4A2E1B'), 0, 1.05, 2.2));
  // Main shaft
  const shaftH = height - 6.0;
  g.add(box(3.5, shaftH, 3.5, stoneM, 0, 2.4 + shaftH / 2, 0));
  // Corner quoins / vertical pilasters
  for (const sx of [-1.75, 1.75]) {
    for (const sz of [-1.75, 1.75]) {
      g.add(box(0.32, shaftH + 0.2, 0.32, trimM, sx, 2.4 + shaftH / 2, sz));
    }
  }
  // Cornice ledge
  const clockBaseY = 2.4 + shaftH;
  g.add(box(4.1, 0.45, 4.1, trimM, 0, clockBaseY, 0));
  // Clock housing cube
  const clockY = clockBaseY + 1.85;
  g.add(box(3.7, 3.3, 3.7, stoneM, 0, clockY, 0));

  // 4 Working Clock Faces (+Z, -Z, +X, -X)
  const faceMat = glowFace
    ? new THREE.MeshStandardMaterial({ color: '#FFFDF5', emissive: '#FFE8A3', emissiveIntensity: 0.22, roughness: 0.3 })
    : MATERIALS.marble('#FFFDF5');
  const hands = [];
  const dirs = [
    [0, 0, 1.88, 0],
    [0, 0, -1.88, Math.PI],
    [1.88, 0, 0, Math.PI / 2],
    [-1.88, 0, 0, -Math.PI / 2],
  ];
  for (const [dx, dy, dz, ry] of dirs) {
    const fg = new THREE.Group();
    fg.position.set(dx, clockY + dy, dz);
    fg.rotation.y = ry;
    const rim = new THREE.Mesh(new THREE.TorusGeometry(1.22, 0.11, 10, 28), goldM);
    const dial = new THREE.Mesh(new THREE.CircleGeometry(1.18, 28), faceMat);
    fg.add(rim, dial);
    // 12 hour tick marks
    for (let h = 0; h < 12; h++) {
      const a = (h / 12) * Math.PI * 2;
      const tick = box(0.06, h % 3 === 0 ? 0.22 : 0.12, 0.04, darkM, Math.sin(a) * 0.96, Math.cos(a) * 0.96, 0.03);
      tick.rotation.z = -a;
      fg.add(tick);
    }
    const hourPivot = new THREE.Group();
    hourPivot.position.z = 0.06;
    hourPivot.add(box(0.09, 0.62, 0.04, darkM, 0, 0.26, 0));
    const minPivot = new THREE.Group();
    minPivot.position.z = 0.09;
    minPivot.add(box(0.06, 0.92, 0.04, darkM, 0, 0.40, 0));
    const pin = new THREE.Mesh(new THREE.SphereGeometry(0.08, 8, 8), goldM);
    pin.position.z = 0.11;
    fg.add(hourPivot, minPivot, pin);
    hands.push({ hourPivot, minPivot });
    g.add(fg);
  }

  // Belfry + Brass Bell + Spire Roof
  const belfryY = clockY + 2.2;
  g.add(box(3.9, 0.35, 3.9, trimM, 0, belfryY - 0.5, 0));
  for (const sx of [-1.2, 1.2]) {
    for (const sz of [-1.2, 1.2]) {
      g.add(box(0.32, 1.8, 0.32, trimM, sx, belfryY + 0.5, sz));
    }
  }
  const bell = new THREE.Mesh(new THREE.ConeGeometry(0.55, 0.9, 12), goldM);
  bell.position.y = belfryY + 0.45;
  g.add(bell);
  const spire = new THREE.Mesh(new THREE.ConeGeometry(2.65, 4.6, 4), roofM);
  spire.rotation.y = Math.PI / 4;
  spire.position.y = belfryY + 3.6;
  spire.castShadow = true;
  g.add(spire);
  const finial = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.08, 1.4, 8), goldM);
  finial.position.y = belfryY + 6.4;
  g.add(finial);

  g.userData.setTime = (hours = 11, minutes = 55) => {
    const mAng = -(minutes / 60) * Math.PI * 2;
    const hAng = -(((hours % 12) + minutes / 60) / 12) * Math.PI * 2;
    for (const h of hands) {
      h.minPivot.rotation.z = mAng;
      h.hourPivot.rotation.z = hAng;
    }
  };
  g.userData.setTime(11, 55);
  return g;
}

/** 3. Modular Town Street Segment (asphalt road, curbs, sidewalks, streetlamps, hydrant, bench, trees) */
export function buildStreetSegment(opts = {}) {
  const { length = 24, roadWidth = 6.4, lampsOn = false, wet = false, withCrosswalk = true } = opts;
  const g = new THREE.Group();
  g.name = 'TownStreetSegment';

  const road = box(roadWidth, 0.14, length, MATERIALS.asphalt(wet, [1, Math.max(1, Math.round(length / 6))]), 0, 0.07, 0);
  g.add(road);

  // Sidewalks + Curbs
  const walkM = MATERIALS.stone('#B7BEC7', [1, Math.round(length / 3)]);
  const curbM = MATERIALS.stone('#8C949E');
  for (const s of [-1, 1]) {
    g.add(box(2.4, 0.24, length, walkM, s * (roadWidth / 2 + 1.2), 0.12, 0));
    g.add(box(0.24, 0.28, length, curbM, s * (roadWidth / 2 + 0.12), 0.14, 0));
  }

  // Zebra Crosswalk at front end
  if (withCrosswalk) {
    const stripeM = MATERIALS.smoothPlastic('#F8FAFC', 0.6);
    for (let x = -roadWidth / 2 + 0.7; x <= roadWidth / 2 - 0.7; x += 0.9) {
      g.add(box(0.48, 0.02, 2.2, stripeM, x, 0.15, length * 0.35));
    }
  }

  // Streetlamps
  const poleM = MATERIALS.metal('#27303D', 0.35, 0.8);
  const bulbM = lampsOn ? MATERIALS.neon('#FFE499', 2.8) : MATERIALS.windowGlass(false, '#E2E8F0');
  for (let z = -length / 2 + 4; z <= length / 2 - 4; z += 8) {
    for (const s of [-1, 1]) {
      const lx = s * (roadWidth / 2 + 0.65);
      g.add(box(0.16, 4.4, 0.16, poleM, lx, 2.35, z));
      g.add(box(1.1, 0.12, 0.14, poleM, lx - s * 0.45, 4.5, z));
      g.add(box(0.45, 0.16, 0.28, bulbM, lx - s * 0.9, 4.38, z));
      if (lampsOn) {
        const pl = new THREE.PointLight('#FFD782', 8, 12, 1.6);
        pl.position.set(lx - s * 0.9, 4.1, z);
        g.add(pl);
      }
    }
  }

  // Red Fire Hydrant + Park Bench
  const hyd = new THREE.Group();
  hyd.position.set(roadWidth / 2 + 0.65, 0.24, -2);
  hyd.add(new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.16, 0.62, 10), MATERIALS.smoothPlastic('#DC2626', 0.35)));
  hyd.children[0].position.y = 0.31;
  g.add(hyd);

  const bench = new THREE.Group();
  bench.position.set(-(roadWidth / 2 + 1.5), 0.24, 1.5);
  bench.rotation.y = Math.PI / 2;
  bench.add(box(1.6, 0.08, 0.46, MATERIALS.woodPlank('#7C4D2B'), 0, 0.44, 0));
  bench.add(box(1.6, 0.42, 0.08, MATERIALS.woodPlank('#7C4D2B'), 0, 0.72, -0.22));
  bench.add(box(0.1, 0.44, 0.44, poleM, -0.68, 0.22, 0));
  bench.add(box(0.1, 0.44, 0.44, poleM, 0.68, 0.22, 0));
  g.add(bench);

  return g;
}

/** 4. Stylized Blocky / Low-Poly Tree (Oak, Pine, Autumn, Cherry Blossom) */
export function buildTree(type = 'oak', scale = 1.0) {
  const g = new THREE.Group();
  g.name = `Tree_${type}`;
  const trunkM = MATERIALS.woodPlank('#6B4423', [1, 2]);
  const leafColors = {
    oak: '#3D9949',
    pine: '#236B38',
    autumn: '#E06B26',
    cherry: '#F49AC2',
    dead: '#4A423D',
  };
  const leafM = MATERIALS.studPlastic(leafColors[type] || '#3D9949', [1, 1], 0.65);
  g.add(box(0.48, 2.2, 0.48, trunkM, 0, 1.1, 0));

  if (type === 'pine') {
    for (let i = 0; i < 3; i++) {
      const cone = new THREE.Mesh(new THREE.ConeGeometry(1.5 - i * 0.32, 1.8, 6), leafM);
      cone.position.y = 2.4 + i * 1.15;
      cone.castShadow = true;
      g.add(cone);
    }
  } else if (type !== 'dead') {
    g.add(box(2.2, 1.4, 2.2, leafM, 0, 2.8, 0));
    g.add(box(1.5, 1.0, 1.5, leafM, 0.2, 3.8, -0.1));
    g.add(box(1.2, 0.9, 1.2, leafM, -0.6, 2.6, 0.5));
  }
  g.scale.setScalar(scale);
  return g;
}

/** 5. Classic Roblox Stud Baseplate Ground + Procedural Rolling Mountains Ring */
export function buildGroundAndMountains(opts = {}) {
  const {
    groundType = 'grass', // grass | stud | snow | mars | cobble | void
    groundSize = 140,
    mountainCount = 18,
    mountainRadius = 56,
    snowCaps = true,
    mountainColor = '#5E6C7A',
  } = opts;

  const g = new THREE.Group();
  g.name = 'GroundAndMountains';

  const gMat = groundType === 'stud' ? MATERIALS.studPlastic('#48A84C', [36, 36])
    : groundType === 'snow' ? MATERIALS.smoothPlastic('#EDF6FF', 0.72)
    : groundType === 'mars' ? MATERIALS.stone('#B85735', [18, 18])
    : groundType === 'cobble' ? MATERIALS.cobble('#7A818C', [24, 24])
    : groundType === 'void' ? MATERIALS.smoothPlastic('#120E24', 0.4)
    : MATERIALS.grass('#4CA652', [24, 24]);

  const plane = new THREE.Mesh(new THREE.PlaneGeometry(groundSize, groundSize), gMat);
  plane.rotation.x = -Math.PI / 2;
  plane.receiveShadow = true;
  plane.name = 'GroundPlane';
  g.add(plane);

  if (groundType === 'void') {
    const grid = new THREE.GridHelper(groundSize, 60, '#7C3AED', '#2E1F5E');
    grid.position.y = 0.02;
    g.add(grid);
  }

  // Stylized multi-faceted mountain peaks surrounding horizon
  const rockM = MATERIALS.stone(mountainColor, [2, 2]);
  const snowM = MATERIALS.smoothPlastic('#F1F7FF', 0.65);
  for (let i = 0; i < mountainCount; i++) {
    const a = (i / mountainCount) * Math.PI * 2 + (i % 3) * 0.08;
    const dist = mountainRadius + (i % 4) * 7;
    const h = 14 + ((i * 7) % 16);
    const r = h * (0.68 + (i % 3) * 0.14);
    const peak = new THREE.Group();
    const cone = new THREE.Mesh(new THREE.ConeGeometry(r, h, 6 + (i % 3)), rockM);
    cone.position.y = h / 2 - 0.5;
    cone.rotation.y = i * 1.1;
    cone.castShadow = false;
    cone.receiveShadow = true;
    peak.add(cone);
    if (snowCaps && h > 18) {
      const cap = new THREE.Mesh(new THREE.ConeGeometry(r * 0.36, h * 0.36, 6 + (i % 3)), snowM);
      cap.position.y = h * 0.82 - 0.45;
      cap.rotation.y = i * 1.1;
      peak.add(cap);
    }
    peak.position.set(Math.cos(a) * dist, 0, Math.sin(a) * dist);
    g.add(peak);
  }

  return g;
}

/** 6. Complete "In This Town" Square Set (Street + Clock Tower + 6 Houses + Trees + Mountains) */
export function buildClassicTown(opts = {}) {
  const { lampsOn = false, wet = false, litWindows = false, groundType = 'grass' } = opts;
  const g = new THREE.Group();
  g.name = 'ClassicBlockTown';

  g.add(buildGroundAndMountains({ groundType, snowCaps: true }));
  g.add(buildStreetSegment({ length: 38, lampsOn, wet, withCrosswalk: true }));

  // Cobblestone Plaza at end of street with Iconic Clock Tower
  g.add(box(18, 0.18, 14, MATERIALS.cobble('#858D99', [6, 5]), 0, 0.09, -24));
  const tower = buildClockTower({ glowFace: true });
  tower.position.set(0, 0.18, -26);
  g.add(tower);
  g.userData.clockTower = tower;

  // Row of varied stylized houses along both sides of the street
  const houseSpecs = [
    { x: -9.5, z: 10, ry: Math.PI / 2, style: 'suburban', wallColor: '#F2E5D5', roofColor: '#9E3A32', floors: 1 },
    { x: -9.8, z: 0, ry: Math.PI / 2, style: 'brick', wallColor: '#A84838', roofColor: '#374151', floors: 2 },
    { x: -9.5, z: -10, ry: Math.PI / 2, style: 'medieval', wallColor: '#D6CFC2', roofColor: '#4B3621', floors: 2 },
    { x: 9.5, z: 10, ry: -Math.PI / 2, style: 'cottage', wallColor: '#D9A76A', roofColor: '#2F5D50', floors: 1 },
    { x: 9.8, z: 0, ry: -Math.PI / 2, style: 'suburban', wallColor: '#DCEEFF', roofColor: '#2C4257', floors: 2 },
    { x: 9.5, z: -10, ry: -Math.PI / 2, style: 'modern', wallColor: '#F1F5F9', roofColor: '#334155', floors: 2 },
  ];
  for (const hs of houseSpecs) {
    const h = buildHouse({ ...hs, litWindows });
    h.position.set(hs.x, 0, hs.z);
    h.rotation.y = hs.ry;
    g.add(h);
  }

  // Trees & fences framing the town
  const treeCoords = [
    [-7, 15, 'oak'], [7, 15, 'cherry'], [-13, -17, 'pine'], [13, -17, 'pine'],
    [-8, -22, 'oak'], [8, -22, 'autumn'], [-15, 5, 'pine'], [15, 5, 'oak'],
  ];
  for (const [x, z, type] of treeCoords) {
    const tr = buildTree(type, 1.05);
    tr.position.set(x, 0, z);
    g.add(tr);
  }
  return g;
}

/** 7. Human Chess Arena (8x8 alternating marble/obsidian chessboard + pillars) */
export function buildChessArena(tileSize = 2.2) {
  const g = new THREE.Group();
  g.name = 'HumanChessArena';
  const whiteM = MATERIALS.marble('#F1F5F9');
  const blackM = MATERIALS.marble('#18181B');
  for (let r = 0; r < 8; r++) {
    for (let c = 0; c < 8; c++) {
      g.add(box(tileSize, 0.3, tileSize, (r + c) % 2 === 0 ? whiteM : blackM, (c - 3.5) * tileSize, 0.15, (r - 3.5) * tileSize));
    }
  }
  const pillarM = MATERIALS.stone('#64748B', [1, 3]);
  for (const sx of [-1, 1]) {
    for (const sz of [-1, 1]) {
      g.add(box(1.4, 9.0, 1.4, pillarM, sx * tileSize * 4.5, 4.5, sz * tileSize * 4.5));
    }
  }
  return g;
}

/** 8. Stone Burden Well (featured in viral Minecraft/Roblox mystery stories) */
export function buildStoneWell() {
  const g = new THREE.Group();
  g.name = 'StoneBurdenWell';
  const st = MATERIALS.stone('#7A828C', [2, 1]);
  const wood = MATERIALS.woodPlank('#6B4423');
  const ring = new THREE.Mesh(new THREE.CylinderGeometry(1.3, 1.35, 1.05, 12, 1, true), st);
  ring.position.y = 0.525;
  ring.material.side = THREE.DoubleSide;
  const darkWater = new THREE.Mesh(new THREE.CircleGeometry(1.2, 16), MATERIALS.smoothPlastic('#090D16', 0.1));
  darkWater.rotation.x = -Math.PI / 2;
  darkWater.position.y = 0.3;
  g.add(ring, darkWater);
  g.add(box(0.18, 2.5, 0.18, wood, -1.25, 1.6, 0));
  g.add(box(0.18, 2.5, 0.18, wood, 1.25, 1.6, 0));
  const roof = new THREE.Mesh(new THREE.ConeGeometry(2.0, 1.3, 4), MATERIALS.roofShingle('#5C3A21'));
  roof.rotation.y = Math.PI / 4;
  roof.position.y = 3.3;
  g.add(roof);
  return g;
}
