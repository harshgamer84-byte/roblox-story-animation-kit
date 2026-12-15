# Roblox & AI-Story Animation Studio Kit (96-Video Benchmark + Reusable 3D/2D/Audio Library + Upgraded Skills)

A complete, sorted, data-driven production studio built from analyzing **96 viral Roblox / "In This Town" / "In This World" animated videos** (**370,065,739 combined views** across 36 user-provided Shorts, Top 30 Niche Shorts, and Top 30 Niche Longform videos).

## Repository & Drive Structure
```
roblox-story-animation-kit/
├── README.md
├── 01_analysis/
│   ├── Roblox_AI_Story_Master_Analysis.xlsx   # 10-tab formatted Excel workbook (live formulas, 96 videos, 43 heatmaps, 243 chapters)
│   ├── ANALYSIS_REPORT.md                     # Executive findings, exact parameters & local CV scan guide
│   ├── video_catalog_96.json                  # Raw verified metadata for all 96 videos
│   ├── research/
│   │   └── internet_best_practices_2026.md    # 2026 YouTube algorithm, lighting, Kokoro multi-voice & retention research
│   └── scripts/
│       ├── discover_96.py                     # Reproducible 96-video discovery script
│       ├── analyze_videos.py                  # Full CV/audio/subtitle frame scanner (run locally with --cookies-from-browser chrome)
│       └── build_excel.py                     # 10-tab Excel workbook generator
├── 02_asset_library/
│   ├── README.md                              # Full asset usage guide
│   ├── manifest.json                          # Complete indexed asset manifest
│   ├── 3d/                                    # 6 modular Three.js ES libraries + Node GLB exporter
│   │   ├── materials.js                       # 16 procedural PBR materials (Roblox studs, wood, brick, stone, asphalt, neon, etc.)
│   │   ├── skies_and_lighting.js              # GLSL SkyDome + animated clouds + stars + 10 mood/lighting presets
│   │   ├── characters.js                      # Riggable R6/R15 BlockCharacter (10 presets, 16 canvas faces, 14 animations)
│   │   ├── environments.js                    # Houses, working Clock Tower, Streets, Trees, Ground/Mountains, Full Town, Chess Arena, Stone Well
│   │   ├── weapons_and_props.js               # 16 procedural weapons & viral story props
│   │   ├── vfx_and_camera.js                  # 7 procedural 3D VFX + 6 viral camera rigs
│   │   └── export_glb.mjs                     # Standalone binary .glb exporter
│   ├── glb_models/                            # 20 exported standalone binary .glb 3D models (Blender/Roblox/Unity/Three.js ready)
│   ├── 2d/                                    # Procedural 2D Canvas engine + 10 standalone .svg assets
│   └── audio/                                 # 9 multi-character Kokoro+DSP voice profiles, 40+ SFX, 6 BGM beds + 12 WAV previews
├── 03_skills_upgraded/                        # Mirror of all upgraded production skills (also synced live in ~/.gemini/skills/)
│   ├── faceless-shorts/                       # NEW block-world 3D style (9:16 + 16:9, 60 FPS, --4k), multi-voice voice.py, 40+ SFX mix.py
│   ├── block-world-assets/                    # NEW standalone reusable asset-library skill
│   ├── ai-video-editor/                       # Upgraded with 2026 viral retention guide & 108s chapter act resets
│   └── stream-clips/                          # Upgraded with 180s extended Shorts mode, story-arc hooks & safe-zone cap_y=0.68
├── 04_interactive_demos/
│   ├── block_world_studio.html                # Interactive 2D/2.5D Asset Explorer & Story Stage with live WebAudio SFX
│   └── benchmark_dashboard_96.html            # Interactive 96-Video Benchmark & Retention Heatmap Dashboard
├── 05_episodes/                               # v3.2 Ep 1 & Ep 2 Blender + Kokoro + Seamless Transition Pipeline & QA
│   ├── apply_v32_upgrades.py                  # Framing, pink-flyer bridge & vm540 render patcher
│   ├── ep1_gravity_optional_v3_2.py           # Ep 1 ("Gravity Is Optional", 42s, 16 shots) Blender 4.x script
│   ├── ep2_feelings_permit_v3_2.py            # Ep 2 ("Feelings Need a Permit", 72s, 26 shots) Blender 4.x script
│   ├── ep_audio_master.py                     # Multi-voice Kokoro-82M + SFX/BGM + -14 LUFS + ASS captions/stickers muxer
│   ├── make_seamless_ep1_ep2.py               # 0.40s pink-flyer wipe + audio crossfade seamless stitcher
│   ├── qa/                                    # Final contact sheets, transition strip & JSON audio reports
│   └── README.md                              # Honest measured specs, commands & Google Drive MP4 links
├── 06_deep_playlist_analysis/                 # 245-Video Playlist + 32-Channel (981 Viral Vids) Multi-Archetype Analysis
│   ├── 00_MASTER_OVERVIEW.md                  # Full 6-archetype comparison, 35-channel leaderboard & honest data audit
│   ├── master_playlist_analysis.xlsx          # 6-tab Excel workbook (Archetypes, Channels, 220 Playlist + 981 Expanded, Gap Audit)
│   ├── archetypes/                            # 6 SEPARATE viral archetype folders (ANALYSIS.md, parameters.json, CSVs)
│   ├── gap_audit_our_videos/                  # Objective CV & audio Gap Audit of our Ep 1 & Ep 2 vs viral channels
│   ├── LIGHTING_SHIFT_PLAYBOOK.md             # Exact lighting-shift parameters & triggers for 10 story occasions
│   ├── ACTING_AND_EXPRESSION_BIBLE.md         # Facial expression timing, hair-flow physics & hand/head/leg acting rules
│   ├── voices_and_voice_fx/                   # 16-preset FFmpeg Voice FX Rack + 16 verified demo WAVs + voice catalog
│   └── scripts_library/                       # Remix templates, 220+981 hook catalog & local transcript extractor
├── 07_roblox_studio_and_cinema_pipeline/      # Roblox Studio Future .rbxlx Kit + Upgraded Blender 4.x Cinema Pipeline
│   ├── roblox_studio/                         # InThisTown_Cinema_Template.rbxlx + 4 Luau Cinema Directors
│   ├── blender_cinema/                        # cinema_roblox_renderer.py + Golden Hour / Night Shift / Before-vs-After QA
│   └── README.md                              # Setup & usage guide for Windows/Mac Roblox Studio & Blender 4.x
└── 08_winter_never_ends_v5/                   # "In This Town, Winter Never Ends" (75s, 25-Shot Simo Häyhä Cinema Production)
    ├── blender_winter_cinema_v5.py            # 25-shot Blender 4.x EEVEE Cinema Renderer (Poly Haven HDRI/PBR + v4 3D VFX)
    ├── winter_audio_master.py                 # Kokoro-82M multi-voice + arctic foley/score + 0 dB dead silence + ASS pop-word captions
    ├── characters/                            # Board-accurate Simo White Death, Peaceful Farmer, Scout, Commander & Infantry (.glb)
    ├── reference_boards/                      # User's 75s script + 8 Simo Häyhä character & cabin design boards
    ├── audio/                                 # Synced pop-word ASS captions
    ├── qa/                                    # Character turnaround, 25-shot pre-QA & burned-in final MP4 25-shot QA sheets
    └── README.md                              # Verified specs, workstation 2K 60fps commands & Google Drive MP4 links
```

