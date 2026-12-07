#!/usr/bin/env python3
"""Discover and catalog the 96-video benchmark dataset:
  - 36 user-provided Shorts
  - Top 30 niche Shorts (deduplicated, sorted by views, channel-balanced)
  - Top 30 niche Longform videos (16:9, >=185s, sorted by views, channel-balanced)
"""
import concurrent.futures
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

OUT_DIR = Path('/home/antigravity/roblox-story-animation-kit/01_analysis')
CACHE_DIR = Path('/home/antigravity/work_cache/meta')
OUT_DIR.mkdir(parents=True, exist_ok=True)
CACHE_DIR.mkdir(parents=True, exist_ok=True)

USER_36_IDS = [
    'g2J1K8Lk0Bo', 'SwRZI3YFIJg', 'rCROKD2hs1M', 'gGgp5NuYVK0',
    '412lMN2Z1ts', '3zXcKhF4-RA', 'KsasTF2eo6Y', 'YUEdYL9el7E',
    '5G4Ze_X--hQ', 'RJ2Pgm7O3NM', 'TIF6CRz5FgY', 'ZEQSnjoKMAY',
    'pdn2KtTsBjQ', 'QfgZ4FuDoeU', 'wXYkRc_w99Q', 'rWu0XI8iUi4',
    '5Ay1pnX6n-A', 'Juv4kVZf-TY', '3u5oCX1Uk70', 'iRpD9-edQg8',
    'p5zF93fK1Rw', 'JIrssBH6QJw', '2uwQhltWbVY', 'nl5rSE7Xokg',
    'YmAu7EyW-Hw', 'H6PqCbglx20', 'WKEnQawNCRo', 'p6aw6FHbVnE',
    'h4ors4Jpvkk', 'C52ZW_tr_Zw', 'G9snTWfJR5s', 'FsECBsRxCTw',
    'T6Cll8kQJdc', '3kO7IW2Tcck', '4SfupkVCB2w', 't_LvyR8hYgA',
]

EXTRA_CHANNELS = [
    '@Gneef', '@ItsBaseplate', '@Baseplate', '@ZeroRobloxTV',
    '@GreenBroRants', '@TskyeTheRock', '@butterbloxe', '@bloxetales',
    '@Wuiby', '@SmurfyBlox', '@Doodlestorian', '@Xenost',
    '@AzureBlox', '@TeamDeam', '@studonomy', '@InThisSeed',
    '@OrangJuiceRoblox', '@ragoonblox', '@Bummer28', '@BloxReverie',
]

LONGFORM_SEARCHES = [
    'ytsearch25:in this town roblox animation story',
    'ytsearch25:in this world roblox animation story',
    'ytsearch20:roblox animation full movie story',
    'ytsearch20:roblox stories compilation animation',
]

SHORTS_SEARCHES = [
    'ytsearch25:in this town roblox shorts animation',
    'ytsearch25:in this world roblox animation #shorts',
]


def run_ytdlp_json(target, extra_args=None, timeout=60):
    cmd = ['yt-dlp', '--js-runtimes', 'node', '--no-warnings', '--skip-download', '-J']
    if extra_args:
        cmd.extend(extra_args)
    cmd.append(target)
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        if p.returncode != 0 or not p.stdout.strip():
            return None
        return json.loads(p.stdout)
    except Exception:
        return None


def fetch_video_meta(vid):
    cache_file = CACHE_DIR / f'{vid}.json'
    if cache_file.exists():
        try:
            return json.loads(cache_file.read_text())
        except Exception:
            pass
    data = run_ytdlp_json(f'https://www.youtube.com/watch?v={vid}', timeout=45)
    if data:
        slim = {
            'id': data.get('id', vid),
            'title': data.get('title', ''),
            'channel': data.get('channel') or data.get('uploader') or '',
            'uploader_id': data.get('uploader_id', ''),
            'channel_url': data.get('channel_url') or data.get('uploader_url') or '',
            'duration': data.get('duration') or 0,
            'view_count': data.get('view_count') or 0,
            'like_count': data.get('like_count') or 0,
            'comment_count': data.get('comment_count') or 0,
            'upload_date': data.get('upload_date', ''),
            'width': data.get('width') or 0,
            'height': data.get('height') or 0,
            'fps': data.get('fps') or 0,
            'vcodec': data.get('vcodec', ''),
            'acodec': data.get('acodec', ''),
            'asr': data.get('asr') or 0,
            'tbr': data.get('tbr') or 0,
            'tags': data.get('tags') or [],
            'categories': data.get('categories') or [],
            'description': (data.get('description') or '')[:2000],
            'webpage_url': data.get('webpage_url', f'https://www.youtube.com/watch?v={vid}'),
            'has_auto_subs': bool((data.get('automatic_captions') or {}).get('en')),
            'has_manual_subs': bool((data.get('subtitles') or {}).get('en')),
            'chapters': data.get('chapters') or [],
            'heatmap': data.get('heatmap') or [],
        }
        cache_file.write_text(json.dumps(slim, indent=2))
        return slim
    return None


def flat_list(url, max_items=15):
    data = run_ytdlp_json(url, ['--flat-playlist', '--playlist-end', str(max_items)], timeout=45)
    if not data:
        return []
    entries = data.get('entries') or []
    out = []
    for e in entries:
        if not e or not e.get('id'):
            continue
        out.append({
            'id': e['id'],
            'title': e.get('title', ''),
            'channel': e.get('channel') or e.get('uploader') or data.get('channel') or data.get('uploader') or '',
            'uploader_id': e.get('uploader_id') or data.get('uploader_id') or '',
            'duration': e.get('duration') or 0,
            'view_count': e.get('view_count') or 0,
            'url': e.get('url') or f"https://www.youtube.com/watch?v={e['id']}",
        })
    return out


