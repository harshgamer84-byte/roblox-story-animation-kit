import type { AudioTrackLaneId } from '../types/studio';
import {
  computeLipSyncEnvelopeFromAudioBuffer,
  type LoadedAudioTrackData,
} from './audioLipSyncEngine';

export type ProceduralAudioPresetId =
  | 'tension_drone'
  | 'storm_ambience'
  | 'heroic_synth'
  | 'whoosh_impact'
  | 'heartbeat_twist'
  | 'laser_climax';

export interface ProceduralAudioPresetMeta {
  id: ProceduralAudioPresetId;
  label: string;
  laneId: AudioTrackLaneId;
  durationSec: number;
  description: string;
}

export const PROCEDURAL_AUDIO_PRESETS: ProceduralAudioPresetMeta[] = [
  {
    id: 'tension_drone',
    label: 'Dark Tension Pulse',
    laneId: 'bgm',
    durationSec: 16,
    description: 'Cinematic sub-bass pulse + suspense pad for betrayal/thriller Shorts.',
  },
  {
    id: 'storm_ambience',
    label: 'Rainstorm & Thunder',
    laneId: 'bgm',
    durationSec: 16,
    description: 'Filtered rain noise with rolling low-end thunder swells.',
  },
  {
    id: 'heroic_synth',
    label: 'Heroic Synth Arp',
    laneId: 'bgm',
    durationSec: 16,
    description: 'Driving cinematic arpeggio for chase scenes and climax reveals.',
  },
  {
    id: 'whoosh_impact',
    label: 'Riser + Bass Drop',
    laneId: 'sfx',
    durationSec: 4,
    description: 'Filtered noise riser slamming into a sub-bass impact hit.',
  },
  {
    id: 'heartbeat_twist',
    label: 'Plot-Twist Heartbeat',
    laneId: 'sfx',
    durationSec: 6,
    description: 'Accelerating low-frequency heartbeat for shock reveals.',
  },
  {
    id: 'laser_climax',
    label: 'Plasma Slash & Boom',
    laneId: 'sfx',
    durationSec: 3,
    description: 'Sweeping sci-fi energy slash with metallic resonance.',
  },
];

/**
 * Deterministically synthesize mono PCM samples (Float32Array in [-1, 1]) for instant BGM/SFX tracks.
 */
