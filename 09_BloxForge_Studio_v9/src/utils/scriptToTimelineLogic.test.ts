import test from 'node:test';
import assert from 'node:assert/strict';
import type { SceneObject } from '../types/studio';
import {
  buildFallbackAnimaticPlan,
  buildTimelineFromAnimaticPlan,
  extractJsonObjectFromText,
  normalizeAnimaticPlan,
  VALID_CAMERA_EFFECTS,
  VALID_DIORAMA_IDS,
  VALID_EXPRESSIONS,
  VALID_LIGHTING_PRESETS,
  VALID_POSES,
  VALID_VFX_TYPES,
  type AnimaticCharacterInput,
  type ScriptToAnimaticPlan,
} from './scriptToTimelineLogic.ts';
import {
  evaluateCameraAtTime,
  evaluateCaptionAtTime,
  evaluateCharacterAtTime,
  evaluateLightingAtTime,
  evaluateVfxAtTime,
} from './timelineEngine';

const SAMPLE_CHARACTERS: AnimaticCharacterInput[] = [
  { id: 'char-kael', name: 'Kael', role: 'Hero', accentHex: '#F59E0B' },
  { id: 'char-vex', name: 'Vex', role: 'Betrayer', accentHex: '#F43F5E' },
  { id: 'char-nova', name: 'Nova', role: 'Tech Ally', accentHex: '#38BDF8' },
];

const SAMPLE_STAGE_OBJECTS: SceneObject[] = [
  {
    id: 'obj-kael-1',
    name: 'Kael',
    kind: 'character',
    assetId: 'char-kael',
    position: [-1.4, 0, 0.2],
    rotation: [0, Math.PI * 0.35, 0],
    scale: [1, 1, 1],
    visible: true,
    locked: false,
    pose: 'idle_breath',
    expression: 'neutral',
  },
  {
    id: 'obj-vex-1',
    name: 'Vex',
    kind: 'character',
    assetId: 'char-vex',
    position: [1.5, 0, -0.1],
    rotation: [0, -Math.PI * 0.35, 0],
    scale: [1, 1, 1],
    visible: true,
    locked: false,
    pose: 'idle_breath',
    expression: 'smirk',
  },
];

test('buildFallbackAnimaticPlan parses screenplay script into 2.5s-4.5s shots with diorama, VFX, and twist silence', () => {
  const script = `
ACT I · RAINY ALLEY
KAEL: Stay back! The storm is closing in fast.
VEX: Wait... you never checked who locked the vault, did you? It was a betrayal from the start!
KAEL: Impossible! You were my brother, and now fire consumes the whole city!
NOVA: Run now before the ground shatters beneath us!
  `.trim();

  const plan = buildFallbackAnimaticPlan(script, SAMPLE_CHARACTERS, {
    title: 'Vault Betrayal',
  });

  assert.equal(plan.title, 'Vault Betrayal');
  assert.equal(plan.shots.length, 4);
  assert.ok(VALID_DIORAMA_IDS.includes(plan.dioramaId!));

  const presetsUsed = new Set<string>();
  let prevEnd = 0;
  for (const shot of plan.shots) {
    const dur = Number((shot.endSec - shot.startSec).toFixed(2));
    assert.ok(dur >= 2.5 && dur <= 4.5, `Expected shot duration 2.5..4.5s, got ${dur}s`);
    assert.equal(shot.startSec, prevEnd, 'Shots should be contiguous');
    prevEnd = shot.endSec;

    assert.ok(shot.captionText && shot.captionText.length > 0);
    assert.ok(shot.lightingPreset && VALID_LIGHTING_PRESETS.includes(shot.lightingPreset));
    assert.ok(shot.expression && VALID_EXPRESSIONS.includes(shot.expression));
    assert.ok(shot.pose && VALID_POSES.includes(shot.pose));
    assert.ok(shot.vfxType && VALID_VFX_TYPES.includes(shot.vfxType));
    assert.ok(shot.cameraEffect && VALID_CAMERA_EFFECTS.includes(shot.cameraEffect));
    if (shot.cameraPreset) presetsUsed.add(shot.cameraPreset);
  }

  assert.ok(presetsUsed.size >= 2, 'Fallback shots should vary camera presets');
  assert.equal(plan.shots[0].actorId, 'char-kael');
  assert.equal(plan.shots[1].actorId, 'char-vex');
  assert.equal(plan.shots[1].expression, 'shocked');
  assert.equal(plan.shots[1].cameraEffect, 'hitchcock_dolly_zoom');
  assert.ok(
    (plan.deadSilenceZones?.length ?? 0) >= 1,
    'Twist beat should trigger a dead-silence drop zone'
  );
});

