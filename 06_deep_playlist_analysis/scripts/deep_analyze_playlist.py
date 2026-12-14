#!/usr/bin/env python3
"""
Stage 2 Deep Multi-Parameter Video, Audio, Lighting-Shift, Voice-FX & Script Analyzer (v4.0)
--------------------------------------------------------------------------------------------
Processes:
  1. All Roblox videos in full_roblox_catalog.json -> downloads & archives ALL English scripts.
  2. Runs deep frame-by-frame CV + Lighting Shift + Audio/Voice-FX analysis on target videos
     (prioritizing ALL playlist Roblox videos + top viral videos from every expanded channel)
     PLUS our own Ep 1 & Ep 2 MP4s for an objective Gap Audit.
  3. Generates 4x4 visual contact sheets for top videos of EVERY distinct channel.
  4. Immediately deletes temp .mp4/.wav files after extraction to keep disk usage tiny.
  5. Stops immediately if YouTube returns a bot check or HTTP 429 (never bypasses).
"""
import argparse
import concurrent.futures
import json
import math
import os
import re
import subprocess
import sys
import threading
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw
from scipy import signal as sp_signal
from scipy.io import wavfile

CACHE = Path("/home/antigravity/work_cache/playlist_245")
SUB_DIR = CACHE / "subs"
VID_DIR = CACHE / "videos"
TEL_DIR = CACHE / "telemetry"
OUT_DIR = Path("/home/antigravity/roblox-story-animation-kit/06_deep_playlist_analysis")
SCRIPTS_DIR = OUT_DIR / "scripts_library"
SHEETS_DIR = OUT_DIR / "contact_sheets_all"
for d in (SUB_DIR, VID_DIR, TEL_DIR, SCRIPTS_DIR / "by_channel", SHEETS_DIR):
    d.mkdir(parents=True, exist_ok=True)

BOT_GATE_EVENT = threading.Event()
COOKIES_BROWSER = None


def _cookie_args():
    return ["--cookies-from-browser", COOKIES_BROWSER] if COOKIES_BROWSER else []


def safe_slug(s: str, max_len: int = 42) -> str:
    s = re.sub(r"[^a-zA-Z0-9_-]+", "_", (s or "unknown").strip()).strip("_")
    return (s or "unknown")[:max_len]


def run_cmd(cmd, timeout=120):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        combined = (p.stderr or "") + "\n" + (p.stdout or "")
        if "Sign in to confirm you're not a bot" in combined or "HTTP Error 429" in combined:
            BOT_GATE_EVENT.set()
        return p
    except Exception:
        return None


def download_subtitles(vid: str):
    existing = list(SUB_DIR.glob(f"{vid}*.json3")) + list(SUB_DIR.glob(f"{vid}*.vtt"))
    if existing:
        return existing
    if BOT_GATE_EVENT.is_set():
        return []
    run_cmd([
        "yt-dlp", "--js-runtimes", "node", "--no-warnings", *_cookie_args(), "--skip-download",
        "--write-subs", "--write-auto-subs", "--sub-langs", "en,en-orig",
        "--sub-format", "json3/vtt/best",
        "-o", str(SUB_DIR / f"{vid}.%(ext)s"),
        f"https://www.youtube.com/watch?v={vid}",
    ], timeout=40)
    return list(SUB_DIR.glob(f"{vid}*.json3")) + list(SUB_DIR.glob(f"{vid}*.vtt"))