export function synthesizeProceduralAudioSamples(
  presetId: ProceduralAudioPresetId,
  durationSec: number,
  sampleRate = 24000
): Float32Array {
  const safeDur = Math.max(1, Math.min(60, durationSec));
  const length = Math.floor(safeDur * sampleRate);
  const out = new Float32Array(length);

  // Deterministic PRNG for noise (no Math.random flakiness)
  let seed = 1337 + presetId.length * 97;
  const nextNoise = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return (seed / 0xffffffff) * 2 - 1;
  };

  let lp = 0;

  for (let i = 0; i < length; i++) {
    const t = i / sampleRate;
    const progress = t / safeDur;
    const fadeIn = Math.min(1, t / 0.15);
    const fadeOut = Math.min(1, (safeDur - t) / 0.25);
    const env = fadeIn * fadeOut;

    let sample = 0;

    if (presetId === 'tension_drone') {
      const pulse = 0.55 + 0.45 * Math.sin(2 * Math.PI * 1.25 * t);
      const sub = Math.sin(2 * Math.PI * 55 * t) * 0.42;
      const fifth = Math.sin(2 * Math.PI * 82.41 * t + Math.sin(t * 0.7)) * 0.22;
      const shimmer = Math.sin(2 * Math.PI * 220 * t) * 0.08 * (0.5 + 0.5 * Math.sin(t * 2.5));
      sample = (sub + fifth + shimmer) * pulse;
    } else if (presetId === 'storm_ambience') {
      const white = nextNoise();
      lp += (white - lp) * 0.14;
      const rain = (white - lp) * 0.22 + lp * 0.35;
      const thunderWindow = Math.max(0, Math.sin(t * 0.85 - 1.1));
      const thunder = Math.pow(thunderWindow, 4) * Math.sin(2 * Math.PI * 44 * t) * 0.55;
      sample = rain + thunder;
    } else if (presetId === 'heroic_synth') {
      const notes = [220, 261.63, 329.63, 392.0, 329.63, 261.63, 293.66, 329.63];
      const stepIdx = Math.floor(t * 4) % notes.length;
      const stepLocal = (t * 4) % 1;
      const noteEnv = Math.exp(-stepLocal * 3.8);
      const freq = notes[stepIdx];
      const lead = (Math.sin(2 * Math.PI * freq * t) + 0.35 * Math.sin(2 * Math.PI * freq * 2 * t)) * noteEnv * 0.26;
      const bass = Math.sin(2 * Math.PI * (freq / 4) * t) * 0.32;
      sample = lead + bass;
    } else if (presetId === 'whoosh_impact') {
      const hitTime = safeDur * 0.55;
      if (t < hitTime) {
        const rise = t / hitTime;
        const n = nextNoise();
        lp += (n - lp) * (0.04 + rise * 0.35);
        sample = lp * rise * 0.65 + Math.sin(2 * Math.PI * (70 + rise * 340) * t) * rise * 0.2;
      } else {
        const dt = t - hitTime;
        const dropFreq = 115 * Math.exp(-dt * 2.4) + 32;
        sample = Math.sin(2 * Math.PI * dropFreq * dt) * Math.exp(-dt * 2.2) * 0.85;
      }
    } else if (presetId === 'heartbeat_twist') {
      const rate = 1.1 + progress * 1.4;
      const phase = (t * rate) % 1;
      const lub = phase < 0.14 ? Math.sin((phase / 0.14) * Math.PI) * Math.sin(2 * Math.PI * 52 * t) : 0;
      const dub =
        phase >= 0.2 && phase < 0.34
          ? Math.sin(((phase - 0.2) / 0.14) * Math.PI) * Math.sin(2 * Math.PI * 44 * t) * 0.78
          : 0;
      sample = (lub + dub) * 0.85;
    } else {
      // laser_climax
      const sweepFreq = 920 * Math.exp(-t * 3.1) + 95;
      const slash = Math.sin(2 * Math.PI * sweepFreq * t) * Math.exp(-t * 1.8) * 0.6;
      const crackle = nextNoise() * Math.exp(-t * 4.5) * 0.25;
      sample = slash + crackle;
    }

    out[i] = Math.max(-0.98, Math.min(0.98, sample * env));
  }

  return out;
}

/**
 * Create a browser LoadedAudioTrackData directly from synthesized PCM samples so it plays
 * immediately in the Cinema Timeline and renders crisp Canvas waveforms.
 */
export function buildSynthesizedAudioTrack(
  preset: ProceduralAudioPresetMeta,
  audioCtx: AudioContext,
  targetDurationSec?: number
): LoadedAudioTrackData {
  const sampleRate = 24000;
  const dur = targetDurationSec ?? preset.durationSec;
  const samples = synthesizeProceduralAudioSamples(preset.id, dur, sampleRate);
  const buffer = audioCtx.createBuffer(1, samples.length, sampleRate);
  buffer.getChannelData(0).set(samples);
  const envelope = computeLipSyncEnvelopeFromAudioBuffer(buffer);
  return {
    laneId: preset.laneId,
    fileName: `${preset.label} (Synth).wav`,
    buffer,
    envelope,
  };
}

/**
 * Decode a base64-encoded WAV (e.g. returned from Gemini 3.8 TTS `/api/ai/generate-voiceover`)
 * into a browser AudioBuffer + pre-computed RMS lip-sync envelope.
 */
export async function decodeBase64AudioToTrack(
  base64Data: string,
  laneId: AudioTrackLaneId,
  fileName: string,
  audioCtx: AudioContext
): Promise<LoadedAudioTrackData> {
  const binStr = atob(base64Data);
  const bytes = new Uint8Array(binStr.length);
  for (let i = 0; i < binStr.length; i++) {
    bytes[i] = binStr.charCodeAt(i);
  }
  const arrayBuffer = bytes.buffer.slice(0);
  const decoded = await audioCtx.decodeAudioData(arrayBuffer);
  const envelope = computeLipSyncEnvelopeFromAudioBuffer(decoded);
  return {
    laneId,
    fileName,
    buffer: decoded,
    envelope,
  };
}
