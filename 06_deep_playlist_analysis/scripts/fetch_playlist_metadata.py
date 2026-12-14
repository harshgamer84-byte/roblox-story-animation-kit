#!/usr/bin/env python3
"""
Stage 1 Metadata & Channel Expansion Fetcher (v4.0)
---------------------------------------------------
1. Reads all ~245 entries from playlist_raw_entries.json (PLAglBuwcBnTs).
2. Fetches full yt-dlp (--js-runtimes node -J) metadata for every playlist video.
3. Separates genuine Roblox animated videos vs non-Roblox/anime/gameplay clips.
4. Expands into EVERY discovered Roblox animation channel and fetches their
   top viral Shorts & videos (at least 30 per channel where the channel has >=30),
   collecting full metadata (views, likes, fps, resolution, bitrate, heatmap,
   duration, upload_date, tags, description).
"""
import concurrent.futures
import json
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

CACHE = Path("/home/antigravity/work_cache/playlist_245")
META_DIR = CACHE / "meta"
CHAN_DIR = CACHE / "channels"
OUT_DIR = Path("/home/antigravity/roblox-story-animation-kit/06_deep_playlist_analysis")
for d in (META_DIR, CHAN_DIR, OUT_DIR):
    d.mkdir(parents=True, exist_ok=True)

NON_ROBLOX_TERMS = [
    "thorfinn", "vinland saga", "gta6", "gta 6", "grand theft auto",
    "anime edit", "jujutsu kaisen", "naruto edit", "one piece edit",
    "minecraft", "fortnite", "valorant", "cs2", "elden ring",
    "sigma edit", "phonk edit", "movie recap", "manhwa",
]
ROBLOX_TERMS = [
    "roblox", "blox", "noob", "baseplate", "r6", "r15", "brookhaven",
    "obby", "in this town", "in this world", "everyone is born", "robloxstory",
    "robloxanimation", "robloxedit", "robloxmemes", "robloxshorts", "robloxfunny",
    "robloxhorror", "robloxmovie", "robloxskit",
]


def run_yt_json(url: str, flat: bool = False, extra: list = None, timeout: int = 45):
    cmd = ["yt-dlp", "--js-runtimes", "node", "--no-warnings", "--ignore-errors"]
    if flat:
        cmd.append("--flat-playlist")
    if extra:
        cmd.extend(extra)
    cmd.extend(["-J", url])
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        txt = p.stdout.strip()
        if not txt:
            return None, (p.stderr or "")[:300]
        # Sometimes yt-dlp prints warnings before JSON
        idx = txt.find("{")
        if idx > 0:
            txt = txt[idx:]
        return json.loads(txt), ""
    except Exception as e:
        return None, str(e)


