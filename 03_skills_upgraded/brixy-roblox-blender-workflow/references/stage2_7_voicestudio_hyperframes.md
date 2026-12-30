# Stage 2 (VoiceStudio) & Stage 7 (HyperFrames + FFmpeg + Whisper + WhisperSpeech) Playbook

Shared production playbook for both `brixy-roblox-blender-workflow` and `brixy-roblox-bloodshot-workflow`.

---

## Stage 2 — VoiceStudio (`debpalash/VoiceStudio`) Local Voice Generation

**VoiceStudio** is a `$0`, fully-local, open-source ElevenLabs alternative (`https://github.com/debpalash/VoiceStudio`, `https://voicestudio.sh`) with multi-engine TTS (OmniVoice, Kokoro, CosyVoice 3, Qwen3-TTS, etc.), zero-shot voice cloning, voice design, MCP, CLI, and an **ElevenLabs-compatible local HTTP API**.

### Install VoiceStudio
```bash
# One-command installer (Linux / macOS)
curl -fsSL https://voicestudio.sh/install | sh
```

### Supported Inline Expressive Tags (Drop Directly Into Stage 1 Scripts!)
| Effect | Inline Tag / Control | Engine Support |
| :--- | :--- | :--- |
| Timed pause | `[pause]`, `[pause 500ms]`, `[pause 1.5s]` | Every engine |
| Pacing & emphasis | `[slow]…[/slow]`, `[fast]…[/fast]`, `[emphasis]…[/emphasis]` | Speed-capable engines |
| Spell initialisms | `[spell]…[/spell]` or `[[TERM\|custom reading]]` | Every engine |
| Laughter / sigh | `[laughter]`, `[sigh]` | Default VoiceStudio (OmniVoice), CosyVoice 3 |
| Sharp audible breath | `[breath]` | CosyVoice 3 (opt-in) |
| Whispering | `style: "whisper"` (Voice Design / style field) | Style-capable engines |

### Generate Locked Stage 2 Voiceover via Local API (`127.0.0.1:3900`)
```bash
# Direct HTTP call (ElevenLabs-compatible endpoint — no cloud API key needed)
curl -s http://127.0.0.1:3900/elevenlabs/v1/text-to-speech/default?output_format=mp3_44100_128 \
  -H "Content-Type: application/json" \
  -d '{"text":"[slow]In this town, winter drops to minus forty.[/slow] [pause 600ms] Breaking three snow rules will get you erased from the map."}' \
  --output audio/line_01_narrator.mp3

# With word/character timestamps for instant shot & caption sync:
curl -s http://127.0.0.1:3900/elevenlabs/v1/text-to-speech/default/with-timestamps \
  -H "Content-Type: application/json" \
  -d '{"text":"Wait—stop! [pause 250ms] Did that snowbank just blink?"}' \
  --output audio/line_10_scout.json
```

```python
# Python SDK drop-in (points ElevenLabs client at local VoiceStudio)
from elevenlabs.client import ElevenLabs

client = ElevenLabs(base_url="http://127.0.0.1:3900/elevenlabs", api_key="local")
voices = client.voices.search().voices
audio = client.text_to_speech.convert(
    voice_id=voices[0].voice_id,
    text="Quiet morning. [pause 400ms] Good day to go home.",
    model_id="eleven_multilingual_v2",
    output_format="mp3_44100_128",
)
with open("audio/line_15_farmer.mp3", "wb") as f:
    for chunk in audio:
        f.write(chunk)
```

### Headless Server Fallback (WhisperSpeech / Kokoro-82M)
When running on a headless Linux VM where the VoiceStudio desktop server is not active:
- **WhisperSpeech (`https://github.com/WhisperSpeech/WhisperSpeech`)**: Open-source inverted-Whisper TTS (`pip install WhisperSpeech`) for natural neural narration & voice cloning.
- **Kokoro-82M** (or Edge-TTS): Fast multi-speaker local narration (`bm_george`, `am_michael`, `am_fenrir`, `bm_lewis`) normalized to `-14 LUFS`.

---

## Stage 7 — HyperFrames + FFmpeg + Whisper + WhisperSpeech Final Assembly

Replaces manual CapCut timeline dragging with a **100% deterministic, agent-controllable `$0` post-production stack**:

### 1. Word-Level Alignment & Pickup Lines (Whisper + WhisperSpeech)
```bash
# Install faster-whisper or use HyperFrames' built-in local transcriber (parakeet / whisper.cpp)
npx hyperframes models install parakeet   # optional faster model; whisper.cpp works out of the box
npx hyperframes transcribe audio/master_vo.wav --output captions/words.json

# Or standalone faster-whisper for exact per-word JSON timings:
python3 -c "
from faster_whisper import WhisperModel
import json
m = WhisperModel('small', compute_type='int8')
segs, _ = m.transcribe('audio/master_vo.wav', word_timestamps=True)
words = [{'w': w.word.strip(), 's': round(w.start,3), 'e': round(w.end,3)} for s in segs for w in s.words]
open('captions/words.json','w').write(json.dumps(words, indent=2))
"
```
- If Whisper reveals a slurred word or rushed twist pause, regenerate ONLY that pickup line via **VoiceStudio** (`127.0.0.1:3900/elevenlabs`) or **WhisperSpeech**, then re-splice cleanly with FFmpeg!

### 2. Programmatic Timeline, Animated Captions & Transitions (HyperFrames)
```bash
# Scaffold a 9:16 vertical HyperFrames composition around your rendered 3D shot plates
npx hyperframes init edit_project --non-interactive

# Place rendered Blender/Bloodshot shot clips + locked VO + SFX + BGM in index.html
# Use HyperFrames CLI media & timeline tools:
npx hyperframes timeline trim shot_03 --start 0.15
npx hyperframes audio-duck --voice audio/master_vo.wav --music audio/bgm.wav --duck 0.25
npx hyperframes normalize-audio audio/master_mix.wav --output audio/master_norm.wav

# Pre-render automated QA (checks contrast, caption overflow, missing fonts, empty first frame)
npx hyperframes check
npx hyperframes snapshot --at 0:01.5 --output qa/hook_preview.png

# Deterministic MP4 render (headless Chromium + FFmpeg)
npx hyperframes render --output out/hyperframes_edit.mp4
```

### 3. Cinema Mastering Pass (FFmpeg)
Apply final sharpening, hard `0 dB` dead-silence drops (e.g., `59.0–60.8s`), `-20 dB` BGM ducking, and broadcast loudness normalization (`-14.0 LUFS` / `-1.0 dBTP` / BT.709 H.264 High `CRF 15`):
```bash
ffmpeg -y -i out/hyperframes_edit.mp4 \
  -vf "cas=strength=0.34,format=yuv420p" \
  -af "volume=enable='between(t,59.0,60.8)':volume=0,loudnorm=I=-14:TP=-1.0:LRA=11" \
  -c:v libx264 -profile:v high -crf 15 -pix_fmt yuv420p \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -c:a aac -b:a 192k -movflags +faststart \
  out/final_master_9x16.mp4
```
