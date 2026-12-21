import type {
  HandAttachSocket,
  ProceduralAssetBlueprint,
  ProceduralPartShape,
  ProceduralPartSpec,
  SceneObject,
  Vec3Tuple,
} from '../types/studio';

const VALID_SHAPES: readonly ProceduralPartShape[] = [
  'box',
  'cylinder',
  'sphere',
  'cone',
  'torus',
  'capsule',
];

const VALID_CATEGORIES: ReadonlyArray<ProceduralAssetBlueprint['category']> = [
  'Weapon',
  'Gadget',
  'Prop',
  'Vehicle',
  'Environment',
  'Accessory',
];

export interface CuratedInternetAsset {
  id: string;
  name: string;
  category: string;
  license: string;
  url: string;
  description: string;
}

export const CURATED_INTERNET_3D_ASSETS: CuratedInternetAsset[] = [
  {
    id: 'khronos-lantern',
    name: 'Vintage Street Lantern',
    category: 'Prop',
    license: 'CC0 / Khronos',
    url: 'https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/Lantern/glTF-Binary/Lantern.glb',
    description: 'Detailed iron street lantern — great for rainy alley & horror mystery shots.',
  },
  {
    id: 'khronos-damaged-helmet',
    name: 'Sci-Fi Battle Helmet',
    category: 'Accessory',
    license: 'CC-BY / Khronos',
    url: 'https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/DamagedHelmet/glTF-Binary/DamagedHelmet.glb',
    description: 'Weathered metallic visor helmet with emissive accents.',
  },
  {
    id: 'khronos-boombox',
    name: 'Retro BoomBox',
    category: 'Gadget',
    license: 'CC0 / Khronos',
    url: 'https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/BoomBox/glTF-Binary/BoomBox.glb',
    description: 'Classic 80s boombox prop for suburban street & comedy scenes.',
  },
  {
    id: 'khronos-antique-camera',
    name: 'Antique Cinema Camera',
    category: 'Gadget',
    license: 'CC-BY / Khronos',
    url: 'https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/AntiqueCamera/glTF-Binary/AntiqueCamera.glb',
    description: 'Vintage wood-and-brass camera prop for flashback or detective stories.',
  },
  {
    id: 'khronos-water-bottle',
    name: 'Tactical Canteen Bottle',
    category: 'Prop',
    license: 'CC0 / Khronos',
    url: 'https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/WaterBottle/glTF-Binary/WaterBottle.glb',
    description: 'Hand-held survival flask ready for arctic or wilderness scenes.',
  },
];

