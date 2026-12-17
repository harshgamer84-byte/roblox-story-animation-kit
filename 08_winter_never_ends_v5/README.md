# "In This Town, Winter Never Ends" — v5 Cinema 3D Roblox Animation (75.0s • 25 Shots)

Full 75.0-second, 25-shot 3D Roblox historical cinema Short inspired by the viral **"In This Town, ..."** rule-escalation storytelling formula and the 1939–1940 Winter War legend of **Simo Häyhä** (*"The White Death"*), built using every v4/v5 visual, rigging, VFX, lighting-shift, and audio-mastering upgrade from this repository and matched directly to the user's character reference boards.

---

## 1. Visual & Audio Upgrades Applied (v4/v5 Cinema Standard)

- **Board-Accurate 3D Character Cast** ([`build_winter_cast.py`](characters/build_winter_cast.py), exported to [`characters/glb/`](characters/glb/)):
  - `simo_white_death.glb`: Snow-dusted matte-white hooded winter smock, open front hood window framing charcoal knit cap + determined eyebrows + glossy catchlight eyes (with animatable eyelids), white snow face mask, drawstring cords, brown leather belt with 4 ammo pouches, dark charcoal knit mittens with thumbs, snow-dusted brown winter boots, leather backpack, and **vintage Finnish M/28-30 walnut & blued-steel bolt-action iron-sight rifle (STRICTLY NO SCOPE)**.
  - `simo_peaceful_farmer.glb`: Parted warm light-brown hair with secondary `HairFlow` bones, charcoal cable-knit turtleneck sweater under snow-dusted dark brown wool overcoat with lapels, winter boots, and glowing amber brass/wood Finnish oil lantern casting real dynamic orange light onto the snow.
  - `invading_scout.glb`: Slate-olive winter greatcoat, fur ushanka with side ear flaps, grey scarf, twin-barrel specular glass binoculars with animated starburst glint flare, animatable shiver & wide-eyed shock expression.
  - `invading_commander.glb`: Tall `1.06×` charcoal-navy winter officer greatcoat with twin rows of brass buttons, gold shoulder epaulettes, crimson collar tabs, peaked officer winter cap with gold star, arrogant scowl.
  - `infantry_soldier.glb`: Marching winter infantry columns across the frozen invasion ridge.
- **Poly Haven CC0 Real Assets & Lighting Shifts** ([`blender_winter_cinema_v5.py`](blender_winter_cinema_v5.py)):
  - 6 real Poly Haven CC0 HDRIs (`golden_hour_sunset`, `sunny_suburban_day`, `moody_overcast_drama`, `dark_horror_night`, `dramatic_climax_sunset`, `indoor_studio_soft`) + 1K PBR textures (`bark_brown_02`, `wood_planks`, `medieval_blocks_03`, `brown_leather`, `fabric_pattern_07`, `denmin_fabric_02`, `metal_plate`) + realistic 3D models (`wooden_table_02`, `Barrel_01`, `rock_moss_set_01`).
  - **12 Story-Synced Lighting Moods**: Warm amber farmhouse vs `-40°C` arctic blue snow → pale volumetric pine god-rays → cold steel-blue Kollaa woods → heavy slate war clouds → orange-amber artillery firestorm → ethereal cyan-white "White Death" backlight halo → March 6 shockwave burst → serene cold-blue dead silence → twilight valley → cool sunlit 1940 field hospital → **live animated steel-blue → radiant golden March 13 dawn transition** as Simo's eyes open → golden sunset porch → **exact Shot 25 → Shot 01 seamless loop**.
  - **Reusable v4 3D VFX Kits**: `vfx_fire_flame.glb`, `vfx_gas_smoke_air.glb`, `vfx_rocks_debris.glb`, `vfx_shockwave_impact.glb`, feathered volumetric god-rays, animated frost-breath mist (and strictly zero breath from Simo on Shot 14), smooth round bokeh snowflakes, and **exact Hitchcock Dolly-Zoom (`VFOV 32° → 62°`)** on Shot 18.
- **Audio & Pop-Word Captions** ([`winter_audio_master.py`](winter_audio_master.py)):
  - **Kokoro-82M neural cast**: Narrator (`bm_george`), Invading Scout (`am_fenrir`), Commander (`bm_lewis`), The Farmer (`am_michael`) with v4 bright broadcast presence EQ (`+3.4 dB @ 3.2 kHz`, air shelf `@ 9.2 kHz`).
  - **Custom 48 kHz Arctic Cinema Score & Foley**: Snow crunches, fragile D-minor piano, `42–44 Hz` sub-bass trailer booms, crystalline binocular glint *zing!*, frosty breath exhales, lantern latch *click*, marching cadence, tense cello ostinato, metallic rifle bolt *click-clack*, heartbeat, whip-zoom whoosh, double thunderous artillery barrages, haunting violin, deep brass *BRAAAM!*, **HARD DIGITAL-ZERO `0 dB` DEAD SILENCE (`59.00–60.80s`)**, clock ticks, warm `523 Hz` peace bell, and uplifting D-major dawn strings.
  - Two-pass EBU R128 loudnorm (`-14.03 LUFS`, `-4.00 dBTP`), BGM sidechain-ducked `-20 dB` under narration, `0` VO overlaps.
  - Word-synced `Archivo-800` pop-word captions at `70%` Y with exact speaker colors (`#BAE6FD`, `#FB7185`, `#FB923C`, `#FFE033`), chapter badges, tribute card (`SIMO HÄYHÄ • 1905–2002`), and **zero text on Shots 19–20**.

