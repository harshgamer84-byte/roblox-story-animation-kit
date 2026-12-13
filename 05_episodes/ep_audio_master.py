#!/usr/bin/env python3
"""v3.2 Episode Audio + Caption + Sticker Master (system Python, no Blender needed).

    python3 ep_audio_master.py --episode ep1 --script ep1_gravity_optional_v3_2.py \
        --frames /path/_build_v3/frames --fps 24 --out in_this_town_ep1.mp4

Reads DURATION_SEC / SHOTS / CAST_VOICES / LINES straight out of the Blender script (AST, no bpy),
then applies the roblox-story-animation-kit v3 audio + caption rules:
  * Kokoro-82M ONNX neural voices (local, legal) + per-character FFmpeg DSP, `vo_tighten`
    (internal pauses > 140 ms -> 75 ms), auto-fit each line inside its scripted slot.
  * Procedural BGM/SFX from 02_asset_library/audio/synth_sfx_bgm.py (zero samples), BGM ducked
    -20 dB under speech, HARD digital-zero dead silence windows on the T-pose twists.
  * Two-pass EBU R128 loudnorm to -14.0 LUFS / -1.0 dBTP.
  * Pop-word ASS captions (3-word chunks, active word in speaker colour, 113% pop), Archivo 800,
    auto-fit to 84% width (measured with the real TTF), speaker name tags, comic stickers.
  * Lanczos 720p -> 1080x1920 upscale + light unsharp, H.264 High CRF 16, AAC 256k.
"""
import argparse, ast, json, math, re, shutil, subprocess, sys, tempfile
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy import signal

KIT = Path("/home/antigravity/roblox-story-animation-kit")
sys.path.insert(0, str(KIT / "02_asset_library/audio"))
import synth_sfx_bgm as S  # noqa: E402

KDIR = Path.home() / ".faceless-shorts/kokoro"
FONTS_DIR = Path.home() / ".local/share/fonts"
CAP_FONT_FILE, CAP_FONT = FONTS_DIR / "archivo-800.ttf", "CVE archivo-800"
STK_FONT_FILE, STK_FONT = FONTS_DIR / "anton-400.ttf", "CVE anton-400"
SR = 48000
W, H = 1080, 1920

# Per-character legal DSP on top of distinct Kokoro base voices (no third-party voice cloning)
CHAR_DSP = {
    "narrator": {"pitch": 0.0, "eq": "highpass=f=85,equalizer=f=2800:width_type=q:width=1.2:g=2.5,acompressor=threshold=-18dB:ratio=3:attack=5:release=60"},
    "arthur":   {"pitch": 0.0, "eq": "highpass=f=90,equalizer=f=3200:width_type=q:width=1.2:g=2"},
    "pigeon":   {"pitch": 3.0, "eq": "highpass=f=180,equalizer=f=2600:width_type=q:width=1.2:g=3"},
    "mayor":    {"pitch": -1.5, "eq": "highpass=f=80,equalizer=f=2200:width_type=q:width=1.1:g=2,aecho=0.85:0.75:25:0.12"},
    "gus":      {"pitch": 1.5, "eq": "highpass=f=120,equalizer=f=2400:width_type=q:width=1.2:g=2.5"},
    "printer":  {"pitch": 2.0, "eq": "highpass=f=300,lowpass=f=5200,equalizer=f=1800:width_type=q:width=1.0:g=4,aecho=0.6:0.5:12:0.25"},
    "judge":    {"pitch": -2.2, "eq": "equalizer=f=120:width_type=q:width=1.0:g=4,lowpass=f=6500,aecho=0.8:0.7:30:0.15,acompressor=threshold=-16dB:ratio=3.5"},
}
SPEAKER_LABEL = {"narrator": "", "arthur": "ARTHUR", "pigeon": "OFFICER PIGEON", "mayor": "MAYOR CLIPBOARD",
                 "gus": "GUS", "printer": "CASHIER PRINTER", "judge": "TRAFFIC CONE JUDGE"}

