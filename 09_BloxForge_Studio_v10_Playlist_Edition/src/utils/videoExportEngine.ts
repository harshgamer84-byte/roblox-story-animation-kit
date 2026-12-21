import type { AudioTrackLaneId, CaptionCue, TimelineProject } from '../types/studio';
import {
  computeDeadSilenceGainSchedule,
  getActiveDeadSilenceZone,
  type LoadedAudioTrackData,
} from './audioLipSyncEngine';

export type AspectRatioPreset = 'free' | '9:16' | '16:9' | '1:1';

export type ExportResolutionId =
  | '1080x1920'
  | '1440x2560'
  | '1920x1080'
  | '1080x1080';

export type VideoExportMode =
  | 'realtime_webm'
  | 'deterministic_webm'
  | 'png_sequence_zip';

export interface AspectPresetSpec {
  id: AspectRatioPreset;
  label: string;
  shortLabel: string;
  ratio: number | null;
  defaultResolution: ExportResolutionId;
  description: string;
}

export const ASPECT_RATIO_PRESETS: Record<AspectRatioPreset, AspectPresetSpec> = {
  free: {
    id: 'free',
    label: 'Free Viewport',
    shortLabel: 'Free',
    ratio: null,
    defaultResolution: '1920x1080',
    description: 'Full unconstrained workspace viewport',
  },
  '9:16': {
    id: '9:16',
    label: '9:16 Vertical Shorts (1080×1920)',
    shortLabel: '9:16 Shorts',
    ratio: 9 / 16,
    defaultResolution: '1080x1920',
    description: 'YouTube Shorts, TikTok & Reels vertical frame',
  },
  '16:9': {
    id: '16:9',
    label: '16:9 Cinema (1920×1080)',
    shortLabel: '16:9 Cinema',
    ratio: 16 / 9,
    defaultResolution: '1920x1080',
    description: 'Widescreen YouTube cinema frame',
  },
  '1:1': {
    id: '1:1',
    label: '1:1 Square',
    shortLabel: '1:1 Square',
    ratio: 1,
    defaultResolution: '1080x1080',
    description: 'Square social feed frame',
  },
};

export interface ExportResolutionSpec {
  id: ExportResolutionId;
  label: string;
  width: number;
  height: number;
  aspectPreset: AspectRatioPreset;
}

export const EXPORT_RESOLUTIONS: Record<ExportResolutionId, ExportResolutionSpec> = {
  '1080x1920': {
    id: '1080x1920',
    label: '1080×1920 · Shorts Full HD (9:16)',
    width: 1080,
    height: 1920,
    aspectPreset: '9:16',
  },
  '1440x2560': {
    id: '1440x2560',
    label: '1440×2560 · Shorts 2K QHD (9:16)',
    width: 1440,
    height: 2560,
    aspectPreset: '9:16',
  },
  '1920x1080': {
    id: '1920x1080',
    label: '1920×1080 · Cinema 1080p (16:9)',
    width: 1920,
    height: 1080,
    aspectPreset: '16:9',
  },
  '1080x1080': {
    id: '1080x1080',
    label: '1080×1080 · Square HD (1:1)',
    width: 1080,
    height: 1080,
    aspectPreset: '1:1',
  },
};

export interface ActiveFrameRect {
  x: number;
  y: number;
  width: number;
  height: number;
  aspect: number;
  masked: boolean;
}

/**
 * Computes the centered letterbox/pillarbox active render frame inside a viewport container.
 */