---

## 2. Reproducing & Upgrading to 2K 60 FPS on a GPU Workstation

### Build & Export Characters + Turnaround QA
```bash
blender --background --python characters/build_winter_cast.py
```

### Render 25-Shot QA Contact Sheet
```bash
blender --background --python blender_winter_cinema_v5.py -- --mode preview_stills --profile vm540
```

### Render Full Animation
- **CPU VM Preview (`432×768 @ 24 fps`, upscaled via Lanczos to `1080×1920`):**
  ```bash
  blender --background --python blender_winter_cinema_v5.py -- --mode render --profile vm_turbo --out-dir ./frames
  ```
- **GPU Workstation Master (`1440×2560 @ 60 fps`, `64` EEVEE samples + soft shadows):**
  ```bash
  blender --background --python blender_winter_cinema_v5.py -- --mode render --profile gpu2k --out-dir ./frames_2k60
  ```

### Master Audio + Burn Pop-Word Captions + Mux Final MP4
```bash
python3 winter_audio_master.py --frames ./frames --fps 24 --out in_this_town_winter_never_ends.mp4
# Or for 2K 60fps GPU frames:
python3 winter_audio_master.py --frames ./frames_2k60 --fps 60 --width 1440 --height 2560 --out in_this_town_winter_never_ends_2k60.mp4
```

## Final Verified Delivery (Google Drive)
- **Upgraded v5.2 Expressive-Cast MP4 (`05_Episodes_Rendered_MP4s`):** https://drive.google.com/file/d/1hHFzu5IBchdAs9c2QNqe6RZOFO_gEyjS/view
- **Original v5.0 MP4 (`05_Episodes_Rendered_MP4s`):** https://drive.google.com/file/d/1C93uSdSZGia1VO7DFccjGaUUb7aIUUSl/view
- **Full Production Folder (`08_Winter_Never_Ends_v5`):** https://drive.google.com/drive/folders/1RiE7TB-3Q_ToUxThx9cWO9e-kbY8qwk5
- **v5.2 Character Appeal & Expression Upgrades:**
  - Distinct per-character silhouettes, palettes & headgear: `Simo White Death` (continuous curved draped snow hood + knee patch + piercing Arctic-blue eyes), `Simo Peaceful Farmer` (lush multi-lock parted golden-chestnut hair, 3D braided cable-knit sweater, warm rosy cheeks & curved Roblox smile), `Invading Scout` (`0.94×` rookie build, fluffy ushanka with animated floppy ear-flaps, crimson-and-cream striped scarf & hanging tail, big amber-hazel eyes, comic sweat drop), `Invading Commander` (`1.09×` broad officer silhouette, sculpted thick handlebar mustache, crimson cap band + gold chin-cord + epaulettes + Sam Browne strap + medals), `Infantry Soldier` (domed matte steel-olive helmet + rolled wool bedroll).
  - Full 6-shape sculpted 3D mouth rig (`smile`, `calm`, `smirk`, `talk_open` with teeth & tongue, `shock_o`, `shiver` chattering teeth) + upper/lower eyelids + vertical/rotational brows + animated eye-look + live syllable lip-sync (`Shots 09, 24`) + `O_shock` snap (`Shot 15`).
  - Visual QA: Turnaround (`qa/qa_winter_cast_turnaround.jpg`), 4×3 Expressions Matrix (`qa/qa_winter_expressions_sheet.jpg`), and final burned-in 25-shot MP4 sheet (`qa/winter_final_mp4_qa.jpg`).
- **Verified Stream Telemetry (`ffprobe` + `ebur128`):**
  - Video: `1080×1920` (9:16 vertical), `24 fps`, `75.00s` (`1,800` frames rendered at `432×768` `vm_turbo` on CPU VM and Lanczos-upscaled + unsharp-mastered), H.264 High (`78.04 MB`).
  - Audio: AAC Stereo `48 kHz` (`245 kbps`), **`-14.0 LUFS`** integrated loudness, **`3.3 LU`** LRA, **`-3.9 dBFS`** true peak, **0 VO overlaps**.
  - Dead Silence Check (`59.1–60.7s`, Shot 19–20): **`-240.0 dBFS`** digital zero (true `0 dB` dead silence + zero on-screen text).


