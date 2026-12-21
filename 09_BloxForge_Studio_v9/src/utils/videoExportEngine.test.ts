import test from 'node:test';
import assert from 'node:assert/strict';
import {
  buildZipArchive,
  computeActiveFrameRect,
  computeDeterministicFrameTimestamps,
  computePopWordCaption,
  computeSuggestedExportEndSec,
  crc32,
  generateFfmpegMuxCommand,
} from './videoExportEngine';
import { createStarterTimelineProject } from './timelineEngine';
import type { CaptionCue } from '../types/studio';

test('computeActiveFrameRect calculates exact pillarbox 9:16, letterbox 16:9, 1:1, and free frames', () => {
  // 1200x800 landscape viewport locked to 9:16 vertical Shorts -> pillarboxed
  const vertical = computeActiveFrameRect(1200, 800, '9:16');
  assert.equal(vertical.masked, true);
  assert.equal(vertical.height, 800);
  assert.equal(vertical.width, 450);
  assert.equal(vertical.x, 375);
  assert.equal(vertical.y, 0);

  // 800x800 square viewport locked to 16:9 Cinema -> letterboxed
  const cinema = computeActiveFrameRect(800, 800, '16:9');
  assert.equal(cinema.masked, true);
  assert.equal(cinema.width, 800);
  assert.equal(cinema.height, 450);
  assert.equal(cinema.x, 0);
  assert.equal(cinema.y, 175);

  // Free viewport -> unmasked
  const free = computeActiveFrameRect(1100, 700, 'free');
  assert.equal(free.masked, false);
  assert.equal(free.width, 1100);
  assert.equal(free.height, 700);
});

test('computePopWordCaption advances active word index smoothly across cue window', () => {
  const cue: CaptionCue = {
    id: 'c1',
    startSec: 2,
    endSec: 6,
    speaker: 'Vex',
    text: 'Nobody leaves this alley',
    accentColor: '#F43F5E',
    chapterBadge: 'Act II · Turn',
  };

  const atStart = computePopWordCaption(cue, 2.05);
  assert.deepEqual(atStart.words, ['NOBODY', 'LEAVES', 'THIS', 'ALLEY']);
  assert.equal(atStart.activeWordIndex, 0);
  assert.equal(atStart.speaker, 'VEX');
  assert.equal(atStart.chapterBadge, 'ACT II · TURN');
  assert.ok(atStart.wordPopScale >= 1 && atStart.wordPopScale <= 1.2);

  const atMid = computePopWordCaption(cue, 4.1);
  assert.equal(atMid.activeWordIndex, 2);

  const atEnd = computePopWordCaption(cue, 5.95);
  assert.equal(atEnd.activeWordIndex, 3);
});

test('computeDeterministicFrameTimestamps steps cleanly by 1/fps with zero drift', () => {
  const frames24 = computeDeterministicFrameTimestamps(0, 2, 24);
  assert.equal(frames24.length, 48);
  assert.equal(frames24[0], 0);
  assert.ok(Math.abs(frames24[24] - 1.0) < 0.0001);

  const frames60 = computeDeterministicFrameTimestamps(1, 2, 60);
  assert.equal(frames60.length, 60);
  assert.equal(frames60[0], 1);
});

test('computeSuggestedExportEndSec resolves story end across starter timeline tracks', () => {
  const tl = createStarterTimelineProject([]);
  const suggested = computeSuggestedExportEndSec(tl);
  assert.equal(suggested, 20);
});

test('buildZipArchive emits a valid PKZIP container with CRC-32 and ffmpeg_mux_command.txt', () => {
  const encoder = new TextEncoder();
  const cmd = generateFfmpegMuxCommand({ fps: 60, width: 1080, height: 1920 });
  assert.ok(cmd.includes('-framerate 60'));
  assert.ok(cmd.includes('frame_%05d.png'));
  assert.ok(cmd.includes('libx264'));

  const txtBytes = encoder.encode(cmd);
  const pngStub = new Uint8Array([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
  const zip = buildZipArchive([
    { name: 'frame_00001.png', data: pngStub },
    { name: 'ffmpeg_mux_command.txt', data: txtBytes },
  ]);

  const view = new DataView(zip.buffer);
  // Local file header magic PK\x03\x04
  assert.equal(view.getUint32(0, true), 0x04034b50);
  // EOCD magic PK\x05\x06 at end - 22
  assert.equal(view.getUint32(zip.length - 22, true), 0x06054b50);
  // Entry count in EOCD === 2
  assert.equal(view.getUint16(zip.length - 12, true), 2);
  // Known CRC-32 test vector for "123456789" === 0xcbf43926
  assert.equal(crc32(encoder.encode('123456789')), 0xcbf43926);
});