export function computeActiveFrameRect(
  viewportW: number,
  viewportH: number,
  preset: AspectRatioPreset
): ActiveFrameRect {
  const safeW = Math.max(1, viewportW);
  const safeH = Math.max(1, viewportH);
  const spec = ASPECT_RATIO_PRESETS[preset];

  if (!spec.ratio) {
    return {
      x: 0,
      y: 0,
      width: safeW,
      height: safeH,
      aspect: safeW / safeH,
      masked: false,
    };
  }

  const targetAspect = spec.ratio;
  const viewAspect = safeW / safeH;

  let width: number;
  let height: number;
  if (viewAspect > targetAspect) {
    // Pillarbox (bars on left/right)
    height = safeH;
    width = Math.round(height * targetAspect);
  } else {
    // Letterbox (bars on top/bottom)
    width = safeW;
    height = Math.round(width / targetAspect);
  }

  const x = Math.round((safeW - width) / 2);
  const y = Math.round((safeH - height) / 2);

  return {
    x,
    y,
    width,
    height,
    aspect: targetAspect,
    masked: true,
  };
}

export interface PopWordCaptionState {
  speaker: string;
  accentColor: string;
  chapterBadge: string;
  words: string[];
  activeWordIndex: number;
  wordPopScale: number;
  progress: number;
}

/**
 * Breaks a timeline CaptionCue into uppercase viral Pop-Word tokens and resolves
 * which word is actively highlighted at `timeSec` with a spring pop scale.
 */
export function computePopWordCaption(
  cue: CaptionCue,
  timeSec: number
): PopWordCaptionState {
  const words = cue.text
    .trim()
    .split(/\s+/)
    .filter(Boolean)
    .map((w) => w.toUpperCase());

  if (words.length === 0) {
    return {
      speaker: cue.speaker.toUpperCase(),
      accentColor: cue.accentColor || '#F59E0B',
      chapterBadge: (cue.chapterBadge ?? '').trim().toUpperCase(),
      words: [],
      activeWordIndex: -1,
      wordPopScale: 1,
      progress: 0,
    };
  }

  const span = Math.max(0.05, cue.endSec - cue.startSec);
  const progress = Math.max(0, Math.min(0.9999, (timeSec - cue.startSec) / span));
  const scaled = progress * words.length;
  const activeWordIndex = Math.min(words.length - 1, Math.floor(scaled));
  const wordLocalT = scaled - activeWordIndex; // 0..1 within current word
  // Punchy pop-in curve on word onset (peaks at 1.14x then settles to 1.04x)
  const wordPopScale =
    wordLocalT < 0.25
      ? 1.0 + 0.14 * (wordLocalT / 0.25)
      : 1.04 + 0.1 * Math.max(0, 1 - (wordLocalT - 0.25) / 0.45);

  return {
    speaker: cue.speaker.toUpperCase(),
    accentColor: cue.accentColor || '#F59E0B',
    chapterBadge: (cue.chapterBadge ?? '').trim().toUpperCase(),
    words,
    activeWordIndex,
    wordPopScale: Number(wordPopScale.toFixed(3)),
    progress,
  };
}

/**
 * Computes the effective story end timestamp across all timeline tracks so exports
 * can target the actual animated sequence cleanly without trailing dead air.
 */
export function computeSuggestedExportEndSec(timeline: TimelineProject): number {
  let maxEnd = 0;
  for (const s of timeline.shots) maxEnd = Math.max(maxEnd, s.endSec);
  for (const k of timeline.characterKeyframes) maxEnd = Math.max(maxEnd, k.timeSec + 2);
  for (const l of timeline.lightingKeyframes) maxEnd = Math.max(maxEnd, l.timeSec + 2);
  for (const v of timeline.vfxClips) maxEnd = Math.max(maxEnd, v.endSec);
  for (const c of timeline.captionCues) maxEnd = Math.max(maxEnd, c.endSec);
  if (timeline.audioTracks) {
    for (const lane of Object.values(timeline.audioTracks)) {
      if (lane.durationSec > 0) {
        maxEnd = Math.max(maxEnd, lane.offsetSec + lane.durationSec);
      }
    }
  }
  if (maxEnd <= 0.5) return timeline.durationSec;
  return Number(Math.min(timeline.durationSec, maxEnd).toFixed(2));
}

