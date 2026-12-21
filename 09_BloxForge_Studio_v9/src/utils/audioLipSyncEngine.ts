import type {
  AudioTrackConfig,
  AudioTrackLaneId,
  DeadSilenceZone,
} from '../types/studio';

export const RMS_CLOSED_DB = -28;
export const RMS_MID_DB = -21;
export const RMS_WIDE_DB = -14;
export const RMS_MID_MOUTH_OPEN = 0.45;
export const DEFAULT_ANALYSIS_RATE_HZ = 60;

export interface LipSyncEnvelope {
  analysisRateHz: number;
  durationSec: number;
  rmsDb: Float32Array;
  mouthOpen: Float32Array;
  headNodPitch: Float32Array;
  waveformPeaks: Float32Array;
}

export interface EvaluatedLipSync {
  mouthOpen: number;
  headNodPitch: number;
  rmsDb: number;
  isStressedPeak: boolean;
}

export interface LoadedAudioTrackData {
  laneId: AudioTrackLaneId;
  fileName: string;
  buffer: AudioBuffer;
  envelope: LipSyncEnvelope;
}

/**
 * Convert linear RMS amplitude (0..1+) to decibels relative to full scale (dBFS).
 */
export function linearRmsToDb(rms: number): number {
  if (!Number.isFinite(rms) || rms <= 1e-5) return -100;
  return 20 * Math.log10(rms);
}

/**
 * Map dBFS RMS voice level to Roblox character mouthOpen (0.0 .. 1.0):
 * - Below -28 dB: 0.0 (closed)
 * - At -21 dB: 0.45 (half-open)
 * - Above -14 dB: 1.0 (wide open)
 */
export function mapDbToMouthOpen(db: number): number {
  if (!Number.isFinite(db) || db <= RMS_CLOSED_DB) return 0;
  if (db >= RMS_WIDE_DB) return 1;
  if (db <= RMS_MID_DB) {
    const t = (db - RMS_CLOSED_DB) / (RMS_MID_DB - RMS_CLOSED_DB);
    return Number((t * RMS_MID_MOUTH_OPEN).toFixed(4));
  }
  const t = (db - RMS_MID_DB) / (RMS_WIDE_DB - RMS_MID_DB);
  return Number((RMS_MID_MOUTH_OPEN + t * (1 - RMS_MID_MOUTH_OPEN)).toFixed(4));
}

/**
 * Pre-compute a per-frame smoothed RMS amplitude envelope, mouthOpen curve,
 * stressed-peak speaking head nod pitch curve, and compact waveform peaks from mono PCM samples.
 */