export const FORGE_STARTER_BLUEPRINTS: ProceduralAssetBlueprint[] = [
  {
    id: 'forge-plasma-katana',
    name: 'Ember Plasma Katana',
    category: 'Weapon',
    description: 'Glowing cyberpunk Roblox sword sized for right-hand combat poses.',
    source: 'forge',
    defaultScale: 1,
    handHoldOffset: [0, -0.05, 0.25],
    handHoldRotation: [Math.PI / 2.2, 0, 0],
    parts: [
      {
        id: 'grip',
        label: 'Wrapped Grip',
        shape: 'cylinder',
        position: [0, 0.16, 0],
        rotation: [0, 0, 0],
        scale: [0.055, 0.32, 0.055],
        colorHex: '#1F2430',
        roughness: 0.85,
        metalness: 0.1,
      },
      {
        id: 'guard',
        label: 'Cross Guard',
        shape: 'box',
        position: [0, 0.34, 0],
        rotation: [0, 0, 0],
        scale: [0.22, 0.04, 0.1],
        colorHex: '#F59E0B',
        roughness: 0.28,
        metalness: 0.85,
      },
      {
        id: 'blade-core',
        label: 'Steel Spine',
        shape: 'box',
        position: [0, 0.86, -0.015],
        rotation: [0, 0, 0],
        scale: [0.04, 1.0, 0.055],
        colorHex: '#CBD5E1',
        roughness: 0.22,
        metalness: 0.9,
      },
      {
        id: 'blade-edge',
        label: 'Plasma Edge',
        shape: 'box',
        position: [0, 0.88, 0.025],
        rotation: [0, 0, 0],
        scale: [0.022, 0.98, 0.032],
        colorHex: '#FF7A1A',
        roughness: 0.2,
        metalness: 0.3,
        emissiveHex: '#FF5500',
        emissiveIntensity: 2.2,
      },
    ],
  },
  {
    id: 'forge-tactical-radio',
    name: 'Tactical Walkie-Talkie',
    category: 'Gadget',
    description: 'Hand-held comm radio with glowing amber channel screen & whip antenna.',
    source: 'forge',
    defaultScale: 1,
    handHoldOffset: [0, -0.04, 0.08],
    handHoldRotation: [0.2, 0, 0],
    parts: [
      {
        id: 'body',
        label: 'Chassis',
        shape: 'box',
        position: [0, 0.16, 0],
        rotation: [0, 0, 0],
        scale: [0.16, 0.28, 0.09],
        colorHex: '#2A313E',
        roughness: 0.65,
        metalness: 0.25,
      },
      {
        id: 'screen',
        label: 'Signal Display',
        shape: 'box',
        position: [0, 0.22, 0.048],
        rotation: [0, 0, 0],
        scale: [0.11, 0.07, 0.012],
        colorHex: '#38BDF8',
        roughness: 0.15,
        metalness: 0.2,
        emissiveHex: '#0EA5E9',
        emissiveIntensity: 1.8,
      },
      {
        id: 'speaker',
        label: 'Speaker Grille',
        shape: 'box',
        position: [0, 0.1, 0.048],
        rotation: [0, 0, 0],
        scale: [0.11, 0.1, 0.01],
        colorHex: '#11151E',
        roughness: 0.9,
        metalness: 0.15,
      },
      {
        id: 'antenna',
        label: 'Antenna',
        shape: 'cylinder',
        position: [0.055, 0.42, 0],
        rotation: [0, 0, 0],
        scale: [0.014, 0.28, 0.014],
        colorHex: '#181C24',
        roughness: 0.5,
        metalness: 0.6,
      },
    ],
  },
  {
    id: 'forge-recon-drone',
    name: 'Hover Recon Drone',
    category: 'Vehicle',
    description: 'Compact floating surveillance quad-drone with glowing cyan scanner eye.',
    source: 'forge',
    defaultScale: 1,
    parts: [
      {
        id: 'core',
        label: 'Drone Core',
        shape: 'sphere',
        position: [0, 0.35, 0],
        rotation: [0, 0, 0],
        scale: [0.42, 0.24, 0.48],
        colorHex: '#334155',
        roughness: 0.38,
        metalness: 0.72,
      },
      {
        id: 'eye',
        label: 'Scanner Lens',
        shape: 'sphere',
        position: [0, 0.34, 0.22],
        rotation: [0, 0, 0],
        scale: [0.14, 0.14, 0.08],
        colorHex: '#22D3EE',
        roughness: 0.1,
        metalness: 0.2,
        emissiveHex: '#06B6D4',
        emissiveIntensity: 2.4,
      },
      {
        id: 'rotor-fl',
        label: 'Front-Left Rotor',
        shape: 'torus',
        position: [-0.36, 0.4, 0.28],
        rotation: [Math.PI / 2, 0, 0],
        scale: [0.16, 0.16, 0.12],
        colorHex: '#F59E0B',
        roughness: 0.4,
        metalness: 0.6,
      },
      {
        id: 'rotor-fr',
        label: 'Front-Right Rotor',
        shape: 'torus',
        position: [0.36, 0.4, 0.28],
        rotation: [Math.PI / 2, 0, 0],
        scale: [0.16, 0.16, 0.12],
        colorHex: '#F59E0B',
        roughness: 0.4,
        metalness: 0.6,
      },
      {
        id: 'rotor-bl',
        label: 'Back-Left Rotor',
        shape: 'torus',
        position: [-0.36, 0.4, -0.28],
        rotation: [Math.PI / 2, 0, 0],
        scale: [0.16, 0.16, 0.12],
        colorHex: '#94A3B8',
        roughness: 0.4,
        metalness: 0.6,
      },
      {
        id: 'rotor-br',
        label: 'Back-Right Rotor',
        shape: 'torus',
        position: [0.36, 0.4, -0.28],
        rotation: [Math.PI / 2, 0, 0],
        scale: [0.16, 0.16, 0.12],
        colorHex: '#94A3B8',
        roughness: 0.4,
        metalness: 0.6,
      },
    ],
  },
  {
    id: 'forge-relic-chest',
    name: 'Glowing Relic Chest',
    category: 'Prop',
    description: 'Iron-bound wooden treasure chest radiating mysterious golden energy.',
    source: 'forge',
    defaultScale: 1,
    parts: [
      {
        id: 'base',
        label: 'Timber Box',
        shape: 'box',
        position: [0, 0.28, 0],
        rotation: [0, 0, 0],
        scale: [0.95, 0.54, 0.62],
        colorHex: '#5A3820',
        roughness: 0.82,
        metalness: 0.08,
      },
      {
        id: 'lid',
        label: 'Vaulted Lid',
        shape: 'cylinder',
        position: [0, 0.56, 0],
        rotation: [0, 0, Math.PI / 2],
        scale: [0.6, 0.94, 0.6],
        colorHex: '#6B4226',
        roughness: 0.78,
        metalness: 0.1,
      },
      {
        id: 'lock',
        label: 'Gold Clasp',
        shape: 'box',
        position: [0, 0.48, 0.32],
        rotation: [0, 0, 0],
        scale: [0.16, 0.18, 0.06],
        colorHex: '#FBBF24',
        roughness: 0.25,
        metalness: 0.88,
        emissiveHex: '#F59E0B',
        emissiveIntensity: 1.4,
      },
      {
        id: 'band-l',
        label: 'Left Iron Strap',
        shape: 'box',
        position: [-0.32, 0.36, 0],
        rotation: [0, 0, 0],
        scale: [0.08, 0.66, 0.66],
        colorHex: '#1E2430',
        roughness: 0.45,
        metalness: 0.78,
      },
      {
        id: 'band-r',
        label: 'Right Iron Strap',
        shape: 'box',
        position: [0.32, 0.36, 0],
        rotation: [0, 0, 0],
        scale: [0.08, 0.66, 0.66],
        colorHex: '#1E2430',
        roughness: 0.45,
        metalness: 0.78,
      },
    ],
  },
  {
    id: 'forge-medkit',
    name: 'Emergency Medkit Case',
    category: 'Prop',
    description: 'High-contrast white-and-crimson survival medkit with carry handle.',
    source: 'forge',
    defaultScale: 1,
    handHoldOffset: [0, -0.18, 0.04],
    handHoldRotation: [0, Math.PI / 2, 0],
    parts: [
      {
        id: 'case',
        label: 'Hard Case',
        shape: 'box',
        position: [0, 0.2, 0],
        rotation: [0, 0, 0],
        scale: [0.46, 0.34, 0.16],
        colorHex: '#F1F5F9',
        roughness: 0.35,
        metalness: 0.15,
      },
      {
        id: 'cross-v',
        label: 'Cross Vertical',
        shape: 'box',
        position: [0, 0.2, 0.086],
        rotation: [0, 0, 0],
        scale: [0.07, 0.2, 0.016],
        colorHex: '#EF4444',
        roughness: 0.35,
        metalness: 0.1,
        emissiveHex: '#DC2626',
        emissiveIntensity: 0.45,
      },
      {
        id: 'cross-h',
        label: 'Cross Horizontal',
        shape: 'box',
        position: [0, 0.2, 0.086],
        rotation: [0, 0, 0],
        scale: [0.2, 0.07, 0.016],
        colorHex: '#EF4444',
        roughness: 0.35,
        metalness: 0.1,
        emissiveHex: '#DC2626',
        emissiveIntensity: 0.45,
      },
      {
        id: 'handle',
        label: 'Carry Handle',
        shape: 'box',
        position: [0, 0.4, 0],
        rotation: [0, 0, 0],
        scale: [0.18, 0.05, 0.06],
        colorHex: '#DC2626',
        roughness: 0.5,
        metalness: 0.2,
      },
    ],
  },
];

