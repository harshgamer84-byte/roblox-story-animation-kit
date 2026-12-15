#!/usr/bin/env python3
"""
v5 Cinema Audio, Foley, Score & Pop-Word Caption Master
"In This Town, Winter Never Ends" (75.0s • 25 Shots)
-------------------------------------------------------
- Kokoro-82M neural voices (bm_george, am_fenrir, bm_lewis, am_michael)
- v4 Voice FX broadcast presence & character DSP chains
- Custom 48 kHz procedural Arctic Cinema Score & Foley (zero external samples)
- BGM sidechain-ducked -20 dB under narration
- HARD DIGITAL-ZERO 0 dB DEAD SILENCE on 59.00–60.80s (Shot 19–20)
- Two-pass EBU R128 loudnorm to -14.0 LUFS / -1.0 dBTP
- Word-synced Archivo-800 Pop-Word ASS Captions (70% Y) + tasteful cinema titles
- Final H.264 High CRF 16 / AAC 256k 1080x1920 vertical master mux
"""
import argparse
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

KDIR = Path.home() / ".faceless-shorts/kokoro"
FONTS_DIR = Path.home() / ".local/share/fonts"
CAP_FONT_FILE, CAP_FONT = FONTS_DIR / "archivo-800.ttf", "CVE archivo-800"
TTL_FONT_FILE, TTL_FONT = FONTS_DIR / "anton-400.ttf", "CVE anton-400"

SR = 48000
DURATION_SEC = 75.0

CAST_VOICES = {
    "narrator":  {"kokoro": "bm_george",  "speed": 0.99, "hex": "BAE6FD", "label": ""},
    "scout":     {"kokoro": "am_fenrir",  "speed": 1.04, "hex": "FB7185", "label": "INVADING SCOUT"},
    "commander": {"kokoro": "bm_lewis",   "speed": 0.93, "hex": "FB923C", "label": "COMMANDER"},
    "farmer":    {"kokoro": "am_michael", "speed": 0.95, "hex": "FFE033", "label": "SIMO"},
}

# v4 Broadcast Presence & Character DSP Chains (fixes dark 900 Hz Ep1/2 vocal centroid!)
CHAR_DSP = {
    "narrator": {
        "pitch": 0.0,
        "eq": (
            "highpass=f=80,equalizer=f=220:t=q:w=1.2:g=-1.5,"
            "equalizer=f=3200:t=q:w=1.0:g=3.4,treble=g=2.4:f=9200,"
            "acompressor=threshold=-18dB:ratio=3.5:attack=5:release=60:makeup=2.5,alimiter=limit=0.92"
        ),
    },
    "scout": {
        "pitch": 0.65,
        "eq": (
            "highpass=f=120,equalizer=f=3400:t=q:w=1.1:g=3.6,treble=g=2.5:f=8800,"
            "acompressor=threshold=-18dB:ratio=4:attack=3:release=45:makeup=2.5,alimiter=limit=0.92"
        ),
    },
    "commander": {
        "pitch": -0.85,
        "eq": (
            "highpass=f=75,equalizer=f=145:t=q:w=1.1:g=3.5,equalizer=f=2800:t=q:w=1.0:g=3.0,"
            "aecho=0.88:0.80:38:0.14,"
            "acompressor=threshold=-16dB:ratio=4:attack=6:release=70:makeup=2.5,alimiter=limit=0.92"
        ),
    },
    "farmer": {
        "pitch": -0.35,
        "eq": (
            "highpass=f=80,equalizer=f=190:t=q:w=1.2:g=2.0,equalizer=f=3000:t=q:w=1.1:g=2.8,"
            "treble=g=2.0:f=9500,"
            "acompressor=threshold=-19dB:ratio=3:attack=8:release=80:makeup=2,alimiter=limit=0.92"
        ),
    },
}

