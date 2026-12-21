import type {
  AudioTrackConfig,
  AudioTrackLaneId,
  CameraEffectId,
  CaptionCue,
  CharacterActingKeyframe,
  CustomBoneOffsets,
  DeadSilenceZone,
  EnvironmentDioramaId,
  ExpressionId,
  LightingPresetId,
  LightingTimelineKeyframe,
  PoseMotionId,
  SceneObject,
  ShotClip,
  TimelineEasing,
  TimelineFps,
  TimelineProject,
  Vec3Tuple,
  VfxTimelineClip,
  VfxTypeId,
} from '../types/studio';
import { LIGHTING_RIG_PRESETS } from './studioLogic.ts';

export type AnimaticCameraPresetId =
  | 'hero'
  | 'closeup'
  | 'low_angle'
  | 'orbit_wide'
  | 'over_shoulder'
  | 'establishing';

export interface AnimaticCharacterInput {
  id: string;
  name: string;
  role?: string;
  accentHex?: string;
}

export interface AnimaticDeadSilenceSpec {
  label?: string;
  startSec: number;
  endSec: number;
}

export interface AnimaticShotSpec {
  title: string;
  startSec: number;
  endSec: number;
  cameraPreset?: AnimaticCameraPresetId;
  startPos?: Vec3Tuple;
  endPos?: Vec3Tuple;
  startTarget?: Vec3Tuple;
  endTarget?: Vec3Tuple;
  startFov?: number;
  endFov?: number;
  easing?: TimelineEasing;
  cameraEffect?: CameraEffectId;
  lightingPreset?: LightingPresetId;
  vfxType?: VfxTypeId;
  actorId?: string;
  expression?: ExpressionId;
  pose?: PoseMotionId;
  captionSpeaker?: string;
  captionText?: string;
  chapterBadge?: string;
}

export interface ScriptToAnimaticPlan {
  title?: string;
  fps?: TimelineFps;
  dioramaId?: EnvironmentDioramaId;
  shots: AnimaticShotSpec[];
  deadSilenceZones?: AnimaticDeadSilenceSpec[];
}

export interface BuildTimelineFromAnimaticResult {
  timeline: TimelineProject;
  dioramaId: EnvironmentDioramaId;
}

export const MIN_ANIMATIC_DURATION_SEC = 5;
export const MAX_ANIMATIC_DURATION_SEC = 180;
export const MAX_ANIMATIC_SHOTS = 40;

export const VALID_LIGHTING_PRESETS: readonly LightingPresetId[] = [
  'golden_hour',
  'storm_betrayal',
  'crimson_climax',
  'neon_midnight',
  'flashback_sepia',
  'daylight_comedy',
];

export const VALID_EXPRESSIONS: readonly ExpressionId[] = [
  'warm_smile',
  'neutral',
  'determined',
  'smirk',
  'furious',
  'shocked',
  'terrified',
  'sad_crying',
  'deadpan',
  'shiver_cold',
];

export const VALID_POSES: readonly PoseMotionId[] = [
  'idle_breath',
  'dramatic_turn',
  'sprint_chase',
  'knockback_fall',
  'victory_fist',
  'fear_recoil',
];

export const VALID_VFX_TYPES: readonly VfxTypeId[] = [
  'none',
  'fire_embers',
  'water_splash',
  'rock_shatter',
  'gas_smoke',
  'charring_burn',
  'bobbing_water',
  'rain_storm',
];

export const VALID_DIORAMA_IDS: readonly EnvironmentDioramaId[] = [
  'wet_alley',
  'magma_arena',
  'storm_pier',
  'stone_courtyard',
  'arctic_pine_forest',
  'suburban_town_street',
  'wooden_interior_room',
];

export const VALID_CAMERA_EFFECTS: readonly CameraEffectId[] = [
  'none',
  'handheld_shake',
  'whip_zoom',
  'hitchcock_dolly_zoom',
];

export const VALID_EASINGS: readonly TimelineEasing[] = [
  'linear',
  'easeInOut',
  'easeOutExpo',
  'step',
];

export const VALID_CAMERA_PRESETS: readonly AnimaticCameraPresetId[] = [
  'hero',
  'closeup',
  'low_angle',
  'orbit_wide',
  'over_shoulder',
  'establishing',
];

const FALLBACK_SPEAKER_ACCENTS = [
  '#F59E0B',
  '#38BDF8',
  '#F43F5E',
  '#34D399',
  '#A78BFA',
  '#FB923C',
];

function clampNum(val: number, min: number, max: number): number {
  if (!Number.isFinite(val)) return min;
  return Math.max(min, Math.min(max, val));
}

function round2(val: number): number {
  return Number(val.toFixed(2));
}

function isOneOf<T extends string>(val: unknown, list: readonly T[]): val is T {
  return typeof val === 'string' && (list as readonly string[]).includes(val);
}

function sanitizeVec3(raw: unknown, bound = 40): Vec3Tuple | undefined {
  if (!Array.isArray(raw) || raw.length !== 3) return undefined;
  const x = Number(raw[0]);
  const y = Number(raw[1]);
  const z = Number(raw[2]);
  if (!Number.isFinite(x) || !Number.isFinite(y) || !Number.isFinite(z)) return undefined;
  return [
    round2(clampNum(x, -bound, bound)),
    round2(clampNum(y, -bound, bound)),
    round2(clampNum(z, -bound, bound)),
  ];
}

function sanitizeShortText(raw: unknown, maxLen: number): string | undefined {
  if (typeof raw !== 'string') return undefined;
  const cleaned = raw.replace(/\s+/g, ' ').trim();
  if (!cleaned) return undefined;
  return cleaned.length > maxLen ? `${cleaned.slice(0, maxLen - 1).trim()}…` : cleaned;
}

/**
 * Safely extract a JSON object from raw model output (handling markdown fences or stray prose).
 */
export function extractJsonObjectFromText(rawText: string): unknown | null {
  if (typeof rawText !== 'string') return null;
  const trimmed = rawText.trim();
  if (!trimmed) return null;

  // Strip ```json ... ``` or ``` ... ``` wrappers if present
  const fenceMatch = trimmed.match(/```(?:json)?\s*([\s\S]*?)```/i);
  const candidate = fenceMatch ? fenceMatch[1].trim() : trimmed;

  try {
    return JSON.parse(candidate);
  } catch {
    // Fallback: slice from first '{' to last '}'
    const firstBrace = candidate.indexOf('{');
    const lastBrace = candidate.lastIndexOf('}');
    if (firstBrace >= 0 && lastBrace > firstBrace) {
      try {
        return JSON.parse(candidate.slice(firstBrace, lastBrace + 1));
      } catch {
        return null;
      }
    }
    return null;
  }
}