## Key Data-Driven Discoveries (100 Videos · 389.5M Views + MIT Frame-by-Frame Study)
1. **3-Minute Shorts Mini-Movie Format**: User 36 Shorts median = **170s** (141–180s); Top 30 Niche Shorts median = **164s** (121–179s).
2. **60 FPS Dominance**: **90.0%** of Top 30 Niche Shorts (27/30), **80.6%** of User 36 Shorts (29/36), and **63.3%** of Top 30 Longform (19/30) render at **60 FPS**.
3. **4K Bitrate Unlock**: **40.9%** of all 66 Shorts (27/66) upload at `2160×3840` to force YouTube's high-bitrate AV1/VP9 codec tier.
4. **Longform 108-Second Chapter Cadence**: Across **243 real chapters** in 22 top Longform videos, median chapter duration is **108.0s** (mean 118.6s), with post-hook rewatch peaking at **45.5%** into the video (median intensity `0.984`).
5. **Shorts Twist Rewatch Surge**: Real YouTube heatmaps show a **2.1× replay jump** in the final `85–100%` twist/loop segment on User 36 Shorts.

## v3 Studio Upgrades (Merged MIT `laSenu/roblox-in-this-town` + Cinema Directing)
- **3-Tier Render Routing:** Tier 1A **Blender 4.x (`bpy`)** script (`02_asset_library/blender/render_block_world_blender.py` + Poly Haven HDRI/Nishita Sun + CMU/Mixamo BVH), Tier 1B **Roblox Studio MCP** (`laSenu/roblox-in-this-town`), Tier 2 **Three.js/HTML `block-world`**.
- **Viral Camera & Hook Grammar:** `CAMERA_RIGS.frame0Hook()` (centered front-3/4 hero by 1.5s — 11/12 viral hits vs 0/5 flops), `playerCamera()` (`FOV 58–68°`, 2+ people in 25–60% of shots, 49–83% same-place continuity), `vertigoDollyZoom()` (`34°→62°` focal-compensated), and `whipPunchZoom()` (`easeOutExpo` + micro shake).
- **Zero-Clip Rigs & Comic Stickers:** Dedicated neck cylinder, open-front hair shell, `polygonOffset` face decals, `tpose` freeze animation, and `drawComicSticker2D()` (`???`, `!!!`, `AURA: 100%`).
- **Audio Precision:** `voice.py --tighten` (`vo_tighten` trims pauses `>140ms`), 10th profile `narrator_viral_lively` (210–255 WPM, F0 ~190 Hz), and hard `0 dB` `dead_silence` twist cutouts in `mix.py`.
- **11-Tab Excel Workbook:** Expanded to **100 videos (389.5M views)** + Tab `11_MIT_Frame_Benchmarks`, plus radial optical-flow zoom divergence in `analyze_videos.py`.