/**
 * Generates deterministic frame timestamps [startSec, startSec + 1/fps, ...]
 * ensuring exact frame pacing with zero dropped frames on slow GPUs.
 */
export function computeDeterministicFrameTimestamps(
  startSec: number,
  endSec: number,
  fps: number
): number[] {
  const safeFps = Math.max(1, Math.round(fps));
  const span = Math.max(0.1, endSec - startSec);
  const totalFrames = Math.max(1, Math.round(span * safeFps));
  const out: number[] = [];
  for (let i = 0; i < totalFrames; i++) {
    out.push(Number((startSec + i / safeFps).toFixed(5)));
  }
  return out;
}

/**
 * Composites viral Pop-Word captions and the top Chapter Badge onto a 2D export canvas.
 * Matches the live ViewportFramingOverlay layout (70% Y band on 9:16 vertical Shorts).
 */
export function drawBurnInCaptionsToCanvas(
  ctx: CanvasRenderingContext2D,
  width: number,
  height: number,
  cue: CaptionCue | null,
  timeSec: number
): void {
  if (!cue) return;
  const pop = computePopWordCaption(cue, timeSec);
  const isVertical = height > width;

  ctx.save();

  // 1. Subtle Top Chapter Pill (sits cleanly below YouTube Shorts top chrome)
  if (pop.chapterBadge) {
    const pillFontSize = Math.round(Math.max(16, (isVertical ? width : height) * 0.025));
    ctx.font = `800 ${pillFontSize}px "Plus Jakarta Sans", "Inter", system-ui, sans-serif`;
    const textMetrics = ctx.measureText(pop.chapterBadge);
    const dotSize = Math.round(pillFontSize * 0.34);
    const padX = Math.round(pillFontSize * 0.95);
    const padY = Math.round(pillFontSize * 0.48);
    const pillW = textMetrics.width + padX * 2 + dotSize * 2.2;
    const pillH = pillFontSize + padY * 2;
    const pillX = (width - pillW) / 2;
    const pillY = Math.round(height * (isVertical ? 0.115 : 0.065));
    const radius = pillH / 2;

    ctx.fillStyle = 'rgba(11, 13, 18, 0.78)';
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.18)';
    ctx.lineWidth = Math.max(1.5, width * 0.0018);
    ctx.beginPath();
    ctx.roundRect(pillX, pillY, pillW, pillH, radius);
    ctx.fill();
    ctx.stroke();

    // Accent indicator dot
    ctx.fillStyle = pop.accentColor;
    ctx.beginPath();
    ctx.arc(pillX + padX + dotSize * 0.5, pillY + pillH / 2, dotSize * 0.5, 0, Math.PI * 2);
    ctx.fill();

    // Chapter text
    ctx.fillStyle = '#F8FAFC';
    ctx.textBaseline = 'middle';
    ctx.textAlign = 'left';
    ctx.fillText(pop.chapterBadge, pillX + padX + dotSize * 2, pillY + pillH / 2 + 1);
  }

  // 2. Bold Pop-Word Caption Block at Optimal 70% Y Band (vertical) or 82% Y (cinema)
  if (pop.words.length > 0) {
    const baseFontSize = Math.round(
      isVertical ? width * 0.062 : Math.min(width * 0.038, height * 0.064)
    );
    const lineHeight = Math.round(baseFontSize * 1.24);
    const maxTextWidth = width * (isVertical ? 0.8 : 0.78);
    const spaceWidth = baseFontSize * 0.34;

    ctx.font = `900 ${baseFontSize}px "Outfit", "Plus Jakarta Sans", "Impact", system-ui, sans-serif`;

    // Word-wrap into 1-3 balanced lines (preserving original indices for active word highlight)
    interface WordItem {
      text: string;
      index: number;
      width: number;
    }
    const lines: WordItem[][] = [];
    let currentLine: WordItem[] = [];
    let currentWidth = 0;

    for (let i = 0; i < pop.words.length; i++) {
      const wText = pop.words[i];
      const wMetrics = ctx.measureText(wText);
      const wWidth = wMetrics.width;
      const needed = currentLine.length === 0 ? wWidth : spaceWidth + wWidth;
      if (currentLine.length > 0 && currentWidth + needed > maxTextWidth) {
        lines.push(currentLine);
        currentLine = [{ text: wText, index: i, width: wWidth }];
        currentWidth = wWidth;
      } else {
        currentLine.push({ text: wText, index: i, width: wWidth });
        currentWidth += needed;
      }
    }
    if (currentLine.length > 0) lines.push(currentLine);

    const anchorCenterY = Math.round(height * (isVertical ? 0.7 : 0.82));
    const blockHeight = lines.length * lineHeight;
    const startY = anchorCenterY - blockHeight / 2 + lineHeight / 2;

    // Optional compact speaker label above the pop-words
    if (pop.speaker) {
      const spkSize = Math.round(baseFontSize * 0.42);
      ctx.font = `800 ${spkSize}px "Plus Jakarta Sans", system-ui, sans-serif`;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.lineJoin = 'round';
      ctx.lineWidth = Math.max(4, spkSize * 0.28);
      ctx.strokeStyle = '#000000';
      const spkY = startY - lineHeight * 0.78;
      ctx.strokeText(pop.speaker, width / 2, spkY);
      ctx.fillStyle = pop.accentColor;
      ctx.fillText(pop.speaker, width / 2, spkY);
    }

    ctx.textBaseline = 'middle';
    ctx.textAlign = 'center';
    ctx.lineJoin = 'round';
    ctx.miterLimit = 2;

    for (let li = 0; li < lines.length; li++) {
      const line = lines[li];
      const totalLineW =
        line.reduce((acc, item) => acc + item.width, 0) +
        Math.max(0, line.length - 1) * spaceWidth;
      let cursorX = (width - totalLineW) / 2;
      const y = startY + li * lineHeight;

      for (const item of line) {
        const isActive = item.index === pop.activeWordIndex;
        const wordCenterX = cursorX + item.width / 2;

        ctx.save();
        ctx.translate(wordCenterX, y);
        if (isActive) {
          ctx.scale(pop.wordPopScale, pop.wordPopScale);
        }
        ctx.font = `900 ${baseFontSize}px "Outfit", "Plus Jakarta Sans", "Impact", system-ui, sans-serif`;
        ctx.shadowColor = 'rgba(0, 0, 0, 0.85)';
        ctx.shadowBlur = Math.round(baseFontSize * 0.16);
        ctx.shadowOffsetY = Math.round(baseFontSize * 0.08);
        ctx.lineWidth = Math.max(6, Math.round(baseFontSize * 0.22));
        ctx.strokeStyle = '#000000';
        ctx.strokeText(item.text, 0, 0);

        ctx.shadowBlur = 0;
        ctx.shadowOffsetY = 0;
        ctx.fillStyle = isActive ? pop.accentColor : '#FFFFFF';
        ctx.fillText(item.text, 0, 0);
        ctx.restore();

        cursorX += item.width + spaceWidth;
      }
    }
  }

  ctx.restore();
}