export function computeLipSyncEnvelopeFromSamples(
  monoSamples: Float32Array,
  sampleRate: number,
  analysisRateHz = DEFAULT_ANALYSIS_RATE_HZ,
  waveformBins = 480
): LipSyncEnvelope {
  const safeSampleRate = Math.max(8000, Math.round(sampleRate || 44100));
  const safeAnalysisHz = Math.max(12, Math.min(120, Math.round(analysisRateHz)));
  const totalSamples = monoSamples.length;
  const durationSec = totalSamples / safeSampleRate;

  if (totalSamples === 0 || durationSec <= 0) {
    return {
      analysisRateHz: safeAnalysisHz,
      durationSec: 0,
      rmsDb: new Float32Array(0),
      mouthOpen: new Float32Array(0),
      headNodPitch: new Float32Array(0),
      waveformPeaks: new Float32Array(0),
    };
  }

  const frameCount = Math.max(1, Math.ceil(durationSec * safeAnalysisHz));
  const samplesPerFrame = safeSampleRate / safeAnalysisHz;

  const rmsDb = new Float32Array(frameCount);
  const mouthOpen = new Float32Array(frameCount);
  const headNodPitch = new Float32Array(frameCount);

  // Asymmetric attack/release smoothing constants (fast attack ~24ms, smooth release ~85ms)
  const dt = 1 / safeAnalysisHz;
  const attackCoeff = 1 - Math.exp(-dt / 0.024);
  const releaseCoeff = 1 - Math.exp(-dt / 0.085);
  const nodAttack = 1 - Math.exp(-dt / 0.045);
  const nodRelease = 1 - Math.exp(-dt / 0.16);

  let smoothedMouth = 0;
  let runningAvgRms = 0;
  let smoothedNod = 0;

  for (let f = 0; f < frameCount; f++) {
    const startIdx = Math.floor(f * samplesPerFrame);
    const endIdx = Math.min(totalSamples, Math.max(startIdx + 1, Math.floor((f + 1) * samplesPerFrame)));
    let sumSq = 0;
    const count = Math.max(1, endIdx - startIdx);
    for (let i = startIdx; i < endIdx; i++) {
      const s = monoSamples[i];
      sumSq += s * s;
    }
    const rms = Math.sqrt(sumSq / count);
    const db = linearRmsToDb(rms);
    rmsDb[f] = db;

    const rawTarget = mapDbToMouthOpen(db);
    const coeff = rawTarget > smoothedMouth ? attackCoeff : releaseCoeff;
    smoothedMouth += (rawTarget - smoothedMouth) * coeff;
    if (smoothedMouth < 0.012 && rawTarget === 0) {
      smoothedMouth = 0;
    }
    mouthOpen[f] = Math.max(0, Math.min(1, smoothedMouth));

    // Track slow moving average to detect stressed vocal peaks (syllable emphasis)
    runningAvgRms += (rms - runningAvgRms) * 0.08;
    const isStressed = db > -18.5 && rms > runningAvgRms * 1.18;
    const targetNod = isStressed
      ? Math.min(0.115, 0.045 + Math.max(0, (db + 18.5) / 14) * 0.07)
      : 0;
    const nCoeff = targetNod > smoothedNod ? nodAttack : nodRelease;
    smoothedNod += (targetNod - smoothedNod) * nCoeff;
    if (smoothedNod < 0.002 && targetNod === 0) smoothedNod = 0;
    headNodPitch[f] = smoothedNod;
  }

  // Downsample peak magnitudes for crisp Canvas waveform rendering
  const binCount = Math.max(32, Math.min(waveformBins, totalSamples));
  const waveformPeaks = new Float32Array(binCount);
  const samplesPerBin = totalSamples / binCount;
  for (let b = 0; b < binCount; b++) {
    const startIdx = Math.floor(b * samplesPerBin);
    const endIdx = Math.min(totalSamples, Math.max(startIdx + 1, Math.floor((b + 1) * samplesPerBin)));
    let peak = 0;
    // Stride if bin has thousands of samples to keep decode instantaneous
    const stride = Math.max(1, Math.floor((endIdx - startIdx) / 128));
    for (let i = startIdx; i < endIdx; i += stride) {
      const abs = Math.abs(monoSamples[i]);
      if (abs > peak) peak = abs;
    }
    waveformPeaks[b] = Math.min(1, peak);
  }

  return {
    analysisRateHz: safeAnalysisHz,
    durationSec,
    rmsDb,
    mouthOpen,
    headNodPitch,
    waveformPeaks,
  };
}

/**
 * Downmix a browser AudioBuffer to mono Float32Array and compute its lip-sync + waveform envelope.
 */
export function computeLipSyncEnvelopeFromAudioBuffer(
  buffer: AudioBuffer,
  analysisRateHz = DEFAULT_ANALYSIS_RATE_HZ
): LipSyncEnvelope {
  const numChannels = Math.max(1, buffer.numberOfChannels);
  const len = buffer.length;
  const mono = new Float32Array(len);

  if (numChannels === 1) {
    mono.set(buffer.getChannelData(0));
  } else {
    const scale = 1 / numChannels;
    for (let c = 0; c < numChannels; c++) {
      const ch = buffer.getChannelData(c);
      for (let i = 0; i < len; i++) {
        mono[i] += ch[i] * scale;
      }
    }
  }

  return computeLipSyncEnvelopeFromSamples(mono, buffer.sampleRate, analysisRateHz);
}

/**
 * Sample the pre-computed RMS lip-sync envelope at an arbitrary timeline timestamp (seconds).
 */
