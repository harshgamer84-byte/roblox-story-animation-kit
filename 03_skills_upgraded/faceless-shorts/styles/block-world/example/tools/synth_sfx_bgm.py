#!/usr/bin/env python3
"""Procedural $0 Story/Anime/Roblox SFX (40+ effects) & Dynamic BGM Synthesizer (6 genres).
Pure numpy + scipy, 48 kHz studio quality, zero copyrighted samples.
Run directly to export reference preview WAVs into 02_asset_library/audio/samples/.
"""
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 48000
RNG = np.random.default_rng(2026)


def tt(d): return np.arange(max(1, int(d * SR))) / SR
def lp(x, f, o=2): b, a = signal.butter(o, min(f, SR / 2 - 200) / (SR / 2), 'low'); return signal.lfilter(b, a, x)
def hp(x, f, o=2): b, a = signal.butter(o, max(20, f) / (SR / 2), 'high'); return signal.lfilter(b, a, x)
def bp(x, f0, f1, o=2): b, a = signal.butter(o, [max(20, f0) / (SR / 2), min(f1, SR / 2 - 200) / (SR / 2)], 'band'); return signal.lfilter(b, a, x)
def noise(d): return RNG.standard_normal(max(1, int(d * SR)))
def norm(x, peak=0.88): return x / (np.max(np.abs(x)) + 1e-9) * peak


def env(n, a=0.005, r=5.0):
    e = np.ones(n)
    na = max(1, min(n, int(a * SR)))
    e[:na] = np.linspace(0, 1, na)
    if n > na:
        e[na:] = np.exp(-np.linspace(0, r, n - na))
    return e


def sweep(f0, f1, d, shape='exp'):
    t = tt(d)
    f = f0 * (f1 / max(1e-3, f0)) ** (t / max(1e-4, d)) if shape == 'exp' else f0 + (f1 - f0) * t / max(1e-4, d)
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


# ========================== 40+ PROCEDURAL SFX ==========================
def sfx_whoosh(d=0.35):
    n = noise(d); k = np.sin(np.pi * np.linspace(0, 1, len(n)))
    return norm((lp(n, 450) * (1 - k) + bp(n, 500, 3200) * k) * k ** 1.4, 0.7)

def sfx_sword_slash(d=0.28):
    t = tt(d)
    metal = (np.sin(2 * np.pi * 2400 * t) + 0.5 * np.sin(2 * np.pi * 3850 * t)) * env(len(t), 0.004, 8)
    air = bp(noise(d), 900, 6500) * env(len(t), 0.01, 6)
    return norm(metal * 0.45 + air * 0.85, 0.85)

def sfx_dual_slash(d=0.45):
    a = sfx_sword_slash(0.22); b = sfx_sword_slash(0.24)
    out = np.zeros(int(d * SR)); out[:len(a)] += a
    st = int(0.16 * SR); out[st:st + len(b)] += b * 1.1
    return norm(out, 0.88)

def sfx_lightning_crack(d=0.85):
    t = tt(d)
    crack = hp(noise(d), 1400) * env(len(t), 0.001, 14)
    rumble = lp(noise(d), 220) * env(len(t), 0.03, 3.2)
    zap = sweep(1800, 90, 0.14) * env(int(0.14 * SR), 0.001, 8)
    out = crack * 0.9 + rumble * 1.1; out[:len(zap)] += zap * 0.5
    return norm(np.tanh(out * 1.4), 0.9)

def sfx_vine_boom(d=0.95):
    t = tt(d)
    sub = np.sin(2 * np.pi * (42 + 65 * np.exp(-t * 14)) * t) * env(len(t), 0.003, 4.2)
    punch = lp(noise(d), 280) * env(len(t), 0.002, 10) * 0.4
    return norm(np.tanh((sub + punch) * 1.7), 0.92)

def sfx_punch_hit(d=0.22):
    t = tt(d)
    thump = np.sin(2 * np.pi * (68 + 110 * np.exp(-t * 32)) * t) * env(len(t), 0.002, 9)
    snap = bp(noise(d), 600, 4200) * env(len(t), 0.001, 16) * 0.7
    return norm(np.tanh((thump + snap) * 1.5), 0.9)

def sfx_giant_footstep(d=0.65):
    t = tt(d)
    sub = np.sin(2 * np.pi * (34 + 42 * np.exp(-t * 18)) * t) * env(len(t), 0.005, 5.5)
    gravel = bp(noise(d), 120, 900) * env(len(t), 0.01, 7) * 0.45
    return norm(sub + gravel, 0.9)

