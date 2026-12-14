# Scene Lighting Shift Playbook (Exact Parameters, Triggers & Occasions)

One of the single biggest visual differences between cheap-looking Roblox animations (flat constant daylight throughout the entire video, like our Ep 1 & Ep 2 where `warmth_rb` stayed stuck at `-12.8` to `-18.2` and `deep_shadow_pct` stayed at `4.8–5.8%`) and viral 1M–22M view Roblox Shorts is **intentional, story-synchronized lighting shifts**.

Every preset below is already implemented in BOTH:
- **Roblox Studio:** `07_roblox_studio_and_cinema_pipeline/roblox_studio/luau/LightingShiftController.lua` (`Lighting.Technology = Future`)
- **Blender 4.x:** `07_roblox_studio_and_cinema_pipeline/blender_cinema/cinema_roblox_renderer.py` (Poly Haven CC0 HDRIs + Sun/Area/Point rigs + `AgX - Punchy` + Bloom)

---

## Master Lighting Shift Matrix (All 10 Viral Story Occasions)

| # | Story Occasion (WHEN) | Visual Shift (HOW) | Transition Speed | Roblox Studio Exact Values (`Future`) | Blender 4.x Exact Values (`AgX - Punchy`) | Target `luma_mean` / `warmth_rb` |
|---|---|---|---|---|---|---|
| 1 | **Normal World Setup / Frame-0 Hook** (0–15s) | Clean vibrant daylight, crisp shadows, bright sky readability | Cut-in (`0.0s`) | `ClockTime=14.5`, `Brightness=3.0`, `Exposure=+0.05`, `Atmo.Density=0.24`, `Bloom=0.22`, `Sat=+0.18` | HDRI `sunny_suburban_day` (`1.05`), Sun `4.2` (`5600K`), `GTAO=1.0`, `Bloom=0.12` | `135–155` / `+4 to +12` |
| 2 | **Emotional Realization / Heartfelt Bond / Ending Resolution** | Warm golden sunset glow, long shadows, soft lens bloom | Slow ease (`1.2–2.0s`) | `ClockTime=17.6`, `Brightness=3.4`, `Exposure=+0.15`, `Atmo.Color=(255,178,120)`, `Bloom=0.45`, `Contrast=+0.22` | HDRI `golden_hour_sunset` (`1.15`), Sun `4.6` (`3400K` low `24°`), cool blue Rim `320W`, `Bloom=0.16` | `120–145` / `+18 to +32` |
| 3 | **Betrayal / Dark Secret Reveal / Villain Entrance** | Instant drop in ambient light, cold blue shadows, heavy fog tightening around background | Fast ease (`0.35–0.60s`) or hard cut on beat | `ClockTime=22.8`, `Brightness=0.85`, `Exposure=-0.35`, `Atmo.Density=0.56`, `Tint=(185,205,255)`, `Sat=-0.18` | HDRI `dark_horror_night` (`0.35`), Moon Sun `1.1` (`7800K`), Rim light highlights eyes/silhouette, `Exposure=-0.25` | `42–75` / `-14 to -26` |
| 4 | **Power Awakening / Domain Expansion / Aura Burst** | Sky darkens so emissive aura/lightning pops; intense bloom + colored point light on hero's face | Snap (`0.12–0.25s`) | `ClockTime=19.2`, `Brightness=2.4`, `Exposure=+0.28`, `Bloom=1.15` (`Threshold=0.65`), `Contrast=+0.36`, `Sat=+0.35` | HDRI `neon_night_street` (`0.42`), emissive `vfx_power_aura` (`Strength=5.5–8.0`), colored PointLight `680W`, `Bloom=0.34` | `75–115` / high sat `>115` |
| 5 | **Impact Hit / Lightning Strike / Vine-Boom Shock Flash** | 2–3 frame (`0.08–0.12s`) blinding white/cyan exposure spike that snaps back into dark drama | Instant flash (`0.08s` in, `0.35s` out) | `FlashAndShift()` -> `Brightness=6.5`, `Exposure=+1.10`, `Bloom=1.80` for `0.10s`, then tween to target | Keyframe `Exposure=+1.4` for 2 frames + `PointLight=2500W` + `vfx_lightning_bolt` / `vfx_shockwave_impact`, decay over 8 frames | Spike `>220` (`bloom>15%`) |
| 6 | **Flashback / Childhood Memory / Tragic Backstory** | Warm desaturated sepia/amber haze + high bloom dreaminess + vignette | Cross-dissolve (`0.50–0.80s`) | `ClockTime=16.4`, `Atmo.Density=0.42`, `Tint=(255,235,200)`, `Sat=-0.35`, `Bloom=0.65`, `DOF.FarIntensity=0.45` | HDRI `golden_hour_sunset`, compositor Saturation `0.62`, warm amber tint, `DOF f/2.0`, `Bloom=0.28` | `130–155` / `+14 to +24` |
| 7 | **Horror Stalker / SCP / Monster Dread** | Pitch-dark background (`>40%` deep shadows), narrow flashlight cone or glowing monster eyes only | Hard cut or flicker (`0.15s`) | `ClockTime=0.5`, `Brightness=0.35`, `Atmo.Density=0.72`, SpotLight flashlight (`Angle=42°`, `Shadows=true`), glowing `Neon` eyes | HDRI `dark_horror_night` (`0.18`), SpotLight cone `450W`, volumetric scatter `0.03`, glowing character eyes (`emit=9.0`) | `22–52` / `-10 to -22` |
| 8 | **Comedic Freeze / Awkward Silence / "Wait What?" Punchline** | Instant flat desaturation OR dramatic spotlight dimming background by `-40%` while hero stays lit | Hard 1-frame cut on `0 dB` silence drop | `ColorCorrection.Saturation=-0.65`, `Brightness=-0.12`, hero key light stays bright | Drop World HDRI Strength `1.0 -> 0.25` in 1 frame + add frontal SpotLight on hero face | Sudden `Δluma = -28` |
| 9 | **Neon Urban Night / Street Chase / Robbery** | Deep indigo night sky + alternating warm orange streetlamp pools (`2800K`) + cyan/magenta signs | Cut on exterior transition | `ClockTime=23.5`, `Brightness=1.25`, `Bloom=0.95`, warm street `PointLight (255,180,85)` + neon `Part.Material=Neon` | HDRI `neon_night_street` (`0.42`), warm StreetLamp `420W (2800K)` + cyan/pink emissive signs + wet asphalt roughness `0.28` | `55–90` / dual warm/cool |
| 10 | **Interior Courtroom / Classroom / Bloxy Mart** | Controlled overhead soft studio/fluorescent fill + strong directional window sunbeams | Hard cut on door entry | `Indoor` ceiling `SurfaceLight`s + `SunRays.Intensity=0.14` + `DOF` focused on speaker (`FocusDistance=12`) | HDRI `indoor_studio_soft` (`0.65`), ceiling `AREA` lights (`5000K`) + warm window `SUN` rim | `110–140` / `-2 to +8` |

---

## Core Cinematography Rules for Lighting Shifts
1. **Never keep one flat lighting rig for an entire 2.5-minute video.** Top 3-minute viral Shorts average **3 to 6 intentional mood/lighting shifts** synchronized to Act 1 (Setup) → Inciting Incident → Midpoint Reversal → Darkest Moment → Climax Power/Twist → Resolution.
2. **Always pair lighting shifts with audio triggers:**
   - Dark betrayal drop ↔ low sub-bass boom (`80 Hz`) or `0 dB` dead silence (`0.35–0.75s`).
   - Power aura burst ↔ rising synth sweep + lightning crack + `god_titan_boss` or `shouting_overdrive` voice FX.
   - Shock flash ↔ Vine boom / glass shatter / bass drop (`> +6 dB` transient).
3. **Separate hero from background with a Rim Light:** Even in bright daylight, add a subtle back-side `AREA` or `PointLight` (cool blue in golden hour, warm orange in blue night) so the beveled Roblox head and shoulders pop sharply against the background.