def parse_subtitles(vid: str):
    words = []
    json3_files = sorted(SUB_DIR.glob(f"{vid}*.json3"))
    if json3_files:
        try:
            data = json.loads(json3_files[0].read_text(errors="ignore"))
            for ev in data.get("events") or []:
                t0 = (ev.get("tStartMs") or 0) / 1000.0
                for s in ev.get("segs") or []:
                    txt = (s.get("utf8") or "").replace("\n", " ").strip()
                    if not txt:
                        continue
                    off = (s.get("tOffsetMs") or 0) / 1000.0
                    for w in txt.split():
                        clean = re.sub(r"\s+", "", w)
                        if clean:
                            words.append((round(t0 + off, 2), clean))
        except Exception:
            pass
    if not words:
        vtt_files = sorted(SUB_DIR.glob(f"{vid}*.vtt"))
        if vtt_files:
            raw = vtt_files[0].read_text(errors="ignore")
            cur_t = 0.0
            seen = set()
            for line in raw.splitlines():
                m = re.match(r"(\d+):(\d+):(\d+\.\d+)\s*-->", line)
                if m:
                    cur_t = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
                    continue
                if "-->" in line or line.startswith(("WEBVTT", "Kind:", "Language:")):
                    continue
                txt = re.sub(r"<[^>]+>", "", line).strip()
                if txt and txt not in seen:
                    seen.add(txt)
                    for w in txt.split():
                        words.append((round(cur_t, 2), w))

    if not words:
        return {
            "has_transcript": False, "word_count": 0, "wpm_overall": 0.0,
            "hook_wpm_15s": 0.0, "hook_text_5s": "", "hook_archetype": "Unknown",
            "dialogue_ratio": 0.0, "has_cta_ending": False,
            "full_text": "", "timestamped_lines": [], "words": [],
        }

    full_text = " ".join(w for _, w in words)
    t_span = max(1.0, words[-1][0] - words[0][0])
    wpm = round(len(words) / (t_span / 60.0), 1)
    hook_15 = [w for t, w in words if t <= 15.0]
    hook_wpm = round(len(hook_15) / (min(15.0, t_span) / 60.0), 1)
    hook_5s = " ".join(w for t, w in words if t <= 6.5)[:240]
    lh = hook_5s.lower()

    if any(k in lh for k in ["in this town", "in this world", "in this city", "in this village", "in a world"]):
        hook_arch = "World-Rule (In This Town/World)"
    elif any(k in lh for k in ["everyone is born", "everyone gets", "every person", "when you turn", "at birth"]):
        hook_arch = "Birth-Trait / System Rule"
    elif any(k in lh for k in ["what if", "imagine", "have you ever", "would you", "?"]):
        hook_arch = "Hypothetical / Question"
    elif any(k in lh for k in ["strongest", "weakest", "level", "rank", "power", "ability", "weapon", "monster", "god", "aura", "domain"]):
        hook_arch = "Power-System / Underdog"
    else:
        hook_arch = "Cold-Open Conflict / Action"

    quote_hits = len(re.findall(r'["“”]|(\bsaid\b|\byelled\b|\basked\b|\bshouted\b|\bwhispered\b|\bscreamed\b)', full_text.lower()))
    dialogue_ratio = round(min(1.0, quote_hits / max(1, len(words) / 25.0)), 3)
    tail = " ".join(w for _, w in words[-30:]).lower()
    has_cta = any(k in tail for k in ["comment", "subscribe", "which one", "would you", "tell me", "part 2", "part two"])

    # Group words into clean ~3.5s timestamped script lines
    ts_lines = []
    cur_start, buf = words[0][0], []
    for t, w in words:
        if t - cur_start >= 3.5 and buf:
            ts_lines.append({"t": round(cur_start, 2), "text": " ".join(buf)})
            cur_start, buf = t, [w]
        else:
            buf.append(w)
    if buf:
        ts_lines.append({"t": round(cur_start, 2), "text": " ".join(buf)})

    return {
        "has_transcript": True,
        "word_count": len(words),
        "wpm_overall": wpm,
        "hook_wpm_15s": hook_wpm,
        "hook_text_5s": hook_5s,
        "hook_archetype": hook_arch,
        "dialogue_ratio": dialogue_ratio,
        "has_cta_ending": has_cta,
        "full_text": full_text,
        "timestamped_lines": ts_lines,
        "words": words,
    }


def download_compact_mp4(vid: str, duration_s: float):
    if BOT_GATE_EVENT.is_set():
        return None
    mp4 = VID_DIR / f"{vid}.mp4"
    if mp4.exists() and mp4.stat().st_size > 15000:
        return mp4
    fmt = "bestvideo[height<=360][ext=mp4]+bestaudio[ext=m4a]/best[height<=360][ext=mp4]/best[height<=480]/best"
    cmd = [
        "yt-dlp", "--js-runtimes", "node", "--no-warnings", *_cookie_args(),
        "-f", fmt, "--merge-output-format", "mp4",
        "-o", str(mp4),
    ]
    if duration_s and duration_s > 245:
        cmd.extend(["--download-sections", "*0:00-4:00"])
    cmd.append(f"https://www.youtube.com/watch?v={vid}")
    run_cmd(cmd, timeout=140)
    if mp4.exists() and mp4.stat().st_size > 15000:
        return mp4
    return None