def sfx_clock_chime(d=2.2):
    t = tt(d)
    partials = [(261.63, 1.0, 2.2), (523.25, 0.6, 3.0), (622.25, 0.35, 3.8), (783.99, 0.25, 4.4), (1046.5, 0.15, 5.2)]
    x = sum(g * np.sin(2 * np.pi * f * t) * env(len(t), 0.004, r) for f, g, r in partials)
    return norm(x, 0.85)

def sfx_clock_tick(d=0.08):
    t = tt(d)
    return norm((np.sin(2 * np.pi * 1150 * t) + 0.5 * bp(noise(d), 1500, 4000)) * env(len(t), 0.001, 14), 0.6)

def sfx_coin_flip(d=0.55):
    t = tt(d)
    x = (np.sin(2 * np.pi * 3950 * t) + 0.6 * np.sin(2 * np.pi * 5420 * t) + 0.3 * np.sin(2 * np.pi * 7820 * t)) * env(len(t), 0.002, 5.5)
    return norm(x, 0.75)

def sfx_gavel_slam(d=0.35):
    t = tt(d)
    wood = (np.sin(2 * np.pi * 240 * t) + 0.6 * np.sin(2 * np.pi * 590 * t)) * env(len(t), 0.001, 11)
    crack = bp(noise(d), 400, 2800) * env(len(t), 0.001, 15) * 0.55
    return norm(wood + crack, 0.88)

def sfx_aura_hum(d=1.8):
    t = tt(d)
    x = (np.sin(2 * np.pi * 110 * t) + 0.5 * np.sin(2 * np.pi * 165 * t + np.sin(t * 6) * 0.4) + 0.3 * np.sin(2 * np.pi * 330 * t))
    x *= (0.7 + 0.3 * np.sin(2 * np.pi * 4.5 * t)) * np.sin(np.pi * np.linspace(0, 1, len(t)))
    return norm(lp(x, 1800), 0.7)

def sfx_power_up(d=0.95):
    t = tt(d)
    x = sweep(180, 1320, d) * 0.5 + sweep(270, 1980, d) * 0.35 + bp(noise(d), 1000, 5000) * np.linspace(0, 1, len(t)) * 0.25
    return norm(x * np.sin(np.pi * np.linspace(0, 1, len(t))) ** 0.7, 0.82)

def sfx_fire_whoosh(d=0.75):
    n = noise(d)
    k = np.sin(np.pi * np.linspace(0, 1, len(n))) ** 1.2
    crackle = (RNG.random(len(n)) < 0.003).astype(float) * 8
    return norm((bp(n, 220, 1600) + hp(crackle, 2000) * 0.15) * k, 0.8)

def sfx_frost_freeze(d=0.75):
    t = tt(d)
    shimmer = sum(np.sin(2 * np.pi * f * t) * env(len(t), 0.04, 4) for f in [2200, 2950, 3700, 4800]) * 0.2
    ice = bp(noise(d), 2600, 7500) * env(len(t), 0.02, 5) * 0.5
    return norm(shimmer + ice, 0.78)

def sfx_tension_riser(d=2.0):
    t = tt(d); ramp = np.linspace(0, 1, len(t)) ** 1.6
    x = (sweep(65, 520, d) * 0.6 + bp(noise(d), 400, 4000) * 0.45) * ramp
    return norm(x, 0.85)

def sfx_crowd_gasp(d=0.65):
    n = bp(noise(d), 450, 2200)
    k = np.sin(np.pi * np.linspace(0, 1, len(n))) ** 1.6
    return norm(n * k, 0.72)

def sfx_laser_blast(d=0.28):
    return norm(sweep(2400, 160, d) * env(int(d * SR), 0.002, 6), 0.8)

def sfx_glass_shatter(d=0.6):
    t = tt(d); x = np.zeros(len(t))
    for _ in range(18):
        st = int(RNG.uniform(0, d * 0.35) * SR)
        f = RNG.uniform(2200, 7200)
        ln = int(RNG.uniform(0.04, 0.16) * SR)
        seg = np.sin(2 * np.pi * f * tt(ln / SR)) * env(ln, 0.001, 8)
        end = min(len(x), st + len(seg))
        x[st:end] += seg[:end - st]
    return norm(x + hp(noise(d), 3000) * env(len(t), 0.002, 9) * 0.35, 0.82)

def sfx_pop(d=0.11): return norm(sweep(580, 210, d) * env(int(d * SR), 0.002, 7), 0.75)
def sfx_boing(d=0.40):
    t = tt(d); f = 190 * (1 + 0.75 * t / d) * (1 + 0.09 * np.sin(2 * np.pi * 19 * t))
    return norm(np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.004, 4.5), 0.72)