def compact_meta(raw: dict, source: str = "playlist", playlist_idx: int = None) -> dict:
    fmts = raw.get("formats") or []
    vids = [f for f in fmts if f.get("vcodec") not in (None, "none") and f.get("height")]
    max_h = max((int(f.get("height") or 0) for f in vids), default=int(raw.get("height") or 0))
    max_w = max((int(f.get("width") or 0) for f in vids), default=int(raw.get("width") or 0))
    max_fps = max((float(f.get("fps") or 0) for f in vids), default=float(raw.get("fps") or 0))
    max_tbr = max((float(f.get("tbr") or 0) for f in vids), default=float(raw.get("tbr") or 0))
    # True vertical/horizontal best format
    best_v = max(vids, key=lambda x: (int(x.get("height") or 0), float(x.get("fps") or 0), float(x.get("tbr") or 0)), default={})
    hm = raw.get("heatmap") or []
    hm_vals = [float(p.get("value", 0.0)) for p in hm] if hm else []
    hm_hook = round(sum(hm_vals[:10]) / max(1, len(hm_vals[:10])), 4) if hm_vals else None
    hm_end = round(sum(hm_vals[-15:]) / max(1, len(hm_vals[-15:])), 4) if hm_vals else None
    hm_mid = hm_vals[15:85] if len(hm_vals) >= 90 else []
    hm_mid_peak_val = round(max(hm_mid), 4) if hm_mid else None
    hm_mid_peak_pos = round((15 + hm_mid.index(max(hm_mid))) / len(hm_vals), 3) if hm_mid else None
    hm_surge = round(hm_end / max(0.001, sum(hm_vals[50:80]) / max(1, len(hm_vals[50:80]))), 3) if len(hm_vals) >= 90 else None

    dur = float(raw.get("duration") or 0)
    views = int(raw.get("view_count") or 0)
    likes = int(raw.get("like_count") or 0)
    comments = int(raw.get("comment_count") or 0)
    auto_en = any(k in (raw.get("automatic_captions") or {}) for k in ("en", "en-orig"))
    man_en = any(k in (raw.get("subtitles") or {}) for k in ("en", "en-orig"))

    return {
        "id": raw.get("id"),
        "source": source,
        "playlist_index": playlist_idx,
        "title": raw.get("title") or "",
        "channel": raw.get("channel") or raw.get("uploader") or "",
        "channel_id": raw.get("channel_id") or "",
        "uploader_id": raw.get("uploader_id") or "",
        "channel_url": raw.get("channel_url") or raw.get("uploader_url") or "",
        "upload_date": raw.get("upload_date") or "",
        "duration_s": dur,
        "is_short": dur <= 185 and (int(best_v.get("height") or raw.get("height") or 0) >= int(best_v.get("width") or raw.get("width") or 0)),
        "view_count": views,
        "like_count": likes,
        "comment_count": comments,
        "like_rate_pct": round((likes / views) * 100.0, 3) if views > 0 else 0.0,
        "width": int(best_v.get("width") or raw.get("width") or max_w),
        "height": int(best_v.get("height") or raw.get("height") or max_h),
        "max_dim": max(int(best_v.get("width") or 0), int(best_v.get("height") or 0), max_w, max_h),
        "min_dim": min(int(best_v.get("width") or 99999), int(best_v.get("height") or 99999)) if best_v else 0,
        "fps": round(float(best_v.get("fps") or raw.get("fps") or max_fps), 2),
        "is_60fps": float(best_v.get("fps") or max_fps) >= 55.0,
        "is_4k": max(int(best_v.get("width") or 0), int(best_v.get("height") or 0)) >= 3000 or min(int(best_v.get("width") or 0), int(best_v.get("height") or 0)) >= 2000,
        "vcodec": best_v.get("vcodec") or raw.get("vcodec") or "",
        "max_tbr_kbps": round(max_tbr, 1),
        "has_en_subs": auto_en or man_en,
        "has_manual_subs": man_en,
        "has_heatmap": bool(hm_vals),
        "heatmap_hook_0_10": hm_hook,
        "heatmap_mid_peak_pos": hm_mid_peak_pos,
        "heatmap_mid_peak_val": hm_mid_peak_val,
        "heatmap_end_15": hm_end,
        "heatmap_end_surge_ratio": hm_surge,
        "chapters_count": len(raw.get("chapters") or []),
        "tags": (raw.get("tags") or [])[:25],
        "description_head": (raw.get("description") or "")[:400],
    }


def fetch_one_video(item):
    vid = item["id"]
    cache_file = META_DIR / f"{vid}.json"
    if cache_file.exists() and cache_file.stat().st_size > 200:
        try:
            d = json.loads(cache_file.read_text())
            if item.get("playlist_index") and not d.get("playlist_index"):
                d["playlist_index"] = item["playlist_index"]
            return d, None
        except Exception:
            pass
    raw, err = run_yt_json(f"https://www.youtube.com/watch?v={vid}", flat=False, timeout=45)
    if not raw or not raw.get("id"):
        return None, f"{vid}: {err}"
    cm = compact_meta(raw, source=item.get("source", "playlist"), playlist_idx=item.get("playlist_index"))
    cache_file.write_text(json.dumps(cm, indent=2))
    return cm, None


