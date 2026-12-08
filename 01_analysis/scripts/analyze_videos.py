#!/usr/bin/env python3
"""Frame-by-frame CV, acoustic, subtitle/script, and contact-sheet analyzer for all 96 videos."""
import concurrent.futures
import json
import math
import os
import re
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import signal as sp_signal
from scipy.io import wavfile

ROOT = Path('/home/antigravity/roblox-story-animation-kit/01_analysis')
CATALOG_PATH = ROOT / 'video_catalog_96.json'
TELEMETRY_PATH = ROOT / 'frame_telemetry_96.json'
SHEETS_DIR = ROOT / 'contact_sheets'
CACHE = Path('/home/antigravity/work_cache')
VID_DIR = CACHE / 'videos'
SUB_DIR = CACHE / 'subs'
RES_DIR = CACHE / 'results'
for d in (SHEETS_DIR, VID_DIR, SUB_DIR, RES_DIR):
    d.mkdir(parents=True, exist_ok=True)


def run_cmd(cmd, timeout=180):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except Exception as e:
        return None


COOKIES_BROWSER = None


def _cookie_args():
    return ['--cookies-from-browser', COOKIES_BROWSER] if COOKIES_BROWSER else []


def download_video_and_subs(vid, is_longform=False):
    """Download compact video (<=360p for fast accurate CV + audio) and auto/manual English subtitles."""
    mp4_path = VID_DIR / f'{vid}.mp4'
    sub_files = list(SUB_DIR.glob(f'{vid}*.json3')) + list(SUB_DIR.glob(f'{vid}*.vtt'))
    if not sub_files:
        run_cmd([
            'yt-dlp', '--js-runtimes', 'node', '--no-warnings', *_cookie_args(), '--skip-download',
            '--write-subs', '--write-auto-subs', '--sub-langs', 'en,en-orig',
            '--sub-format', 'json3/vtt/best',
            '-o', str(SUB_DIR / f'{vid}.%(ext)s'),
            f'https://www.youtube.com/watch?v={vid}',
        ], timeout=45)

    if not mp4_path.exists() or mp4_path.stat().st_size < 10000:
        fmt = 'bestvideo[height<=360][ext=mp4]+bestaudio[ext=m4a]/best[height<=360][ext=mp4]/best[height<=480]/best'
        cmd = [
            'yt-dlp', '--js-runtimes', 'node', '--no-warnings', *_cookie_args(),
            '-f', fmt, '--merge-output-format', 'mp4',
            '-o', str(mp4_path),
        ]
        if is_longform:
            cmd.extend(['--download-sections', '*0:00-4:00'])
        cmd.append(f'https://www.youtube.com/watch?v={vid}')
        run_cmd(cmd, timeout=180)
        if not mp4_path.exists() or mp4_path.stat().st_size < 10000:
            run_cmd([
                'yt-dlp', '--js-runtimes', 'node', '--no-warnings', *_cookie_args(),
                '-f', 'worst[ext=mp4]/best[height<=360]/worst',
                '-o', str(mp4_path),
                f'https://www.youtube.com/watch?v={vid}',
            ], timeout=180)

    return mp4_path if (mp4_path.exists() and mp4_path.stat().st_size > 10000) else None