def analyze_audio_deep(mp4_path: Path, vid: str):
    wav_path = VID_DIR / f"{vid}.wav"
    res = {
        "lufs_integrated": None, "lra_lu": None, "true_peak_dbtp": None,
        "rms_db_mean": None, "dynamic_range_db": None,
        "silence_ratio_pct": None, "dead_silence_drops_count": 0,
        "pitch_f0_mean_hz": None, "pitch_f0_median_hz": None,
        "pitch_f0_std_hz": None, "pitch_f0_range_hz": None,
        "spectral_centroid_hz": None, "spectral_rolloff_hz": None,
        "bass_energy_pct": None, "vocal_band_pct": None, "treble_air_pct": None,
        "sfx_impact_per_min": None, "bgm_presence_ratio": None,
        "voice_archetype": "Unknown", "voice_fx_flags": [],
    }
    eb = run_cmd([
        "ffmpeg", "-nostats", "-i", str(mp4_path),
        "-filter_complex", "ebur128=peak=true", "-f", "null", "-",
    ], timeout=50)
    if eb and eb.stderr:
        mi = re.search(r"Integrated loudness:\s*\n\s*I:\s*([-\d.]+)\s*LUFS", eb.stderr)
        ml = re.search(r"LRA:\s*([-\d.]+)\s*LU", eb.stderr)
        mt = re.search(r"True peak:\s*\n\s*Peak:\s*([-\d.]+)\s*dBFS", eb.stderr)
        if mi: res["lufs_integrated"] = float(mi.group(1))
        if ml: res["lra_lu"] = float(ml.group(1))
        if mt: res["true_peak_dbtp"] = float(mt.group(1))

    run_cmd([
        "ffmpeg", "-y", "-v", "error", "-i", str(mp4_path),
        "-t", "240", "-ac", "1", "-ar", "22050", str(wav_path),
    ], timeout=45)
    if not wav_path.exists():
        return res

    try:
        sr, data = wavfile.read(str(wav_path))
        if data.ndim > 1:
            data = data.mean(axis=1)
        y = data.astype(np.float64) / 32768.0
        dur = len(y) / sr
        if dur < 1.0:
            return res

        hop = int(sr * 0.05)  # 50ms
        nf = len(y) // hop
        frames = y[:nf * hop].reshape(nf, hop)
        rms = np.sqrt(np.mean(frames ** 2, axis=1) + 1e-12)
        rms_db = 20.0 * np.log10(rms + 1e-12)

        res["rms_db_mean"] = round(float(np.mean(rms_db)), 2)
        p95, p10 = np.percentile(rms_db, [95, 10])
        res["dynamic_range_db"] = round(float(p95 - p10), 2)
        res["silence_ratio_pct"] = round(float(np.mean(rms_db < -38.0) * 100.0), 2)
        # BGM bed presence: % of frames above -34 dB
        res["bgm_presence_ratio"] = round(float(np.mean(rms_db > -34.0)), 3)

        # Dead silence twist drops: >= 0.25s (5 frames) below -45 dB preceded and followed by > -22 dB
        silent_mask = rms_db < -45.0
        drops, i = 0, 5
        while i < nf - 5:
            if silent_mask[i]:
                j = i
                while j < nf and silent_mask[j]:
                    j += 1
                if (j - i) >= 5:
                    pre = np.max(rms_db[max(0, i - 10):i])
                    post = np.max(rms_db[j:min(nf, j + 10)])
                    if pre > -24.0 and post > -24.0:
                        drops += 1
                i = j
            else:
                i += 1
        res["dead_silence_drops_count"] = drops

        # SFX impact spikes (> +5.5 dB over local 1.5s median)
        if nf > 35:
            loc_med = sp_signal.medfilt(rms_db, kernel_size=31)
            spikes = (rms_db - loc_med) > 5.5
            impacts, last_i = 0, -10
            for idx in np.where(spikes)[0]:
                if idx - last_i >= 7:
                    impacts += 1
                    last_i = idx
            res["sfx_impact_per_min"] = round(impacts / (dur / 60.0), 1)
        else:
            res["sfx_impact_per_min"] = 0.0

        # Spectral bands (Welch PSD)
        freqs, psd = sp_signal.welch(y, fs=sr, nperseg=2048)
        tot = float(np.sum(psd)) + 1e-12
        bass = float(np.sum(psd[(freqs >= 20) & (freqs < 250)]) / tot) * 100.0
        vocal = float(np.sum(psd[(freqs >= 250) & (freqs < 3500)]) / tot) * 100.0
        treble = float(np.sum(psd[(freqs >= 3500) & (freqs <= 10500)]) / tot) * 100.0
        centroid = float(np.sum(freqs * psd) / tot)
        cum = np.cumsum(psd) / tot
        rolloff = float(freqs[min(len(freqs) - 1, int(np.searchsorted(cum, 0.85)))])
        res["bass_energy_pct"] = round(bass, 1)
        res["vocal_band_pct"] = round(vocal, 1)
        res["treble_air_pct"] = round(treble, 1)
        res["spectral_centroid_hz"] = round(centroid, 1)
        res["spectral_rolloff_hz"] = round(rolloff, 1)

        # F0 voice pitch analysis
        b, a = sp_signal.butter(3, [75 / (sr / 2), 390 / (sr / 2)], btype="band")
        y_bp = sp_signal.filtfilt(b, a, y)
        win, step = int(sr * 0.04), int(sr * 0.12)
        min_lag, max_lag = int(sr / 360), int(sr / 75)
        f0s = []
        active_thr = np.percentile(rms, 45)
        for st in range(0, len(y_bp) - win, step):
            seg = y_bp[st:st + win]
            if np.sqrt(np.mean(seg ** 2)) < active_thr * 0.5:
                continue
            seg = seg - np.mean(seg)
            ac = np.correlate(seg, seg, mode="full")[win - 1:]
            if ac[0] <= 1e-9:
                continue
            ac = ac / ac[0]
            sub = ac[min_lag:max_lag]
            if len(sub) == 0:
                continue
            pi = int(np.argmax(sub))
            if sub[pi] > 0.42:
                f0 = sr / (min_lag + pi)
                if 75 <= f0 <= 350:
                    f0s.append(f0)

        fx_flags = []
        if len(f0s) >= 5:
            arr = np.array(f0s)
            med = float(np.median(arr))
            p10_f0, p90_f0 = np.percentile(arr, [10, 90])
            res["pitch_f0_mean_hz"] = round(float(np.mean(arr)), 1)
            res["pitch_f0_median_hz"] = round(med, 1)
            res["pitch_f0_std_hz"] = round(float(np.std(arr)), 1)
            res["pitch_f0_range_hz"] = round(float(p90_f0 - p10_f0), 1)
            if med < 118:
                res["voice_archetype"] = "Deep Dramatic Male / Boss Narrator"
            elif med < 148:
                res["voice_archetype"] = "Mid-Tone Energetic Male Storyteller"
            elif med < 185:
                res["voice_archetype"] = "Youthful High-Energy Narrator"
            else:
                res["voice_archetype"] = "High-Pitch / Female / Stylized Character"
            if p10_f0 < 98 and bass > 26:
                fx_flags.append("sub_bass_boss_or_demon_voice")
            if p90_f0 > 240:
                fx_flags.append("high_pitch_or_stylized_fx")
            if (p90_f0 - p10_f0) > 85:
                fx_flags.append("multi_character_pitch_shifts")
        if vocal > 74 and treble < 8:
            fx_flags.append("band_limited_radio_or_megaphone")
        if res["true_peak_dbtp"] is not None and res["true_peak_dbtp"] > -0.3:
            fx_flags.append("hot_limiter_or_overdrive_scream")
        if res["dynamic_range_db"] and res["dynamic_range_db"] > 22:
            fx_flags.append("high_contrast_cinematic_dynamics")
        if drops >= 1:
            fx_flags.append("dead_silence_twist_drop")
        res["voice_fx_flags"] = fx_flags
    except Exception:
        pass
    finally:
        wav_path.unlink(missing_ok=True)
    return res