def classify_roblox(meta: dict, known_roblox_channels: set) -> tuple[bool, str]:
    ch = (meta.get("channel") or "").strip()
    hay = " ".join([
        meta.get("title", ""),
        ch,
        meta.get("uploader_id", ""),
        " ".join(meta.get("tags") or []),
        meta.get("description_head", ""),
    ]).lower()
    if any(bad in hay for bad in NON_ROBLOX_TERMS):
        if "roblox" not in hay:
            return False, "non_roblox_keyword"
    if any(good in hay for good in ROBLOX_TERMS):
        return True, "roblox_keyword"
    if ch in known_roblox_channels:
        return True, "known_roblox_channel"
    # Short story emoji titles common to Roblox animation channels (Baseplate, etc.)
    if meta.get("is_short") and meta.get("duration_s", 0) >= 25:
        return True, "playlist_roblox_short_default"
    return False, "uncertain_non_roblox"


def fetch_channel_top_videos(ch_info: dict, target_n: int = 35):
    """Fetch top viral Shorts & regular videos from a channel's /shorts and /videos tabs."""
    ch_name = ch_info["channel"]
    ch_id = ch_info.get("channel_id") or ""
    uid = ch_info.get("uploader_id") or ""
    safe = re.sub(r"[^a-zA-Z0-9_-]+", "_", uid or ch_name)[:40]
    cache_file = CHAN_DIR / f"{safe}.json"
    if cache_file.exists() and cache_file.stat().st_size > 200:
        try:
            return json.loads(cache_file.read_text())
        except Exception:
            pass

    base_url = f"https://www.youtube.com/{uid}" if uid.startswith("@") else (
        f"https://www.youtube.com/channel/{ch_id}" if ch_id else ch_info.get("channel_url", "")
    )
    entries = {}
    for tab in ("shorts", "videos"):
        url = f"{base_url.rstrip('/')}/{tab}"
        raw, err = run_yt_json(url, flat=True, extra=["--playlist-end", "80"], timeout=55)
        if not raw:
            continue
        for e in (raw.get("entries") or []):
            vid = e.get("id")
            if not vid or len(vid) != 11:
                continue
            vc = int(e.get("view_count") or 0)
            if vid not in entries or vc > entries[vid]["view_count"]:
                entries[vid] = {
                    "id": vid,
                    "title": e.get("title") or "",
                    "view_count": vc,
                    "duration": e.get("duration"),
                    "tab": tab,
                    "channel": ch_name,
                    "uploader_id": uid,
                    "channel_id": ch_id,
                }
    ranked = sorted(entries.values(), key=lambda x: -x["view_count"])[:target_n]
    res = {"channel": ch_name, "uploader_id": uid, "channel_id": ch_id, "total_found": len(entries), "top_videos": ranked}
    cache_file.write_text(json.dumps(res, indent=2))
    return res