def parse_subtitles(vid):
    """Parse json3 or vtt subtitles into full transcript, word count, WPM, hook text, dialogue ratio."""
    json3_files = sorted(SUB_DIR.glob(f'{vid}*.json3'))
    words = []
    if json3_files:
        try:
            data = json.loads(json3_files[0].read_text(errors='ignore'))
            for ev in data.get('events') or []:
                t0 = (ev.get('tStartMs') or 0) / 1000.0
                segs = ev.get('segs') or []
                for s in segs:
                    txt = (s.get('utf8') or '').replace('\n', ' ').strip()
                    if not txt or txt == ' ':
                        continue
                    off = (s.get('tOffsetMs') or 0) / 1000.0
                    for w in txt.split():
                        clean = re.sub(r'\s+', '', w)
                        if clean:
                            words.append((t0 + off, clean))
        except Exception:
            pass
    if not words:
        vtt_files = sorted(SUB_DIR.glob(f'{vid}*.vtt'))
        if vtt_files:
            raw = vtt_files[0].read_text(errors='ignore')
            cur_t = 0.0
            seen_lines = set()
            for line in raw.splitlines():
                m = re.match(r'(\d+):(\d+):(\d+\.\d+)\s*-->', line)
                if m:
                    cur_t = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
                    continue
                if '-->' in line or line.startswith('WEBVTT') or line.startswith('Kind:') or line.startswith('Language:'):
                    continue
                txt = re.sub(r'<[^>]+>', '', line).strip()
                if txt and txt not in seen_lines:
                    seen_lines.add(txt)
                    for w in txt.split():
                        words.append((cur_t, w))

    if not words:
        return {
            'has_transcript': False, 'word_count': 0, 'wpm': 0.0, 'hook_wpm_15s': 0.0,
            'hook_text_5s': '', 'hook_archetype': 'Unknown', 'dialogue_ratio': 0.0,
            'has_cta_ending': False, 'transcript_preview': '',
        }

    full_text = ' '.join(w for _, w in words)
    t_span = max(1.0, words[-1][0] - words[0][0])
    wpm = round(len(words) / (t_span / 60.0), 1)
    hook_words_15 = [w for t, w in words if t <= 15.0]
    hook_wpm = round(len(hook_words_15) / (min(15.0, t_span) / 60.0), 1)
    hook_5s = ' '.join(w for t, w in words if t <= 6.5)[:220]
    lower_hook = hook_5s.lower()

    if any(k in lower_hook for k in ['in this town', 'in this world', 'in this city', 'in this village', 'in a world']):
        hook_arch = 'World-Rule ("In This Town/World")'
    elif any(k in lower_hook for k in ['everyone is born', 'everyone gets', 'every person', 'when you turn', 'at birth']):
        hook_arch = 'Birth-Trait / Rule Hook'
    elif any(k in lower_hook for k in ['what if', 'imagine', 'have you ever', '?']):
        hook_arch = 'Hypothetical / Question Hook'
    elif any(k in lower_hook for k in ['strongest', 'weakest', 'level', 'rank', 'power', 'ability', 'weapon', 'spirit', 'dragon', 'aura']):
        hook_arch = 'Power-System / Underdog Hook'
    else:
        hook_arch = 'Action / Conflict Cold Open'

    quote_hits = len(re.findall(r'["“”]|(\bsaid\b|\byelled\b|\basked\b|\bshouted\b|\bwhispered\b)', full_text.lower()))
    dialogue_ratio = round(min(1.0, quote_hits / max(1, len(words) / 25.0)), 3)
    tail = ' '.join(w for _, w in words[-30:]).lower()
    has_cta = any(k in tail for k in ['comment', 'subscribe', 'which one', 'would you', 'tell me', 'like and', 'part 2', 'part two'])

    return {
        'has_transcript': True,
        'word_count': len(words),
        'wpm': wpm,
        'hook_wpm_15s': hook_wpm,
        'hook_text_5s': hook_5s,
        'hook_archetype': hook_arch,
        'dialogue_ratio': dialogue_ratio,
        'has_cta_ending': has_cta,
        'transcript_preview': full_text[:450],
    }