function isPrivateOrBlockedIpv4(ip: string): boolean {
  const parts = ip.split('.').map((p) => Number(p));
  if (parts.length !== 4 || parts.some((n) => !Number.isInteger(n) || n < 0 || n > 255)) {
    return true;
  }
  const [a, b] = parts;
  if (a === 0 || a === 10 || a === 127) return true;
  if (a === 169 && b === 254) return true; // link-local / cloud metadata
  if (a === 172 && b >= 16 && b <= 31) return true;
  if (a === 192 && b === 168) return true;
  if (a === 100 && b >= 64 && b <= 127) return true; // CGNAT
  if (a >= 224) return true; // multicast/reserved
  return false;
}

export function isBlockedIpAddress(ip: string): boolean {
  const trimmed = ip.trim().toLowerCase();
  if (!trimmed) return true;
  if (trimmed.includes(':')) {
    // IPv6 check: block loopback, unspecified, link-local, unique-local, IPv4-mapped private
    if (trimmed === '::1' || trimmed === '::') return true;
    if (trimmed.startsWith('fe80:') || trimmed.startsWith('fc') || trimmed.startsWith('fd')) {
      return true;
    }
    if (trimmed.startsWith('::ffff:')) {
      const mapped = trimmed.slice('::ffff:'.length);
      return isPrivateOrBlockedIpv4(mapped);
    }
    return false;
  }
  return isPrivateOrBlockedIpv4(trimmed);
}

