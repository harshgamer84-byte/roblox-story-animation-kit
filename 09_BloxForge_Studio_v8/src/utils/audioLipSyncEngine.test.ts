import test from 'node:test';
import assert from 'node:assert/strict';
import {
  computeDeadSilenceGainSchedule,
  computeEffectiveTrackGain,
  computeLipSyncEnvelopeFromSamples,
  encodeMonoWavBytes,
  evaluateLipSyncAtTime,
  getActiveDeadSilenceZone,
  linearRmsToDb,
  mapDbToMouthOpen,
} from './audioLipSyncEngine';
import {
  createDefaultAudioTracks,
  createStarterTimelineProject,
  evaluateCaptionAtTime,
} from './timelineEngine';

test('mapDbToMouthOpen enforces -28 dB closed, -21 dB half-open (0.45), and -14 dB wide open (1.0)', () => {
  assert.equal(mapDbToMouthOpen(-100), 0);
  assert.equal(mapDbToMouthOpen(-28), 0);
  assert.equal(mapDbToMouthOpen(-28.5), 0);
  assert.equal(mapDbToMouthOpen(-21), 0.45);
  assert.equal(mapDbToMouthOpen(-14), 1);
  assert.equal(mapDbToMouthOpen(-6), 1);
  assert.ok(mapDbToMouthOpen(-24.5) > 0.15 && mapDbToMouthOpen(-24.5) < 0.35);
  assert.ok(mapDbToMouthOpen(-17.5) > 0.65 && mapDbToMouthOpen(-17.5) < 0.85);
});

test('computeLipSyncEnvelopeFromSamples tracks silence, mid speech, loud peaks, and stressed head nods', () => {
  const sampleRate = 24000;
  const totalSec = 3;
  const samples = new Float32Array(sampleRate * totalSec);

  // 0.0s - 1.0s: silence (< -28 dB)
  // 1.0s - 2.0s: mid-level voice (~ -21 dB RMS -> amplitude ~ 0.126 for sine wave)
  for (let i = sampleRate; i < sampleRate * 2; i++) {
    samples[i] = Math.sin((2 * Math.PI * 220 * i) / sampleRate) * 0.126;
  }
  // 2.0s - 3.0s: loud stressed shout (~ -8 dB RMS -> amplitude ~ 0.55)
  for (let i = sampleRate * 2; i < sampleRate * 3; i++) {
    samples[i] = Math.sin((2 * Math.PI * 310 * i) / sampleRate) * 0.55;
  }

  const env = computeLipSyncEnvelopeFromSamples(samples, sampleRate, 60, 120);
  assert.equal(env.waveformPeaks.length, 120);
  assert.ok(env.durationSec >= 2.99 && env.durationSec <= 3.01);

  const atSilence = evaluateLipSyncAtTime(env, 0.5, 0);
  assert.equal(atSilence.mouthOpen, 0);
  assert.equal(atSilence.headNodPitch, 0);

  const atMid = evaluateLipSyncAtTime(env, 1.5, 0);
  assert.ok(
    atMid.mouthOpen >= 0.35 && atMid.mouthOpen <= 0.55,
    `Expected mid mouthOpen near 0.45, got ${atMid.mouthOpen}`
  );

  const atPeak = evaluateLipSyncAtTime(env, 2.35, 0);
  assert.ok(atPeak.mouthOpen >= 0.92, `Expected wide mouthOpen near 1.0, got ${atPeak.mouthOpen}`);

  // Right after onset of loud stressed syllable (2.05s - 2.2s), subtle speaking head nod triggers
  const atStressOnset = evaluateLipSyncAtTime(env, 2.1, 0);
  assert.ok(
    atStressOnset.headNodPitch > 0.02,
    `Expected positive speaking head nod pitch on stressed peak, got ${atStressOnset.headNodPitch}`
  );
});