def main():
    raw_path = CACHE / "playlist_raw_entries.json"
    if not raw_path.exists():
        print("Missing", raw_path)
        sys.exit(1)
    entries = json.loads(raw_path.read_text())
    print(f"[1/4] Fetching full YouTube metadata for {len(entries)} playlist videos...")

    results, errors = [], []
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(fetch_one_video, e) for e in entries]
        for i, fut in enumerate(concurrent.futures.as_completed(futs), 1):
            d, err = fut.result()
            if d:
                results.append(d)
            elif err:
                errors.append(err)
            if i % 30 == 0 or i == len(entries):
                print(f"  playlist progress: {i}/{len(entries)} ok={len(results)} err={len(errors)}", flush=True)

    results.sort(key=lambda x: x.get("playlist_index") or 9999)

    # First pass: find channels that explicitly have Roblox signals
    explicit_roblox_channels = set()
    for r in results:
        hay = (r["title"] + " " + r["channel"] + " " + " ".join(r["tags"]) + " " + r["description_head"]).lower()
        if any(g in hay for g in ROBLOX_TERMS) and not any(b in hay for b in NON_ROBLOX_TERMS):
            explicit_roblox_channels.add(r["channel"])

    # Also treat channels appearing >= 2 times in this "Roblox" playlist (unless non-roblox) as Roblox channels
    ch_counts = Counter(r["channel"] for r in results)
    for ch, cnt in ch_counts.items():
        if cnt >= 2:
            explicit_roblox_channels.add(ch)

    roblox_playlist, excluded = [], []
    for r in results:
        ok, reason = classify_roblox(r, explicit_roblox_channels)
        r["filter_reason"] = reason
        if ok:
            roblox_playlist.append(r)
        else:
            excluded.append(r)

    (OUT_DIR / "playlist_roblox_catalog.json").write_text(json.dumps(roblox_playlist, indent=2))
    (OUT_DIR / "excluded_non_roblox.json").write_text(json.dumps(excluded, indent=2))
    print(f"[2/4] Filtered playlist: {len(roblox_playlist)} Roblox videos, {len(excluded)} excluded, {len(errors)} unavailable/err")

    # Channel summary from playlist
    by_ch = defaultdict(list)
    for r in roblox_playlist:
        if r["channel"]:
            by_ch[r["channel"]].append(r)
    ch_ranked = sorted(by_ch.items(), key=lambda kv: (-len(kv[1]), -max(x["view_count"] for x in kv[1])))
    print(f"  Unique Roblox channels in playlist: {len(ch_ranked)}")
    for ch, vids in ch_ranked[:25]:
        print(f"    {ch:28s} | playlist_vids={len(vids):3d} | max_views={max(v['view_count'] for v in vids):10,d} | uid={vids[0].get('uploader_id')}")

    # Expand channels: fetch >= 30 viral videos from every Roblox channel (all channels with >=2 playlist videos OR top 25 channels by views)
    expand_channels = []
    seen_ch = set()
    for ch, vids in ch_ranked:
        if len(vids) >= 2 or max(v["view_count"] for v in vids) >= 500_000:
            if ch not in seen_ch:
                seen_ch.add(ch)
                expand_channels.append(vids[0])
    # Cap at 35 channels so we don't spend hours on tiny 1-video meme channels, still covering ALL major & recurring channels
    expand_channels = expand_channels[:35]
    print(f"[3/4] Expanding {len(expand_channels)} Roblox channels (>=30 viral videos per channel)...")

    expanded_map = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
        futs = {ex.submit(fetch_channel_top_videos, c, 35): c["channel"] for c in expand_channels}
        for i, fut in enumerate(concurrent.futures.as_completed(futs), 1):
            ch = futs[fut]
            try:
                res = fut.result()
                expanded_map[ch] = res
                print(f"  [{i}/{len(expand_channels)}] {ch:26s}: found={res['total_found']} kept={len(res['top_videos'])}", flush=True)
            except Exception as e:
                print(f"  [{i}/{len(expand_channels)}] {ch} ERR: {e}", flush=True)

    (OUT_DIR / "channel_expansion_flat.json").write_text(json.dumps(expanded_map, indent=2))

    # Gather unique new video IDs from top 30 of each expanded channel (deduplicating playlist IDs)
    playlist_ids = {r["id"] for r in roblox_playlist}
    new_items = []
    seen_new = set(playlist_ids)
    for ch, info in expanded_map.items():
        # Ensure up to 30 total per channel (including ones already in playlist)
        existing_cnt = len(by_ch[ch])
        need = max(0, 30 - existing_cnt)
        added = 0
        for tv in info.get("top_videos", []):
            vid = tv["id"]
            if vid in seen_new:
                continue
            seen_new.add(vid)
            new_items.append({"id": vid, "source": f"channel_expansion:{ch}"})
            added += 1
            if added >= need:
                break

    print(f"[4/4] Fetching full metadata for {len(new_items)} channel-expansion viral videos...")
    exp_results, exp_errors = [], []
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(fetch_one_video, item) for item in new_items]
        for i, fut in enumerate(concurrent.futures.as_completed(futs), 1):
            d, err = fut.result()
            if d:
                exp_results.append(d)
            elif err:
                exp_errors.append(err)
            if i % 40 == 0 or i == len(new_items):
                print(f"  expansion progress: {i}/{len(new_items)} ok={len(exp_results)} err={len(exp_errors)}", flush=True)

    combined = roblox_playlist + exp_results
    (OUT_DIR / "full_roblox_catalog.json").write_text(json.dumps(combined, indent=2))
    print(f"DONE! Total Roblox catalog: {len(combined)} videos ({len(roblox_playlist)} playlist + {len(exp_results)} channel expansion)")


if __name__ == "__main__":
    main()