export function evaluateLipSyncAtTime(
  envelope: LipSyncEnvelope | null | undefined,
  timeSec: number,
  offsetSec = 0
): EvaluatedLipSync {
  if (!envelope || envelope.mouthOpen.length === 0) {
    return { mouthOpen: 0, headNodPitch: 0, rmsDb: -100, isStressedPeak: false };
  }

  const localSec = timeSec - offsetSec;
  if (localSec < 0 || localSec > envelope.durationSec) {
    return { mouthOpen: 0, headNodPitch: 0, rmsDb: -100, isStressedPeak: false };
  }

  const floatIdx = localSec * envelope.analysisRateHz;
  const idx0 = Math.max(0, Math.min(envelope.mouthOpen.length - 1, Math.floor(floatIdx)));
  const idx1 = Math.min(envelope.mouthOpen.length - 1, idx0 + 1);
  const frac = Math.max(0, Math.min(1, floatIdx - idx0));

  const mouthOpen =
    envelope.mouthOpen[idx0] + (envelope.mouthOpen[idx1] - envelope.mouthOpen[idx0]) * frac;
  const headNodPitch =
    envelope.headNodPitch[idx0] +
    (envelope.headNodPitch[idx1] - envelope.headNodPitch[idx0]) * frac;
  const rmsDb = envelope.rmsDb[idx0] + (envelope.rmsDb[idx1] - envelope.rmsDb[idx0]) * frac;

  return {
    mouthOpen: Number(Math.max(0, Math.min(1, mouthOpen)).toFixed(3)),
    headNodPitch: Number(headNodPitch.toFixed(4)),
    rmsDb: Number(rmsDb.toFixed(1)),
    isStressedPeak: headNodPitch > 0.03,
  };
}

/**
 * Returns the active Dead-Silence Cutout Zone at `timeSec`, or null if outside all cutout zones.
 * Uses half-open interval [startSec, endSec) so audio & captions snap cleanly back in at `endSec`.
 */
export function getActiveDeadSilenceZone(
  zones: DeadSilenceZone[] | undefined,
  timeSec: number
): DeadSilenceZone | null {
  if (!zones || zones.length === 0) return null;
  for (const zone of zones) {
    if (zone.endSec > zone.startSec && timeSec >= zone.startSec && timeSec < zone.endSec) {
      return zone;
    }
  }
  return null;
}

/**
 * Resolve effective digital gain for an audio lane at `timeSec`.
 * - Respects per-track volume, Mute, and Solo across all 3 lanes.
 * - During a Dead-Silence Cutout Zone, BGM and SFX (and ambient wind) hard-cut to exact digital `0`.
 */
export function computeEffectiveTrackGain(
  laneId: AudioTrackLaneId | 'ambient',
  tracks: Record<AudioTrackLaneId, AudioTrackConfig>,
  deadSilenceZones: DeadSilenceZone[],
  timeSec: number,
  ambientBaseGain = 0.12
): number {
  const inDeadSilence = Boolean(getActiveDeadSilenceZone(deadSilenceZones, timeSec));

  if (laneId === 'ambient') {
    return inDeadSilence ? 0 : ambientBaseGain;
  }

  // Hard 0 dB (true digital 0.0) cutout for BGM and SFX during Dead-Silence Drop zones
  if (inDeadSilence && (laneId === 'bgm' || laneId === 'sfx')) {
    return 0;
  }

  const track = tracks[laneId];
  if (!track || track.muted) return 0;

  const anySolo =
    tracks.voiceover.solo || tracks.bgm.solo || tracks.sfx.solo;
  if (anySolo && !track.solo) return 0;

  return Math.max(0, Math.min(1.5, track.volume));
}

/**
 * Build exact Web Audio gain automation breakpoints for a track over `[startSec, endSec]`
 * so Dead-Silence Cutouts snap to true digital `0` with sample-accurate timing.
 */