# ---------------------------------------------------------------------------------------------
# Per-episode cue sheets (stickers, SFX, BGM layers, hard-silence windows)
# sticker: (t0, t1, text, fill_hex, x_frac, y_frac, angle_deg, size_frac)
# ---------------------------------------------------------------------------------------------
CUES = {
    "ep1": {
        "silence": [(33.40, 35.60)],
        "bgm": [("town_lofi_bounce", 0.0, 20.8, 1.0), ("mystery_fog_drone", 20.8, 30.2, 0.55),
                ("town_lofi_bounce", 30.2, 33.4, 1.0), ("town_lofi_bounce", 35.6, 36.8, 1.0),
                ("mystery_fog_drone", 36.8, 42.0, 0.8)],
        "sfx": [(0.00, "pop", 0.5), (2.40, "whoosh", 0.5), (4.80, "pop", 0.5), (6.85, "level_up", 0.45),
                (9.40, "whoosh", 0.4), (11.70, "whoosh", 0.6), (11.80, "boing", 0.5), (13.50, "vine_boom", 0.7),
                (16.20, "whoosh", 0.45), (18.80, "pop", 0.5), (20.80, "whoosh", 0.5), (23.40, "aura_hum", 0.5),
                (25.95, "gavel_slam", 0.8), (26.00, "vine_boom", 0.55), (28.00, "boing", 0.45),
                (30.20, "tension_riser", 0.45), (35.60, "clock_tick", 0.6), (36.80, "glass_shatter", 0.45),
                (41.15, "pop", 0.8), (41.55, "whoosh", 0.7)],
        "stickers": [(11.75, 13.40, "!!!", "FB7185", 0.78, 0.20, -8, 0.085),
                     (14.20, 16.10, "???", "FFE033", 0.24, 0.22, 7, 0.075),
                     (25.95, 28.00, "AURA: 97%", "EF4444", 0.50, 0.16, -5, 0.070),
                     (26.30, 28.00, "EMOTION PROBATION", "FB923C", 0.50, 0.23, 4, 0.040),
                     (28.05, 30.10, "FRESH WAX!", "34D399", 0.72, 0.19, 8, 0.050),
                     (30.25, 33.40, "4:12 PM", "FFE033", 0.26, 0.17, -6, 0.060),
                     (33.40, 35.60, "???", "FFFFFF", 0.50, 0.20, 0, 0.090),
                     (41.55, 42.00, "NO FEELINGS\\NPERMIT", "F472B6", 0.50, 0.42, -4, 0.085)],
    },
    "ep2": {
        "silence": [(61.00, 63.00)],
        "bgm": [("town_lofi_bounce", 0.0, 32.5, 1.0), ("anime_combat_electro", 32.5, 41.2, 0.7),
                ("town_lofi_bounce", 41.2, 61.0, 0.9), ("town_lofi_bounce", 63.0, 70.2, 1.0),
                ("anime_combat_electro", 70.2, 72.0, 0.7)],
        "sfx": [(0.00, "whoosh", 0.7), (2.45, "pop", 0.45), (6.40, "gavel_slam", 0.85), (6.42, "vine_boom", 0.45),
                (8.20, "whoosh", 0.4), (11.20, "pop", 0.4), (13.85, "level_up", 0.45), (16.50, "whoosh", 0.4),
                (19.50, "clock_tick", 0.7), (24.85, "punch_hit", 0.5), (27.05, "alarm", 0.6),
                (29.60, "whoosh", 0.6), (29.70, "alarm", 0.55), (32.50, "whoosh", 0.5), (35.40, "whoosh", 0.5),
                (38.40, "whoosh", 0.5), (41.25, "gavel_slam", 0.7), (41.65, "gavel_slam", 0.7),
                (44.30, "gavel_slam", 0.9), (44.32, "vine_boom", 0.6), (47.00, "pop", 0.45),
                (52.00, "power_up", 0.6), (52.10, "tension_riser", 0.35), (55.20, "level_up", 0.55),
                (55.40, "coin_flip", 0.4), (56.10, "coin_flip", 0.35), (56.90, "coin_flip", 0.35),
                (58.25, "sparkle", 0.5), (63.00, "clock_tick", 0.7), (64.60, "whoosh", 0.4),
                (69.50, "sparkle", 0.55), (70.20, "alarm", 0.7), (70.22, "vine_boom", 0.55)],
        "stickers": [(0.00, 0.45, "NO FEELINGS\\NPERMIT", "F472B6", 0.50, 0.42, -4, 0.085),
                     (6.40, 8.20, "PAID", "22C55E", 0.70, 0.18, -10, 0.090),
                     (9.40, 11.10, "$12/HR NOSTALGIA", "FFE033", 0.50, 0.18, 5, 0.050),
                     (24.85, 26.90, "ACHOO!", "38BDF8", 0.30, 0.20, -8, 0.080),
                     (27.05, 29.50, "+12% TOO CHEERFUL", "EF4444", 0.50, 0.17, 4, 0.050),
                     (29.65, 32.40, "CODE YELLOW!", "FACC15", 0.50, 0.17, -6, 0.075),
                     (44.25, 46.90, "GUILTY!", "F97316", 0.70, 0.19, 8, 0.085),
                     (52.05, 55.10, "TAX-DEDUCTIBLE?!", "22C55E", 0.50, 0.17, -4, 0.055),
                     (55.25, 58.10, "400% REFUND", "FACC15", 0.50, 0.16, 5, 0.070),
                     (58.25, 60.90, "AURA: 497%", "FB923C", 0.50, 0.16, -5, 0.070),
                     (61.00, 63.00, "???", "FFFFFF", 0.50, 0.20, 0, 0.090),
                     (70.25, 72.00, "UNLICENSED\\NPRIDE!", "EF4444", 0.50, 0.18, -6, 0.075)],
    },
}