def rgb_hex(rgb):
    return "#{:02X}{:02X}{:02X}".format(int(rgb[0]), int(rgb[1]), int(rgb[2]))


def save_contact_sheet(frames_with_ts, out_path: Path, title_text: str):
    if not frames_with_ts:
        return
    cols, rows = 4, 4
    n = cols * rows
    if len(frames_with_ts) > n:
        idxs = np.linspace(0, len(frames_with_ts) - 1, n).astype(int)
        chosen = [frames_with_ts[i] for i in idxs]
    else:
        chosen = frames_with_ts
    h0, w0 = chosen[0][1].shape[:2]
    aspect = w0 / max(1, h0)
    cell_h = 340 if aspect < 1 else 216
    cell_w = int(cell_h * aspect)
    header_h = 42
    canvas = Image.new("RGB", (cols * cell_w, header_h + rows * cell_h), (16, 18, 24))
    draw = ImageDraw.Draw(canvas)
    draw.text((12, 12), title_text[:120], fill=(245, 245, 255))
    for idx, (ts, bgr) in enumerate(chosen[:n]):
        r, c = divmod(idx, cols)
        im = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)).resize((cell_w, cell_h), Image.Resampling.LANCZOS)
        x, y = c * cell_w, header_h + r * cell_h
        canvas.paste(im, (x, y))
        draw.rectangle([x + 4, y + 4, x + 78, y + 24], fill=(0, 0, 0))
        draw.text((x + 8, y + 7), f"{ts:05.1f}s", fill=(255, 230, 80))
    canvas.save(out_path, quality=88)


def classify_lighting_shift(dluma, dwarm, dsat, dbloom, context_text: str) -> str:
    ctx = (context_text or "").lower()
    if dbloom >= 9.0 or any(k in ctx for k in ["explode", "flash", "lightning", "strike", "power", "aura", "awaken", "domain", "glow", "sun"]):
        if dluma > 10 or dbloom >= 9.0:
            return "power_aura_or_impact_flash"
    if dluma <= -20 and any(k in ctx for k in ["night", "dark", "shadow", "monster", "die", "kill", "fear", "evil", "betray", "secret", "horror", "demon"]):
        return "dark_reveal_betrayal_or_horror"
    if dluma <= -22:
        return "day_to_night_or_interior_drop"
    if dluma >= 22:
        return "bright_exterior_or_reveal_lift"
    if abs(dwarm) >= 18:
        if dwarm > 0:
            return "warm_sunset_fire_or_flashback_shift"
        return "cold_blue_tension_or_night_shift"
    if abs(dsat) >= 26:
        return "vivid_vfx_or_emotional_grade_shift"
    return "scene_lighting_cut"