LINES = [
    {"key": "rx_01", "at": 0.10,  "end": 5.65,  "speaker": "narrator",  "text": "In this town, winter drops to minus forty—and breaking three snow rules will get you erased from the map."},
    {"key": "rx_02", "at": 5.80,  "end": 11.45, "speaker": "narrator",  "text": "Rule one: never carry glass into the pines. Even a tiny lens reflects the pale sun."},
    {"key": "rx_03", "at": 11.60, "end": 17.35, "speaker": "narrator",  "text": "Rule two: never let your breath turn to steam. In this forest, white mist means someone is watching."},
    {"key": "rx_04", "at": 17.50, "end": 23.20, "speaker": "narrator",  "text": "Rule three: if you see a quiet farmer step into the snowdrifts... turn your whole army around."},
    {"key": "rx_05", "at": 23.40, "end": 27.85, "speaker": "commander", "text": "It's one farmer with an old wooden rifle. March through the treeline."},
    {"key": "rx_06", "at": 28.00, "end": 31.35, "speaker": "narrator",  "text": "Five hundred thousand soldiers ignored all three rules."},
    {"key": "rx_07", "at": 31.50, "end": 36.65, "speaker": "narrator",  "text": "Out in the frozen woods of Kollaa, the farmer put on a plain white coat and vanished."},
    {"key": "rx_08", "at": 36.80, "end": 42.05, "speaker": "narrator",  "text": "He threw away every scope—using only cold iron sights so the sun never betrayed him."},
    {"key": "rx_09", "at": 42.20, "end": 47.35, "speaker": "narrator",  "text": "He packed fresh snow inside his mouth... so not even a single puff of breath gave him away."},
    {"key": "rx_10", "at": 47.50, "end": 50.25, "speaker": "scout",     "text": "Wait—stop! Did that snowbank just blink?"},
    {"key": "rx_11", "at": 50.40, "end": 54.25, "speaker": "narrator",  "text": "They called in artillery barrages. Counter-snipers. Entire companies."},
    {"key": "rx_12", "at": 54.40, "end": 58.75, "speaker": "narrator",  "text": "The smoke cleared. Nothing moved. They gave the ghost a name: The White Death."},
    # HARD 0 dB DEAD SILENCE: 59.00 – 60.80s
    {"key": "rx_13", "at": 61.00, "end": 66.45, "speaker": "narrator",  "text": "On day ninety-eight, an explosive round finally brought him down. Everyone thought the winter rules were over."},
    {"key": "rx_14", "at": 66.55, "end": 70.30, "speaker": "narrator",  "text": "Seven days later, he opened his eyes—on the exact morning the war ended."},
    {"key": "rx_15", "at": 70.40, "end": 72.32, "speaker": "farmer",    "text": "Quiet morning. Good day to go home."},
    {"key": "rx_16", "at": 72.42, "end": 74.95, "speaker": "narrator",  "text": "He walked back to his farm... and lived to ninety-six."},
]

# Tasteful cinematic top-third chapter badges (NONE during 59.0-61.0s silence!)
CINEMA_BADGES = [
    (5.80,  8.50,  "RULE 01 — NO GLASS",       "BAE6FD", 0.50, 0.13, 0.036),
    (11.60, 14.50, "RULE 02 — NO BREATH",      "BAE6FD", 0.50, 0.13, 0.036),
    (17.50, 20.30, "RULE 03 — THE FARMER",     "FFE033", 0.50, 0.13, 0.036),
    (28.00, 31.30, "500,000 SOLDIERS",         "FB923C", 0.50, 0.14, 0.044),
    (56.85, 58.95, "THE WHITE DEATH",          "FFFFFF", 0.50, 0.15, 0.056),
    (61.00, 64.00, "DAY 98",                   "CBD5E1", 0.50, 0.13, 0.042),
    (66.85, 71.00, "MARCH 13, 1940",           "FDE68A", 0.50, 0.13, 0.042),
    (73.40, 75.00, "SIMO HÄYHÄ • 1905–2002",   "FFE033", 0.50, 0.15, 0.036),
]

SILENCE_WINDOWS = [(59.00, 60.80)]


# ==============================================================================
# VOICE SYNTHESIS (KOKORO-82M + VO_TIGHTEN + ZERO OVERLAPS)
# ==============================================================================
def ff_filter(x: np.ndarray, sr: int, chain: str) -> np.ndarray:
    if not chain:
        return x
    with tempfile.TemporaryDirectory() as td:
        i, o = Path(td) / "i.wav", Path(td) / "o.wav"
        wavfile.write(i, sr, (np.clip(x, -1, 1) * 32767).astype(np.int16))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(i), "-af", chain,
                        "-ar", str(sr), "-ac", "1", str(o)], check=True)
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


