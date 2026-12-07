# 2026 Viral Retention & Story Pacing Guide (Derived from 96-Video Benchmark Study)

Apply these empirically calibrated rules when editing videos or designing `story.js` graphics in `ai-video-editor`:

## 1. Format & Technical Standards
- **Frame Rate**: Preserve 60 FPS whenever source footage is 60 FPS (90% of top viral animated Shorts and 63% of top Longform run 60 FPS).
- **4K Delivery**: Pass `--height 2160` on final render when targeting high-retention YouTube uploads to trigger YouTube's AV1/VP9 high-bitrate encoder tier.
- **Loudness**: Master at `-14.0 LUFS` integrated / `-1.0 dBTP` true peak, 48 kHz stereo.

## 2. Hook & Chapter-Act Pacing
- **First 0–3 s (Shorts) / 0–15 s (Longform)**: Place your strongest visual graphic or cold-open premise immediately — YouTube heatmap analysis (n=43) confirms 0–10% is the primary drop/lock gate.
- **Longform 108-Second Act Reset**: Across 243 real chapters in top viral story videos, median chapter duration is **108.0 seconds**. Place a visual chapter card, scene shift, or motion-graphic reset every 90–120 seconds in longform edits to sustain the midpoint rewatch hump (~45.5% into video).
- **Ending Payoff Surge**: Reserve a clean visual twist or summary payoff in the final 10–15% to trigger completion + rewatch spikes.

## 3. Block World 2D/SVG Integration
- Reusable 2D Canvas helpers (`drawTownBackground2D`, `drawBlockCharacter2D`, `drawSpeedLines2D`, `drawViralCaption2D`) and 10 standalone SVGs live in `/home/antigravity/roblox-story-animation-kit/02_asset_library/2d/` (see `block-world-assets` skill).
- Use `drawSpeedLines2D` and impact white flashes (2–3 frames) on punchy reveals or combat/story twists.