export function computeDeadSilenceGainSchedule(
  laneId: AudioTrackLaneId | 'ambient',
  tracks: Record<AudioTrackLaneId, AudioTrackConfig>,
  deadSilenceZones: DeadSilenceZone[],
  startSec: number,
  endSec: number,
  ambientBaseGain = 0.12
): Array<{ offsetSec: number; gain: number }> {
  const baseGain = computeEffectiveTrackGain(laneId, tracks, [], startSec, ambientBaseGain);
  if (laneId === 'voiceover' || baseGain === 0 || deadSilenceZones.length === 0) {
    return [{ offsetSec: 0, gain: baseGain }];
  }

  const sortedZones = [...deadSilenceZones]
    .filter((z) => z.endSec > z.startSec && z.endSec > startSec && z.startSec < endSec)
    .sort((a, b) => a.startSec - b.startSec);

  if (sortedZones.length === 0) {
    return [{ offsetSec: 0, gain: baseGain }];
  }

  const events: Array<{ offsetSec: number; gain: number }> = [];
  const startsInside = sortedZones.some((z) => startSec >= z.startSec && startSec < z.endSec);
  events.push({ offsetSec: 0, gain: startsInside ? 0 : baseGain });

  for (const z of sortedZones) {
    const dropAt = Math.max(0, z.startSec - startSec);
    const restoreAt = Math.min(endSec - startSec, z.endSec - startSec);
    if (z.startSec > startSec) {
      events.push({ offsetSec: Number(dropAt.toFixed(5)), gain: 0 });
    }
    if (z.endSec <= endSec) {
      const stillInAnother = sortedZones.some(
        (other) => other.id !== z.id && z.endSec >= other.startSec && z.endSec < other.endSec
      );
      if (!stillInAnother) {
        events.push({ offsetSec: Number(restoreAt.toFixed(5)), gain: baseGain });
      }
    }
  }

  return events;
}

/**
 * Encode a mono Float32Array PCM buffer as a standard 16-bit PCM WAV byte array.
 * Useful for exporting or verifying valid audio buffers in tests without external deps.
 */
export function encodeMonoWavBytes(samples: Float32Array, sampleRate = 22050): Uint8Array {
  const numSamples = samples.length;
  const dataBytes = numSamples * 2;
  const buffer = new ArrayBuffer(44 + dataBytes);
  const view = new DataView(buffer);

  const writeStr = (offset: number, s: string) => {
    for (let i = 0; i < s.length; i++) {
      view.setUint8(offset + i, s.charCodeAt(i));
    }
  };

  writeStr(0, 'RIFF');
  view.setUint32(4, 36 + dataBytes, true);
  writeStr(8, 'WAVE');
  writeStr(12, 'fmt ');
  view.setUint32(16, 16, true); // PCM chunk size
  view.setUint16(20, 1, true); // PCM format
  view.setUint16(22, 1, true); // mono
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * 2, true); // byte rate
  view.setUint16(32, 2, true); // block align
  view.setUint16(34, 16, true); // bits per sample
  writeStr(36, 'data');
  view.setUint32(40, dataBytes, true);

  let ptr = 44;
  for (let i = 0; i < numSamples; i++) {
    const clamped = Math.max(-1, Math.min(1, samples[i]));
    view.setInt16(ptr, Math.round(clamped * 32767), true);
    ptr += 2;
  }

  return new Uint8Array(buffer);
}

/**
 * Runtime Web Audio multi-track player synced to the Cinema Timeline playhead.
 * Keeps decoded AudioBuffers and LipSyncEnvelopes outside React state for zero-GC playback.
 */
export class MultiTrackAudioRuntime {
  private ctx: AudioContext | null = null;
  private tracks = new Map<AudioTrackLaneId, LoadedAudioTrackData>();
  private activeSources = new Map<AudioTrackLaneId, AudioBufferSourceNode>();
  private activeGains = new Map<AudioTrackLaneId, GainNode>();
  private ambientSource: AudioBufferSourceNode | null = null;
  private ambientGain: GainNode | null = null;
  private ambientNoiseBuffer: AudioBuffer | null = null;
  private isPlaying = false;