def extract_script_data(script_path: Path):
    tree = ast.parse(script_path.read_text(encoding="utf-8"))
    want = {"DURATION_SEC", "SHOTS", "CAST_VOICES", "LINES"}
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id in want:
                out[node.targets[0].id] = ast.literal_eval(node.value)
    missing = want - out.keys()
    assert not missing, f"missing {missing} in {script_path}"
    return out


# ------------------------------------------- VOICES -------------------------------------------
def ff_filter(x: np.ndarray, sr: int, chain: str) -> np.ndarray:
    if not chain:
        return x
    with tempfile.TemporaryDirectory() as td:
        i, o = Path(td) / "i.wav", Path(td) / "o.wav"
        wavfile.write(i, sr, (np.clip(x, -1, 1) * 32767).astype(np.int16))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(i), "-af", chain, "-ar", str(sr), "-ac", "1", str(o)], check=True)
        _, d = wavfile.read(o)
    return d.astype(np.float64) / 32768.0


def silences(x, sr, thr=0.015, min_len=0.06):
    hop = int(0.01 * sr)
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


def trim(x, sr, thr=0.008):
    idx = np.where(np.abs(x) > thr)[0]
    if not len(idx):
        return x
    return x[max(0, idx[0] - int(0.01 * sr)): min(len(x), idx[-1] + int(0.04 * sr))]


def vo_tighten(x, sr, max_pause=0.14, keep=0.075):
    ps = [p for p in silences(x, sr, min_len=max_pause) if p[0] > 0.02]
    if not ps:
        return x
    chunks, cur, kn = [], 0, int(keep * sr)
    for a, b in ps:
        ia, ib = int(a * sr), int(b * sr)
        if ia > cur:
            chunks.append(x[cur:ia])
        chunks.append(x[ia:min(ib, ia + kn)])
        cur = ib
    chunks.append(x[cur:])
    return np.concatenate(chunks)


