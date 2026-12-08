"""Multi-Character & Blended-Voice Narration for $0 (Kokoro-82M ONNX + optional FFmpeg DSP per character).

  scripts/py scripts/voice.py <project>          script.json -> data/narration.wav + data/lines.json
  scripts/py scripts/voice.py --list             list base voices + 9 calibrated character profiles
  scripts/py scripts/voice.py --download         fetch Kokoro model files (~340 MB, once)

Supports BOTH classic single-voice scripts AND multi-character dialogue scripts:
  script.json:
    {
      "voice": "narrator_fast",        # base Kokoro voice OR profile ID from voice_profiles.json
      "speed": 1.12,
      "lead": 0.25, "outro": 0.6, "gap": 0.14,
      "lines": [
        { "speaker": "narrator_fast", "text": "In this town, the clock tower stops whenever someone lies.", "caps": "IN THIS *TOWN" },
        { "speaker": "villain_boss",  "text": "You shouldn't have opened that door.", "caps": "YOU SHOULDN'T *HAVE" }
      ]
    }
"""
import argparse, json, os, re, shutil, subprocess, tempfile, urllib.request
from pathlib import Path
import numpy as np
from scipy.io import wavfile

HOME = Path(os.environ.get('FACELESS_HOME', Path.home() / '.faceless-shorts'))
KDIR = HOME / 'kokoro'
PROFILES_PATHS = [
    Path(__file__).resolve().parent.parent / 'styles/block-world/voice_profiles.json',
    Path('/home/antigravity/roblox-story-animation-kit/02_asset_library/audio/voice_profiles.json'),
]
FILES = {
    'kokoro-v1.0.onnx': 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx',
    'voices-v1.0.bin': 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin',
}
GOOD = {
    'am_michael': 'US male, steady explainer (default)', 'am_puck': 'US male, lively, playful', 'am_fenrir': 'US male, deeper',
    'am_onyx': 'US male, low villain/boss', 'af_heart': 'US female, warm', 'af_bella': 'US female, bright',
    'af_nicole': 'US female, soft whisper', 'bm_george': 'UK male, documentary', 'bm_fable': 'UK male, storyteller',
    'bf_emma': 'UK female, calm',
}
SR = 24000


def load_profiles():
    for p in PROFILES_PATHS:
        if p.exists():
            try:
                return json.loads(p.read_text()).get('profiles', {})
            except Exception:
                pass
    return {}


def ensure_models():
    KDIR.mkdir(parents=True, exist_ok=True)
    for name, url in FILES.items():
        p = KDIR / name
        if p.exists() and p.stat().st_size > 1_000_000:
            continue
        print(f'downloading {name} (once)...', flush=True)
        tmp = p.with_suffix('.part')
        urllib.request.urlretrieve(url, tmp)
        tmp.rename(p)


def trim(x, thr=0.008):
    idx = np.where(np.abs(x) > thr)[0]
    if not len(idx):
        return x
    a = max(0, idx[0] - int(0.01 * SR))
    b = min(len(x), idx[-1] + int(0.03 * SR))
    return x[a:b]


def silences(x, thr=0.012, min_len=0.06):
    hop = int(0.01 * SR)
    n = len(x) // hop
    if n < 2:
        return []
    rms = np.sqrt(np.mean(x[:n * hop].reshape(n, hop) ** 2, axis=1))
    quiet = rms < thr * (np.abs(x).max() + 1e-9)
    out, st = [], None
    for f, q in enumerate(quiet):
        if q and st is None:
            st = f
        if (not q or f == n - 1) and st is not None:
            if (f - st) * 0.01 >= min_len:
                out.append((st * 0.01, f * 0.01))
            st = None
    return out


