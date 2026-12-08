# Viral v3 Directing Blueprint & Verified Open-Source Studio Ecosystem

This document combines the strongest directing, camera, and audio-contrast patterns from the **16-Shot Directing Blueprint** with verified empirical measurements from MIT-licensed **`laSenu/roblox-in-this-town`** (`131★`) and our **100-video benchmark dataset (389.5M views)**.

---

## 1. Three-Tier Rendering Architecture (Pick the Right Engine Per Project)

| Tier | Engine & Stack | Best For | Key Tooling / Repos |
|---|---|---|---|
| **Tier 1A: Cinema 3D Master** | **Blender 4.x (Cycles / EEVEE Next)** + Poly Haven CC0 4K HDRIs + CMU/Mixamo BVH Mocap | Highest-polish `@butterbloxe` / `@Doodlestorian` / `@Gneef` rival quality (2K/4K 60 FPS) | `02_asset_library/blender/render_block_world_blender.py` + `02_asset_library/glb_models/*.glb` + [`squall01337/mixamo-llm-mocap`](https://github.com/squall01337/mixamo-llm-mocap) (`489★`) |
| **Tier 1B: Native Roblox Studio** | **Roblox Studio (Future Lighting + MCP)** + Creator Store Kits (scripts stripped) | Authentic game-camera "In This Town" hits (`@ItsBaseplate`, `@TskyeTheRock`, `@GreenBroRants`) | [`laSenu/roblox-in-this-town`](https://github.com/laSenu/roblox-in-this-town) (`131★`, MIT — ~75 solved Studio pitfalls + measured rules) |
| **Tier 2: Instant Code / HTML / WebGL** | **`faceless-shorts` `block-world` (Three.js + 2D Canvas)** + Headless Chrome 60 FPS + `--4k` | Zero-install \$0 automated Shorts, Longform & interactive HTML prototypes | `02_asset_library/3d/` + `03_skills_upgraded/faceless-shorts/styles/block-world/` |

**Post-Production & Ecosystem References (All Verified Public Repos):**
- [`OpenMontageInc/OpenMontage`](https://github.com/OpenMontageInc/OpenMontage) (`86,293★`) — Agentic video post-production pipelines & mastering
- [`zhuyansen/awesome-claude-video-skills`](https://github.com/zhuyansen/awesome-claude-video-skills) (`3,560★`) — Security-graded index of 180 video coding-agent skills

---

## 2. Empirical Frame-by-Frame Viral Rules (MIT `laSenu/roblox-in-this-town` + 100-Video Study)

| Parameter | Viral Hit Target | Weak / Flop Trap to Avoid |
|---|---|---|
| **Frame-0 Character Hook** | Centered, sharp front-3/4 hero readable by **1.5 s** (head 10–15% height, rule visible with sound off) — **11/12 hits vs 0/5 flops** | Empty aerial shot, dark frame, tiny distant figures, back of character's head |
| **Base Camera ("Player Camera")** | **FOV 55°–70°**, height **7–13 studs (2.2–3.6 m)** pitched down **15°–30°**, distance 9–16 studs | Eye-level FOV 40° interview close-up of 1 isolated character |
| **Place Continuity** | **49–83% of cuts stay in the SAME lived-in place**; camera travels station-to-station (**82–96%** time moving) | Random location teleport every sentence (18–33% continuity) |
| **Cast Density** | **2+ people visible in 25–60% of shots**; 1 recurring channel hero + 1–2 partners | 1 lonely character in empty grey streets, or 15 random avatars |
| **Shot-Size Mix** | **45–55% Wide/Full**, **30–40% Medium**, **7–15% MCU/CU** (never 2 close-ups in a row), **5–10% Inserts** | 50%+ close-ups or monotonous single framing |
| **Cut Rhythm** | Median **1.35–2.6 s** per shot; cut 0–3 frames early on stressed word; ≥30° angle or 1.6× size change | Static holds >3 s or jump cuts <30° |
| **Color & Lighting** | Saturation **0.45–0.75**, brightness **0.27–0.55**, one color world + warm practical lamps, `Key:Fill = 4.5:1–6:1` | Washed-out grey (`0.29–0.31` sat) or competing shrill neon |
| **Voice Pace & Pitch** | Lively narrator **210–255 WPM (3.5–4.3 wps)**, F0 **170–213 Hz**, `vo_tighten` trims pauses >140 ms (max pause <0.8 s) | Slow monotone with >0.8 s dead air gaps |
| **Audio Contrast & Silence** | `-14 LUFS` (`-1.0 dBTP`), BGM ducked `-8 to -12 dB` under voice, **hard `0 dB` dead silence** (0.8–2.2 s) on twists / T-pose freezes | Flat constant BGM drowning out punchlines |
| **Comic Stickers** | Small punchy badges on key words (`???`, `!!!`, `ZZZ`, `1 HOUR LATER`, `AURA: 97%`, speed lines) | Captions only with zero visual punctuation |
| **Zero-Clip Rig Geometry** | Dedicated neck cylinder, external open-front hair shell (`r_hair > r_head`), `polygonOffset` face decals, seated knee clearance | Hair clipping forehead, head sinking into torso, knees piercing tables |

---

## 3. Master 16-Shot Directing Arc Template (42 s Punchy OR Scaled 4× to 168 s Viral Mini-Movie)
1. **Shot 01 (`0.0–2.4s`) — Front-3/4 Hook (`46°→58°`)**: Hero centered, 7-word surreal town rule, pulls back to reveal Clock Tower & background NPCs.
2. **Shot 02 (`2.4–4.8s`) — Player-Camera Tracking (`62°`)**: Same lived-in street, 2+ townsfolk reacting casually.
3. **Shot 03 (`4.8–6.8s`) — Reaction CU (`42°→32°`)**: Brief hero line / deadpan micro-nod.
4. **Shot 04 (`6.8–9.4s`) — Over-the-Shoulder Insert (`42°→36°`)**: Foreground shoulder frames the world-rule object (clock/sign/statue).
5. **Shot 05 (`9.4–11.7s`) — Low-Angle Action Glide (`38°`)**: Side character enters performing an absurd rule-governed action.
6. **Shot 06 (`11.7–13.5s`) — Comedy Whip-Zoom (`46°→27°`)**: `easeOutExpo` snap zoom + micro shake + `"!!!"` comic sticker.
7. **Shots 07–09 (`13.5–20.8s`) — Rule Escalation Sequence**: Dutch low-angle + vertical crane + snap CU pushing the rule to an absurd extreme.
8. **Shots 10–13 (`20.8–30.2s`) — Midpoint Reversal / Audit**: Interior/arena lighting shift, Aura scanner VFX rings, authority boss confrontation, ceiling/background visual gag.
9. **Shot 14 (`30.2–33.4s`) — True Vertigo Dolly-Zoom (`34°→62°`)**: Subject stays locked in screen size while Clock Tower & street warp behind them; tension riser audio.
10. **Shot 15 (`33.4–36.8s`) — Hard `0 dB` Dead-Silence T-Pose Freeze**: BGM cuts completely to pure silence for 1.5–2.2 s as background crowd freezes in T-pose + `"???"` sticker.
11. **Shot 16 (`36.8–42.0s`) — Seamless Twist Loop**: Mirrors Shot 01 framing with a final glitch/prop twist + comment prompt looping cleanly back to `0.0s`.