/**
 * Strictly validate an external 3D asset URL before any server-side fetch to block SSRF
 * and disallowed schemes. Only public HTTPS URLs are permitted.
 */
export function validateExternalAssetUrl(rawUrl: string): {
  valid: boolean;
  normalizedUrl?: string;
  error?: string;
} {
  const trimmed = rawUrl.trim();
  if (!trimmed) {
    return { valid: false, error: 'Please paste an HTTPS 3D model URL (.glb or .gltf).' };
  }
  if (trimmed.length > 2048) {
    return { valid: false, error: 'URL is too long.' };
  }

  let parsed: URL;
  try {
    parsed = new URL(trimmed);
  } catch {
    return { valid: false, error: 'Invalid URL format.' };
  }

  if (parsed.protocol !== 'https:') {
    return { valid: false, error: 'Only secure HTTPS URLs are allowed for internet 3D assets.' };
  }
  if (parsed.username || parsed.password) {
    return { valid: false, error: 'URLs with embedded credentials are not allowed.' };
  }

  const host = parsed.hostname.toLowerCase();
  if (
    !host ||
    host === 'localhost' ||
    host.endsWith('.localhost') ||
    host.endsWith('.local') ||
    host.endsWith('.internal') ||
    host === 'metadata.google.internal' ||
    host === 'metadata'
  ) {
    return { valid: false, error: 'Local or internal hostnames are blocked.' };
  }

  // Literal IPv4 or IPv6 hostname check
  const bareHost = host.startsWith('[') && host.endsWith(']') ? host.slice(1, -1) : host;
  if (/^\d{1,3}(\.\d{1,3}){3}$/.test(bareHost) || bareHost.includes(':')) {
    if (isBlockedIpAddress(bareHost)) {
      return { valid: false, error: 'Private, loopback, or metadata IP addresses are blocked.' };
    }
  }

  return { valid: true, normalizedUrl: parsed.toString() };
}

function clamp(val: number, min: number, max: number): number {
  if (!Number.isFinite(val)) return min;
  return Math.max(min, Math.min(max, val));
}