def render_line_audio(k, text: str, voice: str, lang: str, speed: float, dsp: dict, tight: bool = False):
    raw, ksr = k.create(text, voice=voice, speed=float(speed), lang=lang)
    x = np.asarray(raw, dtype=np.float64)
    chain = []
    if abs(dsp["pitch"]) > 0.05:
        f = 2 ** (dsp["pitch"] / 12.0)
        chain.append(f"asetrate={int(ksr * f)},aresample={ksr},atempo={1 / f:.5f}")
    if dsp["eq"]:
        chain.append(dsp["eq"])
    x = trim(ff_filter(x, ksr, ",".join(chain)), ksr)
    pre_tight = signal.resample_poly(x, SR // 1000, ksr // 1000) if ksr != SR else x
    mp, kp = (0.09, 0.035) if tight else (0.14, 0.075)
    return vo_tighten(pre_tight, SR, max_pause=mp, keep=kp), pre_tight


def synth_voices():
    from kokoro_onnx import Kokoro
    k = Kokoro(str(KDIR / "kokoro-v1.0.onnx"), str(KDIR / "voices-v1.0.bin"))
    placed, report = [], []
    lines = sorted(LINES, key=lambda l: l["at"])
    for idx, ln in enumerate(lines):
        prof = CAST_VOICES[ln["speaker"]]
        voice = prof["kokoro"]
        base_speed = float(prof["speed"])
        lang = "en-gb" if voice.startswith("b") else "en-us"
        speak_text = ln["text"].replace("—", ", ").replace("...", ", ").replace("Kollaa", "Kollah")
        dsp = CHAR_DSP[ln["speaker"]]

        x, pre_tight = render_line_audio(k, speak_text, voice, lang, base_speed, dsp, tight=False)
        kspeed = base_speed

        nxt = lines[idx + 1]["at"] if idx + 1 < len(lines) else DURATION_SEC
        script_cap = float(ln["end"]) + 0.04
        # Strictly respect dead silence before 59.00s!
        if ln["at"] < 59.00:
            script_cap = min(script_cap, 58.85)
        slot = max(0.4, min(nxt - 0.05, script_cap, DURATION_SEC - 0.02) - ln["at"])
        dur = len(x) / SR
        tempo = 1.0
        if dur > slot:
            x_t = vo_tighten(pre_tight, SR, max_pause=0.09, keep=0.035)
            x, dur = x_t, len(x_t) / SR
        if dur > slot:
            sp2 = min(1.42, base_speed * (dur / slot) * 1.04)
            if sp2 > base_speed + 0.01:
                x, _ = render_line_audio(k, speak_text, voice, lang, sp2, dsp, tight=True)
                kspeed = sp2
                dur = len(x) / SR
        if dur > slot:
            tempo = min(1.40, (dur / slot) * 1.02)
            x = ff_filter(x, SR, f"atempo={tempo:.4f}")
        x = x / (np.abs(x).max() + 1e-9) * 0.92
        dur = len(x) / SR
        placed.append({
            "key": ln["key"], "speaker": ln["speaker"], "text": ln["text"],
            "at": ln["at"], "dur": round(dur, 3), "end": round(ln["at"] + dur, 3),
            "kokoro_speed": round(kspeed, 3), "tempo": round(tempo, 3), "audio": x,
        })
        wps = len(ln["text"].split()) / max(0.1, dur)
        report.append(f"{ln['key']:6s} {ln['speaker']:9s} at={ln['at']:6.2f} end={ln['at']+dur:6.2f} slot={slot:5.2f}s kspd={kspeed:4.2f} {wps*60:5.0f} WPM")
        print(report[-1], flush=True)

    for i in range(len(placed) - 1):
        assert placed[i]["end"] <= placed[i + 1]["at"] - 0.01, f"VO overlap: {placed[i]} vs {placed[i+1]}"
    for p in placed:
        assert not (p["end"] > 58.98 and p["at"] < 60.82), f"Dead-silence violation: {p}"
    return placed, report


# ==============================================================================
# PROCEDURAL ARCTIC CINEMA SCORE & FOLEY SYNTHESIZER (48 kHz)
# ==============================================================================
def _bp(x, lo, hi, order=3):
    sos = signal.butter(order, [lo / (SR / 2), hi / (SR / 2)], btype="band", output="sos")
    return signal.sosfilt(sos, x)


def _lp(x, cut, order=3):
    sos = signal.butter(order, cut / (SR / 2), btype="low", output="sos")
    return signal.sosfilt(sos, x)


def _hp(x, cut, order=2):
    sos = signal.butter(order, cut / (SR / 2), btype="high", output="sos")
    return signal.sosfilt(sos, x)


def _env(n, atk_s=0.02, rel_s=0.15):
    e = np.ones(n)
    a = min(n // 2, max(1, int(atk_s * SR)))
    r = min(n // 2, max(1, int(rel_s * SR)))
    e[:a] = np.linspace(0, 1, a)
    e[-r:] = np.linspace(1, 0, r)
    return e


def sfx_snow_crunch(dur=0.32, seed=1):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    w = rng.standard_normal(n)
    # Crisp granular ice crunch (bandpass 900-4200Hz + low boot thump)
    crisp = _bp(w, 900, 4400) * np.exp(-np.linspace(0, 6.5, n)) * (0.6 + 0.4 * np.sin(np.linspace(0, 28, n)) ** 2)
    t = np.arange(n) / SR
    thump = np.sin(2 * np.pi * (85 * np.exp(-t * 14)) * t) * np.exp(-t * 18) * 0.45
    return (crisp * 0.65 + thump) * _env(n, 0.008, 0.08)


def sfx_sub_boom(freq=44.0, dur=2.2):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = freq * (1.0 + 0.85 * np.exp(-t * 9.0))
    phase = 2 * np.pi * np.cumsum(f) / SR
    sub = np.sin(phase) * np.exp(-t * 1.45) + 0.35 * np.sin(phase * 2.0) * np.exp(-t * 2.6)
    rng = np.random.default_rng(42)
    hit = _lp(rng.standard_normal(n), 320) * np.exp(-t * 8.0) * 0.65
    return np.tanh((sub + hit) * 1.35) * 0.85 * _env(n, 0.004, 0.35)


def sfx_glint_zing(dur=0.95):
    n = int(dur * SR)
    t = np.arange(n) / SR
    freqs = [2637.0, 3520.0, 5274.0, 6644.0]
    y = sum(np.sin(2 * np.pi * f * t + i) * np.exp(-t * (2.6 + i * 0.8)) / (i + 1) for i, f in enumerate(freqs))
    return y * 0.45 * _env(n, 0.005, 0.25)


def sfx_frost_exhale(dur=1.45):
    rng = np.random.default_rng(7)
    n = int(dur * SR)
    t = np.arange(n) / SR
    w = rng.standard_normal(n)
    breath = _bp(w, 450, 2600) * np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.4
    cold_air = _bp(w, 2800, 6800) * np.exp(-t * 1.8) * 0.25
    return (breath * 0.55 + cold_air) * _env(n, 0.08, 0.25)


def sfx_bolt_click_clack():
    rng = np.random.default_rng(13)
    dur = 0.62
    n = int(dur * SR)
    y = np.zeros(n)
    for t_ms, f0 in [(0.02, 2200), (0.14, 1650), (0.34, 2600), (0.45, 1900)]:
        i0 = int(t_ms * SR)
        ln = int(0.065 * SR)
        t = np.arange(ln) / SR
        ping = (np.sin(2 * np.pi * f0 * t) + 0.6 * np.sin(2 * np.pi * f0 * 1.47 * t)) * np.exp(-t * 58)
        noise = _bp(rng.standard_normal(ln), 1200, 7000) * np.exp(-t * 75)
        y[i0:i0 + ln] += (ping * 0.5 + noise * 0.7)
    return np.clip(y * 0.85, -1, 1)


def sfx_lantern_click():
    rng = np.random.default_rng(19)
    n = int(0.32 * SR)
    t = np.arange(n) / SR
    click = np.sin(2 * np.pi * 1850 * t) * np.exp(-t * 75) * 0.55
    rustle = _bp(rng.standard_normal(n), 300, 1800) * np.exp(-t * 6.5) * 0.35
    return (click + rustle) * _env(n, 0.003, 0.08)


def sfx_heartbeat(dur=4.8, bpm=68.0):
    n = int(dur * SR)
    y = np.zeros(n)
    step = 60.0 / bpm
    t_cur = 0.05
    while t_cur < dur - 0.35:
        for dt, amp in [(0.0, 0.72), (0.22, 0.45)]:
            i0 = int((t_cur + dt) * SR)
            ln = int(0.18 * SR)
            if i0 + ln < n:
                t = np.arange(ln) / SR
                y[i0:i0 + ln] += np.sin(2 * np.pi * (52 * np.exp(-t * 8)) * t) * np.exp(-t * 16) * amp
        t_cur += step
    return y


def sfx_whip_whoosh(dur=0.45):
    rng = np.random.default_rng(29)
    n = int(dur * SR)
    t = np.arange(n) / SR
    w = rng.standard_normal(n)
    # Rising & falling filtered noise sweep
    lo_b = _bp(w, 200, 950)
    hi_b = _bp(w, 1200, 4800)
    sw = np.sin(np.pi * t / dur) ** 1.5
    return (lo_b * 0.65 + hi_b * 0.45 * (t / dur)) * sw * 0.9


def sfx_artillery_boom(dur=2.6, seed=71):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    w = rng.standard_normal(n)
    # Initial detonation blast + deep rolling snow-valley thunder
    blast = _lp(w, 480) * np.exp(-t * 2.4) * 1.35
    crackle = _bp(w, 1200, 5200) * np.exp(-t * 6.5) * 0.55
    sub = np.sin(2 * np.pi * (38 + 42 * np.exp(-t * 11)) * t) * np.exp(-t * 1.7) * 0.95
    return np.tanh((blast + crackle + sub) * 1.15) * 0.92 * _env(n, 0.004, 0.45)


def sfx_braaam(dur=2.2):
    n = int(dur * SR)
    t = np.arange(n) / SR
    # Iconic deep cinema brass chord (D1 = 36.71 Hz, D2 = 73.42 Hz, A2 = 110 Hz)
    y = np.zeros(n)
    for f, g in [(36.71, 0.50), (73.42, 0.45), (110.0, 0.28), (146.83, 0.20), (220.0, 0.12)]:
        # Saw-like brass harmonics
        for h in range(1, 6):
            y += np.sin(2 * np.pi * f * h * t + h * 0.3) * (g / (h ** 1.15))
    shimmer = np.sin(2 * np.pi * 2349.3 * t) * np.exp(-t * 1.6) * 0.08
    return np.tanh(y * 1.45) * 0.72 * _env(n, 0.035, 0.45) + shimmer


def sfx_concussion_snap():
    # Crisp 0.18s concussion punch right BEFORE 59.00s digital silence!
    rng = np.random.default_rng(99)
    n = int(0.18 * SR)
    t = np.arange(n) / SR
    thump = np.sin(2 * np.pi * (95 * np.exp(-t * 22)) * t) * np.exp(-t * 18)
    blast = _lp(rng.standard_normal(n), 1800) * np.exp(-t * 20) * 0.8
    ring = np.sin(2 * np.pi * 3800 * t) * np.exp(-t * 12) * 0.25
    return np.tanh((thump + blast + ring) * 1.4) * 0.92 * _env(n, 0.002, 0.015)


def sfx_peace_bell(freq=523.25, dur=3.8):
    n = int(dur * SR)
    t = np.arange(n) / SR
    # Warm C5 resonant bell partials
    partials = [(1.0, 0.55, 0.9), (2.0, 0.30, 1.6), (2.76, 0.14, 2.5), (4.07, 0.07, 3.8)]
    y = sum(a * np.sin(2 * np.pi * freq * r * t) * np.exp(-t * dec) for r, a, dec in partials)
    return y * 0.65 * _env(n, 0.006, 0.45)


def sfx_clock_tick(n_ticks=4, interval=0.72):
    dur = n_ticks * interval + 0.2
    n = int(dur * SR)
    y = np.zeros(n)
    for i in range(n_ticks):
        i0 = int((0.05 + i * interval) * SR)
        ln = int(0.04 * SR)
        t = np.arange(ln) / SR
        f = 1800 if i % 2 == 0 else 1450
        y[i0:i0 + ln] += np.sin(2 * np.pi * f * t) * np.exp(-t * 110) * 0.55
    return y


def build_arctic_score(dur=75.0):
    """Compose a full 75-second dynamic Arctic cinema soundtrack in D-minor → D-major dawn."""
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    rng = np.random.default_rng(1939)
    score = np.zeros(n)

    # 1. Ambient Arctic wind bed (present across Acts 1-3 & Epilogue, muted during silence)
    wind_raw = rng.standard_normal(n)
    wind = _bp(wind_raw, 180, 780) * (0.14 + 0.08 * np.sin(2 * np.pi * 0.11 * t))
    wind_hi = _bp(wind_raw, 850, 1950) * (0.04 + 0.03 * np.sin(2 * np.pi * 0.17 * t + 1.2))
    score += (wind + wind_hi) * 0.55

    def add_pad(t0, t1, freqs, amp=0.16, atk=0.8, rel=1.0, wave="sine"):
        i0, i1 = int(t0 * SR), min(n, int(t1 * SR))
        if i1 <= i0:
            return
        lt = np.arange(i1 - i0) / SR
        seg = np.zeros(i1 - i0)
        for f in freqs:
            if wave == "string":
                seg += (np.sin(2 * np.pi * f * lt) + 0.35 * np.sin(2 * np.pi * f * 2 * lt + 0.2) +
                        0.15 * np.sin(2 * np.pi * f * 3 * lt)) * (1.0 + 0.04 * np.sin(2 * np.pi * 4.8 * lt))
            else:
                seg += np.sin(2 * np.pi * f * lt) + 0.25 * np.sin(2 * np.pi * f * 2 * lt)
        seg = seg / max(1, len(freqs)) * amp * _env(len(seg), atk, rel)
        score[i0:i1] += seg

    def add_piano(t0, freq, dur_n=2.8, amp=0.22):
        i0 = int(t0 * SR)
        ln = min(n - i0, int(dur_n * SR))
        if ln <= 0:
            return
        lt = np.arange(ln) / SR
        note = (np.sin(2 * np.pi * freq * lt) * np.exp(-lt * 1.15) +
                0.42 * np.sin(2 * np.pi * freq * 2 * lt) * np.exp(-lt * 2.1) +
                0.18 * np.sin(2 * np.pi * freq * 3 * lt) * np.exp(-lt * 3.4))
        score[i0:i0 + ln] += note * amp * _env(ln, 0.008, 0.25)

    # ACT 1 (0-23.4s): Eerie fragile D-minor piano & arctic drones
    add_pad(0.0, 23.4, [73.42, 110.0, 146.83], amp=0.16, atk=0.4, rel=0.8, wave="string")
    for pt, pf in [(0.15, 293.66), (2.95, 349.23), (5.85, 261.63), (8.70, 220.0),
                   (11.65, 293.66), (14.65, 329.63), (17.55, 261.63), (20.45, 220.0)]:
        add_piano(pt, pf, dur_n=3.0, amp=0.22)
    # High eerie harmonic at Shot 06
    add_pad(14.6, 17.5, [1174.66, 1318.51], amp=0.07, atk=0.4, rel=0.6)

    # ACT 2 (23.4-47.5s): Ominous marching cadence + tense cello ostinato
    add_pad(23.4, 47.5, [65.41, 73.42, 110.0], amp=0.22, atk=0.5, rel=0.5, wave="string")
    # Heavy marching pulse 20.4-31.5s
    tm = 20.5
    while tm < 31.3:
        sc = sfx_snow_crunch(0.24, seed=int(tm * 100)) * 0.42
        i0 = int(tm * SR)
        score[i0:i0 + len(sc)] += sc[:max(0, n - i0)]
        tm += 0.56
    # Tense cello 8th-note ostinato 31.5-47.5s
    tc = 31.55
    ost_notes = [73.42, 73.42, 87.31, 73.42, 82.41, 73.42, 65.41, 73.42]
    idx = 0
    while tc < 47.3:
        add_piano(tc, ost_notes[idx % len(ost_notes)], dur_n=0.42, amp=0.19)
        tc += 0.38
        idx += 1

    # ACT 3 (47.5-59.0s): Sudden freeze on 47.5-50.4s, then intense war climax & solo violin
    add_pad(50.4, 58.9, [55.0, 73.42, 110.0, 146.83], amp=0.24, atk=0.25, rel=0.2, wave="string")
    add_pad(54.4, 58.9, [587.33, 659.25], amp=0.14, atk=0.35, rel=0.2, wave="string")  # haunting violin

    # ACT 4 (61.0-75.0s): Solemn twilight piano → radiant March 13 D-major dawn strings!
    add_piano(61.10, 293.66, dur_n=3.0, amp=0.22)
    add_piano(64.20, 220.00, dur_n=2.8, amp=0.20)
    add_pad(64.2, 66.8, [110.0, 146.83, 220.0], amp=0.16, atk=0.8, rel=0.5, wave="sine")
    # Uplifting D-major (D3, F#3, A3, D4, F#4) dawn resolution 66.8-75.0s!
    add_pad(66.8, 75.0, [146.83, 185.00, 220.00, 293.66, 369.99], amp=0.25, atk=1.0, rel=1.4, wave="string")
    for pt, pf in [(67.0, 293.66), (68.6, 369.99), (70.2, 440.00), (71.4, 587.33), (73.4, 293.66)]:
        add_piano(pt, pf, dur_n=2.6, amp=0.18)

    return np.clip(score, -0.95, 0.95)


def build_mix(placed, out_wav: Path):
    n = int(round(DURATION_SEC * SR))
    voice = np.zeros(n)
    for p in placed:
        i0 = int(p["at"] * SR)
        seg = p["audio"][:max(0, n - i0)]
        voice[i0:i0 + len(seg)] += seg

    bgm = build_arctic_score(DURATION_SEC)

    # Precision Foley & Cinematic SFX Layer
    sfx = np.zeros(n)
    def place_sfx(t0, arr, gain=1.0):
        i0 = int(t0 * SR)
        seg = arr[:max(0, n - i0)] * gain
        sfx[i0:i0 + len(seg)] += seg

    place_sfx(0.02,  sfx_snow_crunch(0.35, 1), 0.55)
    place_sfx(3.00,  sfx_sub_boom(44.0, 2.2), 0.72)
    place_sfx(5.82,  sfx_glint_zing(0.95), 0.65)
    place_sfx(11.68, sfx_frost_exhale(1.45), 0.62)
    place_sfx(17.55, sfx_lantern_click(), 0.68)
    place_sfx(23.42, sfx_snow_crunch(0.28, 9), 0.72)
    place_sfx(28.00, sfx_sub_boom(42.0, 2.4), 0.85)
    place_sfx(36.88, sfx_bolt_click_clack(), 0.75)
    place_sfx(42.25, sfx_snow_crunch(0.30, 17), 0.52)
    place_sfx(42.40, sfx_heartbeat(4.8, 68.0), 0.58)
    place_sfx(47.50, sfx_whip_whoosh(0.45), 0.82)
    place_sfx(50.42, sfx_artillery_boom(2.6, 71), 0.92)
    place_sfx(52.10, sfx_artillery_boom(2.4, 83), 0.85)
    place_sfx(56.82, sfx_braaam(2.10), 0.88)
    place_sfx(58.81, sfx_concussion_snap(), 0.95)
    # 59.00–60.80s: HARD DIGITAL-ZERO DEAD SILENCE!
    place_sfx(61.02, sfx_clock_tick(4, 0.74), 0.65)
    place_sfx(66.85, sfx_peace_bell(523.25, 3.8), 0.70)
    place_sfx(73.50, sfx_snow_crunch(0.35, 31), 0.45)

    # Sidechain duck BGM -20 dB under voice, -11 dB bed otherwise
    hop = int(0.01 * SR)
    frames = int(math.ceil(n / hop))
    vr = np.array([np.sqrt(np.mean(voice[i * hop:(i + 1) * hop] ** 2)) if i * hop < n else 0 for i in range(frames)])
    active = (vr > 0.01).astype(float)
    kern = np.ones(12) / 12.0
    active = np.clip(np.convolve(active, kern, mode="same") * 2.0, 0, 1)
    duck_db = -11.0 + active * (-9.0)  # -20 dB under voice!
    duck = np.repeat(10 ** (duck_db / 20.0), hop)[:n]

    mix = voice * 1.0 + bgm * duck + sfx * 10 ** (-6.5 / 20.0)

    # Enforce TRUE DIGITAL-ZERO 0 dB DEAD SILENCE on [59.00, 60.80]
    for t0, t1 in SILENCE_WINDOWS:
        i0, i1 = int(t0 * SR), int(t1 * SR)
        fade_out = int(0.012 * SR)
        fade_in = int(0.018 * SR)
        mix[i0 - fade_out:i0] *= np.linspace(1.0, 0.0, fade_out)
        mix[i0:i1] = 0.0
        mix[i1:i1 + fade_in] *= np.linspace(0.0, 1.0, fade_in)

    # Verify silence window is strictly zero!
    s_i0, s_i1 = int(59.02 * SR), int(60.78 * SR)
    assert float(np.max(np.abs(mix[s_i0:s_i1]))) == 0.0, "Dead silence window not digital zero!"

    mix = np.clip(mix, -1.0, 1.0)
    wavfile.write(out_wav, SR, (mix * 32767).astype(np.int16))
    return out_wav


def measure_lufs(path: Path):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af",
                        "loudnorm=I=-14:TP=-1:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    js = json.loads(p.stderr[p.stderr.rindex("{"): p.stderr.rindex("}") + 1])
    return float(js["input_i"]), float(js["input_tp"])


def loudnorm_two_pass(inp: Path, out: Path, I=-14.0, TP=-1.0, LRA=11.0):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(inp), "-af",
                        f"loudnorm=I={I}:TP={TP}:LRA={LRA}:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    js = json.loads(p.stderr[p.stderr.rindex("{"): p.stderr.rindex("}") + 1])
    af = (f"loudnorm=I={I}:TP={TP}:LRA={LRA}:measured_I={js['input_i']}:measured_TP={js['input_tp']}:"
          f"measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(inp), "-af", af,
                    "-ar", str(SR), "-ac", "2", str(out)], check=True)
    # Re-enforce exact digital zero on 59.00-60.80 after loudnorm dither
    sr_r, d = wavfile.read(out)
    d = d.copy()
    d[int(59.01 * sr_r):int(60.79 * sr_r)] = 0
    wavfile.write(out, sr_r, d)
    cur_i, cur_tp = measure_lufs(out)
    if abs(cur_i - I) > 0.25:
        gain = min(I - cur_i, (TP - 0.15) - cur_tp)
        if abs(gain) > 0.05:
            tmp = out.with_suffix(".tmp.wav")
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(out), "-af", f"volume={gain:.2f}dB",
                            "-ar", str(SR), "-ac", "2", str(tmp)], check=True)
            sr_r, d = wavfile.read(tmp)
            d = d.copy()
            d[int(59.01 * sr_r):int(60.79 * sr_r)] = 0
            wavfile.write(out, sr_r, d)
            tmp.unlink(missing_ok=True)
            cur_i, cur_tp = measure_lufs(out)
    return cur_i, cur_tp