def analyze_video_cv_deep(mp4_path: Path, vid: str, transcript_words: list, save_sheet_path: Path = None, title_text: str = ""):
    cap = cv2.VideoCapture(str(mp4_path))
    if not cap.isOpened():
        return None
    src_fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    analyzed_dur = total_frames / max(1.0, src_fps)
    sample_fps = 5.0 if analyzed_dur <= 190 else 2.5
    stride = max(1, int(round(src_fps / sample_fps)))
    actual_sfps = src_fps / stride

    prev_hist, prev_gray = None, None
    hist_diffs, frame_diffs = [], []
    timeline = []  # (ts, luma, warm, sat, bloom, shadow)
    luma_l, luma_std_l, contrast_l, sat_l, sat_p90_l, colorf_l, warm_l = [], [], [], [], [], [], []
    shadow_clip_l, deep_shadow_l, bloom_l = [], [], []
    sharp_l, edge_l, hf_tex_l, bokeh_l, center_sal_l = [], [], [], [], []
    motion_l, hook_motion_l, pan_l, zoom_l, shake_l = [], [], [], [], []
    cap_bands = {"top": [], "middle": [], "lower_third": [], "bottom": []}
    color_samples, sheet_frames = [], []
    prev_pan_vec = None

    fidx, sampled = 0, 0
    sheet_stride = max(1, int((total_frames / stride) / 16))

    while True:
        if not cap.grab():
            break
        if fidx % stride == 0:
            ok, frame = cap.retrieve()
            if not ok or frame is None:
                fidx += 1
                continue
            ts = fidx / max(1.0, src_fps)
            if save_sheet_path and (sampled % sheet_stride == 0) and len(sheet_frames) < 20:
                sheet_frames.append((ts, frame.copy()))

            if w > h:
                sw, sh = 180, max(64, int(180 * h / max(1, w)))
            else:
                sh, sw = 180, max(64, int(180 * w / max(1, h)))
            small = cv2.resize(frame, (sw, sh))
            hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
            gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)

            hist = cv2.calcHist([hsv], [0, 1], None, [16, 8], [0, 180, 0, 256])
            cv2.normalize(hist, hist)
            if prev_hist is not None:
                corr = cv2.compareHist(prev_hist, hist, cv2.HISTCMP_CORREL)
                bhatt = cv2.compareHist(prev_hist, hist, cv2.HISTCMP_BHATTACHARYYA)
                fdiff = float(np.mean(np.abs(gray.astype(np.float32) - prev_gray.astype(np.float32))))
                hist_diffs.append((ts, float(bhatt), float(1.0 - corr), fdiff))
                frame_diffs.append(fdiff)

                if sampled % 2 == 0:
                    flow = cv2.calcOpticalFlowFarneback(prev_gray, gray, None, 0.5, 2, 9, 2, 5, 1.1, 0)
                    fx, fy = flow[..., 0], flow[..., 1]
                    mag = np.sqrt(fx ** 2 + fy ** 2)
                    m_val = float(np.mean(mag))
                    motion_l.append(m_val)
                    if ts <= 3.2:
                        hook_motion_l.append(m_val)
                    px, py = float(np.median(fx)), float(np.median(fy))
                    pan_l.append(math.hypot(px, py))
                    if prev_pan_vec is not None:
                        shake_l.append(math.hypot(px - prev_pan_vec[0], py - prev_pan_vec[1]))
                    prev_pan_vec = (px, py)
                    yy, xx = np.mgrid[0:sh, 0:sw]
                    dx = (xx - sw / 2.0) / max(1.0, sw / 2.0)
                    dy = (yy - sh / 2.0) / max(1.0, sh / 2.0)
                    zoom_l.append(abs(float(np.mean(fx * dx + fy * dy))))
            prev_hist, prev_gray = hist, gray

            # Lighting, color & texture detail every 2nd sample (2.5 Hz)
            if sampled % 2 == 0:
                bf = small[:, :, 0].astype(np.float32)
                gf = small[:, :, 1].astype(np.float32)
                rf = small[:, :, 2].astype(np.float32)
                luma = 0.299 * rf + 0.587 * gf + 0.114 * bf
                lm = float(np.mean(luma))
                luma_l.append(lm)
                luma_std_l.append(float(np.std(luma)))
                p5, p95 = np.percentile(luma, [5, 95])
                contrast_l.append(float(p95 - p5))
                sat_ch = hsv[:, :, 1].astype(np.float32)
                sm = float(np.mean(sat_ch))
                sat_l.append(sm)
                sat_p90_l.append(float(np.percentile(sat_ch, 90)))
                sc = float(np.mean(luma < 20) * 100.0)
                ds = float(np.mean(luma < 50) * 100.0)
                bl = float(np.mean(luma > 235) * 100.0)
                shadow_clip_l.append(sc)
                deep_shadow_l.append(ds)
                bloom_l.append(bl)
                wm = float(np.mean(rf - bf))
                warm_l.append(wm)
                timeline.append((round(ts, 2), lm, wm, sm, bl, ds))

                # Hasler-Susstrunk colorfulness
                rg = rf - gf
                yb = 0.5 * (rf + gf) - bf
                cf = math.sqrt(float(np.std(rg) ** 2 + np.std(yb) ** 2)) + 0.3 * math.sqrt(float(np.mean(rg) ** 2 + np.mean(yb) ** 2))
                colorf_l.append(cf)

                # Sharpness, edges, FFT texture detail & bokeh (center vs perimeter sharpness)
                lap = cv2.Laplacian(gray, cv2.CV_32F)
                lap_var = float(np.var(lap))
                sharp_l.append(lap_var)
                edges = cv2.Canny(gray, 80, 180)
                edge_l.append(float(np.mean(edges > 0)))

                cy0, cy1 = int(sh * 0.25), int(sh * 0.75)
                cx0, cx1 = int(sw * 0.25), int(sw * 0.75)
                c_lap = float(np.var(lap[cy0:cy1, cx0:cx1]))
                mask = np.ones_like(lap, dtype=bool)
                mask[cy0:cy1, cx0:cx1] = False
                p_lap = float(np.var(lap[mask])) + 1e-3
                bokeh_l.append(min(8.0, c_lap / p_lap))

                c_edge = float(np.mean(edges[cy0:cy1, cx0:cx1] > 0))
                center_sal_l.append(c_edge / max(0.001, float(np.mean(edges > 0))))

                # High-frequency texture energy (2D FFT)
                if sampled % 6 == 0:
                    f2 = np.fft.fftshift(np.fft.fft2(gray.astype(np.float32) - lm))
                    mag2 = np.abs(f2) ** 2
                    yy, xx = np.mgrid[0:sh, 0:sw]
                    rr = np.sqrt((yy - sh / 2) ** 2 + (xx - sw / 2) ** 2)
                    rmax = min(sh, sw) / 2.0
                    hf = float(np.sum(mag2[rr > rmax * 0.30]) / (np.sum(mag2) + 1e-9))
                    hf_tex_l.append(hf)
                    # Sample pixels for dominant palette
                    rgb_s = cv2.cvtColor(cv2.resize(small, (32, 32)), cv2.COLOR_BGR2RGB).reshape(-1, 3)
                    color_samples.append(rgb_s)

                # Caption zone detection (high-contrast bright text strokes by vertical band)
                bright = (luma > 210) & (edges > 0)
                cap_bands["top"].append(float(np.mean(bright[0:int(sh * 0.25), :])))
                cap_bands["middle"].append(float(np.mean(bright[int(sh * 0.25):int(sh * 0.55), :])))
                cap_bands["lower_third"].append(float(np.mean(bright[int(sh * 0.55):int(sh * 0.80), :])))
                cap_bands["bottom"].append(float(np.mean(bright[int(sh * 0.80):, :])))

            sampled += 1
        fidx += 1
    cap.release()

    if not luma_l:
        return None

    if save_sheet_path and sheet_frames:
        save_contact_sheet(sheet_frames, save_sheet_path, title_text)

    # Shot cut detection (adaptive threshold combining Bhattacharyya + frame diff)
    cuts = []
    last_cut = -1.0
    for ts, bhatt, inv_corr, fdiff in hist_diffs:
        if (bhatt > 0.34 and fdiff > 11.0) or (bhatt > 0.44) or (inv_corr > 0.55 and fdiff > 15.0):
            if ts - last_cut >= 0.40:
                cuts.append(round(ts, 2))
                last_cut = ts

    boundaries = [0.0] + cuts + [round(analyzed_dur, 2)]
    shot_lens = [max(0.25, boundaries[i + 1] - boundaries[i]) for i in range(len(boundaries) - 1)]
    cuts_per_min = round(len(cuts) / max(0.05, analyzed_dur / 60.0), 2)

    # Lighting shift detection along 2.5 Hz timeline
    lighting_shifts = []
    last_shift_t = -2.0
    for i in range(1, len(timeline)):
        t1, l1, w1, s1, b1, ds1 = timeline[i - 1]
        t2, l2, w2, s2, b2, ds2 = timeline[i]
        dl, dw, dsat, dbl = l2 - l1, w2 - w1, s2 - s1, b2 - b1
        if (abs(dl) >= 22.0 or abs(dw) >= 18.0 or abs(dsat) >= 28.0 or dbl >= 10.0) and (t2 - last_shift_t >= 1.2):
            ctx = " ".join(wd for tw, wd in transcript_words if abs(tw - t2) <= 2.2)[:140]
            occ = classify_lighting_shift(dl, dw, dsat, dbl, ctx)
            lighting_shifts.append({
                "t": t2,
                "delta_luma": round(dl, 1),
                "delta_warmth": round(dw, 1),
                "delta_sat": round(dsat, 1),
                "delta_bloom_pct": round(dbl, 1),
                "luma_after": round(l2, 1),
                "occasion": occ,
                "context": ctx,
            })
            last_shift_t = t2

    # Dominant 4-color palette via k-means
    palette = []
    if color_samples:
        pix = np.vstack(color_samples).astype(np.float32)
        if len(pix) > 2500:
            pix = pix[np.linspace(0, len(pix) - 1, 2500).astype(int)]
        _, labels, centers = cv2.kmeans(pix, 4, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 12, 1.0), 3, cv2.KMEANS_PP_CENTERS)
        counts = Counter(labels.flatten())
        palette = [rgb_hex(centers[k]) for k, _ in counts.most_common(4)]

    band_means = {k: float(np.mean(v)) for k, v in cap_bands.items()}
    best_band = max(band_means, key=band_means.get)
    band_y_map = {"top": 0.14, "middle": 0.42, "lower_third": 0.68, "bottom": 0.88}

    return {
        "analyzed_dur_s": round(analyzed_dur, 2),
        "shot_count": len(shot_lens),
        "cuts_count": len(cuts),
        "cuts_per_min": cuts_per_min,
        "avg_shot_len_s": round(float(np.mean(shot_lens)), 2),
        "median_shot_len_s": round(float(np.median(shot_lens)), 2),
        "p10_shot_len_s": round(float(np.percentile(shot_lens, 10)), 2),
        "p90_shot_len_s": round(float(np.percentile(shot_lens, 90)), 2),
        "first_cut_s": cuts[0] if cuts else round(analyzed_dur, 2),
        "cuts_first_5s": sum(1 for c in cuts if c <= 5.0),
        "cuts_first_15s": sum(1 for c in cuts if c <= 15.0),
        "hook_motion_0_3s": round(float(np.mean(hook_motion_l)), 3) if hook_motion_l else 0.0,
        "motion_mean_px": round(float(np.mean(motion_l)), 3) if motion_l else 0.0,
        "motion_p90_px": round(float(np.percentile(motion_l, 90)), 3) if motion_l else 0.0,
        "pan_speed_px": round(float(np.mean(pan_l)), 3) if pan_l else 0.0,
        "zoom_dolly_mean": round(float(np.mean(zoom_l)), 3) if zoom_l else 0.0,
        "zoom_dolly_p90": round(float(np.percentile(zoom_l, 90)), 3) if zoom_l else 0.0,
        "camera_shake_index": round(float(np.mean(shake_l)), 3) if shake_l else 0.0,
        "static_frame_ratio": round(float(np.mean(np.array(frame_diffs) < 1.2)), 3) if frame_diffs else 0.0,
        "luma_mean": round(float(np.mean(luma_l)), 1),
        "luma_std": round(float(np.mean(luma_std_l)), 1),
        "contrast_p95_p5": round(float(np.mean(contrast_l)), 1),
        "shadow_clip_pct": round(float(np.mean(shadow_clip_l)), 2),
        "deep_shadow_pct": round(float(np.mean(deep_shadow_l)), 2),
        "highlight_bloom_pct": round(float(np.mean(bloom_l)), 2),
        "saturation_mean": round(float(np.mean(sat_l)), 1),
        "saturation_p90": round(float(np.mean(sat_p90_l)), 1),
        "colorfulness_hasler": round(float(np.mean(colorf_l)), 1),
        "warmth_rb": round(float(np.mean(warm_l)), 1),
        "dominant_palette_hex": palette,
        "laplacian_sharpness_mean": round(float(np.mean(sharp_l)), 1),
        "edge_density_canny": round(float(np.mean(edge_l)), 4),
        "high_freq_texture_energy": round(float(np.mean(hf_tex_l)), 4) if hf_tex_l else 0.0,
        "depth_blur_bokeh_index": round(float(np.mean(bokeh_l)), 3),
        "center_salience_ratio": round(float(np.mean(center_sal_l)), 3),
        "caption_zone_y_band": best_band,
        "caption_y_norm": band_y_map[best_band],
        "lighting_shifts_count": len(lighting_shifts),
        "lighting_shifts_per_min": round(len(lighting_shifts) / max(0.05, analyzed_dur / 60.0), 2),
        "lighting_shifts": lighting_shifts[:20],
    }


