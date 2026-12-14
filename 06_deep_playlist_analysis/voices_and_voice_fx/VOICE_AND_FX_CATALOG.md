# Voice Archetypes & Complete Voice Effects Catalog (v4.0)

This directory stores our **complete reusable Voice Effects Rack** (`voice_fx_rack.py`) + **16 verified demo `.wav` files** (`demo_wavs/fx_*.wav`) + copyright-safe Kokoro-82M voice mappings tuned to match every viral Roblox animation archetype.

> **Important Note on "Copying" Voices:** To keep your YouTube channel 100% safe from voice-cloning copyright/impersonation takedowns, we match the exact **acoustic profile** (pitch F0 range, speaking rate WPM, broadcast EQ curve, compression, and character DSP effects) using royalty-free local **Kokoro-82M** voices + our 16-preset FFmpeg DSP rack instead of stealing a specific YouTuber's copyrighted personal voice print.

---

## 1. Channel Archetype Voice Profiles (Kokoro-82M + Target Acoustics)

| Viral Archetype / Channel Style | Target F0 (Hz) | Target WPM | Recommended Kokoro-82M Voice | Default Voice FX Preset |
|---|---:|---:|---|---|
| **4K60 Story Masters** (Gneef, GreenBroRants, Noobified) | `140–185 Hz` | `215–245 WPM` | `am_michael` / `af_heart` (speed `1.12`) | `clean_broadcast` (+ `shouting_overdrive` on punchlines) |
| **1080p60 World-Rule Storytellers** (Baseplate, butter blox, Crownster, Tskye) | `125–155 Hz` | `195–230 WPM` | `am_adam` / `am_michael` (speed `1.08`) | `clean_broadcast` |
| **30fps Cinematic & Serialized** (ZerO, PS44MOVIES, Negustory) | `105–135 Hz` | `175–205 WPM` | `bm_george` / `am_fenrir` (speed `1.04`) | `clean_broadcast` + `courtroom_hall` on dramatic lines |
| **Dark Horror / SCP Serials** (Ragoon, Kinto, Volze, RoStoriez) | `95–128 Hz` | `155–185 WPM` | `am_fenrir` / `bm_george` (speed `0.98`) | `clean_broadcast` + `ghost_spirit` / `telepathy_inner` / `muffled_underwater` |
| **Anime Power / Domain Clash** (00fer, Brixy, Bummer, Smurfy) | `120–170 Hz` | `200–240 WPM` | `am_michael` + `am_fenrir` (bosses) | `clean_broadcast` + `god_titan_boss` + `demon_corrupted` + `shouting_overdrive` |
| **Social / School / Comedy Skits** (onca, Jake's World, itsRedBear) | `150–230 Hz` | `210–255 WPM` | `af_bella` / `af_heart` / `am_michael` | `clean_broadcast` + `kid_helium_panic` + `telephone_call` |

---

## 2. All 16 Saved Voice Effects (`voice_fx_rack.py` & `demo_wavs/`)

Run on any speech file:
```bash
python3 voice_fx_rack.py --input speech.wav --preset god_titan_boss --out boss.wav
python3 voice_fx_rack.py --input speech.wav --preset all --out ./fx_preview/
```

| # | Preset Name | Story Occasion / Character | Verified Demo File |
|---:|---|---|---|
| 1 | `clean_broadcast` | Main viral narrator polish (`+3.2dB @ 3.2kHz` presence, `+2dB @ 9.5kHz` air, 4:1 comp) | `demo_wavs/fx_clean_broadcast.wav` |
| 2 | `god_titan_boss` | Ancient gods, S-rank bosses, giant titans, cosmic warnings (`0.74×` pitch + cavern reverb) | `demo_wavs/fx_god_titan_boss.wav` |
| 3 | `demon_corrupted` | Villain reveal, cursed spirit, shadow monster (`0.78×` pitch + ring-mod grit + dark echo) | `demo_wavs/fx_demon_corrupted.wav` |
| 4 | `radio_walkie_talkie` | Police dispatch, security guard, military comms (`420–2800Hz` bandpass + bitcrush) | `demo_wavs/fx_radio_walkie_talkie.wav` |
| 5 | `megaphone_pa` | Mayor broadcast, town alarm, school loudspeaker (`550–3400Hz` + slapback echo) | `demo_wavs/fx_megaphone_pa.wav` |
| 6 | `ghost_spirit` | Ghosts, spirits, haunted whispers (`1.06×` ethereal pitch + chorus + 4-tap reverb) | `demo_wavs/fx_ghost_spirit.wav` |
| 7 | `telepathy_inner` | Inner monologue, mind-reading, system voice inside head | `demo_wavs/fx_telepathy_inner.wav` |
| 8 | `robot_ai_mech` | System HUD announcer, cashier printer bot, mech suit (metallic flanger + bitcrush) | `demo_wavs/fx_robot_ai_mech.wav` |
| 9 | `glitch_error` | Reality glitch, `SYSTEM ERROR`, corrupted timeline (19Hz stutter tremolo + harsh crush) | `demo_wavs/fx_glitch_error.wav` |
| 10 | `kid_helium_panic` | Child character, tiny sidekick, panic squeak (`1.30×` pitch up preserving tempo) | `demo_wavs/fx_kid_helium_panic.wav` |
| 11 | `telephone_call` | Phone call dialogue, voicemail, secret warning (`320–3000Hz` narrowband) | `demo_wavs/fx_telephone_call.wav` |
| 12 | `muffled_underwater` | Underwater, behind closed door, trapped inside helmet/box (`420Hz` steep LPF) | `demo_wavs/fx_muffled_underwater.wav` |
| 13 | `flashback_memory` | Childhood memory, tragic backstory, dream sequence (warm filtered multi-echo) | `demo_wavs/fx_flashback_memory.wav` |
| 14 | `shouting_overdrive` | Comedic rage scream, meme freakout, anime battle yell (`+9dB` hard limited bark) | `demo_wavs/fx_shouting_overdrive.wav` |
| 15 | `slowmo_time_freeze` | Time-stop reveal, dramatic betrayal slow-mo (`0.76×` slowed pitch + sub wash) | `demo_wavs/fx_slowmo_time_freeze.wav` |
| 16 | `courtroom_hall` | Judge, mayor speech, castle throne room, school assembly (medium stone hall reverb) | `demo_wavs/fx_courtroom_hall.wav` |
