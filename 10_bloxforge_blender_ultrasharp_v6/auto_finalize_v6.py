#!/usr/bin/env python3
"""
Unattended Auto-Finalizer for BloxForge + Blender v6 Ultra-Sharp Render.
Waits for both active Blender worker PIDs (1..900 & 901..1800) to finish all
1,800 frames, then automatically masters the 1080x1920 CRF-15 CAS MP4, builds
final 25-shot QA sheets, and uploads deliverables to Google Drive.
"""
import json
import os
import re
import subprocess
import time
from pathlib import Path

FRAMES_DIR = Path("/home/antigravity/work_cache/winter_v6_ultrasharp/frames")
OUT_MP4 = Path("/home/antigravity/work_cache/winter_v6_ultrasharp/in_this_town_winter_never_ends_v6_ultrasharp.mp4")
V6_DIR = Path("/home/antigravity/roblox-story-animation-kit/10_bloxforge_blender_ultrasharp_v6")
ART_DIR = Path("/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/f3be0d2b-eb01-4407-b7fb-937bf305e5e5")
DONE_JSON = Path("/home/antigravity/work_cache/winter_v6_ultrasharp/FINAL_DONE.json")

DRIVE_MP4_FOLDER = "1A6xA4igffm3Y8VVjdpnfpnV6iHUPRrTV"       # 05_Episodes_Rendered_MP4s
DRIVE_WINTER_FOLDER = "1RiE7TB-3Q_ToUxThx9cWO9e-kbY8qwk5"    # 08_Winter_Never_Ends_v5


def blender_running() -> bool:
    res = subprocess.run(["pgrep", "-f", "blender_bloxforge_ultrasharp_v6.py"], capture_output=True)
    return res.returncode == 0


def upload_drive(path: Path, parent_id: str) -> str:
    out = subprocess.check_output(
        ["gdrive", "mutate", "upload", str(path), "--parent", parent_id],
        text=True,
        stderr=subprocess.STDOUT,
    )
    m = re.search(r"ID:\s*([A-Za-z0-9_-]+)", out)
    return m.group(1) if m else out.strip()


def main():
    print("[AUTO-FINALIZER] Watching Blender v6 workers until all 1,800 frames complete...", flush=True)
    while True:
        n = len(list(FRAMES_DIR.glob("frame_*.jpg")))
        alive = blender_running()
        print(f"[AUTO-FINALIZER] frames={n}/1800 | blender_alive={alive}", flush=True)
        if not alive:
            if n >= 1800:
                break
            # Recover any missing frames automatically
            print(f"[AUTO-FINALIZER] Workers stopped at {n}/1800; rendering remaining missing frames...", flush=True)
            py_np = subprocess.check_output(
                ["python3", "-c", "import numpy, os; print(os.path.dirname(os.path.dirname(numpy.__file__)))"],
                text=True,
            ).strip()
            env = os.environ.copy()
            env["PYTHONPATH"] = py_np
            subprocess.run([
                "blender", "--background", "--python-use-system-env",
                "--python", str(V6_DIR / "blender_bloxforge_ultrasharp_v6.py"),
                "--", "--mode", "render", "--profile", "sharp540",
                "--start-frame", "1", "--end-frame", "1800",
                "--out-dir", str(FRAMES_DIR),
            ], env=env, check=True)
            break
        time.sleep(20)

    print("[AUTO-FINALIZER] All 1,800 frames ready! Running master_v6_ultrasharp.py...", flush=True)
    subprocess.run([
        "python3", str(V6_DIR / "master_v6_ultrasharp.py"),
        "--frames", str(FRAMES_DIR),
        "--fps", "24",
        "--out", str(OUT_MP4),
    ], check=True)

    # Copy final QA sheets to artifact dir
    for fn in ("qa_v6_final_mp4_25shots.jpg", "qa_before_v5_vs_after_v6_sharpness.jpg"):
        src = V6_DIR / "qa" / fn
        if src.exists():
            (ART_DIR / fn).write_bytes(src.read_bytes())

    print("[AUTO-FINALIZER] Uploading final v6 Ultra-Sharp MP4 & QA sheets to Google Drive...", flush=True)
    mp4_id_ep = upload_drive(OUT_MP4, DRIVE_MP4_FOLDER)
    mp4_id_win = upload_drive(OUT_MP4, DRIVE_WINTER_FOLDER)
    qa1_id = upload_drive(V6_DIR / "qa/qa_v6_final_mp4_25shots.jpg", DRIVE_WINTER_FOLDER)
    qa2_id = upload_drive(V6_DIR / "qa/qa_before_v5_vs_after_v6_sharpness.jpg", DRIVE_WINTER_FOLDER)
    bf_id = upload_drive(V6_DIR / "winter_never_ends_bloxforge_project.json", DRIVE_WINTER_FOLDER)

    result = {
        "status": "COMPLETE",
        "mp4_path": str(OUT_MP4),
        "mp4_size_mb": round(OUT_MP4.stat().st_size / (1024 * 1024), 2),
        "drive_05_episodes_mp4_id": mp4_id_ep,
        "drive_05_episodes_mp4_url": f"https://drive.google.com/file/d/{mp4_id_ep}/view",
        "drive_08_winter_mp4_id": mp4_id_win,
        "drive_08_winter_mp4_url": f"https://drive.google.com/file/d/{mp4_id_win}/view",
        "drive_qa_25shots_id": qa1_id,
        "drive_qa_before_after_id": qa2_id,
        "drive_bloxforge_json_id": bf_id,
    }
    DONE_JSON.write_text(json.dumps(result, indent=2))
    print("[AUTO-FINALIZER] ALL DONE:", json.dumps(result, indent=2), flush=True)


if __name__ == "__main__":
    main()