def analyze_audio(mp4_path, vid):
    """Extract 22050 Hz mono WAV + EBU R128 loudness + F0 pitch + spectral + SFX impact rate."""
    wav_path = VID_DIR / f'{vid}.wav'
    res = {
        'lufs_integrated': None, 'lra_lu': None, 'true_peak_db': None,
        'rms_db_mean': None, 'dynamic_range_db': None, 'silence_ratio': None,
        'pitch_f0_mean_hz': None, 'pitch_f0_median_hz': None, 'pitch_f0_std_hz': None,
        'spectral_centroid_hz': None, 'spectral_rolloff_hz': None,
        'bass_energy_pct': None, 'vocal_band_pct': None, 'treble_air_pct': None,
        'sfx_impact_per_min': None, 'voice_archetype': 'Unknown',
    }
    # 1. EBU R128 loudness stats via ffmpeg
    eb = run_cmd([
        'ffmpeg', '-nostats', '-i', str(mp4_path),
        '-filter_complex', 'ebur128=peak=true', '-f', 'null', '-',
    ], timeout=60)
    if eb and eb.stderr:
        m_i = re.search(r'Integrated loudness:\s*\n\s*I:\s*([-\d.]+)\s*LUFS', eb.stderr)
        m_lra = re.search(r'LRA:\s*([-\d.]+)\s*LU', eb.stderr)
        m_tp = re.search(r'True peak:\s*\n\s*Peak:\s*([-\d.]+)\s*dBFS', eb.stderr)
        if m_i: res['lufs_integrated'] = float(m_i.group(1))
        if m_lra: res['lra_lu'] = float(m_lra.group(1))
        if m_tp: res['true_peak_db'] = float(m_tp.group(1))

    # 2. Extract 22050 Hz mono WAV (cap at 240s for fast DSP)
    run_cmd([
        'ffmpeg', '-y', '-v', 'error', '-i', str(mp4_path),
        '-t', '240', '-ac', '1', '-ar', '22050', str(wav_path),
    ], timeout=60)
    if not wav_path.exists():
        return res

    try:
        sr, data = wavfile.read(str(wav_path))
        if data.ndim > 1:
            data = data.mean(axis=1)
        y = data.astype(np.float64)
        if np.max(np.abs(y)) > 0:
            y = y / 32768.0
        dur = len(y) / sr
        if dur < 1.0:
            return res

        # Frame-wise RMS (50ms frames)
        hop = int(sr * 0.05)
        n_frames = len(y) // hop
        frames = y[:n_frames * hop].reshape(n_frames, hop)
        rms = np.sqrt(np.mean(frames ** 2, axis=1) + 1e-12)
        rms_db = 20.0 * np.log10(rms + 1e-12)
        res['rms_db_mean'] = round(float(np.mean(rms_db)), 2)
        p95, p10 = np.percentile(rms_db, [95, 10])
        res['dynamic_range_db'] = round(float(p95 - p10), 2)
        res['silence_ratio'] = round(float(np.mean(rms_db < -38.0)), 4)

        # SFX / transient impact spikes (> +6 dB above 1.5s local median)
        if n_frames > 35:
            local_med = sp_signal.medfilt(rms_db, kernel_size=31)
            spikes = (rms_db - local_med) > 5.5
            # count distinct bursts (min 0.35s apart)
            impact_count = 0
            last_idx = -10
            for idx in np.where(spikes)[0]:
                if idx - last_idx >= 7:
                    impact_count += 1
                    last_idx = idx
            res['sfx_impact_per_min'] = round(impact_count / (dur / 60.0), 1)
        else:
            res['sfx_impact_per_min'] = 0.0

        # Spectral bands via Welch PSD
        freqs, psd = sp_signal.welch(y, fs=sr, nperseg=2048)
        total_p = np.sum(psd) + 1e-12
        bass = np.sum(psd[(freqs >= 20) & (freqs < 250)]) / total_p
        vocal = np.sum(psd[(freqs >= 250) & (freqs < 3500)]) / total_p
        treble = np.sum(psd[(freqs >= 3500) & (freqs <= 10500)]) / total_p
        centroid = float(np.sum(freqs * psd) / total_p)
        cum = np.cumsum(psd) / total_p
        rolloff = float(freqs[np.searchsorted(cum, 0.85)])
        res['bass_energy_pct'] = round(float(bass * 100), 1)
        res['vocal_band_pct'] = round(float(vocal * 100), 1)
        res['treble_air_pct'] = round(float(treble * 100), 1)
        res['spectral_centroid_hz'] = round(centroid, 1)
        res['spectral_rolloff_hz'] = round(rolloff, 1)

        # Vocal F0 estimation via bandpass (75-380 Hz) + autocorrelation on active voiced frames
        b, a = sp_signal.butter(3, [75 / (sr / 2), 380 / (sr / 2)], btype='band')
        y_bp = sp_signal.filtfilt(b, a, y)
        win = int(sr * 0.04)  # 40ms
        step = int(sr * 0.12)
        min_lag = int(sr / 340)
        max_lag = int(sr / 80)
        f0s = []
        active_thr = np.percentile(rms, 45)
        for st in range(0, len(y_bp) - win, step):
            seg = y_bp[st:st + win]
            if np.sqrt(np.mean(seg ** 2)) < active_thr * 0.5:
                continue
            seg = seg - np.mean(seg)
            ac = np.correlate(seg, seg, mode='full')[win - 1:]
            if ac[0] <= 1e-9:
                continue
            ac = ac / ac[0]
            sub = ac[min_lag:max_lag]
            if len(sub) == 0:
                continue
            peak_i = int(np.argmax(sub))
            if sub[peak_i] > 0.42:
                f0 = sr / (min_lag + peak_i)
                if 80 <= f0 <= 330:
                    f0s.append(f0)
        if len(f0s) >= 5:
            f0_arr = np.array(f0s)
            f0_med = float(np.median(f0_arr))
            res['pitch_f0_mean_hz'] = round(float(np.mean(f0_arr)), 1)
            res['pitch_f0_median_hz'] = round(f0_med, 1)
            res['pitch_f0_std_hz'] = round(float(np.std(f0_arr)), 1)
            if f0_med < 118:
                res['voice_archetype'] = 'Deep Dramatic Male Narrator'
            elif f0_med < 148:
                res['voice_archetype'] = 'Mid-Tone Energetic Male Storyteller'
            elif f0_med < 185:
                res['voice_archetype'] = 'Youthful / High-Energy Protagonist'
            else:
                res['voice_archetype'] = 'High-Pitch / Female / Stylized Voice'
    except Exception:
        pass
    finally:
        if wav_path.exists():
            wav_path.unlink(missing_ok=True)
    return res