test('buildFallbackAnimaticPlan infers environment diorama from script setting keywords', () => {
  const arcticPlan = buildFallbackAnimaticPlan(
    'INT. SNOWY PINE FOREST - BLIZZARD\nKAEL: It is freezing out here in the arctic frost.',
    SAMPLE_CHARACTERS
  );
  assert.equal(arcticPlan.dioramaId, 'arctic_pine_forest');
  assert.equal(arcticPlan.shots[0].expression, 'shiver_cold');

  const magmaPlan = buildFallbackAnimaticPlan(
    'EXT. VOLCANO MAGMA ARENA\nVEX: The molten lava will swallow your fortress!',
    SAMPLE_CHARACTERS
  );
  assert.equal(magmaPlan.dioramaId, 'magma_arena');
  assert.equal(magmaPlan.shots[0].vfxType, 'fire_embers');
});

test('buildTimelineFromAnimaticPlan generates complete TimelineProject compatible with timelineEngine evaluators', () => {
  const plan = buildFallbackAnimaticPlan(
    `
KAEL: Keep your eyes on the storm dock.
VEX: You never knew the secret I hid from you!
KAEL: I will stop you before the flames reach the pier!
    `.trim(),
    SAMPLE_CHARACTERS
  );

  const { timeline, dioramaId } = buildTimelineFromAnimaticPlan(
    plan,
    SAMPLE_STAGE_OBJECTS,
    SAMPLE_CHARACTERS
  );

  assert.equal(dioramaId, 'storm_pier');
  assert.equal(timeline.timelineMode, true);
  assert.equal(timeline.currentTimeSec, 0);
  assert.ok(timeline.durationSec >= 5 && timeline.durationSec <= 180);
  assert.equal(timeline.shots.length, plan.shots.length);
  assert.ok(timeline.characterKeyframes.length >= plan.shots.length);
  assert.ok(timeline.lightingKeyframes.length >= 1);
  assert.ok(timeline.captionCues.length === plan.shots.length);
  assert.equal(timeline.audioTracks.voiceover.lipSyncTargetObjectId, 'obj-kael-1');

  // Verify every evaluator in timelineEngine.ts runs cleanly on the generated timeline
  const sampleTime = timeline.shots[0].startSec + 0.8;
  const cam = evaluateCameraAtTime(timeline.shots, sampleTime);
  assert.ok(cam !== null && cam.fov >= 18 && cam.fov <= 95);

  const actorState = evaluateCharacterAtTime(
    timeline.characterKeyframes,
    SAMPLE_STAGE_OBJECTS[0].id,
    sampleTime,
    timeline.fps
  );
  assert.ok(actorState !== null);
  assert.ok(VALID_EXPRESSIONS.includes(actorState.expression));
  assert.ok(VALID_POSES.includes(actorState.pose));

  const lightState = evaluateLightingAtTime(timeline.lightingKeyframes, sampleTime);
  assert.ok(lightState !== null && lightState.kelvin >= 1800 && lightState.kelvin <= 10000);

  const vfxState = evaluateVfxAtTime(timeline.vfxClips, sampleTime);
  assert.ok(vfxState === null || VALID_VFX_TYPES.includes(vfxState.vfxType));

  const caption = evaluateCaptionAtTime(timeline.captionCues, sampleTime);
  assert.ok(caption !== null && caption.speaker === 'KAEL');
  assert.equal(caption.accentColor, '#F59E0B');
});

test('buildTimelineFromAnimaticPlan honors explicit camera coordinates when provided', () => {
  const customPlan: ScriptToAnimaticPlan = {
    dioramaId: 'wooden_interior_room',
    fps: 30,
    shots: [
      {
        title: 'Custom Dolly Shot',
        startSec: 0,
        endSec: 4,
        startPos: [1, 2, 6],
        endPos: [0.5, 1.9, 3],
        startTarget: [0, 1.5, 0],
        endTarget: [0, 1.6, 0],
        startFov: 50,
        endFov: 32,
        easing: 'easeOutExpo',
        cameraEffect: 'whip_zoom',
        lightingPreset: 'golden_hour',
        vfxType: 'gas_smoke',
        actorId: 'char-kael',
        expression: 'determined',
        pose: 'victory_fist',
        captionSpeaker: 'KAEL',
        captionText: 'Time to end this.',
      },
    ],
  };

  const { timeline, dioramaId } = buildTimelineFromAnimaticPlan(
    customPlan,
    SAMPLE_STAGE_OBJECTS,
    SAMPLE_CHARACTERS
  );

  assert.equal(dioramaId, 'wooden_interior_room');
  assert.equal(timeline.fps, 30);
  assert.deepEqual(timeline.shots[0].startPos, [1, 2, 6]);
  assert.deepEqual(timeline.shots[0].endPos, [0.5, 1.9, 3]);
  assert.equal(timeline.shots[0].startFov, 50);
  assert.equal(timeline.shots[0].endFov, 32);
  assert.equal(timeline.vfxClips.length, 1);
  assert.equal(timeline.vfxClips[0].vfxType, 'gas_smoke');
});