/**
 * Generates ready-to-paste FFmpeg lossless / 60fps MP4 encoding commands for PNG sequences.
 */
export function generateFfmpegMuxCommand(opts: {
  fps: number;
  width: number;
  height: number;
  prefix?: string;
}): string {
  const prefix = opts.prefix ?? 'frame';
  return [
    `# BloxForge Studio — Lossless & Viral Shorts FFmpeg Encode Commands`,
    `# Target Resolution: ${opts.width}x${opts.height} @ ${opts.fps} FPS`,
    ``,
    `# 1. High-Quality YouTube Shorts / TikTok MP4 (H.264 CRF 14, yuv420p, faststart):`,
    `ffmpeg -y -framerate ${opts.fps} -i ${prefix}_%05d.png -c:v libx264 -preset slow -crf 14 -pix_fmt yuv420p -movflags +faststart bloxforge_${opts.width}x${opts.height}_${opts.fps}fps.mp4`,
    ``,
    `# 2. Lossless Master Archive MP4 (CRF 0):`,
    `ffmpeg -y -framerate ${opts.fps} -i ${prefix}_%05d.png -c:v libx264 -crf 0 -preset veryslow -pix_fmt yuv444p bloxforge_lossless_master.mp4`,
    ``,
    `# 3. Mux With External Voiceover / SFX Track (audio.wav):`,
    `ffmpeg -y -framerate ${opts.fps} -i ${prefix}_%05d.png -i audio.wav -c:v libx264 -preset slow -crf 14 -pix_fmt yuv420p -c:a aac -b:a 320k -shortest -movflags +faststart bloxforge_final_with_audio.mp4`,
    ``,
  ].join('\n');
}