test('Dead-Silence Cutout Zones hard-mute BGM, SFX, ambient wind, and captions while snapping back after drop', () => {
  const tracks = createDefaultAudioTracks('obj-actor-kael');
  tracks.bgm.volume = 0.7;
  tracks.sfx.volume = 0.9;
  tracks.voiceover.volume = 1.0;

  const zones = [
    { id: 'z1', label: 'Twist Drop', startSec: 59.0, endSec: 60.8 },
  ];

  // Before drop
  assert.equal(getActiveDeadSilenceZone(zones, 58.95), null);
  assert.equal(computeEffectiveTrackGain('bgm', tracks, zones, 58.95), 0.7);
  assert.equal(computeEffectiveTrackGain('sfx', tracks, zones, 58.95), 0.9);
  assert.ok(computeEffectiveTrackGain('ambient', tracks, zones, 58.95) > 0);

  // Inside drop: hard digital 0 for BGM, SFX, ambient; voiceover preserved
  assert.equal(getActiveDeadSilenceZone(zones, 59.5)?.id, 'z1');
  assert.equal(computeEffectiveTrackGain('bgm', tracks, zones, 59.5), 0);
  assert.equal(computeEffectiveTrackGain('sfx', tracks, zones, 59.5), 0);
  assert.equal(computeEffectiveTrackGain('ambient', tracks, zones, 59.5), 0);
  assert.equal(computeEffectiveTrackGain('voiceover', tracks, zones, 59.5), 1.0);

  // Right at endSec: snaps immediately back in
  assert.equal(getActiveDeadSilenceZone(zones, 60.8), null);
  assert.equal(computeEffectiveTrackGain('bgm', tracks, zones, 60.8), 0.7);
  assert.equal(computeEffectiveTrackGain('sfx', tracks, zones, 60.8), 0.9);

  // Captions automatically hide inside the Dead-Silence zone and return outside it
  const cues = [
    {
      id: 'c1',
      startSec: 58.0,
      endSec: 62.0,
      speaker: 'KAEL',
      text: 'Wait... who opened the vault?',
      accentColor: '#38BDF8',
    },
  ];
  assert.equal(evaluateCaptionAtTime(cues, 58.5, zones)?.id, 'c1');
  assert.equal(evaluateCaptionAtTime(cues, 59.8, zones), null);
  assert.equal(evaluateCaptionAtTime(cues, 61.0, zones)?.id, 'c1');
});

test('Mute/Solo logic and Dead-Silence WebAudio gain schedule produce exact breakpoints', () => {
  const tracks = createDefaultAudioTracks('obj-actor-kael');
  tracks.bgm.solo = true;
  assert.equal(computeEffectiveTrackGain('bgm', tracks, [], 1), 0.65);
  assert.equal(computeEffectiveTrackGain('sfx', tracks, [], 1), 0);
  assert.equal(computeEffectiveTrackGain('voiceover', tracks, [], 1), 0);

  tracks.bgm.muted = true;
  assert.equal(computeEffectiveTrackGain('bgm', tracks, [], 1), 0);

  tracks.bgm.muted = false;
  const zones = [{ id: 'z1', label: 'Drop', startSec: 4.0, endSec: 5.5 }];
  const sched = computeDeadSilenceGainSchedule('bgm', tracks, zones, 2.0, 10.0);
  assert.deepEqual(sched, [
    { offsetSec: 0, gain: 0.65 },
    { offsetSec: 2, gain: 0 },
    { offsetSec: 3.5, gain: 0.65 },
  ]);
});

test('encodeMonoWavBytes produces valid RIFF/WAVE header and starter timeline includes audio lanes', () => {
  const wav = encodeMonoWavBytes(new Float32Array([0, 0.5, -0.5, 0.25]), 22050);
  assert.equal(String.fromCharCode(wav[0], wav[1], wav[2], wav[3]), 'RIFF');
  assert.equal(String.fromCharCode(wav[8], wav[9], wav[10], wav[11]), 'WAVE');
  assert.equal(wav.byteLength, 44 + 8);
  assert.ok(linearRmsToDb(1) === 0);

  const tl = createStarterTimelineProject([]);
  assert.equal(tl.audioTracks.voiceover.id, 'voiceover');
  assert.equal(tl.audioTracks.bgm.id, 'bgm');
  assert.equal(tl.audioTracks.sfx.id, 'sfx');
  assert.ok(tl.deadSilenceZones.length >= 1);
});