function inferDioramaFromText(
  text: string,
  allowedDioramas?: readonly EnvironmentDioramaId[]
): EnvironmentDioramaId {
  const lower = text.toLowerCase();
  const allowed =
    allowedDioramas && allowedDioramas.length > 0 ? allowedDioramas : VALID_DIORAMA_IDS;
  const pick = (id: EnvironmentDioramaId): EnvironmentDioramaId =>
    allowed.includes(id) ? id : allowed[0] ?? 'wet_alley';

  if (/\b(snow|arctic|blizzard|frost|pine|winter|frozen|freezing|ice|cabin|forest)\b/.test(lower)) {
    return pick('arctic_pine_forest');
  }
  if (/\b(lava|magma|volcano|inferno|molten|arena|eruption|fiery)\b/.test(lower)) {
    return pick('magma_arena');
  }
  if (/\b(pier|dock|harbor|ocean|sea|waves|boat|ship|lighthouse|coast)\b/.test(lower)) {
    return pick('storm_pier');
  }
  if (/\b(bedroom|living room|kitchen|classroom|office|interior|wooden|house|indoors|hallway|room|table|desk)\b/.test(lower)) {
    return pick('wooden_interior_room');
  }
  if (/\b(suburb|town|neighborhood|street|sidewalk|school|crosswalk|car|bus|driveway|city)\b/.test(lower)) {
    return pick('suburban_town_street');
  }
  if (/\b(courtyard|castle|temple|throne|stone|ruins|fortress|medieval|kingdom)\b/.test(lower)) {
    return pick('stone_courtyard');
  }
  return pick('wet_alley');
}

function inferLightingFromBeat(
  text: string,
  shotIndex: number,
  totalShots: number
): LightingPresetId {
  const lower = text.toLowerCase();
  if (/\b(fire|flame|lava|explode|explosion|burn|rage|furious|boss|crimson|blood|smash|climax)\b/.test(lower)) {
    return 'crimson_climax';
  }
  if (/\b(storm|rain|thunder|lightning|betray|betrayal|traitor|thunderstorm|midnight storm|shock|secret)\b/.test(lower)) {
    return 'storm_betrayal';
  }
  if (/\b(neon|cyber|hack|alley|stealth|shadow|midnight|dark|night|spy|sneak)\b/.test(lower)) {
    return 'neon_midnight';
  }
  if (/\b(remember|flashback|memory|years ago|used to|childhood|regret|past|once upon)\b/.test(lower)) {
    return 'flashback_sepia';
  }
  if (/\b(laugh|funny|joke|comedy|morning|sunny|bright|school|parkour|bro|bruh|prank|happy)\b/.test(lower)) {
    return 'daylight_comedy';
  }
  if (/\b(dawn|sunrise|sunset|hope|hero|victory|reveal|golden|peace|redeem|save)\b/.test(lower)) {
    return 'golden_hour';
  }

  // Natural 3-act lighting arc if no explicit keyword matches
  const ratio = totalShots > 1 ? shotIndex / (totalShots - 1) : 0;
  if (ratio < 0.34) return 'neon_midnight';
  if (ratio < 0.72) return 'storm_betrayal';
  return shotIndex === totalShots - 1 ? 'golden_hour' : 'crimson_climax';
}