def tighten_pauses(x, max_pause_s=0.14, keep_s=0.075):
    """vo_tighten: compress internal dead-air pauses longer than max_pause_s (140 ms) down to keep_s (75 ms)."""
    ps = silences(x, thr=0.015, min_len=max_pause_s)
    if not ps:
        return x
    chunks, cursor = [], 0
    keep_n = int(keep_s * SR)
    for a, b in ps:
        ia, ib = int(a * SR), int(b * SR)
        if ia > cursor:
            chunks.append(x[cursor:ia])
        chunks.append(x[ia:min(ib, ia + keep_n)])
        cursor = ib
    if cursor < len(x):
        chunks.append(x[cursor:])
    return np.concatenate(chunks) if chunks else x


def apply_character_dsp(audio_f64, pitch_semitones=0.0, eq_ffmpeg=''):
    """Apply legal pitch-shift & studio EQ/reverb chain via ffmpeg (falls back gracefully if unavailable)."""
    if (abs(pitch_semitones) < 0.05 and not eq_ffmpeg) or not shutil.which('ffmpeg'):
        return audio_f64
    filters = []
    if abs(pitch_semitones) >= 0.05:
        factor = 2.0 ** (pitch_semitones / 12.0)
        filters.append(f'asetrate={int(SR * factor)},aresample={SR},atempo={1.0 / factor:.4f}')
    if eq_ffmpeg:
        filters.append(eq_ffmpeg)
    fchain = ','.join(filters)
    with tempfile.TemporaryDirectory() as td:
        inp = Path(td) / 'in.wav'
        out = Path(td) / 'out.wav'
        wavfile.write(inp, SR, (np.clip(audio_f64, -1, 1) * 32767).astype(np.int16))
        p = subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(inp), '-af', fchain, '-ar', str(SR), '-ac', '1', str(out)], capture_output=True)
        if p.returncode == 0 and out.exists():
            _, d = wavfile.read(out)
            return d.astype(np.float64) / 32768.0
    return audio_f64