def save_script_file(meta: dict, sub_info: dict):
    if not sub_info.get("has_transcript"):
        return
    ch_slug = safe_slug(meta.get("channel") or "unknown", 32)
    ch_dir = SCRIPTS_DIR / "by_channel" / ch_slug
    ch_dir.mkdir(parents=True, exist_ok=True)
    fname = f"{meta['id']}_{safe_slug(meta.get('title', ''), 48)}.txt"
    lines = [
        f"# TITLE: {meta.get('title')}",
        f"# CHANNEL: {meta.get('channel')} ({meta.get('uploader_id')})",
        f"# VIDEO_ID: {meta.get('id')} | URL: https://www.youtube.com/watch?v={meta.get('id')}",
        f"# VIEWS: {meta.get('view_count', 0):,} | LIKES: {meta.get('like_count', 0):,} | DURATION: {meta.get('duration_s')}s | FPS: {meta.get('fps')}",
        f"# HOOK_ARCHETYPE: {sub_info['hook_archetype']} | WORDS: {sub_info['word_count']} | WPM: {sub_info['wpm_overall']} (Hook 15s: {sub_info['hook_wpm_15s']})",
        "",
        "## TIMESTAMPED SCRIPT",
    ]
    for seg in sub_info.get("timestamped_lines") or []:
        lines.append(f"[{seg['t']:06.2f}s] {seg['text']}")
    lines.append("\n## CLEAN PLAIN TEXT (FOR REMIXING)\n")
    lines.append(sub_info["full_text"])
    (ch_dir / fname).write_text("\n".join(lines) + "\n")