def main():
    print('=== Step 1: Fetching metadata for 36 user-provided Shorts ===', flush=True)
    user_meta = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(fetch_video_meta, vid): vid for vid in USER_36_IDS}
        for fut in concurrent.futures.as_completed(futs):
            vid = futs[fut]
            res = fut.result()
            if res:
                res['cohort'] = 'user_36_shorts'
                user_meta[vid] = res
                print(f'  [OK] {vid} | {res["uploader_id"] or res["channel"]} | {res["duration"]}s | {res["view_count"]:,} views | {res["title"][:45]}', flush=True)
            else:
                print(f'  [FAIL] {vid}', flush=True)

    channels = set(EXTRA_CHANNELS)
    for m in user_meta.values():
        uid = m.get('uploader_id')
        if uid and uid.startswith('@'):
            channels.add(uid)

    print(f'\n=== Step 2: Discovering Shorts & Longform across {len(channels)} channels + searches ===', flush=True)
    short_cands = {}
    long_cands = {}
    tasks = []
    for ch in sorted(channels):
        tasks.append(('short', f'https://www.youtube.com/{ch}/shorts?view=0&sort=p', 12))
        tasks.append(('long', f'https://www.youtube.com/{ch}/videos?view=0&sort=p', 12))
    for q in SHORTS_SEARCHES:
        tasks.append(('short_search', q, 25))
    for q in LONGFORM_SEARCHES:
        tasks.append(('long_search', q, 25))

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        futs = {ex.submit(flat_list, url, n): (kind, url) for kind, url, n in tasks}
        for fut in concurrent.futures.as_completed(futs):
            kind, url = futs[fut]
            items = fut.result()
            for it in items:
                vid = it['id']
                if len(vid) != 11:
                    continue
                if vid in USER_36_IDS:
                    continue
                dur = it.get('duration') or 0
                if kind == 'short' or (kind == 'short_search' and 0 < dur <= 185):
                    if vid not in short_cands or (it.get('view_count') or 0) > (short_cands[vid].get('view_count') or 0):
                        short_cands[vid] = it
                elif kind == 'long' or (kind == 'long_search' and dur >= 185):
                    if dur == 0 or dur >= 185:
                        if vid not in long_cands or (it.get('view_count') or 0) > (long_cands[vid].get('view_count') or 0):
                            long_cands[vid] = it

    print(f'  Found {len(short_cands)} candidate Shorts, {len(long_cands)} candidate Longform', flush=True)

    # Sort candidates by views, take top 55 of each to fetch full metadata so we can accurately filter exact aspect/duration & cap per channel
    top_short_ids = [x['id'] for x in sorted(short_cands.values(), key=lambda d: d.get('view_count') or 0, reverse=True)[:55]]
    top_long_ids = [x['id'] for x in sorted(long_cands.values(), key=lambda d: d.get('view_count') or 0, reverse=True)[:65]]

    print('\n=== Step 3: Fetching full metadata for top candidates ===', flush=True)
    fetched_shorts = []
    fetched_longs = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        sfuts = [ex.submit(fetch_video_meta, vid) for vid in top_short_ids]
        lfuts = [ex.submit(fetch_video_meta, vid) for vid in top_long_ids]
        for fut in concurrent.futures.as_completed(sfuts):
            r = fut.result()
            if r and r['duration'] > 0 and r['duration'] <= 185 and (r['height'] >= r['width'] or r['height'] == 0):
                fetched_shorts.append(r)
        for fut in concurrent.futures.as_completed(lfuts):
            r = fut.result()
            # Longform: horizontal (width > height), duration between 180s and 3600s (avoid 10hr loops), Roblox/Minecraft/story relevant
            if r and 180 <= r['duration'] <= 3600 and r['width'] > r['height']:
                fetched_longs.append(r)

    def pick_balanced(items, target=30, max_per_channel=4):
        items = sorted(items, key=lambda d: d.get('view_count') or 0, reverse=True)
        picked, seen = [], set()
        ch_counts = Counter()
        for cap in (max_per_channel, max_per_channel + 3, 99):
            for it in items:
                if len(picked) >= target:
                    break
                if it['id'] in seen:
                    continue
                ch = (it.get('uploader_id') or it.get('channel') or 'unknown').lower()
                if ch_counts[ch] < cap:
                    picked.append(it)
                    seen.add(it['id'])
                    ch_counts[ch] += 1
        return picked

    top_30_shorts = pick_balanced(fetched_shorts, 30, max_per_channel=4)
    for m in top_30_shorts:
        m['cohort'] = 'top_30_shorts'
    top_30_longs = pick_balanced(fetched_longs, 30, max_per_channel=4)
    for m in top_30_longs:
        m['cohort'] = 'top_30_longform'

    ordered_user = [user_meta[vid] for vid in USER_36_IDS if vid in user_meta]
    catalog = {
        'summary': {
            'user_36_count': len(ordered_user),
            'user_36_missing': [vid for vid in USER_36_IDS if vid not in user_meta],
            'top_30_shorts_count': len(top_30_shorts),
            'top_30_longform_count': len(top_30_longs),
            'total_videos': len(ordered_user) + len(top_30_shorts) + len(top_30_longs),
        },
        'videos': ordered_user + top_30_shorts + top_30_longs,
    }
    out_path = OUT_DIR / 'video_catalog_96.json'
    out_path.write_text(json.dumps(catalog, indent=2))
    print('\n=== Discovery Complete ===', flush=True)
    print(json.dumps(catalog['summary'], indent=2), flush=True)
    print(f'Saved to {out_path}', flush=True)


if __name__ == '__main__':
    main()