/**
 * Pick the highest-quality supported MediaRecorder video MIME type.
 */
export function pickBestVideoMimeType(): string {
  if (typeof MediaRecorder === 'undefined') return 'video/webm';
  const candidates = [
    'video/webm;codecs=vp9,opus',
    'video/webm;codecs=vp9',
    'video/webm;codecs=h264,opus',
    'video/webm;codecs=h264',
    'video/webm;codecs=vp8,opus',
    'video/webm;codecs=vp8',
    'video/webm',
  ];
  for (const mime of candidates) {
    if (MediaRecorder.isTypeSupported(mime)) return mime;
  }
  return 'video/webm';
}

// Precomputed standard IEEE 802.3 CRC-32 lookup table for zero-dependency ZIP writer
const CRC32_TABLE = (() => {
  const table = new Uint32Array(256);
  for (let i = 0; i < 256; i++) {
    let c = i;
    for (let k = 0; k < 8; k++) {
      c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    }
    table[i] = c >>> 0;
  }
  return table;
})();

export function crc32(bytes: Uint8Array): number {
  let crc = 0xffffffff;
  for (let i = 0; i < bytes.length; i++) {
    crc = CRC32_TABLE[(crc ^ bytes[i]) & 0xff] ^ (crc >>> 8);
  }
  return (crc ^ 0xffffffff) >>> 0;
}

export interface ZipFileEntry {
  name: string;
  data: Uint8Array;
}

/**
 * Zero-dependency standard PKZIP (Store mode, method 0) archive builder.
 * Ideal for PNG frame sequences (PNGs are already DEFLATE-compressed) + ffmpeg_mux_command.txt.
 */