test('extractJsonObjectFromText and normalizeAnimaticPlan sanitize messy AI payloads safely', () => {
  const fenced = `Here is your animatic:\n\`\`\`json\n{
    "title": "Midnight Heist",
    "dioramaId": "nonexistent_biome",
    "fps": 60,
    "shots": [
      {
        "title": "Opening",
        "startSec": 0,
        "endSec": 3.5,
        "cameraPreset": "orbit_wide",
        "lightingPreset": "invalid_light",
        "expression": "totally_fake",
        "pose": "sprint_chase",
        "vfxType": "rain_storm",
        "actorId": "char-nova",
        "captionSpeaker": "Nova",
        "captionText": "Move! The sirens are right behind us!",
        "startFov": 999
      },
      {
        "title": "Overlapping timestamp fixed",
        "startSec": 1.0,
        "endSec": 4.0,
        "cameraPreset": "closeup",
        "captionText": "Wait... the vault is empty!"
      }
    ],
    "deadSilenceZones": [
      { "label": "Drop", "startSec": 3.0, "endSec": 3.8 },
      { "label": "Bad zone", "startSec": 5.0, "endSec": 4.0 }
    ]
  }\n\`\`\``;

  const parsed = extractJsonObjectFromText(fenced);
  assert.ok(parsed !== null);

  const normalized = normalizeAnimaticPlan(
    parsed,
    'EXT. SUBURBAN TOWN STREET - NIGHT',
    SAMPLE_CHARACTERS
  );
  assert.ok(normalized !== null);
  assert.equal(normalized.dioramaId, 'suburban_town_street');
  assert.equal(normalized.fps, 60);
  assert.equal(normalized.shots.length, 2);
  assert.ok(VALID_LIGHTING_PRESETS.includes(normalized.shots[0].lightingPreset!));
  assert.ok(VALID_EXPRESSIONS.includes(normalized.shots[0].expression!));
  assert.equal(normalized.shots[0].startFov, 95, 'FOV should be clamped to max 95');
  assert.ok(
    normalized.shots[1].startSec >= normalized.shots[0].endSec,
    'Overlapping shot startSec must be shifted monotonically'
  );
  assert.equal(normalized.deadSilenceZones?.length, 1);

  // Completely invalid payloads must return null so API route can fall back cleanly
  assert.equal(normalizeAnimaticPlan({ shots: [] }, 'hello', SAMPLE_CHARACTERS), null);
  assert.equal(normalizeAnimaticPlan('not-an-object', 'hello', SAMPLE_CHARACTERS), null);
  assert.equal(extractJsonObjectFromText('not json at all'), null);
});

test('buildFallbackAnimaticPlan parses bracketed production cues into lighting/VFX while keeping spoken captions clean', () => {
  const studioScript = `
[0:00 - GOLDEN HOUR 3800K, FOV 42]
NARRATOR (Deep Cinema -1.5st): "He promised the gate would stay unlocked until sunrise."
[0:06 - LIGHTING SHIFT -> STORM BETRAYAL 7800K]
KAEL (Expression: Shocked in 4 frames): "Wait... why are you holding the master key?"
[VFX: Heavy rain streaks + water splash ripple]
  `.trim();

  const plan = buildFallbackAnimaticPlan(studioScript, SAMPLE_CHARACTERS);
  assert.equal(plan.shots.length, 2);
  assert.equal(plan.shots[0].captionText, 'He promised the gate would stay unlocked until sunrise.');
  assert.equal(plan.shots[0].lightingPreset, 'golden_hour');
  assert.equal(plan.shots[1].captionSpeaker, 'KAEL');
  assert.equal(plan.shots[1].captionText, 'Wait... why are you holding the master key?');
  assert.equal(plan.shots[1].lightingPreset, 'storm_betrayal');
  assert.equal(plan.shots[1].expression, 'shocked');
  assert.ok(
    plan.shots[1].vfxType === 'rain_storm' || plan.shots[1].vfxType === 'water_splash'
  );
});