# ==============================================================================
# WORD-SYNCED POP-WORD CAPTIONS (70% Y) + CINEMA BADGES
# ==============================================================================
def ass_col(hex6: str, alpha="00"):
    return f"&H{alpha}{hex6[4:6]}{hex6[2:4]}{hex6[0:2]}&"


def ts(sec: float) -> str:
    sec = max(0.0, sec)
    return f"{int(sec // 3600)}:{int(sec % 3600 // 60):02d}:{sec % 60:05.2f}"


def write_ass(placed, out_ass: Path, W=1080, H=1920):
    from PIL import ImageFont
    cap_size = int(H * 0.039)
    cap_font = ImageFont.truetype(str(CAP_FONT_FILE), cap_size)
    margin_v = int(H * 0.265)  # Places captions cleanly around 70% Y!
    hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
ScaledBorderAndShadow: yes
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{CAP_FONT},{cap_size},&H00FFFFFF,&H00FFFFFF,&H00080D14,&HA0000000,0,0,0,0,100,100,1,0,1,7,3,2,60,60,{margin_v},1
Style: Tag,{CAP_FONT},{int(H*0.018)},&H00FFFFFF,&H00FFFFFF,&H00080D14,&HA0000000,0,0,0,0,100,100,3,0,1,5,2,2,60,60,{margin_v + int(cap_size*1.48)},1
Style: Badge,{TTL_FONT},68,&H00FFFFFF,&H00FFFFFF,&H00080D14,&H90000000,0,0,0,0,100,100,4,0,1,6,3,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    for p in placed:
        words = p["text"].upper().replace("—", "— ").split()
        if not words:
            continue
        wts = [len(re.sub(r"[^A-Z0-9]", "", w)) + 2 + (3 if re.search(r"[,.!?—]$", w) else 0) for w in words]
        tot = sum(wts)
        t = p["at"]
        times = []
        for w in wts:
            d = p["dur"] * w / tot
            times.append((t, t + d))
            t += d
        prof = CAST_VOICES[p["speaker"]]
        col = ass_col(prof["hex"])
        if prof["label"]:
            ev.append(f"Dialogue: 1,{ts(p['at'])},{ts(p['end'])},Tag,,0,0,0,,{{\\c{col}}}{prof['label']}")
        for i, (t0, t1) in enumerate(times):
            cs = (i // 3) * 3
            chunk = words[cs:cs + 3]
            tw = cap_font.getlength(" ".join(chunk)) * 1.06 + 16
            fit = min(100, int(100 * (W * 0.84) / tw))
            styled = []
            for j, w in enumerate(chunk):
                if cs + j == i:
                    styled.append(f"{{\\c{col}\\fscx{int(fit*1.13)}\\fscy113}}{w}{{\\c&H00FFFFFF&\\fscx{fit}\\fscy100}}")
                else:
                    styled.append(w)
            end = t1 if i + 1 < len(times) else max(t1, p["end"])
            ev.append(f"Dialogue: 0,{ts(t0)},{ts(end)},Cap,,0,0,0,,{{\\fscx{fit}}}" + " ".join(styled))

    for (t0, t1, text, fill, xf, yf, sz) in CINEMA_BADGES:
        fs = int(H * sz)
        x, y = int(W * xf), int(H * yf)
        ev.append(f"Dialogue: 2,{ts(t0)},{ts(t1)},Badge,,0,0,0,,{{\\an5\\pos({x},{y})\\fs{fs}\\c{ass_col(fill)}\\fad(160,180)}}{text}")

    out_ass.write_text(hdr + "\n".join(ev) + "\n", encoding="utf-8")


def mux(frames_glob: str, fps: int, audio: Path, ass: Path, out_mp4: Path, W=1080, H=1920):
    ass_esc = str(ass).replace(":", "\\:")
    fdir = str(FONTS_DIR).replace(":", "\\:")
    # Subtle cinematic unsharp + gentle arctic-film contrast polish + crisp Lanczos upscale + pop captions
    vf = (
        f"scale={W}:{H}:flags=lanczos,"
        f"unsharp=5:5:0.42:5:5:0.0,"
        f"ass='{ass_esc}':fontsdir='{fdir}',"
        f"format=yuv420p"
    )
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-stats",
        "-framerate", str(fps), "-i", frames_glob, "-i", str(audio),
        "-vf", vf,
        "-c:v", "libx264", "-preset", "slow", "-profile:v", "high", "-crf", "16",
        "-r", str(fps), "-c:a", "aac", "-b:a", "256k", "-ar", str(SR),
        "-t", f"{DURATION_SEC:.3f}", "-movflags", "+faststart", str(out_mp4)
    ], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=Path, help="Directory containing frame_####.jpg or .png")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--audio-only", action="store_true")
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--height", type=int, default=1920)
    a = ap.parse_args()

    out = a.out.resolve()
    work = out.parent / "_audio_winter_v5"
    work.mkdir(parents=True, exist_ok=True)

    placed, report = synth_voices()
    raw = work / "winter_mix_raw.wav"
    build_mix(placed, raw)
    master = work / "winter_master_-14LUFS.wav"
    lufs, tp = loudnorm_two_pass(raw, master)
    ass = work / "winter_captions.ass"
    write_ass(placed, ass, W=a.width, H=a.height)

    meta = {
        "title": "In This Town, Winter Never Ends",
        "duration_s": DURATION_SEC,
        "lufs_integrated": lufs,
        "true_peak_dbtp": tp,
        "dead_silence_window": SILENCE_WINDOWS,
        "lines": [{k: v for k, v in p.items() if k != "audio"} for p in placed],
        "report": report,
    }
    (work / "winter_audio_report.json").write_text(json.dumps(meta, indent=2))
    print(f"[AUDIO OK] {master} | {lufs:.2f} LUFS | TP {tp:.2f} dBTP | 0 VO overlaps | Dead silence 59.0-60.8s verified", flush=True)
    if a.audio_only:
        return
    ext = "jpg" if (a.frames / "frame_0001.jpg").exists() else "png"
    mux(str(a.frames / f"frame_%04d.{ext}"), a.fps, master, ass, out, W=a.width, H=a.height)
    print(f"[MP4 OK] {out} ({out.stat().st_size // (1024*1024)} MB)", flush=True)


if __name__ == "__main__":
    main()