def rgb_to_hex(rgb):
    return '#{:02X}{:02X}{:02X}'.format(int(rgb[0]), int(rgb[1]), int(rgb[2]))


def make_contact_sheet(frames_with_ts, out_path, title_text=''):
    """Create a 4x4 high-res timestamped visual contact sheet."""
    if not frames_with_ts:
        return
    cols, rows = 4, 4
    n_slots = cols * rows
    if len(frames_with_ts) > n_slots:
        idxs = np.linspace(0, len(frames_with_ts) - 1, n_slots).astype(int)
        chosen = [frames_with_ts[i] for i in idxs]
    else:
        chosen = frames_with_ts

    h0, w0 = chosen[0][1].shape[:2]
    aspect = w0 / max(1, h0)
    cell_h = 320 if aspect < 1 else 216
    cell_w = int(cell_h * aspect)
    header_h = 44
    sheet = Image.new('RGB', (cols * cell_w, header_h + rows * cell_h), (18, 20, 26))
    draw = ImageDraw.Draw(sheet)
    draw.text((12, 12), title_text[:110], fill=(240, 244, 255))

    for idx, (ts, bgr) in enumerate(chosen[:n_slots]):
        r, c = divmod(idx, cols)
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        im = Image.fromarray(rgb).resize((cell_w, cell_h), Image.Resampling.LANCZOS)
        x, y = c * cell_w, header_h + r * cell_h
        sheet.paste(im, (x, y))
        draw.rectangle([x + 4, y + 4, x + 78, y + 24], fill=(0, 0, 0))
        draw.text((x + 8, y + 7), f'{ts:05.1f}s', fill=(255, 230, 80))

    sheet.save(out_path, quality=88)