function inferExpressionFromBeat(text: string, shotIndex: number): ExpressionId {
  const lower = text.toLowerCase();
  if (/\b(shock|shocked|no way|impossible|traitor|betray|betrayal|betrayed|gasp|unmask|truth)\b|what\?|wait\.\.\./.test(lower)) {
    return 'shocked';
  }
  if (/\b(scared|terrified|run|help|monster|trap|scream|horror|dread|panic|afraid)\b/.test(lower)) {
    return 'terrified';
  }
  if (/\b(angry|furious|rage|destroy|pay for|enough|shut up|attack|fight|burn|revenge)\b/.test(lower)) {
    return 'furious';
  }
  if (/\b(cry|crying|sorry|goodbye|lost|tears|sad|forgive|alone|miss you|broken)\b/.test(lower)) {
    return 'sad_crying';
  }
  if (/\b(cold|freezing|snow|shiver|frost|ice|winter|chill)\b/.test(lower)) {
    return 'shiver_cold';
  }
  if (/\b(smirk|fool|easy|pathetic|watch this|too late|my plan|heh|knew it)\b/.test(lower)) {
    return 'smirk';
  }
  if (/\b(smile|happy|thank|friend|we did it|victory|safe|welcome|haha|laugh)\b/.test(lower)) {
    return 'warm_smile';
  }
  if (/\b(whatever|seriously|bruh|really\?|deadpan|boring|sigh)\b/.test(lower)) {
    return 'deadpan';
  }
  if (/\b(promise|stop you|stand|ready|never give up|focus|mission|let's go|watch)\b/.test(lower)) {
    return 'determined';
  }

  const cycle: ExpressionId[] = ['determined', 'smirk', 'shocked', 'furious', 'warm_smile'];
  return cycle[shotIndex % cycle.length];
}

function inferPoseFromBeat(text: string, expression: ExpressionId, shotIndex: number): PoseMotionId {
  const lower = text.toLowerCase();
  if (/\b(run|chase|sprint|escape|rush|dash|hurry|after him|after her)\b/.test(lower)) {
    return 'sprint_chase';
  }
  if (/\b(fall|knock|hit|blast|slam|explosion|thrown|trip|collapse|impact)\b/.test(lower)) {
    return 'knockback_fall';
  }
  if (/\b(recoil|step back|back off|trap|scared|terrified|gasp|freeze|shock)\b/.test(lower)) {
    return 'fear_recoil';
  }
  if (/\b(victory|won|finally|power|cheer|fist|rise|hero|stand tall|triumph)\b/.test(lower)) {
    return 'victory_fist';
  }
  if (/\b(turn|reveal|behind|wait|look|face|unmask|betray)\b/.test(lower)) {
    return 'dramatic_turn';
  }
  if (expression === 'terrified' || expression === 'shocked') return 'fear_recoil';
  if (expression === 'furious' || expression === 'warm_smile') return 'victory_fist';
  return shotIndex % 2 === 0 ? 'dramatic_turn' : 'idle_breath';
}

function inferVfxFromBeat(text: string, lightingPreset: LightingPresetId): VfxTypeId {
  const lower = text.toLowerCase();
  if (/\b(fire|flame|ember|lava|inferno|ignite|torch)\b/.test(lower)) return 'fire_embers';
  if (/\b(burn|char|ash|scorch|cinder)\b/.test(lower)) return 'charring_burn';
  if (/\b(shatter|crack|rock|boulder|smash|ground|earthquake|debris|collapse)\b/.test(lower)) {
    return 'rock_shatter';
  }
  if (/\b(splash|wave|ocean|river|water|flood|dive|spray)\b/.test(lower)) return 'water_splash';
  if (/\b(float|bobbing|swim|drift|pier|boat)\b/.test(lower)) return 'bobbing_water';
  if (/\b(smoke|fog|gas|mist|vapor|poison|cloud)\b/.test(lower)) return 'gas_smoke';
  if (/\b(rain|storm|thunder|lightning|downpour|wet)\b/.test(lower)) return 'rain_storm';
  if (lightingPreset === 'storm_betrayal') return 'rain_storm';
  if (lightingPreset === 'crimson_climax') return 'fire_embers';
  return 'none';
}

function inferCameraEffectFromBeat(
  text: string,
  expression: ExpressionId,
  shotIndex: number,
  totalShots: number
): CameraEffectId {
  const lower = text.toLowerCase();
  if (/\b(betray|betrayal|betrayed|traitor|truth|secret|twist|impossible|unmask)\b|wait\.\.\./.test(lower)) {
    return 'hitchcock_dolly_zoom';
  }
  if (/\b(chase|run|explode|explosion|smash|fight|impact|panic|earthquake|storm)\b/.test(lower)) {
    return 'handheld_shake';
  }
  if (/\b(reveal|boom|suddenly|snap|whip|dawn|climax|strike)\b/.test(lower)) {
    return 'whip_zoom';
  }
  if (expression === 'shocked' || expression === 'terrified') return 'hitchcock_dolly_zoom';
  if (shotIndex === totalShots - 1 && totalShots >= 3) return 'whip_zoom';
  return 'none';
}

function inferCameraPresetFromBeat(
  text: string,
  expression: ExpressionId,
  shotIndex: number,
  totalShots: number
): AnimaticCameraPresetId {
  const lower = text.toLowerCase();
  if (shotIndex === 0) return 'establishing';
  if (/\b(whisper|eyes|secret|truth|shock|tears|close|face|traitor)\b/.test(lower)) {
    return 'closeup';
  }
  if (/\b(giant|tower|power|boss|rise|furious|sky|lightning|hero)\b/.test(lower)) {
    return 'low_angle';
  }
  if (/\b(wide|city|town|arena|crowd|surround|circle|orbit|everywhere)\b/.test(lower)) {
    return 'orbit_wide';
  }
  if (expression === 'shocked' || expression === 'terrified' || expression === 'sad_crying') {
    return 'closeup';
  }
  if (shotIndex === totalShots - 1) return 'orbit_wide';

  const rotation: AnimaticCameraPresetId[] = [
    'hero',
    'closeup',
    'over_shoulder',
    'low_angle',
    'orbit_wide',
  ];
  return rotation[shotIndex % rotation.length];
}

function matchCharacterBySpeaker(
  speakerName: string | undefined,
  characters: readonly AnimaticCharacterInput[]
): AnimaticCharacterInput | undefined {
  if (!speakerName || characters.length === 0) return undefined;
  const norm = speakerName.trim().toLowerCase();
  if (!norm) return undefined;
  return (
    characters.find((c) => c.id.toLowerCase() === norm) ??
    characters.find((c) => c.name.toLowerCase() === norm) ??
    characters.find((c) => c.name.toLowerCase().startsWith(norm)) ??
    characters.find((c) => norm.startsWith(c.name.toLowerCase().split(/\s+/)[0]))
  );
}

interface ParsedScriptBeat {
  speaker?: string;
  text: string;
  cueContext?: string;
  chapterBadge?: string;
  isTwistBeat: boolean;
}

function parseScriptIntoBeats(scriptText: string): ParsedScriptBeat[] {
  const cleaned = scriptText.replace(/\r\n/g, '\n').trim();
  if (!cleaned) return [];

  const rawLines = cleaned
    .split('\n')
    .map((l) => l.trim())
    .filter(Boolean);

  let currentChapter: string | undefined;
  let pendingCueContext = '';
  const beats: ParsedScriptBeat[] = [];

  for (const line of rawLines) {
    // Detect explicit chapter / scene / act headings
    const headingMatch = line.match(
      /^(?:#{1,3}\s*|(?:ACT|SCENE|CHAPTER|PART)\s+[A-Z0-9]+(?:\s*[:.\-·]\s*.*)?|(?:INT|EXT)\.\s+.*)$/i
    );
    if (headingMatch && line.length <= 72 && !line.includes('"')) {
      currentChapter = line.replace(/^#{1,3}\s*/, '').toUpperCase().slice(0, 42);
      pendingCueContext = `${pendingCueContext} ${line}`.trim();
      continue;
    }

    // Pure bracketed production cue lines like [0:00 - GOLDEN HOUR 3800K, FOV 42], [VFX: ...], [SFX: ...]
    const bracketCueMatch = line.match(/^\[([^\]]+)\]$/);
    if (bracketCueMatch) {
      const inner = bracketCueMatch[1].trim();
      pendingCueContext = `${pendingCueContext} ${inner}`.trim();
      // If it's a timestamp beat header (e.g., "0:06 - LIGHTING SHIFT -> STORM BETRAYAL"), use as chapter badge
      const tsHeader = inner.match(/^\d+:\d{2}\s*[-–—·]\s*(.+)$/);
      if (tsHeader) {
        currentChapter = tsHeader[1]
          .replace(/,\s*FOV\s*\d+.*$/i, '')
          .trim()
          .toUpperCase()
          .slice(0, 40);
      }
      // Attach VFX/SFX lines immediately following a beat to that beat's cueContext too
      if (/^(?:VFX|SFX)\b/i.test(inner) && beats.length > 0) {
        const lastBeat = beats[beats.length - 1];
        lastBeat.cueContext = `${lastBeat.cueContext ?? ''} ${inner}`.trim();
      }
      continue;
    }

    // Strip leading bullets / numbered list markers / bracketed timestamps like [0:04]
    const stripped = line
      .replace(/^(?:[-*•]|\d+[.)])\s+/, '')
      .replace(/^\[[^\]]{1,18}\]\s*/, '')
      .trim();
    if (!stripped) continue;

    // Check for `SPEAKER (optional notes): Dialogue` pattern
    const speakerMatch = stripped.match(
      /^([A-Za-z][A-Za-z0-9 _'-]{1,24})(?:\s*\(([^)]{1,70})\))?:\s+(.+)$/
    );
    if (speakerMatch) {
      const speaker = speakerMatch[1].trim();
      const speakerNote = speakerMatch[2]?.trim() ?? '';
      const body = speakerMatch[3].trim();
      const cueContext = `${pendingCueContext} ${speakerNote}`.trim() || undefined;
      pendingCueContext = '';
      // Split very long monologues into 2 beats so each shot stays 2.5s-4.5s
      const sentences = body.length > 150 ? splitIntoChunks(body, 2) : [body];
      for (const sentence of sentences) {
        beats.push({
          speaker,
          text: sentence,
          cueContext,
          chapterBadge: currentChapter,
          isTwistBeat: isTwistLine(`${cueContext ?? ''} ${sentence}`),
        });
      }
      continue;
    }

    // Plain prose paragraph -> split into natural beat chunks
    const cueContext = pendingCueContext || undefined;
    pendingCueContext = '';
    const sentences = stripped.length > 135 ? splitIntoChunks(stripped, 6) : [stripped];
    for (const sentence of sentences) {
      beats.push({
        text: sentence,
        cueContext,
        chapterBadge: currentChapter,
        isTwistBeat: isTwistLine(`${cueContext ?? ''} ${sentence}`),
      });
    }
  }

  // Cap total beats to keep within MAX_ANIMATIC_SHOTS and 180s max timeline duration
  return beats.slice(0, MAX_ANIMATIC_SHOTS);
}

function splitIntoChunks(paragraph: string, maxChunks: number): string[] {
  const parts = paragraph
    .split(/(?<=[.!?])\s+/)
    .map((p) => p.trim())
    .filter(Boolean);
  if (parts.length <= 1) return [paragraph];

  const grouped: string[] = [];
  for (const part of parts) {
    const prev = grouped[grouped.length - 1];
    if (prev && prev.length + part.length < 110 && grouped.length < maxChunks) {
      grouped[grouped.length - 1] = `${prev} ${part}`;
    } else if (grouped.length < maxChunks) {
      grouped.push(part);
    } else {
      grouped[grouped.length - 1] = `${grouped[grouped.length - 1]} ${part}`;
    }
  }
  return grouped;
}

function isTwistLine(text: string): boolean {
  return /\b(betray|betrayal|traitor|twist|secret|never|truth|unmask|it was you|trap|impossible|shock|suddenly|wait\.\.\.)\b/i.test(
    text
  );
}

function defaultActBadge(index: number, total: number): string {
  if (total <= 1) return 'SCENE I · OPENING';
  const ratio = index / (total - 1);
  if (ratio < 0.34) return 'ACT I · SETUP';
  if (ratio < 0.72) return 'ACT II · ESCALATION';
  return 'ACT III · CLIMAX';
}

function buildShotTitle(beat: ParsedScriptBeat, index: number, preset: AnimaticCameraPresetId): string {
  const presetLabel: Record<AnimaticCameraPresetId, string> = {
    establishing: 'Establishing',
    hero: 'Hero Push',
    closeup: 'Reaction Close-Up',
    low_angle: 'Low-Angle Power',
    orbit_wide: 'Wide Orbit',
    over_shoulder: 'Over-Shoulder',
  };
  const snippet = beat.text
    .replace(/^["'“”]+|["'“”]+$/g, '')
    .split(/\s+/)
    .slice(0, 4)
    .join(' ');
  const suffix = snippet.length > 0 ? snippet : presetLabel[preset];
  return `Shot ${index + 1} · ${beat.speaker ? `${beat.speaker.toUpperCase()} — ` : ''}${suffix}`.slice(
    0,
    56
  );
}

/**
 * Deterministically parses any pasted Roblox story script into a complete, ready-to-play
 * `ScriptToAnimaticPlan` with 2.5s–4.5s cinematic shots, varied camera moves, expressions,
 * lighting shifts, VFX, dead-silence twist drop, and synced captions.
 */
export function buildFallbackAnimaticPlan(
  scriptText: string,
  characters: readonly AnimaticCharacterInput[] = [],
  options?: {
    title?: string;
    dioramas?: readonly EnvironmentDioramaId[];
    fps?: TimelineFps;
  }
): ScriptToAnimaticPlan {
  const safeChars: AnimaticCharacterInput[] =
    characters.length > 0
      ? [...characters]
      : [
          { id: 'char-kael', name: 'Kael', role: 'Lead', accentHex: '#F59E0B' },
          { id: 'char-vex', name: 'Vex', role: 'Rival', accentHex: '#F43F5E' },
        ];

  const parsedBeats = parseScriptIntoBeats(scriptText);
  const effectiveBeats: ParsedScriptBeat[] =
    parsedBeats.length > 0
      ? parsedBeats
      : [
          {
            speaker: safeChars[0].name,
            text: 'Something is moving in the shadows ahead.',
            chapterBadge: 'ACT I · SETUP',
            isTwistBeat: false,
          },
          {
            speaker: (safeChars[1] ?? safeChars[0]).name,
            text: 'You really thought you could hide the truth forever?',
            chapterBadge: 'ACT II · TWIST',
            isTwistBeat: true,
          },
          {
            speaker: safeChars[0].name,
            text: 'Then let us settle this before the storm breaks.',
            chapterBadge: 'ACT III · CLIMAX',
            isTwistBeat: false,
          },
        ];

  const dioramaId = inferDioramaFromText(scriptText, options?.dioramas);
  const shots: AnimaticShotSpec[] = [];
  const deadSilenceZones: AnimaticDeadSilenceSpec[] = [];

  let cursorSec = 0;
  let twistDropAdded = false;

  for (let i = 0; i < effectiveBeats.length; i++) {
    const beat = effectiveBeats[i];
    const words = beat.text.split(/\s+/).filter(Boolean).length;
    // Target 2.5s–4.5s per shot scaled smoothly by line length
    const rawDuration = clampNum(2.5 + words * 0.14, 2.5, 4.5);
    const shotDuration = round2(rawDuration);

    if (cursorSec + 2.5 > MAX_ANIMATIC_DURATION_SEC) break;
    const startSec = round2(cursorSec);
    const endSec = round2(Math.min(MAX_ANIMATIC_DURATION_SEC, startSec + shotDuration));
    if (endSec - startSec < 1.0) break;

    const matchedChar =
      matchCharacterBySpeaker(beat.speaker, safeChars) ?? safeChars[i % safeChars.length];
    const analysisText = `${beat.cueContext ?? ''} ${beat.text}`;
    const lightingPreset = inferLightingFromBeat(analysisText, i, effectiveBeats.length);
    const expression = inferExpressionFromBeat(analysisText, i);
    const pose = inferPoseFromBeat(analysisText, expression, i);
    const vfxType = inferVfxFromBeat(analysisText, lightingPreset);
    const cameraPreset = inferCameraPresetFromBeat(analysisText, expression, i, effectiveBeats.length);
    const cameraEffect = inferCameraEffectFromBeat(analysisText, expression, i, effectiveBeats.length);
    const easing: TimelineEasing =
      cameraEffect === 'whip_zoom' || expression === 'shocked'
        ? 'easeOutExpo'
        : i === 0
          ? 'easeInOut'
          : 'easeInOut';

    const cleanCaption = beat.text.replace(/^["'“”]+|["'“”]+$/g, '').trim();
    const speakerLabel = (beat.speaker ?? matchedChar.name).toUpperCase().slice(0, 24);

    shots.push({
      title: buildShotTitle(beat, i, cameraPreset),
      startSec,
      endSec,
      cameraPreset,
      easing,
      cameraEffect,
      lightingPreset,
      vfxType,
      actorId: matchedChar.id,
      expression,
      pose,
      captionSpeaker: speakerLabel,
      captionText: cleanCaption.slice(0, 180),
      chapterBadge: beat.chapterBadge ?? defaultActBadge(i, effectiveBeats.length),
    });

    // Add a crisp Dead Silence Drop right before the first plot-twist beat (or dramatic climax cut)
    if (!twistDropAdded && i > 0 && (beat.isTwistBeat || (effectiveBeats.length >= 4 && i === effectiveBeats.length - 2))) {
      const dropStart = round2(Math.max(0.4, startSec - 0.6));
      const dropEnd = round2(Math.min(endSec - 0.4, startSec + 0.7));
      if (dropEnd - dropStart >= 0.5) {
        deadSilenceZones.push({
          label: beat.isTwistBeat ? 'Plot-Twist Dead Silence Drop' : 'Climax Tension Silence',
          startSec: dropStart,
          endSec: dropEnd,
        });
        twistDropAdded = true;
      }
    }

    cursorSec = endSec;
  }

  return {
    title: sanitizeShortText(options?.title, 100) ?? 'Generated 3D Animatic',
    fps: options?.fps === 30 || options?.fps === 60 ? options.fps : 24,
    dioramaId,
    shots,
    deadSilenceZones,
  };
}

/**
 * Strictly validate and normalize an untrusted AI-generated plan into a guaranteed-valid
 * `ScriptToAnimaticPlan`. Returns `null` if no usable shots are present so callers can fall back.
 */
export function normalizeAnimaticPlan(
  raw: unknown,
  scriptText: string,
  characters: readonly AnimaticCharacterInput[] = [],
  validDioramas?: readonly EnvironmentDioramaId[]
): ScriptToAnimaticPlan | null {
  if (!raw || typeof raw !== 'object') return null;
  const obj = raw as Record<string, unknown>;
  if (!Array.isArray(obj.shots) || obj.shots.length === 0) return null;

  const allowedDioramas =
    validDioramas && validDioramas.length > 0 ? validDioramas : VALID_DIORAMA_IDS;
  const inferredDiorama = inferDioramaFromText(scriptText, allowedDioramas);
  const dioramaId: EnvironmentDioramaId =
    isOneOf(obj.dioramaId, allowedDioramas) ? obj.dioramaId : inferredDiorama;

  const fps: TimelineFps = obj.fps === 30 || obj.fps === 60 ? obj.fps : 24;
  const title = sanitizeShortText(obj.title, 100) ?? 'AI Directed 3D Animatic';

  const rawShots = obj.shots.slice(0, MAX_ANIMATIC_SHOTS);
  const normalizedShots: AnimaticShotSpec[] = [];
  let cursorSec = 0;

  for (let i = 0; i < rawShots.length; i++) {
    const entry = rawShots[i];
    if (!entry || typeof entry !== 'object') continue;
    const s = entry as Record<string, unknown>;

    const rawStart = typeof s.startSec === 'number' && Number.isFinite(s.startSec) ? s.startSec : cursorSec;
    const rawEnd = typeof s.endSec === 'number' && Number.isFinite(s.endSec) ? s.endSec : rawStart + 3.2;

    // Enforce monotonically non-decreasing, non-overlapping shot windows
    const startSec = round2(clampNum(Math.max(rawStart, cursorSec), 0, MAX_ANIMATIC_DURATION_SEC - 1));
    const intendedDuration = rawEnd > rawStart ? clampNum(rawEnd - rawStart, 1.0, 12.0) : 3.2;
    const endSec = round2(clampNum(startSec + intendedDuration, startSec + 1.0, MAX_ANIMATIC_DURATION_SEC));
    if (endSec <= startSec) break;

    const captionText = sanitizeShortText(s.captionText, 180);
    const captionSpeaker = sanitizeShortText(s.captionSpeaker, 28);
    const contextText = `${typeof s.title === 'string' ? s.title : ''} ${captionText ?? ''}`;

    const lightingPreset: LightingPresetId = isOneOf(s.lightingPreset, VALID_LIGHTING_PRESETS)
      ? s.lightingPreset
      : inferLightingFromBeat(contextText, i, rawShots.length);

    const expression: ExpressionId = isOneOf(s.expression, VALID_EXPRESSIONS)
      ? s.expression
      : inferExpressionFromBeat(contextText, i);

    const pose: PoseMotionId = isOneOf(s.pose, VALID_POSES)
      ? s.pose
      : inferPoseFromBeat(contextText, expression, i);

    const vfxType: VfxTypeId = isOneOf(s.vfxType, VALID_VFX_TYPES)
      ? s.vfxType
      : inferVfxFromBeat(contextText, lightingPreset);

    const cameraPreset: AnimaticCameraPresetId = isOneOf(s.cameraPreset, VALID_CAMERA_PRESETS)
      ? s.cameraPreset
      : inferCameraPresetFromBeat(contextText, expression, i, rawShots.length);

    const cameraEffect: CameraEffectId = isOneOf(s.cameraEffect, VALID_CAMERA_EFFECTS)
      ? s.cameraEffect
      : inferCameraEffectFromBeat(contextText, expression, i, rawShots.length);

    const easing: TimelineEasing = isOneOf(s.easing, VALID_EASINGS) ? s.easing : 'easeInOut';

    // Map actorId to provided character list if possible
    const requestedActorId = typeof s.actorId === 'string' ? s.actorId.trim() : undefined;
    const matchedChar =
      (requestedActorId
        ? characters.find(
            (c) =>
              c.id === requestedActorId ||
              c.name.toLowerCase() === requestedActorId.toLowerCase()
          )
        : undefined) ??
      matchCharacterBySpeaker(captionSpeaker, characters) ??
      (characters.length > 0 ? characters[i % characters.length] : undefined);

    const startPos = sanitizeVec3(s.startPos);
    const endPos = sanitizeVec3(s.endPos);
    const startTarget = sanitizeVec3(s.startTarget);
    const endTarget = sanitizeVec3(s.endTarget);
    const startFov =
      typeof s.startFov === 'number' && Number.isFinite(s.startFov)
        ? Math.round(clampNum(s.startFov, 18, 95))
        : undefined;
    const endFov =
      typeof s.endFov === 'number' && Number.isFinite(s.endFov)
        ? Math.round(clampNum(s.endFov, 18, 95))
        : undefined;

    normalizedShots.push({
      title: sanitizeShortText(s.title, 64) ?? `Shot ${normalizedShots.length + 1}`,
      startSec,
      endSec,
      cameraPreset,
      ...(startPos ? { startPos } : {}),
      ...(endPos ? { endPos } : {}),
      ...(startTarget ? { startTarget } : {}),
      ...(endTarget ? { endTarget } : {}),
      ...(startFov !== undefined ? { startFov } : {}),
      ...(endFov !== undefined ? { endFov } : {}),
      easing,
      cameraEffect,
      lightingPreset,
      vfxType,
      actorId: matchedChar?.id ?? requestedActorId,
      expression,
      pose,
      captionSpeaker: captionSpeaker?.toUpperCase() ?? matchedChar?.name.toUpperCase(),
      captionText,
      chapterBadge: sanitizeShortText(s.chapterBadge, 44) ?? defaultActBadge(i, rawShots.length),
    });

    cursorSec = endSec;
    if (cursorSec >= MAX_ANIMATIC_DURATION_SEC) break;
  }

  if (normalizedShots.length === 0) return null;

  const totalEndSec = normalizedShots[normalizedShots.length - 1].endSec;
  const deadSilenceZones: AnimaticDeadSilenceSpec[] = Array.isArray(obj.deadSilenceZones)
    ? obj.deadSilenceZones
        .slice(0, 6)
        .filter((z): z is Record<string, unknown> => Boolean(z) && typeof z === 'object')
        .map((z) => {
          const zStart = typeof z.startSec === 'number' && Number.isFinite(z.startSec) ? z.startSec : -1;
          const zEnd = typeof z.endSec === 'number' && Number.isFinite(z.endSec) ? z.endSec : -1;
          return {
            label: sanitizeShortText(z.label, 48) ?? 'Plot-Twist Dead Silence Drop',
            startSec: round2(clampNum(zStart, 0, totalEndSec)),
            endSec: round2(clampNum(zEnd, 0, totalEndSec)),
          };
        })
        .filter((z) => z.endSec - z.startSec >= 0.25)
        .sort((a, b) => a.startSec - b.startSec)
    : [];

  return {
    title,
    fps,
    dioramaId,
    shots: normalizedShots,
    deadSilenceZones,
  };
}

interface ResolvedCameraMotion {
  startPos: Vec3Tuple;
  endPos: Vec3Tuple;
  startTarget: Vec3Tuple;
  endTarget: Vec3Tuple;
  startFov: number;
  endFov: number;
}

function resolveCameraForShot(
  shot: AnimaticShotSpec,
  actorPos: Vec3Tuple,
  shotIndex: number
): ResolvedCameraMotion {
  if (shot.startPos && shot.endPos && shot.startTarget && shot.endTarget) {
    return {
      startPos: shot.startPos,
      endPos: shot.endPos,
      startTarget: shot.startTarget,
      endTarget: shot.endTarget,
      startFov: Math.round(clampNum(shot.startFov ?? 44, 18, 95)),
      endFov: Math.round(clampNum(shot.endFov ?? shot.startFov ?? 40, 18, 95)),
    };
  }

  const [ax, ay, az] = actorPos;
  const side = shotIndex % 2 === 0 ? 1 : -1;
  const preset = shot.cameraPreset ?? 'hero';

  switch (preset) {
    case 'establishing':
      return {
        startPos: [round2(ax + side * 0.8), round2(ay + 2.8), round2(az + 7.2)],
        endPos: [round2(ax + side * 0.2), round2(ay + 2.2), round2(az + 5.6)],
        startTarget: [round2(ax * 0.3), round2(ay + 1.55), round2(az)],
        endTarget: [round2(ax * 0.6), round2(ay + 1.6), round2(az)],
        startFov: Math.round(clampNum(shot.startFov ?? 48, 18, 95)),
        endFov: Math.round(clampNum(shot.endFov ?? 42, 18, 95)),
      };
    case 'closeup':
      return {
        startPos: [round2(ax + side * 0.55), round2(ay + 2.05), round2(az + 2.75)],
        endPos: [round2(ax + side * 0.28), round2(ay + 2.0), round2(az + 2.1)],
        startTarget: [round2(ax), round2(ay + 1.92), round2(az)],
        endTarget: [round2(ax), round2(ay + 1.94), round2(az)],
        startFov: Math.round(clampNum(shot.startFov ?? 34, 18, 95)),
        endFov: Math.round(clampNum(shot.endFov ?? 28, 18, 95)),
      };
    case 'low_angle':
      return {
        startPos: [round2(ax + side * 1.65), round2(ay + 0.95), round2(az + 3.6)],
        endPos: [round2(ax + side * 1.15), round2(ay + 1.15), round2(az + 2.85)],
        startTarget: [round2(ax), round2(ay + 1.85), round2(az)],
        endTarget: [round2(ax), round2(ay + 1.95), round2(az)],
        startFov: Math.round(clampNum(shot.startFov ?? 38, 18, 95)),
        endFov: Math.round(clampNum(shot.endFov ?? 34, 18, 95)),
      };
    case 'orbit_wide':
      return {
        startPos: [round2(ax - side * 3.4), round2(ay + 2.7), round2(az + 5.6)],
        endPos: [round2(ax + side * 3.1), round2(ay + 2.45), round2(az + 5.2)],
        startTarget: [round2(ax * 0.4), round2(ay + 1.55), round2(az)],
        endTarget: [round2(ax * 0.4), round2(ay + 1.6), round2(az)],
        startFov: Math.round(clampNum(shot.startFov ?? 46, 18, 95)),
        endFov: Math.round(clampNum(shot.endFov ?? 42, 18, 95)),
      };
    case 'over_shoulder':
      return {
        startPos: [round2(ax - side * 1.9), round2(ay + 2.0), round2(az + 3.1)],
        endPos: [round2(ax - side * 1.45), round2(ay + 1.98), round2(az + 2.55)],
        startTarget: [round2(ax + side * 0.5), round2(ay + 1.82), round2(az - 0.1)],
        endTarget: [round2(ax + side * 0.35), round2(ay + 1.84), round2(az - 0.05)],
        startFov: Math.round(clampNum(shot.startFov ?? 38, 18, 95)),
        endFov: Math.round(clampNum(shot.endFov ?? 34, 18, 95)),
      };
    case 'hero':
    default:
      return {
        startPos: [round2(ax + side * 1.2), round2(ay + 2.15), round2(az + 4.8)],
        endPos: [round2(ax + side * 0.7), round2(ay + 2.0), round2(az + 3.6)],
        startTarget: [round2(ax), round2(ay + 1.68), round2(az)],
        endTarget: [round2(ax), round2(ay + 1.74), round2(az)],
        startFov: Math.round(clampNum(shot.startFov ?? 44, 18, 95)),
        endFov: Math.round(clampNum(shot.endFov ?? 36, 18, 95)),
      };
  }
}

function buildBoneOffsetsForActing(
  pose: PoseMotionId,
  expression: ExpressionId
): CustomBoneOffsets {
  switch (pose) {
    case 'victory_fist':
      return {
        headPitch: 0.08,
        waistPitch: 0.12,
        rightShoulderPitch: -1.25,
        rightElbowBend: 0.92,
      };
    case 'fear_recoil':
      return {
        headPitch: -0.14,
        waistPitch: -0.18,
        rightShoulderPitch: -0.9,
        rightElbowBend: 1.1,
        leftShoulderPitch: -0.75,
        leftElbowBend: 0.95,
      };
    case 'dramatic_turn':
      return {
        headYaw: 0.22,
        rightShoulderPitch: -0.42,
        rightElbowBend: 0.68,
      };
    case 'sprint_chase':
      return {
        waistPitch: 0.22,
        headPitch: -0.06,
        rightShoulderPitch: -0.75,
        leftShoulderPitch: 0.55,
      };
    case 'knockback_fall':
      return {
        waistPitch: -0.32,
        headPitch: -0.18,
        rightShoulderPitch: -1.1,
        leftShoulderPitch: -1.0,
      };
    case 'idle_breath':
    default:
      if (expression === 'sad_crying') {
        return { headPitch: 0.16, waistPitch: 0.08 };
      }
      if (expression === 'smirk') {
        return { headYaw: -0.14, rightShoulderPitch: -0.25, rightElbowBend: 0.45 };
      }
      return { headYaw: 0.08 };
  }
}

function createAudioTracksForAnimatic(
  leadActorObjectId: string | null
): Record<AudioTrackLaneId, AudioTrackConfig> {
  return {
    voiceover: {
      id: 'voiceover',
      label: 'Voiceover',
      fileName: null,
      durationSec: 0,
      offsetSec: 0,
      volume: 1.0,
      muted: false,
      solo: false,
      lipSyncTargetObjectId: leadActorObjectId,
    },
    bgm: {
      id: 'bgm',
      label: 'Music / BGM',
      fileName: null,
      durationSec: 0,
      offsetSec: 0,
      volume: 0.65,
      muted: false,
      solo: false,
    },
    sfx: {
      id: 'sfx',
      label: 'SFX',
      fileName: null,
      durationSec: 0,
      offsetSec: 0,
      volume: 0.9,
      muted: false,
      solo: false,
    },
  };
}

interface ResolvedActorBinding {
  objectId: string;
  position: Vec3Tuple;
  rotationY: number;
  name: string;
  accentColor: string;
}

function resolveActorForShot(
  shot: AnimaticShotSpec,
  shotIndex: number,
  stageCharObjects: readonly SceneObject[],
  availableCharacters: readonly AnimaticCharacterInput[]
): ResolvedActorBinding {
  const charMetaById = new Map(availableCharacters.map((c) => [c.id, c]));
  const speakerNorm = shot.captionSpeaker?.trim().toLowerCase();

  // 1. Try matching directly to an on-stage character SceneObject
  if (stageCharObjects.length > 0) {
    let matchedObj: SceneObject | undefined;
    if (shot.actorId) {
      matchedObj =
        stageCharObjects.find((o) => o.id === shot.actorId || o.assetId === shot.actorId) ??
        stageCharObjects.find((o) => o.name.toLowerCase() === shot.actorId?.toLowerCase());
    }
    if (!matchedObj && speakerNorm) {
      matchedObj =
        stageCharObjects.find((o) => o.name.toLowerCase() === speakerNorm) ??
        stageCharObjects.find((o) => o.name.toLowerCase().includes(speakerNorm)) ??
        stageCharObjects.find((o) => {
          const meta = o.assetId ? charMetaById.get(o.assetId) : undefined;
          return meta ? meta.name.toLowerCase().includes(speakerNorm) : false;
        });
    }
    const chosen = matchedObj ?? stageCharObjects[shotIndex % stageCharObjects.length];
    const meta =
      (chosen.assetId ? charMetaById.get(chosen.assetId) : undefined) ??
      availableCharacters.find((c) => c.id === shot.actorId) ??
      matchCharacterBySpeaker(chosen.name, availableCharacters);

    return {
      objectId: chosen.id,
      position: [...chosen.position] as Vec3Tuple,
      rotationY: chosen.rotation[1],
      name: meta?.name ?? chosen.name,
      accentColor:
        meta?.accentHex ?? FALLBACK_SPEAKER_ACCENTS[shotIndex % FALLBACK_SPEAKER_ACCENTS.length],
    };
  }

  // 2. Fallback when no character SceneObjects are currently on stage
  const meta =
    (shot.actorId ? charMetaById.get(shot.actorId) : undefined) ??
    matchCharacterBySpeaker(shot.captionSpeaker, availableCharacters) ??
    availableCharacters[shotIndex % Math.max(1, availableCharacters.length)];

  const syntheticIdx = meta ? Math.max(0, availableCharacters.indexOf(meta)) : shotIndex % 2;
  const fallbackPos: Vec3Tuple =
    syntheticIdx % 2 === 0 ? [-1.25, 0, 0.15] : [1.3, 0, -0.15];

  return {
    objectId: meta ? `obj-actor-${meta.id}` : 'obj-actor-lead',
    position: fallbackPos,
    rotationY: syntheticIdx % 2 === 0 ? Math.PI * 0.34 : -Math.PI * 0.36,
    name: meta?.name ?? shot.captionSpeaker ?? 'NARRATOR',
    accentColor:
      meta?.accentHex ?? FALLBACK_SPEAKER_ACCENTS[syntheticIdx % FALLBACK_SPEAKER_ACCENTS.length],
  };
}

/**
 * Converts a `ScriptToAnimaticPlan` into a complete, valid `TimelineProject` ready for immediate
 * playback in `RobloxStage3D` (`timelineMode: true`) along with the matching `dioramaId`.
 */
export function buildTimelineFromAnimaticPlan(
  plan: ScriptToAnimaticPlan,
  currentSceneObjects: readonly SceneObject[] = [],
  availableCharacters: readonly AnimaticCharacterInput[] = []
): BuildTimelineFromAnimaticResult {
  const dioramaId: EnvironmentDioramaId = isOneOf(plan.dioramaId, VALID_DIORAMA_IDS)
    ? plan.dioramaId
    : 'wet_alley';

  const stageCharObjects = currentSceneObjects.filter((o) => o.kind === 'character');
  const fps: TimelineFps = plan.fps === 30 || plan.fps === 60 ? plan.fps : 24;

  const sourceShots =
    Array.isArray(plan.shots) && plan.shots.length > 0
      ? plan.shots.slice(0, MAX_ANIMATIC_SHOTS)
      : buildFallbackAnimaticPlan('', availableCharacters).shots;

  const shots: ShotClip[] = [];
  const characterKeyframes: CharacterActingKeyframe[] = [];
  const lightingKeyframes: LightingTimelineKeyframe[] = [];
  const vfxClips: VfxTimelineClip[] = [];
  const captionCues: CaptionCue[] = [];

  const seenActorIds = new Set<string>();
  let lastLightingPreset: LightingPresetId | null = null;
  let maxEndSec = 0;
  let leadActorObjectId: string | null = stageCharObjects[0]?.id ?? null;

  for (let i = 0; i < sourceShots.length; i++) {
    const spec = sourceShots[i];
    const startSec = round2(clampNum(spec.startSec, 0, MAX_ANIMATIC_DURATION_SEC - 1));
    const endSec = round2(
      clampNum(
        spec.endSec > startSec ? spec.endSec : startSec + 3.0,
        startSec + 0.5,
        MAX_ANIMATIC_DURATION_SEC
      )
    );
    maxEndSec = Math.max(maxEndSec, endSec);

    const actor = resolveActorForShot(spec, i, stageCharObjects, availableCharacters);
    if (!leadActorObjectId) leadActorObjectId = actor.objectId;
    seenActorIds.add(actor.objectId);

    // 1. Camera Shot Clip
    const cam = resolveCameraForShot(spec, actor.position, i);
    shots.push({
      id: `anim-shot-${i + 1}`,
      label: sanitizeShortText(spec.title, 64) ?? `Shot ${i + 1}`,
      startSec,
      endSec,
      startPos: cam.startPos,
      startTarget: cam.startTarget,
      startFov: cam.startFov,
      endPos: cam.endPos,
      endTarget: cam.endTarget,
      endFov: cam.endFov,
      easing: isOneOf(spec.easing, VALID_EASINGS) ? spec.easing : 'easeInOut',
      cameraEffect: isOneOf(spec.cameraEffect, VALID_CAMERA_EFFECTS) ? spec.cameraEffect : 'none',
    });

    // 2. Character Acting Keyframe
    const expression: ExpressionId = isOneOf(spec.expression, VALID_EXPRESSIONS)
      ? spec.expression
      : 'determined';
    const pose: PoseMotionId = isOneOf(spec.pose, VALID_POSES) ? spec.pose : 'idle_breath';
    const microShiftX = i === 0 ? 0 : round2(((i % 3) - 1) * 0.16);
    const microShiftZ = i === 0 ? 0 : round2((i % 2 === 0 ? 1 : -1) * 0.08);
    const rotDelta = i % 2 === 0 ? 0.06 : -0.06;

    characterKeyframes.push({
      id: `anim-ckf-${i + 1}`,
      objectId: actor.objectId,
      timeSec: startSec,
      position: [
        round2(actor.position[0] + microShiftX),
        actor.position[1],
        round2(actor.position[2] + microShiftZ),
      ],
      rotationY: round2(actor.rotationY + rotDelta),
      pose,
      expression,
      expressionSnap: true,
      lookX: actor.position[0] <= 0 ? 0.22 : -0.22,
      lookY: expression === 'sad_crying' ? -0.1 : expression === 'shocked' ? 0.08 : 0,
      blink: 0,
      customBoneOffsets: buildBoneOffsetsForActing(pose, expression),
    });

    // 3. Lighting Shift Keyframe (at t=0 or whenever preset changes)
    const preset: LightingPresetId = isOneOf(spec.lightingPreset, VALID_LIGHTING_PRESETS)
      ? spec.lightingPreset
      : 'storm_betrayal';
    if (i === 0 || preset !== lastLightingPreset) {
      const rig = LIGHTING_RIG_PRESETS[preset];
      const dramaticShift = preset === 'storm_betrayal' || preset === 'crimson_climax';
      lightingKeyframes.push({
        id: `anim-lkf-${lightingKeyframes.length + 1}`,
        timeSec: startSec,
        lightingPreset: preset,
        kelvin: rig.kelvin,
        exposure: rig.exposure,
        fogDensity: rig.fogDensity,
        transitionMs: i === 0 ? 300 : dramaticShift ? 450 : 1600,
      });
      lastLightingPreset = preset;
    }

    // 4. VFX Trigger Clip
    const vfxType: VfxTypeId = isOneOf(spec.vfxType, VALID_VFX_TYPES) ? spec.vfxType : 'none';
    if (vfxType !== 'none') {
      const vfxLabel = vfxType
        .split('_')
        .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
        .join(' ');
      vfxClips.push({
        id: `anim-vfx-${vfxClips.length + 1}`,
        label: vfxLabel,
        vfxType,
        startSec,
        endSec,
        intensity: vfxType === 'fire_embers' || vfxType === 'rock_shatter' ? 1.15 : 0.9,
        origin: [round2(actor.position[0]), 0.25, round2(actor.position[2])],
      });
    }

    // 5. Caption Cue
    const captionText = sanitizeShortText(spec.captionText, 180);
    if (captionText) {
      captionCues.push({
        id: `anim-cap-${captionCues.length + 1}`,
        startSec,
        endSec: round2(Math.max(startSec + 0.4, endSec - 0.1)),
        speaker: (sanitizeShortText(spec.captionSpeaker, 28) ?? actor.name).toUpperCase(),
        text: captionText,
        accentColor: actor.accentColor,
        chapterBadge: sanitizeShortText(spec.chapterBadge, 44),
      });
    }
  }

  // Ensure any additional stage characters not explicitly cast in Shot 1 still have an initial pose at t=0
  for (const stageChar of stageCharObjects) {
    if (!seenActorIds.has(stageChar.id)) {
      characterKeyframes.push({
        id: `anim-ckf-init-${stageChar.id}`,
        objectId: stageChar.id,
        timeSec: 0,
        position: [...stageChar.position] as Vec3Tuple,
        rotationY: stageChar.rotation[1],
        pose: stageChar.pose ?? 'idle_breath',
        expression: stageChar.expression ?? 'neutral',
        expressionSnap: true,
        lookX: stageChar.position[0] <= 0 ? 0.18 : -0.18,
        lookY: 0,
        blink: 0,
        customBoneOffsets: {},
      });
    }
  }

  characterKeyframes.sort((a, b) => a.timeSec - b.timeSec);

  const durationSec = clampNum(
    Math.ceil(maxEndSec),
    MIN_ANIMATIC_DURATION_SEC,
    MAX_ANIMATIC_DURATION_SEC
  );

  const deadSilenceZones: DeadSilenceZone[] = (plan.deadSilenceZones ?? [])
    .map((z, idx) => ({
      id: `anim-dsz-${idx + 1}`,
      label: sanitizeShortText(z.label, 48) ?? 'Plot-Twist Dead Silence Drop',
      startSec: round2(clampNum(z.startSec, 0, durationSec)),
      endSec: round2(clampNum(z.endSec, 0, durationSec)),
    }))
    .filter((z) => z.endSec - z.startSec >= 0.2)
    .sort((a, b) => a.startSec - b.startSec);

  const timeline: TimelineProject = {
    fps,
    durationSec,
    currentTimeSec: 0,
    timelineMode: true,
    shots,
    characterKeyframes,
    lightingKeyframes,
    vfxClips,
    captionCues,
    audioTracks: createAudioTracksForAnimatic(leadActorObjectId),
    deadSilenceZones,
  };

  return { timeline, dioramaId };
}
