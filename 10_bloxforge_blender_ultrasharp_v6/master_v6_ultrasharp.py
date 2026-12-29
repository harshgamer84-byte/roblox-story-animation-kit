#!/usr/bin/env python3
"""
BloxForge + Blender v6 Ultra-Sharp Cinema Master & QA Verifier
==============================================================
Takes the rendered v6 frames (540x960 / 720x1280 / 1080x1920), applies exact
Lanczos scaling + cinema micro-contrast + AMD FidelityFX Contrast Adaptive
Sharpening (CAS, zero dark halos) + mastered -14 LUFS Kokoro-82M cinema audio
+ vector 1080x1920 pop-word captions -> H.264 High CRF 15 BT.709 MP4.
Also builds a 25-shot final MP4 QA sheet + v5.2 vs v6 sharpness comparison!
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

KIT = Path("/home/antigravity/roblox-story-animation-kit")
V6_DIR = KIT / "10_bloxforge_blender_ultrasharp_v6"
AUDIO_DIR = Path("/home/antigravity/work_cache/winter_v5/_audio_winter_v5")
V5_MP4 = Path("/home/antigravity/work_cache/winter_v5_expressive/in_this_town_winter_never_ends_v5_2.mp4")
FONTS_DIR = Path.home() / ".local/share/fonts"

SHOTS_MIDS = [
    (1, 1.5, "S01 Farmhouse"), (2, 4.4, "S02 Pines"), (3, 7.2, "S03 Glint"),
    (4, 10.1, "S04 OTS"), (5, 13.1, "S05 Breath"), (6, 16.1, "S06 Rack"),
    (7, 18.9, "S07 Farmer"), (8, 21.9, "S08 Army"), (9, 25.7, "S09 Cmdr"),
    (10, 29.8, "S10 Boots"), (11, 34.1, "S11 Blind"), (12, 40.8, "S12 IronSight"),
    (13, 43.6, "S13 SnowMouth"), (14, 46.2, "S14 Contrast"), (15, 49.0, "S15 Blink"),
    (16, 52.4, "S16 Artillery"), (17, 55.2, "S17 Smoke"), (18, 57.9, "S18 WhiteDeath"),
    (19, 59.4, "S19 Flash"), (20, 60.4, "S20 Rifle"), (21, 62.6, "S21 Twilight"),
    (22, 65.5, "S22 Hospital"), (23, 69.8, "S23 DawnEyes"), (24, 72.3, "S24 Home"),
    (25, 74.2, "S25 Loop"),
]


def extract_frame(mp4: Path, t_sec: float, out_jpg: Path):
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-ss", f"{t_sec:.3f}",
        "-i", str(mp4), "-frames:v", "1", "-q:v", "2", str(out_jpg)
    ], check=True)


def build_qa_sheets(v6_mp4: Path, qa_dir: Path):
    qa_dir.mkdir(parents=True, exist_ok=True)
    tmp = qa_dir / "_tmp_mp4_frames"
    tmp.mkdir(exist_ok=True)

    # 1. Full 25-shot MP4 QA contact sheet
    tw, th = 270, 480
    sheet = Image.new("RGB", (5 * tw, 5 * th), (8, 12, 20))
    draw = ImageDraw.Draw(sheet)
    for idx, (sid, t_mid, label) in enumerate(SHOTS_MIDS):
        fp = tmp / f"v6_s{sid:02d}.jpg"
        extract_frame(v6_mp4, t_mid, fp)
        im = Image.open(fp).resize((tw, th), Image.Resampling.LANCZOS)
        r, c = divmod(idx, 5)
        sheet.paste(im, (c * tw, r * th))
        draw.rectangle([c * tw, r * th, c * tw + tw, r * th + 24], fill=(8, 12, 20))
        draw.text((c * tw + 6, r * th + 5), f"{label} ({t_mid:.1f}s)", fill=(125, 235, 255))
    sheet_path = qa_dir / "qa_v6_final_mp4_25shots.jpg"
    sheet.save(sheet_path, quality=93)
    print(f"[QA] Saved {sheet_path}", flush=True)

    # 2. Before (v5.2) vs After (v6 Ultra-Sharp) comparison strip on 5 hero shots
    if V5_MP4.exists():
        compare_shots = [(1, 1.5, "S01 Farmhouse"), (7, 18.9, "S07 Farmer"), (15, 49.0, "S15 Scout Shock"), (18, 57.9, "S18 White Death"), (23, 69.8, "S23 Golden Dawn")]
        cw, ch = 360, 640
        comp = Image.new("RGB", (len(compare_shots) * cw, 2 * ch), (10, 14, 22))
        cdraw = ImageDraw.Draw(comp)
        for i, (sid, t_mid, label) in enumerate(compare_shots):
            p5 = tmp / f"cmp_v5_s{sid:02d}.jpg"
            p6 = tmp / f"v6_s{sid:02d}.jpg"
            extract_frame(V5_MP4, t_mid, p5)
            im5 = Image.open(p5).resize((cw, ch), Image.Resampling.LANCZOS)
            im6 = Image.open(p6).resize((cw, ch), Image.Resampling.LANCZOS)
            comp.paste(im5, (i * cw, 0))
            comp.paste(im6, (i * cw, ch))
            cdraw.rectangle([i * cw, 0, (i + 1) * cw, 30], fill=(120, 28, 28))
            cdraw.text((i * cw + 10, 7), f"BEFORE v5.2 · {label}", fill=(255, 235, 235))
            cdraw.rectangle([i * cw, ch, (i + 1) * cw, ch + 30], fill=(14, 90, 56))
            cdraw.text((i * cw + 10, ch + 7), f"AFTER v6 ULTRA-SHARP · {label}", fill=(220, 255, 235))
        cmp_path = qa_dir / "qa_before_v5_vs_after_v6_sharpness.jpg"
        comp.save(cmp_path, quality=94)
        print(f"[QA] Saved {cmp_path}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=Path, default=Path("/home/antigravity/work_cache/winter_v6_ultrasharp/frames"))
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--out", type=Path, default=Path("/home/antigravity/work_cache/winter_v6_ultrasharp/in_this_town_winter_never_ends_v6_ultrasharp.mp4"))
    args = ap.parse_args()

    # Check frame count
    frames = sorted(args.frames.glob("frame_*.jpg"))
    expected = int(round(75.0 * args.fps))
    print(f"[CHECK] Found {len(frames)}/{expected} frames in {args.frames}", flush=True)
    if len(frames) < expected:
        print(f"ERROR: Missing frames ({len(frames)} < {expected})", file=sys.stderr)
        sys.exit(1)

    audio = AUDIO_DIR / "winter_master_-14LUFS.wav"
    ass = AUDIO_DIR / "winter_captions.ass"
    assert audio.exists() and ass.exists(), f"Missing mastered audio/ass in {AUDIO_DIR}"

    args.out.parent.mkdir(parents=True, exist_ok=True)
    ass_esc = str(ass).replace(":", "\\:")
    fdir = str(FONTS_DIR).replace(":", "\\:")

    # Ultra-Sharp Mastering Chain:
    # 1. Exact Lanczos upscale (accurate_rnd + full_chroma_int) -> 1080x1920
    # 2. Clean cinema micro-contrast & shadow depth
    # 3. AMD FidelityFX Contrast Adaptive Sharpening (CAS, 0.34 -> crisp edges, ZERO halos!)
    # 4. Razor-sharp 1080x1920 vector ASS pop-word captions
    vf = (
        "scale=1080:1920:flags=lanczos+accurate_rnd+full_chroma_int,"
        "eq=contrast=1.05:brightness=-0.01:saturation=1.06:gamma=0.98,"
        "cas=strength=0.34,"
        f"ass='{ass_esc}':fontsdir='{fdir}',"
        "format=yuv420p"
    )

    print(f"[MUX] Mastering ultra-sharp 1080x1920 H.264 High CRF 15 -> {args.out}", flush=True)
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-stats",
        "-framerate", str(args.fps),
        "-i", str(args.frames / "frame_%04d.jpg"),
        "-i", str(audio),
        "-vf", vf,
        "-c:v", "libx264", "-preset", "slow", "-profile:v", "high", "-crf", "15",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-r", str(args.fps),
        "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
        "-t", "75.000", "-movflags", "+faststart",
        str(args.out),
    ], check=True)

    mb = args.out.stat().st_size / (1024 * 1024)
    print(f"[MP4 OK] {args.out} ({mb:.2f} MB)", flush=True)

    # Telemetry verification
    probe = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries",
        "stream=codec_name,width,height,r_frame_rate,bit_rate:format=duration,size",
        "-of", "json", str(args.out)
    ], text=True)
    print("[FFPROBE]", json.dumps(json.loads(probe), indent=2), flush=True)

    build_qa_sheets(args.out, V6_DIR / "qa")


if __name__ == "__main__":
    main()