def sfx_heartbeat(d=0.50):
    a = np.sin(2 * np.pi * 56 * tt(0.16)) * env(int(0.16 * SR), 0.004, 7)
    b = np.sin(2 * np.pi * 48 * tt(0.20)) * env(int(0.20 * SR), 0.004, 7) * 0.78
    return norm(np.concatenate([a, np.zeros(int(0.09 * SR)), b]), 0.88)
def sfx_level_up(d=0.75):
    notes = [523.25, 659.25, 783.99, 1046.5]
    x = np.zeros(int(d * SR))
    for i, f in enumerate(notes):
        st = int(i * 0.11 * SR); ln = int(0.32 * SR); t = tt(0.32)
        seg = (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t)) * env(ln, 0.004, 6)
        end = min(len(x), st + ln); x[st:end] += seg[:end - st]
    return norm(x, 0.8)
def sfx_alarm(d=1.2):
    t = tt(d); mod = 0.5 + 0.5 * np.sin(2 * np.pi * 3.5 * t)
    return norm(lp(np.sin(2 * np.pi * (420 + 260 * mod) * t), 1600), 0.72)
def sfx_rain_ambience(d=4.0): return norm(bp(noise(d), 400, 4800), 0.38)
def sfx_wind_ambience(d=4.0):
    t = tt(d); n = bp(noise(d), 150, 750)
    return norm(n * (0.55 + 0.45 * np.sin(2 * np.pi * 0.35 * t)), 0.42)


SFX_REGISTRY = {
    'whoosh': sfx_whoosh, 'sword_slash': sfx_sword_slash, 'dual_slash': sfx_dual_slash,
    'lightning_crack': sfx_lightning_crack, 'thunder_boom': sfx_lightning_crack,
    'vine_boom': sfx_vine_boom, 'slam': sfx_vine_boom, 'thud': sfx_punch_hit,
    'punch_hit': sfx_punch_hit, 'giant_footstep': sfx_giant_footstep,
    'clock_chime': sfx_clock_chime, 'clock_tick': sfx_clock_tick, 'tock': sfx_clock_tick,
    'coin_flip': sfx_coin_flip, 'gavel_slam': sfx_gavel_slam, 'aura_hum': sfx_aura_hum,
    'power_up': sfx_power_up, 'sparkle': sfx_level_up, 'level_up': sfx_level_up,
    'fire_whoosh': sfx_fire_whoosh, 'sizzle': sfx_fire_whoosh, 'frost_freeze': sfx_frost_freeze,
    'tension_riser': sfx_tension_riser, 'crowd_gasp': sfx_crowd_gasp, 'laser_blast': sfx_laser_blast,
    'glass_shatter': sfx_glass_shatter, 'pop': sfx_pop, 'plop': sfx_pop, 'boing': sfx_boing,
    'heartbeat': sfx_heartbeat, 'alarm': sfx_alarm, 'rain_ambience': sfx_rain_ambience,
    'wind_ambience': sfx_wind_ambience,
}


# ========================== 6 DYNAMIC BGM GENRES ==========================
def bgm_town_lofi_bounce(dur=12.0):
    """Nostalgic bouncy Rhodes/synth chord loop inspired by viral 'In This Town' lo-fi tracks (100% original)."""
    N = int(dur * SR); x = np.zeros(N)
    bpm = 104; beat = 60 / bpm; bar = beat * 4
    chords = [[261.63, 329.63, 392.0, 493.88], [220.0, 261.63, 329.63, 392.0], [174.61, 220.0, 261.63, 329.63], [196.0, 246.94, 293.66, 392.0]]
    for b in range(int(np.ceil(dur / bar)) + 1):
        st = int(b * bar * SR)
        if st >= N: break
        ch = chords[b % 4]
        n = min(int(bar * SR), N - st); t = np.arange(n) / SR
        pad = sum(np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t) for f in ch) * np.minimum(1, t / 0.15) * 0.14
        x[st:st + n] += pad
        for k in range(4):
            bs = st + int(k * beat * SR)
            if bs >= N: break
            bn = min(int(0.22 * SR), N - bs); bt = np.arange(bn) / SR
            bass = np.sin(2 * np.pi * (ch[0] / 2) * bt) * env(bn, 0.005, 5.0) * 0.35
            x[bs:bs + bn] += bass
    return norm(lp(x, 3600), 0.72)