def process_one_video(meta: dict, need_cv: bool, need_sheet: bool):
    vid = meta["id"]
    cache_file = TEL_DIR / f"{vid}.json"
    if cache_file.exists() and cache_file.stat().st_size > 200:
        try:
            d = json.loads(cache_file.read_text())
            if (not need_cv) or d.get("cv_ok"):
                return d
        except Exception:
            pass

    download_subtitles(vid)
    sub_info = parse_subtitles(vid)
    save_script_file(meta, sub_info)

    rec = dict(meta)
    rec["transcript"] = {k: v for k, v in sub_info.items() if k not in ("words",)}
    rec["cv_ok"] = False

    if need_cv and not BOT_GATE_EVENT.is_set():
        mp4 = download_compact_mp4(vid, meta.get("duration_s", 160))
        if mp4 and mp4.exists():
            try:
                sheet_path = None
                if need_sheet:
                    ch_s = safe_slug(meta.get("channel") or "ch", 22)
                    sheet_path = SHEETS_DIR / f"{ch_s}__{vid}.jpg"
                title_txt = f"{meta.get('channel')} | {meta.get('title')} | {meta.get('view_count',0):,} views | {meta.get('fps')}fps"
                cv_res = analyze_video_cv_deep(mp4, vid, sub_info.get("words") or [], save_sheet_path=sheet_path, title_text=title_txt)
                aud_res = analyze_audio_deep(mp4, vid)
                if cv_res:
                    rec["cv"] = cv_res
                    rec["audio"] = aud_res
                    rec["cv_ok"] = True
                    if sheet_path and sheet_path.exists():
                        rec["contact_sheet"] = str(sheet_path.relative_to(OUT_DIR))
            finally:
                mp4.unlink(missing_ok=True)

    cache_file.write_text(json.dumps(rec, indent=2))
    return rec