def resolve_voice_style(k, speaker_id, profiles, default_voice, default_speed):
    prof = profiles.get(speaker_id)
    if not prof:
        vname = speaker_id or default_voice
        lang = 'en-gb' if str(vname).startswith('b') else 'en-us'
        return vname, lang, default_speed, 0.0, ''
    blend = prof.get('kokoro_blend') or {}
    voice_arg = prof.get('fallback_voice', default_voice)
    # Kokoro-onnx supports blended numpy voice style arrays directly via get_voice_style()!
    if len(blend) > 1 and hasattr(k, 'get_voice_style'):
        try:
            acc = None
            wsum = sum(blend.values()) or 1.0
            for vn, wt in blend.items():
                vec = k.get_voice_style(vn) * (wt / wsum)
                acc = vec if acc is None else acc + vec
            voice_arg = acc
        except Exception:
            voice_arg = prof.get('fallback_voice', default_voice)
    return (
        voice_arg,
        prof.get('lang', 'en-us'),
        float(prof.get('speed', default_speed)),
        float(prof.get('pitch_semitones', 0.0)),
        prof.get('eq_ffmpeg', ''),
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project', nargs='?')
    ap.add_argument('--list', action='store_true')
    ap.add_argument('--download', action='store_true')
    ap.add_argument('--voice')
    ap.add_argument('--speed', type=float)
    ap.add_argument('--tighten', action='store_true', help='Compress internal speech pauses > 140ms down to 75ms (vo_tighten)')
    a = ap.parse_args()
    profiles = load_profiles()

    if a.list:
        print('=== Base Kokoro Voices ===')
        for k, v in GOOD.items():
            print(f'  {k:14s} {v}')
        if profiles:
            print('\n=== Multi-Character Story Profiles (voice_profiles.json) ===')
            for pid, p in profiles.items():
                print(f'  {pid:16s} {p["label"]} (speed={p["speed"]}, pitch={p["pitch_semitones"]:+.1f}st)')
        return

    ensure_models()
    if a.download:
        return
    if not a.project:
        ap.error('project folder missing')

    from kokoro_onnx import Kokoro
    P = Path(a.project)
    S = json.loads((P / 'script.json').read_text())
    default_voice = a.voice or S.get('voice', 'am_michael')
    default_speed = a.speed or S.get('speed', 1.05)
    k = Kokoro(str(KDIR / 'kokoro-v1.0.onnx'), str(KDIR / 'voices-v1.0.bin'))

    def say(text, speaker_id):
        v_arg, lang, spd, pitch_st, eq = resolve_voice_style(k, speaker_id, profiles, default_voice, default_speed)
        raw = np.asarray(k.create(text, voice=v_arg, speed=spd, lang=lang)[0], dtype=np.float64)
        raw = apply_character_dsp(raw, pitch_st, eq)
        raw = trim(raw)
        if a.tighten or S.get('vo_tighten') or profiles.get(speaker_id, {}).get('vo_tighten'):
            raw = tighten_pauses(raw, max_pause_s=0.14, keep_s=0.075)
        return raw

    # Group contiguous lines by BOTH sentence boundary AND same speaker so character switches get clean acting!
    groups, cur = [], []
    for i, ln in enumerate(S['lines']):
        spk = ln.get('speaker') or default_voice
        if cur and (S['lines'][cur[-1]].get('speaker') or default_voice) != spk:
            groups.append(cur)
            cur = []
        cur.append(i)
        if re.search(r'[.?!]["\')]*$', ln['text'].strip()) or ln.get('break') or i == len(S['lines']) - 1:
            groups.append(cur)
            cur = []

    out = [np.zeros(int(S.get('lead', 0.25) * SR))]
    t = len(out[0]) / SR
    lines = [None] * len(S['lines'])
    for g in groups:
        spk = S['lines'][g[0]].get('speaker') or default_voice
        x = say(' '.join(S['lines'][i]['text'] for i in g), spk)
        cuts = [0.0]
        if len(g) > 1:
            lens = np.array([len(say(S['lines'][i]['text'], spk)) for i in g], dtype=float)
            pauses = silences(x)
            for c in np.cumsum(lens)[:-1] / (lens.sum() + 1e-9) * len(x) / SR:
                near = [p for p in pauses if abs((p[0] + p[1]) / 2 - c) < 0.4]
                if near:
                    p = min(near, key=lambda p: abs((p[0] + p[1]) / 2 - c))
                    cuts.append((p[0], p[1]))
                else:
                    cuts.append((c, c))
        n = len(x) / SR
        for j, i in enumerate(g):
            a0 = 0.0 if j == 0 else cuts[j][1]
            b0 = n if j == len(g) - 1 else cuts[j + 1][0]
            lines[i] = {'i': i, 'speaker': spk, 'text': S['lines'][i]['text'], 'start': round(t + a0, 3), 'end': round(t + b0, 3)}
            print(f'{i:2d} [{spk:14s}] {lines[i]["start"]:6.2f}-{lines[i]["end"]:6.2f}  {S["lines"][i]["text"]}', flush=True)
        gap_s = float(S['lines'][g[-1]].get('gap', S.get('gap', profiles.get(spk, {}).get('gap_s', 0.16))))
        gap = np.zeros(int(gap_s * SR))
        out += [x, gap]
        t += (len(x) + len(gap)) / SR

    outro = np.zeros(int(float(S.get('outro', 0.65)) * SR))
    out.append(outro)
    y = np.concatenate(out)
    y = y / (np.abs(y).max() + 1e-9) * 0.9
    (P / 'data').mkdir(exist_ok=True)
    wavfile.write(P / 'data/narration.wav', SR, (y * 32767).astype(np.int16))
    dur = len(y) / SR
    (P / 'data/lines.json').write_text(json.dumps({'duration': round(dur, 3), 'voice': default_voice, 'speed': default_speed, 'lines': lines}, indent=1))
    print(f'data/narration.wav ({dur:.2f} s, multi-speaker ready) + data/lines.json. Next: words.py')


if __name__ == '__main__':
    main()