  private ensureContext(): AudioContext | null {
    if (typeof window === 'undefined') return null;
    if (!this.ctx) {
      const Ctor =
        window.AudioContext ||
        (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
      if (!Ctor) return null;
      this.ctx = new Ctor();
    }
    if (this.ctx.state === 'suspended') {
      void this.ctx.resume().catch(() => {
        // Autoplay policy will resume on next user gesture
      });
    }
    return this.ctx;
  }

  async decodeAndStoreTrack(
    laneId: AudioTrackLaneId,
    file: File
  ): Promise<LoadedAudioTrackData> {
    const ctx = this.ensureContext();
    if (!ctx) {
      throw new Error('Web Audio API is unavailable in this browser.');
    }
    const raw = await file.arrayBuffer();
    const decoded = await ctx.decodeAudioData(raw.slice(0));
    const envelope = computeLipSyncEnvelopeFromAudioBuffer(decoded, DEFAULT_ANALYSIS_RATE_HZ);
    const data: LoadedAudioTrackData = {
      laneId,
      fileName: file.name,
      buffer: decoded,
      envelope,
    };
    this.tracks.set(laneId, data);
    return data;
  }

  getAudioContext(): AudioContext | null {
    return this.ensureContext();
  }

  storeLoadedTrack(data: LoadedAudioTrackData): LoadedAudioTrackData {
    this.tracks.set(data.laneId, data);
    return data;
  }

  clearTrack(laneId: AudioTrackLaneId): void {
    this.stopLaneSource(laneId);
    this.tracks.delete(laneId);
  }

  getTrack(laneId: AudioTrackLaneId): LoadedAudioTrackData | null {
    return this.tracks.get(laneId) ?? null;
  }

  getAllLoadedTracks(): Partial<Record<AudioTrackLaneId, LoadedAudioTrackData>> {
    const out: Partial<Record<AudioTrackLaneId, LoadedAudioTrackData>> = {};
    for (const [k, v] of this.tracks.entries()) {
      out[k] = v;
    }
    return out;
  }

  private stopLaneSource(laneId: AudioTrackLaneId): void {
    const src = this.activeSources.get(laneId);
    if (src) {
      try {
        src.stop();
        src.disconnect();
      } catch {
        // Ignore already-stopped source
      }
      this.activeSources.delete(laneId);
    }
    const gain = this.activeGains.get(laneId);
    if (gain) {
      try {
        gain.disconnect();
      } catch {
        // Ignore disconnect error
      }
      this.activeGains.delete(laneId);
    }
  }

  private stopAmbient(): void {
    if (this.ambientSource) {
      try {
        this.ambientSource.stop();
        this.ambientSource.disconnect();
      } catch {
        // Ignore
      }
      this.ambientSource = null;
    }
    if (this.ambientGain) {
      try {
        this.ambientGain.disconnect();
      } catch {
        // Ignore
      }
      this.ambientGain = null;
    }
  }

  stopPlayback(): void {
    this.isPlaying = false;
    this.stopLaneSource('voiceover');
    this.stopLaneSource('bgm');
    this.stopLaneSource('sfx');
    this.stopAmbient();
  }

  private getOrCreateWindBuffer(ctx: AudioContext): AudioBuffer {
    if (this.ambientNoiseBuffer && this.ambientNoiseBuffer.sampleRate === ctx.sampleRate) {
      return this.ambientNoiseBuffer;
    }
    const len = ctx.sampleRate * 3;
    const buf = ctx.createBuffer(1, len, ctx.sampleRate);
    const ch = buf.getChannelData(0);
    let last = 0;
    for (let i = 0; i < len; i++) {
      const white = Math.random() * 2 - 1;
      // Gentle brown/pink ambient wind texture
      last = (last + 0.03 * white) / 1.03;
      ch[i] = last * 2.4;
    }
    this.ambientNoiseBuffer = buf;
    return buf;
  }

  /**
   * Start synchronized Web Audio playback from `playheadSec`, scheduling sample-accurate
   * hard `0` digital cuts for all Dead-Silence Drop zones on BGM, SFX, and ambient wind.
   */
  startPlayback(
    playheadSec: number,
    durationSec: number,
    configs: Record<AudioTrackLaneId, AudioTrackConfig>,
    deadSilenceZones: DeadSilenceZone[],
    enableAmbientWind: boolean
  ): void {
    this.stopPlayback();
    const ctx = this.ensureContext();
    if (!ctx) return;

    this.isPlaying = true;
    const ctxNow = ctx.currentTime + 0.015;
    const lanes: AudioTrackLaneId[] = ['voiceover', 'bgm', 'sfx'];

    for (const laneId of lanes) {
      const loaded = this.tracks.get(laneId);
      const cfg = configs[laneId];
      if (!loaded || !cfg) continue;

      const offsetSec = cfg.offsetSec ?? 0;
      const clipEnd = offsetSec + loaded.buffer.duration;
      if (playheadSec >= clipEnd) continue;

      const src = ctx.createBufferSource();
      src.buffer = loaded.buffer;
      const gain = ctx.createGain();

      const schedule = computeDeadSilenceGainSchedule(
        laneId,
        configs,
        deadSilenceZones,
        playheadSec,
        durationSec
      );
      gain.gain.setValueAtTime(schedule[0]?.gain ?? 0, ctxNow);
      for (let i = 1; i < schedule.length; i++) {
        gain.gain.setValueAtTime(schedule[i].gain, ctxNow + schedule[i].offsetSec);
      }

      src.connect(gain);
      gain.connect(ctx.destination);

      if (playheadSec < offsetSec) {
        const delay = offsetSec - playheadSec;
        src.start(ctxNow + delay, 0);
      } else {
        const bufOffset = Math.max(0, playheadSec - offsetSec);
        src.start(ctxNow, bufOffset);
      }

      this.activeSources.set(laneId, src);
      this.activeGains.set(laneId, gain);
    }

    // Subtle ambient wind/rain bed when storm/wind VFX is active (hard-mutes to 0 in dead-silence zones)
    if (enableAmbientWind && (this.tracks.size > 0 || deadSilenceZones.length > 0)) {
      const windSrc = ctx.createBufferSource();
      windSrc.buffer = this.getOrCreateWindBuffer(ctx);
      windSrc.loop = true;

      const filter = ctx.createBiquadFilter();
      filter.type = 'bandpass';
      filter.frequency.setValueAtTime(420, ctxNow);
      filter.Q.setValueAtTime(0.7, ctxNow);

      const windGain = ctx.createGain();
      const windSchedule = computeDeadSilenceGainSchedule(
        'ambient',
        configs,
        deadSilenceZones,
        playheadSec,
        durationSec,
        0.055
      );
      windGain.gain.setValueAtTime(windSchedule[0]?.gain ?? 0, ctxNow);
      for (let i = 1; i < windSchedule.length; i++) {
        windGain.gain.setValueAtTime(windSchedule[i].gain, ctxNow + windSchedule[i].offsetSec);
      }

      windSrc.connect(filter);
      filter.connect(windGain);
      windGain.connect(ctx.destination);
      windSrc.start(ctxNow);

      this.ambientSource = windSrc;
      this.ambientGain = windGain;
    }
  }

  /**
   * Live gain update when user drags volume sliders or toggles Mute/Solo during playback.
   */
  updateLiveGains(
    playheadSec: number,
    configs: Record<AudioTrackLaneId, AudioTrackConfig>,
    deadSilenceZones: DeadSilenceZone[]
  ): void {
    if (!this.isPlaying || !this.ctx) return;
    const now = this.ctx.currentTime;
    const lanes: AudioTrackLaneId[] = ['voiceover', 'bgm', 'sfx'];
    for (const laneId of lanes) {
      const gainNode = this.activeGains.get(laneId);
      if (!gainNode) continue;
      const target = computeEffectiveTrackGain(laneId, configs, deadSilenceZones, playheadSec);
      gainNode.gain.setValueAtTime(target, now);
    }
    if (this.ambientGain) {
      const windTarget = computeEffectiveTrackGain('ambient', configs, deadSilenceZones, playheadSec, 0.055);
      this.ambientGain.gain.setValueAtTime(windTarget, now);
    }
  }

  dispose(): void {
    this.stopPlayback();
    this.tracks.clear();
    if (this.ctx) {
      try {
        void this.ctx.close();
      } catch {
        // Ignore close error
      }
      this.ctx = null;
    }
  }
}
