import test from 'node:test';
import assert from 'node:assert/strict';
import {
  formatSrtTimestamp,
  formatVttTimestamp,
  generateShortsMetadataPack,
  generateSrtFromCaptions,
  generateTimelineRobloxLuau,
  generateVttFromCaptions,
} from './exportExtrasLogic';
import {
  createEpisodeRecord,
  deleteEpisodeRecord,
  duplicateEpisodeRecord,
  renameEpisodeRecord,
  upsertEpisodeRecord,
} from './episodeLibrary';
import {
  createStarterTimelineProject,
  duplicateShotClip,
  moveRangeClip,
  splitShotAtTime,
  trimRangeClip,
} from './timelineEngine';
import { createInitialStageState } from './sceneEditorLogic';
import { INITIAL_CHANNELS, INITIAL_CHARACTERS } from '../data/studioLibrary';
import { synthesizeProceduralAudioSamples } from './proceduralAudioSynth';

test('SRT and VTT subtitle exporters format timestamps and dialogue cues cleanly', () => {
  assert.equal(formatSrtTimestamp(65.345), '00:01:05,345');
  assert.equal(formatVttTimestamp(65.345), '00:01:05.345');

  const cues = [
    {
      id: 'c1',
      startSec: 0,
      endSec: 2.5,
      speaker: 'Kael',
      text: 'Hold the lantern steady!',
      accentColor: '#F59E0B',
    },
    {
      id: 'c2',
      startSec: 2.5,
      endSec: 5.1,
      speaker: 'Vex',
      text: 'The gate is already locked.',
      accentColor: '#38BDF8',
    },
  ];
  const srt = generateSrtFromCaptions(cues);
  assert.ok(srt.includes('00:00:00,000 --> 00:00:02,500'));
  assert.ok(srt.includes('KAEL: Hold the lantern steady!'));

  const vtt = generateVttFromCaptions(cues);
  assert.ok(vtt.startsWith('WEBVTT'));
  assert.ok(vtt.includes('<v Vex>The gate is already locked.'));
});

test('timeline move, trim with ripple, split at playhead, and duplicate work deterministically', () => {
  const stage = createInitialStageState(INITIAL_CHARACTERS);
  const tl = createStarterTimelineProject(stage.sceneObjects);

  // Split Shot 1 (0..6s) at 3.0s
  const split = splitShotAtTime(tl.shots, 3.0);
  assert.equal(split.splitOccurred, true);
  assert.equal(split.shots.length, tl.shots.length + 1);
  assert.equal(split.shots[0].endSec, 3);
  assert.equal(split.shots[1].startSec, 3);

  // Trim first shot end to 4.0s with ripple enabled -> downstream shots shift +1.0s
  const trimmed = trimRangeClip(split.shots, split.shots[0].id, 'end', 4.0, tl.durationSec, true);
  assert.equal(trimmed[0].endSec, 4);
  assert.equal(trimmed[1].startSec, 4);

  // Move clip by +0.5s
  const moved = moveRangeClip(trimmed, trimmed[0].id, 0.5, tl.durationSec, false);
  assert.equal(moved[0].startSec, 0.5);

  // Duplicate shot
  const dup = duplicateShotClip(tl, tl.shots[0].id);
  assert.ok(dup.duplicatedId);
  assert.equal(dup.timeline.shots.length, tl.shots.length + 1);
});

test('Episode Library supports create, duplicate, rename, upsert, and protects last episode from deletion', () => {
  const stage = createInitialStageState(INITIAL_CHARACTERS);
  const tl = createStarterTimelineProject(stage.sceneObjects);
  const ep1 = createEpisodeRecord({
    title: 'Episode 1: Sector 7',
    selectedChannelId: INITIAL_CHANNELS[0].id,
    stageState: stage,
    timeline: tl,
  });

  let list = upsertEpisodeRecord([], ep1);
  assert.equal(list.length, 1);

  const dup = duplicateEpisodeRecord(list, ep1.id);
  assert.ok(dup.created);
  list = dup.episodes;
  assert.equal(list.length, 2);

  list = renameEpisodeRecord(list, dup.created!.id, 'Episode 2: Arctic Ambush');
  assert.equal(list[0].title, 'Episode 2: Arctic Ambush');

  list = deleteEpisodeRecord(list, ep1.id);
  assert.equal(list.length, 1);
  // Deleting the last remaining episode is safely ignored
  list = deleteEpisodeRecord(list, list[0].id);
  assert.equal(list.length, 1);
});

test('Shorts metadata pack, full Timeline Luau export, and procedural audio synth generate valid outputs', () => {
  const stage = createInitialStageState(INITIAL_CHARACTERS);
  const tl = createStarterTimelineProject(stage.sceneObjects);

  const meta = generateShortsMetadataPack('Sector 7 Betrayal', tl, stage.dioramaId, '@BloxCinema');
  assert.ok(meta.suggestedTitle.includes('#shorts'));
  assert.ok(meta.description.includes('Chapters:'));
  assert.ok(meta.hashtags.includes('#roblox'));

  const luau = generateTimelineRobloxLuau(INITIAL_CHANNELS[0], tl, stage, INITIAL_CHARACTERS[0]);
  assert.ok(luau.includes('local CameraShots = {'));
  assert.ok(luau.includes('local CharacterKeyframes = {'));
  assert.ok(luau.includes('PlayCinemaSequence'));

  const samples = synthesizeProceduralAudioSamples('whoosh_impact', 2, 16000);
  assert.equal(samples.length, 32000);
  const maxAmp = samples.reduce((acc, v) => Math.max(acc, Math.abs(v)), 0);
  assert.ok(maxAmp > 0.2 && maxAmp <= 1.0);
});
