#!/usr/bin/env python3
"""Seamless Ep. 1 -> Ep. 2 combined master ("In This Town" 2-part mini-movie).

    python3 make_seamless_ep1_ep2.py ep1.mp4 ep2.mp4 out.mp4 [--overlap 0.40]

Visual bridge: Ep. 1 ends with the pink NO FEELINGS PERMIT flyer flying into the lens, Ep. 2 opens
on the same pink flyer fluttering away. Across a 0.40 s overlap a custom pink "permit" band wipes
left->right (xfade custom expression in GBR space), so Ep. 1's pink frame hands over to Ep. 2's pink
frame with a whip feel. Audio: equal-power crossfade + procedural whoosh accent, then two-pass
loudnorm of the whole film to -14 LUFS / -1 dBTP.
"""
import argparse, json, subprocess, sys, tempfile
from pathlib import Path

import numpy as np
from scipy.io import wavfile

sys.path.insert(0, "/home/antigravity/roblox-story-animation-kit/02_asset_library/audio")
import synth_sfx_bgm as S  # noqa: E402


def probe_dur(p: Path) -> float:
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]).strip())


def lufs(p: Path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(p), "-af", "loudnorm=I=-14:TP=-1:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    return json.loads(r.stderr[r.stderr.rindex("{"): r.stderr.rindex("}") + 1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ep1")
    ap.add_argument("ep2")
    ap.add_argument("out")
    ap.add_argument("--overlap", type=float, default=0.40)
    a = ap.parse_args()
    ep1, ep2, out = Path(a.ep1), Path(a.ep2), Path(a.out)
    d1 = probe_dur(ep1)
    off = d1 - a.overlap
    ov = a.overlap

    # Pink band (#F472B6) sweeping across; in gbrp planes are 0=G,1=B,2=R. P runs 1 -> 0.
    band = "(1-P)*W*1.6"
    expr = (f"if(lt(X,{band}-0.30*W),B,if(lt(X,{band}),"
            f"if(eq(PLANE,0),114,if(eq(PLANE,1),182,244)),A))")
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        whoosh = td / "whoosh.wav"
        w = S.sfx_whoosh(0.55) * 0.55
        wavfile.write(whoosh, S.SR, (np.clip(w, -1, 1) * 32767).astype(np.int16))
        pre = td / "pre.mp4"
        fc = (f"[0:v]format=gbrp[v0];[1:v]format=gbrp[v1];"
              f"[v0][v1]xfade=transition=custom:duration={ov}:offset={off:.3f}:expr='{expr}',format=yuv420p[v];"
              f"[0:a][1:a]acrossfade=d={ov}:c1=qsin:c2=qsin[ax];"
              f"[2:a]adelay={int((off - 0.10) * 1000)}|{int((off - 0.10) * 1000)}[wh];"
              f"[ax][wh]amix=inputs=2:duration=first:normalize=0[a]")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-stats", "-i", str(ep1), "-i", str(ep2), "-i", str(whoosh),
                        "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high",
                        "-c:a", "pcm_s16le", str(pre.with_suffix(".mkv"))], check=True)
        m = lufs(pre.with_suffix(".mkv"))
        af = (f"loudnorm=I=-14:TP=-1:LRA=9:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
              f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
        norm_wav = td / "norm.wav"
        norm2_wav = td / "norm2.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(pre.with_suffix(".mkv")), "-vn", "-af", af,
                        "-ar", "48000", "-ac", "2", str(norm_wav)], check=True)
        m2 = lufs(norm_wav)
        cur_i, cur_tp = float(m2["input_i"]), float(m2["input_tp"])
        chosen_wav = norm_wav
        if abs(cur_i - (-14.0)) > 0.20:
            gain = min(-14.0 - cur_i, (-1.0 - 0.15) - cur_tp)
            if abs(gain) > 0.05:
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(norm_wav), "-af", f"volume={gain:.2f}dB",
                                "-ar", "48000", "-ac", "2", str(norm2_wav)], check=True)
                chosen_wav = norm2_wav
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(pre.with_suffix(".mkv")), "-i", str(chosen_wav),
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
                        "-movflags", "+faststart", str(out)], check=True)
    f = lufs(out)
    print(f"[SEAMLESS] {out} | transition at {off:.2f}-{d1:.2f}s | {probe_dur(out):.2f}s | {f['input_i']} LUFS, TP {f['input_tp']} dBTP")


if __name__ == "__main__":
    main()