def render_line_audio(k, text: str, voice: str, lang: str, speed: float, dsp: dict, tighten_tight: bool = False):
    raw, ksr = k.create(text, voice=voice, speed=float(speed), lang=lang)
    x = np.asarray(raw, dtype=np.float64)
    chain = []
    if abs(dsp["pitch"]) > 0.05:
        f = 2 ** (dsp["pitch"] / 12)
        chain.append(f"asetrate={int(ksr * f)},aresample={ksr},atempo={1 / f:.5f}")
    if dsp["eq"]:
        chain.append(dsp["eq"])
    x = trim(ff_filter(x, ksr, ",".join(chain)), ksr)
    pre_tight = signal.resample_poly(x, SR // 1000, ksr // 1000) if ksr != SR else x
    mp, kp = (0.09, 0.035) if tighten_tight else (0.14, 0.075)
    return vo_tighten(pre_tight, SR, max_pause=mp, keep=kp), pre_tight


def synth_voices(data, work: Path, episode: str = ""):
    from kokoro_onnx import Kokoro
    k = Kokoro(str(KDIR / "kokoro-v1.0.onnx"), str(KDIR / "voices-v1.0.bin"))
    work.mkdir(parents=True, exist_ok=True)
    placed, report = [], []
    lines = sorted(data["LINES"], key=lambda l: l["at"])
    for idx, ln in enumerate(lines):
        prof = data["CAST_VOICES"][ln["speaker"]]
        voice = prof["kokoro"]
        base_speed = float(prof["speed"])
        lang = "en-gb" if voice.startswith("b") else "en-us"
        text = ln["text"].replace("—", ", ").replace("4:12 PM", "four twelve P M").replace("4-B", "four B")
        dsp = CHAR_DSP.get(ln["speaker"], {"pitch": 0.0, "eq": ""})

        x, pre_tight = render_line_audio(k, text, voice, lang, base_speed, dsp, tighten_tight=False)
        kspeed = base_speed

        nxt = lines[idx + 1]["at"] if idx + 1 < len(lines) else data["DURATION_SEC"]
        script_cap = float(ln.get("end", nxt)) + 0.08
        slot = max(0.4, min(nxt - 0.06, script_cap, data["DURATION_SEC"]) - ln["at"])
        dur = len(x) / SR
        tempo = 1.0
        if dur > slot:
            x_tight = vo_tighten(pre_tight, SR, max_pause=0.09, keep=0.035)
            x, dur = x_tight, len(x_tight) / SR
        if dur > slot:
            sp2 = min(1.55, base_speed * (dur / slot) * 1.04)
            if sp2 > base_speed + 0.01:
                x, _ = render_line_audio(k, text, voice, lang, sp2, dsp, tighten_tight=True)
                kspeed = sp2
                dur = len(x) / SR
        if dur > slot:
            tempo = min(1.50, (dur / slot) * 1.02)
            x = ff_filter(x, SR, f"atempo={tempo:.4f}")
        x = x / (np.abs(x).max() + 1e-9) * 0.92
        dur = len(x) / SR
        placed.append({"key": ln["key"], "speaker": ln["speaker"], "text": ln["text"], "at": ln["at"],
                       "dur": round(dur, 3), "end": round(ln["at"] + dur, 3),
                       "kokoro_speed": round(kspeed, 3), "tempo": round(tempo, 3), "audio": x})
        wps = len(ln["text"].split()) / max(0.1, dur)
        report.append(
            f"{ln['key']:6s} {ln['speaker']:9s} at={ln['at']:6.2f} dur={dur:5.2f}s slot={slot:5.2f}s "
            f"kspd={kspeed:4.2f} atempo={tempo:4.2f} {wps*60:5.0f} WPM"
        )
        print(report[-1], flush=True)
    for i in range(len(placed) - 1):
        assert placed[i]["end"] <= placed[i + 1]["at"] - 0.01, (
            f"Overlap: {placed[i]['key']} ends {placed[i]['end']} > {placed[i + 1]['key']} at {placed[i + 1]['at']}"
        )
    if episode == "ep2":
        for p in placed:
            assert not (p["end"] > 61.00 and p["at"] < 62.95), (
                f"Ep2 silence violation: {p['key']} [{p['at']}..{p['end']}] overlaps [61.00..62.95]"
            )
    return placed, report


# ------------------------------------------- MUSIC / SFX ----------------------------------------
def build_mix(data, cues, placed, out_wav: Path):
    n = int(round(data["DURATION_SEC"] * SR))
    voice = np.zeros(n)
    for p in placed:
        i0 = int(p["at"] * SR)
        seg = p["audio"][: max(0, n - i0)]
        voice[i0:i0 + len(seg)] += seg

    bgm = np.zeros(n)
    for name, t0, t1, g in cues["bgm"]:
        i0, i1 = int(t0 * SR), min(n, int(t1 * SR))
        if i1 <= i0:
            continue
        seg = S.BGM_REGISTRY[name](dur=(i1 - i0) / SR + 0.05)[: i1 - i0] * g
        fade = min(int(0.04 * SR), len(seg) // 4)
        if fade > 0:
            seg[:fade] *= np.linspace(0, 1, fade)
            seg[-fade:] *= np.linspace(1, 0, fade)
        bgm[i0:i0 + len(seg)] += seg

    sfx = np.zeros(n)
    for t0, name, g in cues["sfx"]:
        x = S.SFX_REGISTRY[name]()
        i0 = int(t0 * SR)
        seg = x[: max(0, n - i0)] * g
        sfx[i0:i0 + len(seg)] += seg

    # Sidechain duck: BGM -20 dB under speech (spec), -12 dB bed otherwise, smooth 60 ms envelope
    hop = int(0.01 * SR)
    frames = int(math.ceil(n / hop))
    vr = np.array([np.sqrt(np.mean(voice[i * hop:(i + 1) * hop] ** 2)) if i * hop < n else 0 for i in range(frames)])
    active = (vr > 0.01).astype(float)
    kern = np.ones(int(0.12 / 0.01)) / int(0.12 / 0.01)
    active = np.clip(np.convolve(active, kern, mode="same") * 2.0, 0, 1)
    duck_db = -12.0 + active * (-8.0)
    duck = np.repeat(10 ** (duck_db / 20.0), hop)[:n]
    mix = voice * 1.0 + bgm * duck * 1.0 + sfx * 10 ** (-7 / 20)

    # HARD digital-zero dead silence for music + SFX (voices kept per the blueprint)
    for t0, t1 in cues["silence"]:
        i0, i1 = int(t0 * SR), int(t1 * SR)
        mute = np.ones(n)
        mute[i0:i1] = 0.0
        f = int(0.008 * SR)
        mute[i1:i1 + f] = np.linspace(0, 1, f)
        nonvoice = mix - voice
        mix = voice + nonvoice * mute
    mix = np.clip(mix, -1.0, 1.0)
    wavfile.write(out_wav, SR, (mix * 32767).astype(np.int16))
    return voice


def loudnorm_two_pass(inp: Path, out: Path, I=-14.0, TP=-1.0, LRA=9.0):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(inp), "-af", f"loudnorm=I={I}:TP={TP}:LRA={LRA}:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True)
    js = json.loads(p.stderr[p.stderr.rindex("{"): p.stderr.rindex("}") + 1])
    af = (f"loudnorm=I={I}:TP={TP}:LRA={LRA}:measured_I={js['input_i']}:measured_TP={js['input_tp']}:"
          f"measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(inp), "-af", af, "-ar", str(SR), "-ac", "2", str(out)], check=True)
    cur_i, cur_tp = measure_lufs(out)
    if abs(cur_i - I) > 0.20:
        gain = min(I - cur_i, (TP - 0.15) - cur_tp)
        if abs(gain) > 0.05:
            tmp = out.with_suffix(".tmp.wav")
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(out), "-af", f"volume={gain:.2f}dB",
                            "-ar", str(SR), "-ac", "2", str(tmp)], check=True)
            tmp.replace(out)
            cur_i, cur_tp = measure_lufs(out)
    return cur_i, cur_tp


def measure_lufs(path: Path):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", "loudnorm=I=-14:TP=-1:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    js = json.loads(p.stderr[p.stderr.rindex("{"): p.stderr.rindex("}") + 1])
    return float(js["input_i"]), float(js["input_tp"])


# ------------------------------------------- CAPTIONS -------------------------------------------
def ass_col(hex6: str, alpha="00"):
    return f"&H{alpha}{hex6[4:6]}{hex6[2:4]}{hex6[0:2]}&"


def ts(sec: float) -> str:
    sec = max(0.0, sec)
    return f"{int(sec // 3600)}:{int(sec % 3600 // 60):02d}:{sec % 60:05.2f}"


def write_ass(data, cues, placed, out_ass: Path):
    from PIL import ImageFont
    cap_size = int(H * 0.040)
    cap_font = ImageFont.truetype(str(CAP_FONT_FILE), cap_size)
    margin_v = int(H * 0.255)
    hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
ScaledBorderAndShadow: yes
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{CAP_FONT},{cap_size},&H00FFFFFF,&H00FFFFFF,&H000A0A0A,&H96000000,0,0,0,0,100,100,1,0,1,7,3,2,60,60,{margin_v},1
Style: Tag,{CAP_FONT},{int(H*0.019)},&H00FFFFFF,&H00FFFFFF,&H000A0A0A,&H96000000,0,0,0,0,100,100,2,0,1,5,2,2,60,60,{margin_v + int(cap_size*1.45)},1
Style: Stk,{STK_FONT},80,&H00FFFFFF,&H00FFFFFF,&H000A0A0A,&H96000000,0,0,0,0,100,100,2,0,1,9,5,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    for p in placed:
        words = p["text"].upper().replace("—", "— ").split()
        if not words:
            continue
        # Word timing ~ syllable weight (chars) + punctuation pauses, spread over the REAL voice duration
        wts = [len(re.sub(r"[^A-Z0-9]", "", w)) + 2 + (3 if re.search(r"[,.!?—]$", w) else 0) for w in words]
        tot = sum(wts)
        t = p["at"]
        times = []
        for w in wts:
            d = p["dur"] * w / tot
            times.append((t, t + d))
            t += d
        col = ass_col(data["CAST_VOICES"][p["speaker"]]["hex"])
        label = SPEAKER_LABEL.get(p["speaker"], "")
        if label:
            ev.append(f"Dialogue: 1,{ts(p['at'])},{ts(p['end'])},Tag,,0,0,0,,{{\\c{col}}}{label}")
        for i, (t0, t1) in enumerate(times):
            cs = (i // 3) * 3
            chunk = words[cs:cs + 3]
            tw = cap_font.getlength(" ".join(chunk)) * 1.06 + 14
            fit = min(100, int(100 * (W * 0.84) / tw))
            styled = []
            for j, w in enumerate(chunk):
                if cs + j == i:
                    styled.append(f"{{\\c{col}\\fscx{int(fit*1.13)}\\fscy113}}{w}{{\\c&H00FFFFFF&\\fscx{fit}\\fscy100}}")
                else:
                    styled.append(w)
            end = t1 if i + 1 < len(times) else max(t1, p["end"])
            ev.append(f"Dialogue: 0,{ts(t0)},{ts(end)},Cap,,0,0,0,,{{\\fscx{fit}}}" + " ".join(styled))

    for (t0, t1, text, fill, xf, yf, ang, sz) in cues["stickers"]:
        fs = int(H * sz)
        x, y = int(W * xf), int(H * yf)
        if "PERMIT" in text and fill == "F472B6":
            # The pink permit card: black stamp text on the pink flyer, stamped in
            pop = f"\\t(0,120,\\fscx100\\fscy100)\\fscx150\\fscy150"
            ev.append(f"Dialogue: 3,{ts(t0)},{ts(t1)},Stk,,0,0,0,,{{\\an5\\pos({x},{y})\\frz{ang}\\fs{fs}\\c&H00111111&\\3c{ass_col('FFFFFF')}\\bord6\\shad0{pop}}}{text}")
            continue
        pop = "\\fscx40\\fscy40\\t(0,110,\\fscx118\\fscy118)\\t(110,200,\\fscx100\\fscy100)"
        fade = "\\fad(0,120)"
        ev.append(f"Dialogue: 2,{ts(t0)},{ts(t1)},Stk,,0,0,0,,{{\\an5\\pos({x},{y})\\frz{ang}\\fs{fs}\\c{ass_col(fill)}{pop}{fade}}}{text}")
    out_ass.write_text(hdr + "\n".join(ev) + "\n", encoding="utf-8")


# ------------------------------------------- MUX -------------------------------------------------
def mux(frames_glob: str, fps: int, audio: Path, ass: Path, out_mp4: Path, duration: float):
    ass_esc = str(ass).replace(":", "\\:")
    fdir = str(FONTS_DIR).replace(":", "\\:")
    vf = (f"scale={W}:{H}:flags=lanczos,unsharp=5:5:0.45:5:5:0.0,"
          f"ass='{ass_esc}':fontsdir='{fdir}',format=yuv420p")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-stats", "-framerate", str(fps), "-i", frames_glob, "-i", str(audio),
                    "-vf", vf, "-c:v", "libx264", "-preset", "slow", "-profile:v", "high", "-crf", "16",
                    "-r", str(fps), "-c:a", "aac", "-b:a", "256k", "-ar", str(SR), "-t", f"{duration:.3f}",
                    "-movflags", "+faststart", str(out_mp4)], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", choices=list(CUES), required=True)
    ap.add_argument("--script", required=True)
    ap.add_argument("--frames", required=True, help="dir with frame_####.png")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--out", required=True)
    ap.add_argument("--audio-only", action="store_true")
    a = ap.parse_args()
    data = extract_script_data(Path(a.script))
    cues = CUES[a.episode]
    out = Path(a.out).resolve()
    work = out.parent / f"_audio_{a.episode}"
    work.mkdir(parents=True, exist_ok=True)

    placed, report = synth_voices(data, work / "voices", episode=a.episode)
    raw = work / "mix_raw.wav"
    build_mix(data, cues, placed, raw)
    master = work / f"{a.episode}_master_-14LUFS.wav"
    lufs, tp = loudnorm_two_pass(raw, master)
    ass = work / f"{a.episode}_captions.ass"
    write_ass(data, cues, placed, ass)
    meta = {"episode": a.episode, "duration_s": data["DURATION_SEC"], "lufs_integrated": lufs, "true_peak_dbtp": tp,
            "lines": [{k: v for k, v in p.items() if k != "audio"} for p in placed], "report": report}
    (work / f"{a.episode}_audio_report.json").write_text(json.dumps(meta, indent=1))
    print(f"[AUDIO] {master.name}: {lufs:.2f} LUFS, TP {tp:.2f} dBTP")
    if a.audio_only:
        return
    ext = "jpg" if (Path(a.frames) / "frame_0001.jpg").exists() else "png"
    mux(str(Path(a.frames) / f"frame_%04d.{ext}"), a.fps, master, ass, out, data["DURATION_SEC"])
    print(f"[MP4] {out}")


if __name__ == "__main__":
    main()
