# Internet Best Practices & State-of-the-Art Research (2026)
> Curated synthesis for beating top Roblox / "In This Town" / "In This World" AI story channels across Shorts (9:16), Longform (16:9), and Interactive HTML/WebGL.

## 1. YouTube 2026 Algorithm & Monetization Realities
- **Shorts & Longform Algorithm Separation (Late 2025+)**: YouTube fully decoupled Shorts and Longform recommendation graphs. A channel can run Shorts for top-of-funnel story hooks and Longform (8–15 min compilations or full multi-act arcs) for 50–100x higher RPM without cross-dragging metrics.
- **Swipe-Away Rate is #1 Signal (Shorts)**: Swipe-through rate under ~30% kills distribution immediately. Top creators deliver an unmistakable visual + rule hook within **0.0–1.5 seconds** (e.g., giant glowing statue / rule caption / immediate spatial anomaly).
- **Retention Thresholds (2026 Benchmarks)**:
  - Shorts < 30s: target ≥ 65% average viewed (> 100% via seamless loop endings).
  - Shorts 30–60s: target ≥ 50–60% average viewed; 22–45s sweet spot for rapid story arcs, 60–180s for multi-twist "anime power world" Shorts.
  - Longform 8–15 min: target ≥ 45–55% retention using an **8-block structure** (0–15s cold open + premise, escalation resets every 60–90s, mini-cliffhangers before mid-rolls, twist climax, emotional payoff).
- **Inauthentic Content Policy (Updated July 2025+)**: YouTube demotes mass-produced channels that recycle identical towns, templates, or unvaried AI voices. **Differentiation requirement**: unique town layouts, custom lighting moods, dynamic character acting, distinct multi-character voices, and non-formulaic plot twists.

## 2. Visual Craft: Outperforming Standard Roblox Studio / Blender Shorts
- **Canonical Blocky Proportions (R6 / R15 Stud Spec)**:
  - Classic R6 proportions: Torso `2×2×1` (or `4×4×2` half-studs), Arms & Legs `1×2×1`, Head `1.2×1.2×1.2` beveled cylinder/cube — scaled cleanly into Three.js metric units (`1 stud = 0.28 m`, total avatar height ≈ `1.45–1.60 m`).
  - **Upgrade over raw R6**: R15-style articulated elbow, knee, waist, and neck pivots + subtle bevels + expressive 2D Canvas facial decals (16 switchable emotions + blink/mouth sync) + layered accessories (hair, hats, capes, armor, sheriff badge, backpacks).
- **Lighting & Value Separation (Blender/Three.js Pro Rules)**:
  - **Single motivated directional sun/moon** creating readable ground shadows (`PCFSoftShadowMap`, bias `-0.0004`, normalBias `0.02`), paired with a contrasting **HemisphereLight** sky/ground bounce + subtle **Rim Light** separating blocky silhouettes from the background.
  - **Black-and-White Value Check**: Subject silhouette luminance must stand ≥ 20% apart from the background immediately behind it.
  - **Atmospheric Depth**: Combine a procedural gradient SkyDome shader (Rayleigh/Mie zenith-horizon-nadir + animated FBM clouds + sun/moon disc) with calibrated `THREE.FogExp2` so distant mountains, clock towers, and streets recede cinematically.
  - **Stud & Material Authenticity**: Procedural PBR `CanvasTexture` normal/bump + roughness maps for classic Roblox studs, smooth plastic, timber planks, red brick, cobblestone, asphalt with lane stripes, grass blades, glowing neon/emissive VFX, and optional inverted-hull cel/comic outlines for anime-combat impact shots.
- **Animation Fluidity & Blending**:
  - Never freeze characters into static statues during narration: blend base locomotion (`walk`, `run`, `idle` breathing) with upper-body acting layers (`talk` head-bob, `point`, `slash`, `shock` recoil, `weapon_hold`).
  - Use ease-in-out cubic/overshoot curves (`easeOutBack` for impact hits, `easeInOutSine` for camera drift) plus 2–4 frame **hit-stop + white/inverted flash + camera shake + FOV punch** on combat impacts.

## 3. Multi-Character Voice & Audio Mastering ($0 Local Pipeline)
- **Kokoro-82M ONNX Voice Blending & Per-Line Casting**:
  - Instead of one flat narrator reading dialogue quotes, cast distinct Kokoro voices AND weighted voice blends (`voices-v1.0.bin` embeddings support linear interpolation!) per speaker (`narrator`, `hero`, `villain`, `friend`, `elder`, `female_lead`, `whisper`).
  - Apply gentle per-character DSP (pitch shift via phase-vocoder/resampling ±1–3 semitones, presence EQ boost at 2.8 kHz for narrator, warm low-shelf + subtle room reverb for villain/giant, high-pass radio/thought filter for inner monologue).
- **Audio Mix & Mastering Standards**:
  - Target **-14.0 LUFS integrated** (Shorts often push **-12 to -14 LUFS**), True Peak **≤ -1.0 dBTP**.
  - Sidechain/envelope-duck BGM by **-6 to -9 dB** under active speech, swelling smoothly during 0.25–0.5s dramatic pauses and combat drops.
  - Layer **3 audio tiers**: (1) Dialogue/Narration (-14 to -16 dB RMS), (2) Genre-matched BGM bed (e.g., lo-fi nostalgic synth bounce for cozy/eerie towns, driving synthwave/rock pulse for anime combat, minor drone for suspense), (3) Tactile Foley & Impact SFX (footsteps, cloth/sword whoosh, lightning crack, clock bell chime, coin flip, gavel slam, crowd gasp, ambience bed).

## 4. Pacing, Script Architecture & Caption Engineering
- **Word Rate Calibration**:
  - High-retention Shorts: **165–195 WPM** (fast, crisp, zero dead air; pause gaps `0.08–0.18s` between sentences, `0.25s` only before a major twist).
  - Longform Stories (8–20 min): **145–165 WPM** (slightly more breathing room for atmosphere and dialogue acting; chapter-beat transitions every 90–120s).
- **Visual Cut Frequency**:
  - Shorts Hook (0–5s): **1.0–1.8s per shot** (2–4 visual beats in the opening 5s).
  - Shorts Body: **1.5–2.6s per shot**, with continuous camera push/orbit inside every shot.
  - Longform: **2.8–4.8s per shot**, alternating wide town establishing shots, over-the-shoulder dialogue pairs, and rapid 0.6–1.2s montage/combat bursts.
- **Caption Styling & Safe Zones**:
  - Shorts Safe Zone: Center-lower band (`y = 62%–76%` of 1920px height, i.e. `y = 1190–1460px`), keeping well clear of YouTube Shorts right-hand action icons (`x > 84%`) and bottom title/channel bar (`y > 82%`).
  - Dynamic **1–3 word chunks**, bold condensed sans (`Inter ExtraBold` / `Fredoka` / `Anton`), thick dark stroke (`8–12px`) + drop shadow, active word color pop (Yellow `#FFE03D` / Cyan `#4FE3FF` / Red `#FF4555` for danger) + subtle `1.08x` pop-in scale.