export function buildZipArchive(entries: ZipFileEntry[]): Uint8Array {
  const encoder = new TextEncoder();
  const localChunks: Uint8Array[] = [];
  const centralChunks: Uint8Array[] = [];
  let offset = 0;

  for (const entry of entries) {
    const nameBytes = encoder.encode(entry.name);
    const data = entry.data;
    const checksum = crc32(data);

    // Local File Header (30 bytes + name)
    const localHeader = new Uint8Array(30 + nameBytes.length);
    const lv = new DataView(localHeader.buffer);
    lv.setUint32(0, 0x04034b50, true); // signature
    lv.setUint16(4, 20, true); // version needed
    lv.setUint16(6, 0, true); // flags
    lv.setUint16(8, 0, true); // store (no compression)
    lv.setUint16(10, 0, true); // mod time
    lv.setUint16(12, 0, true); // mod date
    lv.setUint32(14, checksum, true);
    lv.setUint32(18, data.length, true); // compressed size
    lv.setUint32(22, data.length, true); // uncompressed size
    lv.setUint16(26, nameBytes.length, true);
    lv.setUint16(28, 0, true); // extra length
    localHeader.set(nameBytes, 30);

    localChunks.push(localHeader, data);

    // Central Directory Header (46 bytes + name)
    const centralHeader = new Uint8Array(46 + nameBytes.length);
    const cv = new DataView(centralHeader.buffer);
    cv.setUint32(0, 0x02014b50, true); // signature
    cv.setUint16(4, 20, true); // version made by
    cv.setUint16(6, 20, true); // version needed
    cv.setUint16(8, 0, true); // flags
    cv.setUint16(10, 0, true); // method: store
    cv.setUint16(12, 0, true);
    cv.setUint16(14, 0, true);
    cv.setUint32(16, checksum, true);
    cv.setUint32(20, data.length, true);
    cv.setUint32(24, data.length, true);
    cv.setUint16(28, nameBytes.length, true);
    cv.setUint16(30, 0, true); // extra
    cv.setUint16(32, 0, true); // comment
    cv.setUint16(34, 0, true); // disk start
    cv.setUint16(36, 0, true); // internal attrs
    cv.setUint32(38, 0, true); // external attrs
    cv.setUint32(42, offset, true); // relative offset of local header
    centralHeader.set(nameBytes, 46);

    centralChunks.push(centralHeader);
    offset += localHeader.length + data.length;
  }

  const centralSize = centralChunks.reduce((sum, c) => sum + c.length, 0);

  // End of Central Directory Record (22 bytes)
  const eocd = new Uint8Array(22);
  const ev = new DataView(eocd.buffer);
  ev.setUint32(0, 0x06054b50, true); // signature
  ev.setUint16(4, 0, true); // disk number
  ev.setUint16(6, 0, true); // start disk
  ev.setUint16(8, entries.length, true);
  ev.setUint16(10, entries.length, true);
  ev.setUint32(12, centralSize, true);
  ev.setUint32(16, offset, true);
  ev.setUint16(20, 0, true); // comment length

  const totalLen = offset + centralSize + eocd.length;
  const output = new Uint8Array(totalLen);
  let pos = 0;
  for (const chunk of localChunks) {
    output.set(chunk, pos);
    pos += chunk.length;
  }
  for (const chunk of centralChunks) {
    output.set(chunk, pos);
    pos += chunk.length;
  }
  output.set(eocd, pos);

  return output;
}

/**
 * Multi-Track WebAudio timeline mix for Real-Time WebM recording:
 * - Mixes all imported Voiceover, Music/BGM, and SFX AudioBuffers respecting volume, mute, and solo
 * - Applies sample-accurate hard digital `0` cutouts during Dead-Silence Drop zones on BGM, SFX, and ambient bed
 * - Falls back to a subtle cinematic tension pad + shot-cut hits when no user audio tracks are loaded
 */