function sanitizeHex(hex: unknown, fallback = '#94A3B8'): string {
  if (typeof hex !== 'string') return fallback;
  const trimmed = hex.trim();
  if (/^#[0-9a-fA-F]{6}$/.test(trimmed)) return trimmed.toUpperCase();
  if (/^#[0-9a-fA-F]{3}$/.test(trimmed)) {
    const [r, g, b] = trimmed.slice(1).split('');
    return `#${r}${r}${g}${g}${b}${b}`.toUpperCase();
  }
  return fallback;
}

function sanitizeVec3(val: unknown, fallback: Vec3Tuple, min = -10, max = 10): Vec3Tuple {
  if (!Array.isArray(val) || val.length < 3) return fallback;
  return [
    Number(clamp(Number(val[0]), min, max).toFixed(3)),
    Number(clamp(Number(val[1]), min, max).toFixed(3)),
    Number(clamp(Number(val[2]), min, max).toFixed(3)),
  ];
}

export function normalizeProceduralBlueprint(
  raw: Partial<ProceduralAssetBlueprint> & { parts?: Array<Partial<ProceduralPartSpec>> },
  fallbackSource: ProceduralAssetBlueprint['source'] = 'forge'
): ProceduralAssetBlueprint {
  const id =
    typeof raw.id === 'string' && raw.id.trim()
      ? raw.id.trim().slice(0, 64)
      : `asset-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 6)}`;
  const name =
    typeof raw.name === 'string' && raw.name.trim()
      ? raw.name.trim().slice(0, 64)
      : 'Custom 3D Prop';
  const category = VALID_CATEGORIES.includes(raw.category as ProceduralAssetBlueprint['category'])
    ? (raw.category as ProceduralAssetBlueprint['category'])
    : 'Prop';
  const description =
    typeof raw.description === 'string' && raw.description.trim()
      ? raw.description.trim().slice(0, 200)
      : 'Procedural multi-part Roblox 3D asset.';
  const source: ProceduralAssetBlueprint['source'] =
    raw.source === 'forge' || raw.source === 'ai_prompt' || raw.source === 'video_extract'
      ? raw.source
      : fallbackSource;

  const rawParts = Array.isArray(raw.parts) && raw.parts.length > 0 ? raw.parts.slice(0, 28) : [];
  const parts: ProceduralPartSpec[] =
    rawParts.length > 0
      ? rawParts.map((p, idx) => {
          const shape = VALID_SHAPES.includes(p.shape as ProceduralPartShape)
            ? (p.shape as ProceduralPartShape)
            : 'box';
          const emissiveIntensity =
            p.emissiveIntensity !== undefined
              ? Number(clamp(Number(p.emissiveIntensity), 0, 4).toFixed(2))
              : 0;
          return {
            id: typeof p.id === 'string' && p.id.trim() ? p.id.trim() : `part-${idx + 1}`,
            label:
              typeof p.label === 'string' && p.label.trim()
                ? p.label.trim().slice(0, 40)
                : `Part ${idx + 1}`,
            shape,
            position: sanitizeVec3(p.position, [0, 0.3, 0], -6, 6),
            rotation: sanitizeVec3(p.rotation, [0, 0, 0], -Math.PI * 2, Math.PI * 2),
            scale: sanitizeVec3(p.scale, [0.4, 0.4, 0.4], 0.015, 6),
            colorHex: sanitizeHex(p.colorHex, '#94A3B8'),
            roughness: Number(clamp(Number(p.roughness ?? 0.5), 0.05, 1).toFixed(2)),
            metalness: Number(clamp(Number(p.metalness ?? 0.2), 0, 1).toFixed(2)),
            emissiveHex: emissiveIntensity > 0 ? sanitizeHex(p.emissiveHex ?? p.colorHex, '#F59E0B') : undefined,
            emissiveIntensity: emissiveIntensity > 0 ? emissiveIntensity : undefined,
          };
        })
      : [
          {
            id: 'part-1',
            label: 'Primary Block',
            shape: 'box',
            position: [0, 0.35, 0],
            rotation: [0, 0, 0],
            scale: [0.6, 0.6, 0.6],
            colorHex: '#F59E0B',
            roughness: 0.4,
            metalness: 0.35,
          },
        ];

  return {
    id,
    name,
    category,
    description,
    source,
    defaultScale: Number(clamp(Number(raw.defaultScale ?? 1), 0.25, 3).toFixed(2)),
    handHoldOffset: raw.handHoldOffset ? sanitizeVec3(raw.handHoldOffset, [0, -0.05, 0.12], -2, 2) : undefined,
    handHoldRotation: raw.handHoldRotation
      ? sanitizeVec3(raw.handHoldRotation, [0, 0, 0], -Math.PI * 2, Math.PI * 2)
      : undefined,
    parts,
  };
}

/**
 * Deterministic prompt-to-3D fallback generator so users always get a distinct multi-part
 * Roblox asset immediately even if the AI backend is rate-limited.
 */
export function buildDeterministicBlueprintFromPrompt(
  prompt: string,
  source: ProceduralAssetBlueprint['source'] = 'ai_prompt'
): ProceduralAssetBlueprint {
  const lower = prompt.toLowerCase();
  const title =
    prompt
      .trim()
      .replace(/[^a-zA-Z0-9\s-]/g, '')
      .split(/\s+/)
      .slice(0, 4)
      .map((w) => w.charAt(0).toUpperCase() + w.slice(1).toLowerCase())
      .join(' ') || 'Forged 3D Asset';

  if (/(sword|blade|katana|axe|dagger|spear|staff)/.test(lower)) {
    const base = FORGE_STARTER_BLUEPRINTS[0];
    const glowHex = /ice|frost|cyan|blue/.test(lower)
      ? '#38BDF8'
      : /void|purple|dark/.test(lower)
        ? '#A855F7'
        : /emerald|toxic|green/.test(lower)
          ? '#22C55E'
          : '#FF6B1A';
    return normalizeProceduralBlueprint(
      {
        ...base,
        id: `forge-${Date.now().toString(36)}`,
        name: title,
        description: `Forged 3D weapon from prompt: "${prompt.trim().slice(0, 90)}"`,
        source,
        parts: base.parts.map((p) =>
          p.id === 'blade-edge' ? { ...p, colorHex: glowHex, emissiveHex: glowHex } : p
        ),
      },
      source
    );
  }

  if (/(drone|robot|bot|camera|helicopter|ship|ufo)/.test(lower)) {
    const base = FORGE_STARTER_BLUEPRINTS[2];
    return normalizeProceduralBlueprint(
      {
        ...base,
        id: `forge-${Date.now().toString(36)}`,
        name: title,
        description: `Forged 3D vehicle/gadget from prompt: "${prompt.trim().slice(0, 90)}"`,
        source,
      },
      source
    );
  }

  if (/(chest|crate|vault|box|safe|trunk|locker)/.test(lower)) {
    const base = FORGE_STARTER_BLUEPRINTS[3];
    return normalizeProceduralBlueprint(
      {
        ...base,
        id: `forge-${Date.now().toString(36)}`,
        name: title,
        description: `Forged 3D container prop from prompt: "${prompt.trim().slice(0, 90)}"`,
        source,
      },
      source
    );
  }

  if (/(radio|phone|walkie|scanner|tablet|gadget|tracker)/.test(lower)) {
    const base = FORGE_STARTER_BLUEPRINTS[1];
    return normalizeProceduralBlueprint(
      {
        ...base,
        id: `forge-${Date.now().toString(36)}`,
        name: title,
        description: `Forged 3D gadget from prompt: "${prompt.trim().slice(0, 90)}"`,
        source,
      },
      source
    );
  }

  // Generic iconic glowing artifact/totem/prop
  const primaryHex = /gold|amber|fire|lava/.test(lower)
    ? '#F59E0B'
    : /ice|snow|blue|cyber|neon/.test(lower)
      ? '#38BDF8'
      : /crimson|red|blood/.test(lower)
        ? '#EF4444'
        : /green|forest|jade/.test(lower)
          ? '#22C55E'
          : '#A855F7';

  return normalizeProceduralBlueprint(
    {
      id: `forge-${Date.now().toString(36)}`,
      name: title,
      category: 'Prop',
      description: `Forged 3D Roblox prop from prompt: "${prompt.trim().slice(0, 90)}"`,
      source,
      parts: [
        {
          id: 'pedestal',
          label: 'Base Frame',
          shape: 'cylinder',
          position: [0, 0.14, 0],
          rotation: [0, 0, 0],
          scale: [0.54, 0.26, 0.54],
          colorHex: '#1E293B',
          roughness: 0.45,
          metalness: 0.7,
        },
        {
          id: 'core-crystal',
          label: 'Energy Core',
          shape: 'cone',
          position: [0, 0.58, 0],
          rotation: [0, 0, 0],
          scale: [0.34, 0.62, 0.34],
          colorHex: primaryHex,
          roughness: 0.18,
          metalness: 0.25,
          emissiveHex: primaryHex,
          emissiveIntensity: 1.9,
        },
        {
          id: 'halo-ring',
          label: 'Trim Ring',
          shape: 'torus',
          position: [0, 0.46, 0],
          rotation: [Math.PI / 2.6, 0.3, 0],
          scale: [0.36, 0.36, 0.24],
          colorHex: '#E2E8F0',
          roughness: 0.25,
          metalness: 0.85,
        },
      ],
    },
    source
  );
}

export function createProceduralSceneObject(
  blueprint: ProceduralAssetBlueprint,
  existingObjects: SceneObject[],
  attach?: { targetObjectId: string; hand: HandAttachSocket }
): SceneObject {
  const index = existingObjects.filter((o) => o.kind === 'procedural' || o.kind === 'prop').length;
  const s = blueprint.defaultScale ?? 1;
  return {
    id: `proc-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 6)}`,
    name: blueprint.name,
    kind: 'procedural',
    assetId: blueprint.id,
    position: attach ? [0, 0, 0] : [Number(((index % 4) * 1.15 - 1.5).toFixed(2)), 0, 0.9],
    rotation: [0, 0, 0],
    scale: [s, s, s],
    visible: true,
    locked: false,
    proceduralBlueprint: blueprint,
    attachedToObjectId: attach?.targetObjectId ?? null,
    attachedHand: attach?.hand ?? null,
  };
}
