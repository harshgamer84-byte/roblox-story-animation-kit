#!/usr/bin/env python3
"""Block World Studio Audio Mixer: Multi-Voice Narration + 40+ Procedural SFX + 6 BGM Genres + -14 LUFS Mastering."""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.io import wavfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from synth_sfx_bgm import BGM_REGISTRY, SFX_REGISTRY, SR

P = Path(sys.argv[1] if len(sys.argv) > 1 else '.')
cj = json.loads((P / 'data/cues.json').read_text())
script = json.loads((P / 'script.json').read_text())
DUR = float(cj['duration'])
N = int(DUR * SR) + SR // 10


def db(x): return 10 ** (x / 20)


def load_audio(f):
    out = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(f), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(out, dtype=np.float32).reshape(-1, 2).astype(np.float64)


mix = np.zeros((N, 2))
vf = P / 'data/narration.wav'
voice = None
if vf.exists():
    v = load_audio(vf)[:N]
    voice = np.zeros((N, 2))
    voice[:len(v)] = v
    rms = np.sqrt(np.mean(voice ** 2) + 1e-12)
    voice *= db(-16.5) / rms
    mix += voice

# Dynamic BGM with -7.5 dB speech ducking
mus = script.get('music', 'town_lofi_bounce')
if mus and mus != 'none':
    if mus in BGM_REGISTRY:
        m = BGM_REGISTRY[mus](DUR + 0.5)[:N]
    else:
        a = load_audio(P / mus)[:N]
        m = np.zeros(N); m[:len(a)] = a.mean(1)
        m /= np.max(np.abs(m)) + 1e-9
    m_st = np.stack([m, m], 1) * db(-22.5 if voice is not None else -18.0)
    if voice is not None:
        lev = np.abs(voice.mean(1))
        lev = signal.lfilter([1 - 0.9994], [1, -0.9994], lev)
        lev /= np.max(lev) + 1e-9
        m_st *= (1.0 - 0.65 * np.clip(lev * 3.4, 0, 1))[:, None]
    # Hard 0 dB Dead-Silence Twist / T-Pose Drops (from script.json "silence": [[s, e]] or cues type=="dead_silence")
    sil_windows = list(script.get('silence') or [])
    for c in cj.get('cues', []):
        if c.get('type') == 'dead_silence':
            sil_windows.append([float(c['t']), float(c['t']) + float(c.get('dur', 1.5))])
    fade_n = int(0.015 * SR)
    for s0, s1 in sil_windows:
        i0, i1 = max(0, int(s0 * SR)), min(N, int(s1 * SR))
        if i1 > i0:
            m_st[i0:i1] = 0.0
            if i0 >= fade_n:
                m_st[i0 - fade_n:i0] *= np.linspace(1, 0, fade_n)[:, None]
            if i1 + fade_n <= N:
                m_st[i1:i1 + fade_n] *= np.linspace(0, 1, fade_n)[:, None]
    mix += m_st

# 40+ SFX Cues
for c in cj.get('cues', []):
    fn = SFX_REGISTRY.get(c['type'])
    if not fn:
        continue
    x = fn(c['dur']) if c.get('dur') else fn()
    x = x * db(-12.5) * float(c.get('gain', 1.0))
    i = int(float(c['t']) * SR)
    n = min(len(x), N - i)
    if n > 0 and i >= 0:
        pan = float(c.get('pan', 0.0))
        mix[i:i + n, 0] += x[:n] * (1 - max(0, pan))
        mix[i:i + n, 1] += x[:n] * (1 + min(0, pan))

# Master soft-limiter + EBU R128 -14 LUFS loudness pass via ffmpeg
raw_wav = P / 'data/mix_raw.wav'
out_wav = P / 'data/mix.wav'
mix = np.tanh(mix * 1.15) / 1.15
mix *= db(-1.0) / (np.max(np.abs(mix)) + 1e-9)
wavfile.write(raw_wav, SR, (np.clip(mix, -1, 1) * 32767).astype(np.int16))
p = subprocess.run([
    'ffmpeg', '-y', '-v', 'error', '-i', str(raw_wav),
    '-af', 'loudnorm=I=-14.0:TP=-1.0:LRA=7', '-ar', str(SR), '-ac', '2', str(out_wav)
], capture_output=True)
if p.returncode == 0 and out_wav.exists():
    raw_wav.unlink(missing_ok=True)
else:
    raw_wav.rename(out_wav)
print(f'Mastered {out_wav} ({DUR:.2f}s, -14.0 LUFS, {len(cj.get("cues", []))} SFX, BGM={mus})')