def analyze_video_cv(mp4_path, vid, duration_meta, save_sheet=False, title_text=''):
    """Frame-by-frame CV analysis: cuts, shot lengths, color/lighting, motion, edges, caption zone."""
    cap = cv2.VideoCapture(str(mp4_path))
    if not cap.isOpened():
        return None

    src_fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    analyzed_dur = total_frames / max(1.0, src_fps)
    # Sample at 5 fps for shorts (<=185s), 2.5 fps for longform downloaded slice (up to 240s)
    sample_fps = 5.0 if analyzed_dur <= 185 else 2.5
    stride = max(1, int(round(src_fps / sample_fps)))
    actual_sample_fps = src_fps / stride

    prev_hist = None
    prev_gray = None
    hist_diffs = []
    frame_diffs = []
    luma_list, sat_list, contrast_list, colorfulness_list, warm_list = [], [], [], [], []
    shadow_list, highlight_list, edge_list, center_ratio_list = [], [], [], []
    motion_list, pan_list, zoom_list = [], [], []
    cap_band_scores = {'top': [], 'middle': [], 'lower_third': [], 'bottom': []}
    color_samples = []
    sheet_frames = []

    frame_idx = 0
    sampled = 0
    sheet_stride = max(1, int((total_frames / stride) / 16))

    while True:
        ret = cap.grab()
        if not ret:
            break
        if frame_idx % stride == 0:
            ok, frame = cap.retrieve()
            if not ok or frame is None:
                frame_idx += 1
                continue
            ts = frame_idx / max(1.0, src_fps)
            if save_sheet and (sampled % sheet_stride == 0) and len(sheet_frames) < 20:
                sheet_frames.append((ts, frame.copy()))

            # Downscale for fast consistent analysis
            small = cv2.resize(frame, (160, int(160 * h / max(1, w))) if w > h else (int(160 * w / max(1, h)), 160))
            sh, sw = small.shape[:2]
            hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
            gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)

            # HSV Histogram for cut detection
            hist = cv2.calcHist([hsv], [0, 1], None, [16, 8], [0, 180, 0, 256])
            cv2.normalize(hist, hist)
            if prev_hist is not None:
                corr = cv2.compareHist(prev_hist, hist, cv2.HISTCMP_CORREL)
                bhatt = cv2.compareHist(prev_hist, hist, cv2.HISTCMP_BHATTACHARYYA)
                fdiff = float(np.mean(np.abs(gray.astype(np.float32) - prev_gray.astype(np.float32))))
                hist_diffs.append((ts, float(bhatt), float(1.0 - corr), fdiff))
                frame_diffs.append(fdiff)

                # Optical flow magnitude + pan speed + radial zoom/dolly divergence
                if sampled % 2 == 0:
                    flow = cv2.calcOpticalFlowFarneback(prev_gray, gray, None, 0.5, 2, 9, 2, 5, 1.1, 0)
                    fx, fy = flow[..., 0], flow[..., 1]
                    mag = np.sqrt(fx ** 2 + fy ** 2)
                    motion_list.append(float(np.mean(mag)))
                    pan_list.append(math.hypot(float(np.median(fx)), float(np.median(fy))))
                    yy, xx = np.mgrid[0:sh, 0:sw]
                    dx = (xx - sw / 2.0) / max(1.0, sw / 2.0)
                    dy = (yy - sh / 2.0) / max(1.0, sh / 2.0)
                    zoom_list.append(abs(float(np.mean(fx * dx + fy * dy))))

            prev_hist = hist
            prev_gray = gray

            # Lighting & color stats (every 2nd sample)
            if sampled % 2 == 0:
                b_ch, g_ch, r_ch = small[:, :, 0].astype(np.float32), small[:, :, 1].astype(np.float32), small[:, :, 2].astype(np.float32)
                luma = 0.299 * r_ch + 0.587 * g_ch + 0.114 * b_ch
                luma_list.append(float(np.mean(luma)))
                p5, p95 = np.percentile(luma, [5, 95])
                contrast_list.append(float(p95 - p5))
                sat_list.append(float(np.mean(hsv[:, :, 1])))
                shadow_list.append(float(np.mean(luma < 40)))
                highlight_list.append(float(np.mean(luma > 235)))
                warm_list.append(float(np.mean(r_ch - b_ch)))

                # Hasler-Susstrunk Colorfulness
                rg = r_ch - g_ch
                yb = 0.5 * (r_ch + g_ch) - b_ch
                cf = math.sqrt(np.std(rg) ** 2 + np.std(yb) ** 2) + 0.3 * math.sqrt(np.mean(rg) ** 2 + np.mean(yb) ** 2)
                colorfulness_list.append(float(cf))

                # Edges & center concentration
                edges = cv2.Canny(gray, 70, 170)
                ed = float(np.mean(edges > 0))
                edge_list.append(ed)
                cy0, cy1 = sh // 4, 3 * sh // 4
                cx0, cx1 = sw // 4, 3 * sw // 4
                center_ed = float(np.mean(edges[cy0:cy1, cx0:cx1] > 0))
                center_ratio_list.append(center_ed / max(1e-5, ed))

                # Caption band detection (high-edge + bright white/yellow pixel concentration by vertical zone)
                bright_mask = ((luma > 210) & ((hsv[:, :, 1] < 55) | ((hsv[:, :, 0] >= 15) & (hsv[:, :, 0] <= 40) & (hsv[:, :, 1] > 110)))).astype(np.float32)
                text_sig = bright_mask * (edges > 0).astype(np.float32)
                cap_band_scores['top'].append(float(np.mean(text_sig[:int(sh * 0.25), :])))
                cap_band_scores['middle'].append(float(np.mean(text_sig[int(sh * 0.35):int(sh * 0.60), :])))
                cap_band_scores['lower_third'].append(float(np.mean(text_sig[int(sh * 0.60):int(sh * 0.82), :])))
                cap_band_scores['bottom'].append(float(np.mean(text_sig[int(sh * 0.82):, :])))

                # Quantized palette sample
                if sampled % 6 == 0:
                    px = small[::4, ::4, ::-1].reshape(-1, 3)
                    color_samples.append(px)

            sampled += 1
        frame_idx += 1
    cap.release()

    if sampled < 5:
        return None

    # Shot cut detection: combine Bhattacharyya histogram distance + frame pixel diff with minimum shot length 0.4s
    bhatts = np.array([x[1] for x in hist_diffs]) if hist_diffs else np.array([0.0])
    fdiffs = np.array([x[3] for x in hist_diffs]) if hist_diffs else np.array([0.0])
    b_thr = max(0.32, float(np.median(bhatts) + 2.4 * np.std(bhatts)))
    f_thr = max(24.0, float(np.median(fdiffs) + 2.2 * np.std(fdiffs)))

    cuts = [0.0]
    for ts, bhatt, corr_d, fdiff in hist_diffs:
        if (bhatt > b_thr or (bhatt > 0.24 and fdiff > f_thr)) and (ts - cuts[-1] >= 0.40):
            cuts.append(round(ts, 2))
    shot_lengths = [round(cuts[i + 1] - cuts[i], 2) for i in range(len(cuts) - 1)]
    tail_len = round(max(0.2, analyzed_dur - cuts[-1]), 2)
    shot_lengths.append(tail_len)

    n_cuts = len(cuts) - 1
    cpm = round(n_cuts / max(0.1, analyzed_dur / 60.0), 1)
    cuts_3s = sum(1 for c in cuts[1:] if c <= 3.0)
    cuts_10s = sum(1 for c in cuts[1:] if c <= 10.0)
    cuts_30s = sum(1 for c in cuts[1:] if c <= 30.0)

    # Dominant 5 colors (quantize to 24-step buckets & pick distinct peaks)
    dom_hexes = []
    if color_samples:
        all_px = np.vstack(color_samples)
        q = (all_px // 24) * 24 + 12
        keys = (q[:, 0].astype(np.int32) << 16) | (q[:, 1].astype(np.int32) << 8) | q[:, 2].astype(np.int32)
        counts = Counter(keys.tolist()).most_common(40)
        chosen_rgb = []
        for k, _ in counts:
            rgb = ((k >> 16) & 255, (k >> 8) & 255, k & 255)
            if all(sum((a - b) ** 2 for a, b in zip(rgb, c)) > 1600 for c in chosen_rgb):
                chosen_rgb.append(rgb)
                dom_hexes.append(rgb_to_hex(rgb))
                if len(dom_hexes) >= 5:
                    break

    mean_luma = float(np.mean(luma_list))
    mean_sat = float(np.mean(sat_list))
    mean_warm = float(np.mean(warm_list))
    mean_motion = float(np.mean(motion_list)) if motion_list else 0.0
    active_motion_pct = round(float(np.mean(np.array(motion_list) > 0.45) * 100), 1) if motion_list else 0.0

    # Lighting mood classifier
    if mean_luma < 68:
        mood = 'Dark / Night / Horror' if mean_sat < 95 else 'Neon / High-Contrast Night'
    elif mean_luma < 115:
        mood = 'Moody / Storm / Overcast' if mean_warm < 8 else 'Dramatic Dusk / Firelight'
    elif mean_warm > 14:
        mood = 'Warm Golden Hour / Sunset'
    elif mean_sat > 110:
        mood = 'Vibrant Stylized Daylight'
    else:
        mood = 'Clean Bright Daylight (Classic Roblox)'

    # Caption zone detection
    band_means = {k: float(np.mean(v)) for k, v in cap_band_scores.items()}
    best_band = max(band_means, key=band_means.get)
    cap_zone = best_band if band_means[best_band] > 0.008 else 'minimal_or_none'

    if save_sheet and sheet_frames:
        make_contact_sheet(sheet_frames, SHEETS_DIR / f'{vid}_sheet.jpg', title_text)

    return {
        'analyzed_duration_s': round(analyzed_dur, 2),
        'cv_width': w,
        'cv_height': h,
        'cv_fps': round(src_fps, 2),
        'sample_fps': round(actual_sample_fps, 2),
        'total_cuts': n_cuts,
        'cuts_per_min': cpm,
        'mean_shot_len_s': round(float(np.mean(shot_lengths)), 2),
        'median_shot_len_s': round(float(np.median(shot_lengths)), 2),
        'min_shot_len_s': round(float(np.min(shot_lengths)), 2),
        'max_shot_len_s': round(float(np.max(shot_lengths)), 2),
        'shot_len_std_s': round(float(np.std(shot_lengths)), 2),
        'cuts_first_3s': cuts_3s,
        'cuts_first_10s': cuts_10s,
        'cuts_first_30s': cuts_30s,
        'cut_timestamps_first_20': cuts[:20],
        'luma_mean': round(mean_luma, 1),
        'luma_std': round(float(np.std(luma_list)), 1),
        'contrast_p95_p5': round(float(np.mean(contrast_list)), 1),
        'saturation_mean': round(mean_sat, 1),
        'colorfulness_index': round(float(np.mean(colorfulness_list)), 1),
        'warmth_r_minus_b': round(mean_warm, 1),
        'shadow_pixel_pct': round(float(np.mean(shadow_list) * 100), 1),
        'highlight_pixel_pct': round(float(np.mean(highlight_list) * 100), 1),
        'dominant_hex_palette': dom_hexes,
        'lighting_mood': mood,
        'motion_mag_mean': round(mean_motion, 3),
        'motion_mag_p90': round(float(np.percentile(motion_list, 90)), 3) if motion_list else 0.0,
        'camera_pan_flow': round(float(np.mean(pan_list)), 3) if pan_list else 0.0,
        'camera_zoom_flow': round(float(np.mean(zoom_list)), 3) if zoom_list else 0.0,
        'static_shot_ratio_pct': round(float(np.mean(np.array(pan_list) < 0.35) * 100), 1) if pan_list else 0.0,
        'active_camera_pct': active_motion_pct,
        'edge_density_pct': round(float(np.mean(edge_list) * 100), 2),
        'center_saliency_ratio': round(float(np.mean(center_ratio_list)), 2),
        'caption_zone_detected': cap_zone,
        'caption_band_scores': {k: round(v * 1000, 2) for k, v in band_means.items()},
        'contact_sheet_saved': bool(save_sheet and sheet_frames),
    }


def process_one(item, sheet_ids):
    vid = item['id']
    res_file = RES_DIR / f'{vid}.json'
    if res_file.exists():
        try:
            cached = json.loads(res_file.read_text())
            if cached.get('cv') and (vid not in sheet_ids or (SHEETS_DIR / f'{vid}_sheet.jpg').exists()):
                return cached
        except Exception:
            pass

    is_long = item.get('cohort') == 'top_30_longform'
    mp4 = download_video_and_subs(vid, is_longform=is_long)
    sub_data = parse_subtitles(vid)
    cv_data = None
    audio_data = None
    if mp4:
        title_text = f"{vid} | {item.get('uploader_id') or item.get('channel')} | {item.get('title')} ({item.get('view_count', 0):,} views)"
        cv_data = analyze_video_cv(mp4, vid, item.get('duration', 0), save_sheet=(vid in sheet_ids), title_text=title_text)
        audio_data = analyze_audio(mp4, vid)
        # Clean up mp4 immediately after analysis to save disk space!
        mp4.unlink(missing_ok=True)

    out = {
        'id': vid,
        'cohort': item.get('cohort'),
        'title': item.get('title'),
        'channel': item.get('channel'),
        'uploader_id': item.get('uploader_id'),
        'webpage_url': item.get('webpage_url'),
        'duration_s': item.get('duration'),
        'view_count': item.get('view_count'),
        'like_count': item.get('like_count'),
        'comment_count': item.get('comment_count'),
        'engagement_like_pct': round((item.get('like_count', 0) / max(1, item.get('view_count', 0))) * 100, 3),
        'upload_date': item.get('upload_date'),
        'width': item.get('width'),
        'height': item.get('height'),
        'aspect_ratio': '9:16' if (item.get('height', 0) > item.get('width', 0)) else '16:9',
        'fps': item.get('fps'),
        'vcodec': item.get('vcodec'),
        'acodec': item.get('acodec'),
        'tags_count': len(item.get('tags') or []),
        'tags_top5': ', '.join((item.get('tags') or [])[:5]),
        'description_snippet': (item.get('description') or '').replace('\n', ' ')[:300],
        'cv': cv_data,
        'audio': audio_data,
        'script': sub_data,
    }
    res_file.write_text(json.dumps(out, indent=2))
    return out


def pick_sheet_ids(videos):
    """Select 24 diverse videos across all cohorts & top channels for full visual contact sheets."""
    sheet_ids = set()
    # 1. Pick 12 from user_36 covering distinct channels & top liked videos
    seen_ch = set()
    u36 = [v for v in videos if v['cohort'] == 'user_36_shorts']
    for v in sorted(u36, key=lambda x: x.get('view_count', 0), reverse=True):
        ch = (v.get('uploader_id') or v.get('channel') or '').lower()
        if ch not in seen_ch and len(sheet_ids) < 12:
            sheet_ids.add(v['id'])
            seen_ch.add(ch)
    # 2. Pick top 6 from top_30_shorts (distinct channels)
    t30s = [v for v in videos if v['cohort'] == 'top_30_shorts']
    for v in sorted(t30s, key=lambda x: x.get('view_count', 0), reverse=True):
        if len(sheet_ids) < 18:
            sheet_ids.add(v['id'])
    # 3. Pick top 6 from top_30_longform (distinct channels)
    seen_lch = set()
    t30l = [v for v in videos if v['cohort'] == 'top_30_longform']
    for v in sorted(t30l, key=lambda x: x.get('view_count', 0), reverse=True):
        ch = (v.get('uploader_id') or v.get('channel') or '').lower()
        if ch not in seen_lch and len(sheet_ids) < 24:
            sheet_ids.add(v['id'])
            seen_lch.add(ch)
    return sheet_ids


def main():
    import argparse
    global COOKIES_BROWSER
    ap = argparse.ArgumentParser()
    ap.add_argument('--cookies-from-browser', default=None, help='Browser for authenticated yt-dlp local run (e.g. chrome, firefox)')
    ap.add_argument('--workers', type=int, default=4)
    args = ap.parse_args()
    COOKIES_BROWSER = args.cookies_from_browser

    catalog = json.loads(CATALOG_PATH.read_text())
    videos = catalog['videos']
    sheet_ids = pick_sheet_ids(videos)
    print(f'Analyzing {len(videos)} videos (generating {len(sheet_ids)} visual contact sheets)...', flush=True)

    results = []
    done = 0
    t0 = time.time()
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(process_one, v, sheet_ids): v for v in videos}
        for fut in concurrent.futures.as_completed(futs):
            v = futs[fut]
            done += 1
            try:
                r = fut.result()
                results.append(r)
                cv = r.get('cv') or {}
                au = r.get('audio') or {}
                sc = r.get('script') or {}
                print(
                    f'[{done:2d}/{len(videos)}] {r["cohort"][:10]:10s} | {r["id"]} | '
                    f'CPM:{cv.get("cuts_per_min","-"):>5} | MSL:{cv.get("mean_shot_len_s","-"):>4}s | '
                    f'LUFS:{au.get("lufs_integrated","-"):>5} | F0:{au.get("pitch_f0_median_hz","-"):>5}Hz | '
                    f'WPM:{sc.get("wpm","-"):>5} | {r["title"][:35]}',
                    flush=True,
                )
            except Exception as e:
                print(f'[{done:2d}/{len(videos)}] ERROR {v["id"]}: {e}', flush=True)

    # Preserve catalog ordering
    by_id = {r['id']: r for r in results}
    ordered = [by_id[v['id']] for v in videos if v['id'] in by_id]
    TELEMETRY_PATH.write_text(json.dumps({
        'generated_at': time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime()),
        'total_analyzed': len(ordered),
        'cv_success_count': sum(1 for r in ordered if r.get('cv')),
        'audio_success_count': sum(1 for r in ordered if r.get('audio') and r['audio'].get('lufs_integrated') is not None),
        'transcript_success_count': sum(1 for r in ordered if r.get('script') and r['script'].get('has_transcript')),
        'contact_sheets': sorted(p.name for p in SHEETS_DIR.glob('*_sheet.jpg')),
        'videos': ordered,
    }, indent=2))
    print(f'\nDONE in {time.time() - t0:.1f}s! Saved {TELEMETRY_PATH}', flush=True)


if __name__ == '__main__':
    main()
