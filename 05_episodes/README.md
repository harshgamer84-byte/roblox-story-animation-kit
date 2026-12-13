# 05_episodes — v3.2 Episode 1, Episode 2 & Seamless Master Pipeline

Production Blender 4.x (`bpy`) scripts, multi-voice Kokoro-82M + procedural SFX/BGM audio mastering, ASS captions/comic stickers, seamless pink-flyer episode transition stitching, and visual/loudness QA reports for **"In This Town"** Episodes 1 & 2.

## Rendered MP4 Deliverables (Google Drive)

> Because GitHub excludes large video binaries via `*.mp4` in `../.gitignore`, all three rendered master MP4s (along with mirrored QA sheets and v3.2 scripts) are hosted in Google Drive folder:
> **https://drive.google.com/drive/folders/1A6xA4igffm3Y8VVjdpnfpnV6iHUPRrTV** (`05_Episodes_Rendered_MP4s`)

| Deliverable | Story / Notes | Duration | Output Format | Exact Size | Integrated Loudness / TP |
|---|---|---:|---|---:|---|
| `in_this_town_ep1.mp4` | Ep 1 — *In This Town, Gravity Is Optional* (16 shots, 1,008 frames; ends on pink `#F472B6` `NO FEELINGS PERMIT` flyer) | `42.00s` | `1080×1920 @ 24 fps` (H.264 CRF 16 / AAC) | `50,878,175 B` (`49M`) | `-14.01 LUFS` / `-3.16 dBTP` (0 VO overlaps) |
| `in_this_town_ep2.mp4` | Ep 2 — *In This Town, Feelings Need a Permit* (26 shots, 1,728 frames; opens directly from `#F472B6` flyer; hard `0 dB` silence at `61.00–63.50s` with `e2_22` ending `60.82s`) | `72.00s` | `1080×1920 @ 24 fps` (H.264 CRF 16 / AAC) | `68,224,043 B` (`66M`) | `-14.02 LUFS` / `-2.83 dBTP` (0 VO overlaps) |
| `in_this_town_ep1_ep2_seamless.mp4` | Combined seamless Ep 1 → Ep 2 master (`0.40s` pink-band wipe + audio crossfade + procedural whoosh at `41.60–42.00s`) | `113.62s` (`2,727` frames) | `1080×1920 @ 24 fps` (H.264 CRF 16 / AAC) | `114,012,484 B` (`109M`) | `-14.01 LUFS` / `-2.85 dBTP` |

## Honest Render & Mastering Specification

- **VM Render Preset (`vm540`):** Rendered on a 2-vCPU / ~8 GB RAM Linux VM without a hardware GPU using Blender 4.x `BLENDER_EEVEE` over software `llvmpipe`. Each frame was rendered natively at **`540×960 @ 24 fps`** (2 TAA samples, JPEG q96, `use_gtao=False`, shadow cube 512 / cascade 1024, `AgX - Punchy`, exposure `-0.20`, EEVEE bloom) rather than native 2K/60fps.
- **2× Upscale & Vector Burn-In:** Frame sequences were upscaled exactly **2.0× via Lanczos + light unsharp** to crisp **`1080×1920`** H.264 (`-crf 16 -preset slow`), with vector `1080×1920` Archivo captions, color-coded speaker tags, and Anton comic stickers burned in after upscaling inside the YouTube Shorts safe zone (`cap_y=0.68`).
- **Hardware Scaling Note:** The upgraded scene scripts (`ep1_gravity_optional_v3_2.py`, `ep2_feelings_permit_v3_2.py`) still retain full native `hd`/`2k` presets for GPU workstations.
- **Multi-Voice Kokoro-82M + SFX/BGM:** Character-distinct Kokoro voices (`af_heart`, `bm_george`, `am_adam`, `am_michael`, `am_fenrir`, `af_bella`) tightened via two-stage `vo_tighten` pause trimming, gentle Kokoro native speed (`<=1.55`), and `atempo` (`<=1.50`), mixed with procedural Foley/SFX + BGM beds, hard `0 dB` twist silence cutout (`61.00–63.50s` in Ep 2), and calibrated to `-14.0 LUFS` / `TP <= -1.0 dBTP`.

## Directory Contents

- `apply_v32_upgrades.py` — Patcher generating v3.2 scripts (camera raycast framing fixes on Ep 2 Court shots 9/10/17/18/20/22, Ep 1→Ep 2 pink `#F472B6` flyer bridge, `vm540` preset, and `.blend` save support).
- `ep1_gravity_optional_v3_2.py` — Upgraded Ep 1 Blender 4.x scene & animation generator.
- `ep2_feelings_permit_v3_2.py` — Upgraded Ep 2 Blender 4.x scene & animation generator.
- `ep_audio_master.py` — Kokoro-82M TTS + DSP + procedural SFX/BGM + `-14 LUFS` loudnorm + ASS captions/stickers + FFmpeg muxer CLI.
- `make_seamless_ep1_ep2.py` — `0.40s` pink-band `xfade` + `acrossfade` + procedural whoosh + `-14 LUFS` stitcher CLI.
- `qa/`
  - `ep1_final_qa.jpg` — 16-shot Episode 1 contact sheet (all 16 shots + pink flyer ending inspected clean).
  - `ep2_final_qa.jpg` — 26-shot Episode 2 contact sheet (all 26 shots, court framing, captions & stickers inspected clean).
  - `seamless_transition_strip.jpg` — 6-frame horizontal transition strip (`41.40s, 41.60s, 41.75s, 41.90s, 42.05s, 42.35s`) verifying smooth pink-flyer handoff into Ep 2 Shot 1 with zero black flash.
  - `ep1_audio_report.json` — Line-by-line Ep 1 VO timing & loudness log.
  - `ep2_audio_report.json` — Line-by-line Ep 2 VO timing & loudness log.

## Reproducible Pipeline Commands

```bash
# 1. Regenerate v3.2 Blender scene scripts
python3 apply_v32_upgrades.py

# 2. Build .blend and render frames in parallel waves (on CPU VM)
LIBGL_ALWAYS_SOFTWARE=1 xvfb-run -a -s "-screen 0 1280x1024x24" \
  blender --background --python ep1_gravity_optional_v3_2.py -- --preset vm540 --save-blend
LIBGL_ALWAYS_SOFTWARE=1 xvfb-run -a -s "-screen 0 1280x1024x24" \
  blender --background in_this_town_ep1_v3_1.blend -s 1 -e 504 -a

# 3. Mux Ep 1 & Ep 2 with Kokoro VO, SFX/BGM, captions & stickers
python3 ep_audio_master.py --episode ep1 --script ep1_gravity_optional_v3_2.py \
  --frames /path/to/ep1/frames --fps 24 --out /path/to/in_this_town_ep1.mp4
python3 ep_audio_master.py --episode ep2 --script ep2_feelings_permit_v3_2.py \
  --frames /path/to/ep2/frames --fps 24 --out /path/to/in_this_town_ep2.mp4

# 4. Stitch seamlessly at the pink flyer bridge (0.40s overlap)
python3 make_seamless_ep1_ep2.py \
  /path/to/in_this_town_ep1.mp4 \
  /path/to/in_this_town_ep2.mp4 \
  /path/to/in_this_town_ep1_ep2_seamless.mp4 --overlap 0.40
```
