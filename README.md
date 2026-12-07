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
└── 04_interactive_demos/
    ├── block_world_studio.html                # Interactive 2D/2.5D Asset Explorer & Story Stage with live WebAudio SFX
    └── benchmark_dashboard_96.html            # Interactive 96-Video Benchmark & Retention Heatmap Dashboard
```

## Key Data-Driven Discoveries (96 Videos · 370.1M Views)
1. **3-Minute Shorts Mini-Movie Format**: User 36 Shorts median = **170s** (141–180s); Top 30 Niche Shorts median = **164s** (121–179s).
2. **60 FPS Dominance**: **90.0%** of Top 30 Niche Shorts (27/30), **80.6%** of User 36 Shorts (29/36), and **63.3%** of Top 30 Longform (19/30) render at **60 FPS**.
3. **4K Bitrate Unlock**: **40.9%** of all 66 Shorts (27/66) upload at `2160×3840` to force YouTube's high-bitrate AV1/VP9 codec tier.
4. **Longform 108-Second Chapter Cadence**: Across **243 real chapters** in 22 top Longform videos, median chapter duration is **108.0s** (mean 118.6s), with post-hook rewatch peaking at **45.5%** into the video (median intensity `0.984`).
5. **Shorts Twist Rewatch Surge**: Real YouTube heatmaps show a **2.1× replay jump** in the final `85–100%` twist/loop segment on User 36 Shorts.