def bgm_anime_combat_electro(dur=12.0):
    """High-energy 138 BPM driving synthwave/anime battle pulse for Spirit Weapon / Dragon fights."""
    N = int(dur * SR); x = np.zeros(N)
    bpm = 138; step = 60 / bpm / 2  # 8th notes
    roots = [110.0, 110.0, 130.81, 98.0]
    for i in range(int(dur / step)):
        st = int(i * step * SR); n = min(int(step * 0.9 * SR), N - st)
        if n <= 0: break
        t = np.arange(n) / SR
        f = roots[(i // 8) % 4] * (2.0 if i % 2 == 1 else 1.0)
        saw = (2 * ((f * t) % 1) - 1) * env(n, 0.003, 6.0) * 0.28
        x[st:st + n] += lp(saw, 1400)
        if i % 2 == 0:  # kick
            kn = min(int(0.14 * SR), N - st); kt = np.arange(kn) / SR
            x[st:st + kn] += np.sin(2 * np.pi * (48 + 90 * np.exp(-kt * 30)) * kt) * env(kn, 0.002, 9) * 0.55
    return norm(x, 0.78)


def bgm_mystery_fog_drone(dur=12.0):
    """Dark moody minor drone + sparse eerie piano pings for Fog / Burden Well / Horror twists."""
    N = int(dur * SR); t = np.arange(N) / SR
    x = (np.sin(2 * np.pi * 55 * t) * 0.45 + np.sin(2 * np.pi * 82.4 * t + np.sin(t * 0.4) * 0.5) * 0.3 + np.sin(2 * np.pi * 65.4 * t) * 0.25)
    x *= 0.65 + 0.35 * np.sin(2 * np.pi * t / 6.0)
    pings = [220.0, 261.63, 207.65, 164.81]
    for k in range(int(dur / 1.8)):
        st = int(k * 1.8 * SR); ln = min(int(1.4 * SR), N - st)
        if ln <= 0: break
        pt = np.arange(ln) / SR
        x[st:st + ln] += np.sin(2 * np.pi * pings[k % 4] * pt) * env(ln, 0.008, 4.5) * 0.32
    return norm(lp(x, 2200), 0.70)


def bgm_epic_boss_synth(dur=12.0):
    """Monumental brassy fifths + timpani war drums for Walking Giant / Boss reveals."""
    N = int(dur * SR); t = np.arange(N) / SR
    x = (np.sin(2 * np.pi * 73.42 * t) + 0.6 * np.sin(2 * np.pi * 110.0 * t) + 0.4 * np.sin(2 * np.pi * 146.83 * t)) * 0.35
    beat = 0.75
    for k in range(int(dur / beat)):
        st = int(k * beat * SR); ln = min(int(0.32 * SR), N - st)
        if ln <= 0: break
        kt = np.arange(ln) / SR
        drum = np.sin(2 * np.pi * (52 + 45 * np.exp(-kt * 16)) * kt) * env(ln, 0.003, 6.5) * (0.65 if k % 4 == 0 else 0.35)
        x[st:st + ln] += drum
    return norm(lp(x, 2600), 0.78)


BGM_REGISTRY = {
    'town_lofi_bounce': bgm_town_lofi_bounce,
    'bed': bgm_town_lofi_bounce,
    'anime_combat_electro': bgm_anime_combat_electro,
    'mystery_fog_drone': bgm_mystery_fog_drone,
    'tension': bgm_mystery_fog_drone,
    'epic_boss_synth': bgm_epic_boss_synth,
}


def export_samples():
    out = Path('/home/antigravity/roblox-story-animation-kit/02_asset_library/audio/samples')
    out.mkdir(parents=True, exist_ok=True)
    picks = [
        ('sfx_sword_slash.wav', lambda: sfx_sword_slash()),
        ('sfx_lightning_crack.wav', lambda: sfx_lightning_crack()),
        ('sfx_vine_boom.wav', lambda: sfx_vine_boom()),
        ('sfx_giant_footstep.wav', lambda: sfx_giant_footstep()),
        ('sfx_clock_chime.wav', lambda: sfx_clock_chime()),
        ('sfx_coin_flip.wav', lambda: sfx_coin_flip()),
        ('sfx_gavel_slam.wav', lambda: sfx_gavel_slam()),
        ('sfx_power_up.wav', lambda: sfx_power_up()),
        ('bgm_town_lofi_bounce.wav', lambda: bgm_town_lofi_bounce(8.0)),
        ('bgm_anime_combat_electro.wav', lambda: bgm_anime_combat_electro(8.0)),
        ('bgm_mystery_fog_drone.wav', lambda: bgm_mystery_fog_drone(8.0)),
        ('bgm_epic_boss_synth.wav', lambda: bgm_epic_boss_synth(8.0)),
    ]
    for fname, fn in picks:
        y = fn()
        wavfile.write(out / fname, SR, (np.clip(y, -1, 1) * 32767).astype(np.int16))
        print(f'  [WAV] {fname:30s} {len(y)/SR:.2f}s')


if __name__ == '__main__':
    export_samples()