def analyze_our_local_videos():
    ours = [
        ("our_ep1_gravity_optional", "/home/antigravity/work_cache/ep1/in_this_town_ep1.mp4", 42.0),
        ("our_ep2_feelings_permit", "/home/antigravity/work_cache/ep2/in_this_town_ep2.mp4", 72.0),
    ]
    out = []
    for name, path_str, dur in ours:
        p = Path(path_str)
        if not p.exists():
            continue
        cv_res = analyze_video_cv_deep(p, name, [], save_sheet_path=None)
        aud_res = analyze_audio_deep(p, name)
        out.append({"id": name, "path": path_str, "duration_s": dur, "fps": 24.0, "width": 1080, "height": 1920, "cv": cv_res, "audio": aud_res})
    (OUT_DIR / "gap_audit_our_videos" / "our_videos_telemetry.json").write_text(json.dumps(out, indent=2))
    print(f"[GAP AUDIT] Analyzed {len(out)} of our local rendered MP4s.")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-cv", type=int, default=140, help="Max videos to run full MP4 CV+Audio analysis on")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--subs-only", action="store_true")
    ap.add_argument("--cookies-from-browser", default=None, help="Browser name for local PC runs (e.g. chrome, edge, firefox)")
    args = ap.parse_args()
    global COOKIES_BROWSER
    COOKIES_BROWSER = args.cookies_from_browser

    cat_path = OUT_DIR / "full_roblox_catalog.json"
    if not cat_path.exists():
        print("Missing", cat_path)
        sys.exit(1)
    catalog = json.loads(cat_path.read_text())

    # 1. Analyze our own two videos first for Gap Audit
    analyze_our_local_videos()

    # 2. Choose which videos get full MP4 CV+Audio + contact sheets:
    #    - Top 3 videos of EVERY unique channel (top 1 gets a contact sheet)
    #    - Then remaining playlist Roblox videos sorted by views, then top expansion videos up to --max-cv
    by_ch = defaultdict(list)
    for m in catalog:
        by_ch[m.get("channel") or "Unknown"].append(m)

    cv_ids = set()
    sheet_ids = set()
    # Every channel gets at least top 1 sheet + top 3 CV
    for ch, vids in sorted(by_ch.items(), key=lambda kv: -max(v.get("view_count", 0) for v in kv[1])):
        vids_sorted = sorted(vids, key=lambda x: -x.get("view_count", 0))
        if vids_sorted:
            sheet_ids.add(vids_sorted[0]["id"])
        for v in vids_sorted[:3]:
            if len(cv_ids) < args.max_cv:
                cv_ids.add(v["id"])

    # Fill remaining CV quota with playlist videos first (sorted by views), then expansion videos
    for v in sorted(catalog, key=lambda x: (0 if x.get("source") == "playlist" else 1, -x.get("view_count", 0))):
        if len(cv_ids) >= args.max_cv:
            break
        cv_ids.add(v["id"])

    if args.subs_only:
        cv_ids.clear()

    print(f"[ANALYZE] Catalog={len(catalog)} videos | CV+Audio targets={len(cv_ids)} | Contact sheets={len(sheet_ids)}")
    results = []
    # Run CV targets first so we have rich CV telemetry even if rate-limited later
    ordered = sorted(catalog, key=lambda x: (0 if x["id"] in cv_ids else 1, -x.get("view_count", 0)))

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(process_one_video, m, m["id"] in cv_ids, m["id"] in sheet_ids) for m in ordered]
        for i, fut in enumerate(concurrent.futures.as_completed(futs), 1):
            r = fut.result()
            if r:
                results.append(r)
            if i % 20 == 0 or i == len(ordered):
                cv_done = sum(1 for x in results if x.get("cv_ok"))
                sub_done = sum(1 for x in results if (x.get("transcript") or {}).get("has_transcript"))
                print(f"  progress: {i}/{len(ordered)} | cv_ok={cv_done} | scripts={sub_done} | bot_gate={BOT_GATE_EVENT.is_set()}", flush=True)

    # Save master telemetry & scripts archive
    results.sort(key=lambda x: -x.get("view_count", 0))
    (OUT_DIR / "master_playlist_telemetry.json").write_text(json.dumps(results, indent=2))

    scripts_master = []
    for r in results:
        tr = r.get("transcript") or {}
        if tr.get("has_transcript"):
            scripts_master.append({
                "id": r["id"],
                "title": r["title"],
                "channel": r["channel"],
                "source": r.get("source"),
                "view_count": r.get("view_count"),
                "duration_s": r.get("duration_s"),
                "hook_archetype": tr.get("hook_archetype"),
                "word_count": tr.get("word_count"),
                "wpm_overall": tr.get("wpm_overall"),
                "hook_wpm_15s": tr.get("hook_wpm_15s"),
                "hook_text_5s": tr.get("hook_text_5s"),
                "full_text": tr.get("full_text"),
            })
    (SCRIPTS_DIR / "all_scripts_master.json").write_text(json.dumps(scripts_master, indent=2))
    print(f"FINISHED! Master telemetry={len(results)} | CV analyzed={sum(1 for x in results if x.get('cv_ok'))} | Scripts saved={len(scripts_master)} | BotGate={BOT_GATE_EVENT.is_set()}")


if __name__ == "__main__":
    main()