export function createTimelineExportAudioMix(
  timeline: TimelineProject,
  startSec: number,
  endSec: number,
  loadedTracks?: Partial<Record<AudioTrackLaneId, LoadedAudioTrackData>>
): { stream: MediaStream; stop: () => void } | null {
  try {
    const AudioCtx =
      window.AudioContext ||
      (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
    if (!AudioCtx) return null;
    const ctx = new AudioCtx();
    const dest = ctx.createMediaStreamDestination();
    const master = ctx.createGain();
    master.gain.value = 0.85;
    master.connect(dest);

    const now = ctx.currentTime + 0.02;
    const totalDur = Math.max(0.5, endSec - startSec);
    const zones = timeline.deadSilenceZones ?? [];
    const configs = timeline.audioTracks;

    const lanes: AudioTrackLaneId[] = ['voiceover', 'bgm', 'sfx'];
    let hasLoadedUserAudio = false;

    if (loadedTracks && configs) {
      for (const laneId of lanes) {
        const loaded = loadedTracks[laneId];
        const cfg = configs[laneId];
        if (!loaded || !cfg) continue;

        const offsetSec = cfg.offsetSec ?? 0;
        const clipEnd = offsetSec + loaded.buffer.duration;
        if (startSec >= clipEnd || endSec <= offsetSec) continue;

        hasLoadedUserAudio = true;
        const src = ctx.createBufferSource();
        src.buffer = loaded.buffer;
        const laneGain = ctx.createGain();

        const schedule = computeDeadSilenceGainSchedule(
          laneId,
          configs,
          zones,
          startSec,
          endSec
        );
        laneGain.gain.setValueAtTime(schedule[0]?.gain ?? 0, now);
        for (let i = 1; i < schedule.length; i++) {
          laneGain.gain.setValueAtTime(schedule[i].gain, now + schedule[i].offsetSec);
        }

        src.connect(laneGain);
        laneGain.connect(master);

        if (startSec < offsetSec) {
          const delay = offsetSec - startSec;
          const playDur = Math.min(loaded.buffer.duration, endSec - offsetSec);
          if (playDur > 0) src.start(now + delay, 0, playDur);
        } else {
          const bufOffset = startSec - offsetSec;
          const playDur = Math.min(loaded.buffer.duration - bufOffset, totalDur);
          if (playDur > 0) src.start(now, bufOffset, playDur);
        }
      }
    }

    // Subtle atmospheric bed if no user BGM/SFX is loaded (also hard-cuts to 0 in Dead-Silence zones)
    if (!hasLoadedUserAudio) {
      const bedGain = ctx.createGain();
      const bedSchedule = configs
        ? computeDeadSilenceGainSchedule('ambient', configs, zones, startSec, endSec, 0.24)
        : [{ offsetSec: 0, gain: 0.24 }];
      bedGain.gain.setValueAtTime(bedSchedule[0]?.gain ?? 0, now);
      for (let i = 1; i < bedSchedule.length; i++) {
        bedGain.gain.setValueAtTime(bedSchedule[i].gain, now + bedSchedule[i].offsetSec);
      }
      bedGain.connect(master);

      const osc = ctx.createOscillator();
      const padGain = ctx.createGain();
      const filter = ctx.createBiquadFilter();
      osc.type = 'triangle';
      osc.frequency.setValueAtTime(65.4, now);
      filter.type = 'lowpass';
      filter.frequency.setValueAtTime(220, now);
      padGain.gain.setValueAtTime(0.001, now);
      padGain.gain.linearRampToValueAtTime(0.32, now + 0.35);
      padGain.gain.setValueAtTime(0.32, now + Math.max(0.4, totalDur - 0.35));
      padGain.gain.linearRampToValueAtTime(0.001, now + totalDur);

      osc.connect(filter);
      filter.connect(padGain);
      padGain.connect(bedGain);
      osc.start(now);
      osc.stop(now + totalDur + 0.05);

      for (const shot of timeline.shots) {
        const rel = shot.startSec - startSec;
        if (rel > 0.05 && rel < totalDur - 0.05 && !getActiveDeadSilenceZone(zones, shot.startSec)) {
          const hitOsc = ctx.createOscillator();
          const hitGain = ctx.createGain();
          hitOsc.type = 'sine';
          hitOsc.frequency.setValueAtTime(140, now + rel);
          hitOsc.frequency.exponentialRampToValueAtTime(38, now + rel + 0.28);
          hitGain.gain.setValueAtTime(0.55, now + rel);
          hitGain.gain.exponentialRampToValueAtTime(0.001, now + rel + 0.32);
          hitOsc.connect(hitGain);
          hitGain.connect(bedGain);
          hitOsc.start(now + rel);
          hitOsc.stop(now + rel + 0.35);
        }
      }
    }

    return {
      stream: dest.stream,
      stop: () => {
        try {
          void ctx.close();
        } catch {
          // Ignore close errors
        }
      },
    };
  } catch {
    return null;
  }
}
