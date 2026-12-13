#!/usr/bin/env python3
"""Apply the v3.2 repo upgrades to the user's uploaded Ep. 1 / Ep. 2 Blender renderers.

Reads the two original v3.1 scripts and writes upgraded copies next to this file:
    ep1_gravity_optional_v3_2.py
    ep2_feelings_permit_v3_2.py

Every patch is an exact string replacement that MUST match (asserted), so the upgrade is
fully reproducible and reviewable. Upgrades (from roblox-story-animation-kit v3 knowledge):
  * `vm720` preset (720x1280 @ 24 fps, 3 TAA samples) sized for CPU-only (llvmpipe) VMs.
  * `--frames-only` (render PNG/JPG frames, master audio + captions in ep_audio_master.py)
    and `--shot-sheet` (one mid-frame per shot for fast visual QA before full renders).
  * AgX "Punchy" look + lower exposure (saturation 0.45-0.75 / brightness 0.27-0.55 target),
    EEVEE-legacy bloom/GTAO instead of the CPU compositor glare on the fast preset.
  * Zero-clip fix: hand boxes were coplanar with forearm boxes (visible z-fighting stripes
    at every cuff in the benchmark frames) -> narrower hand, moved below the sleeve.
  * Hazy, lower and farther mountain ring (grey pyramids dominated the Shot 01 hook).
  * Camera grammar fixes found in the benchmark frames (Ep. 1 Shot 06 over-tight pigeon,
    Ep. 1 Shot 10 Arthur's arm blocking the Mayor).
  * Seamless Ep. 1 -> Ep. 2 bridge: Ep. 1 Shot 16's pink NO FEELINGS PERMIT flyer now flies
    at the lens on the final beat and Ep. 2 Shot 01 opens on the same pink flyer fluttering
    away to reveal the golden-hour Craftsman street.
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
UP = Path("/home/antigravity/upload/0c86361e-ee1d-416e-abbf-19c91f87dd86")
SRC_EP1 = UP / "Blender_4.x_+_Mixamo_CMU_Mocap_+_Kokoro-82M_2K_60fps_Renderer_(Ep._1_v3.1_Synced).py"
SRC_EP2 = UP / "Blender_4.x_Ep._2_(72s,_26-Shot)_+_Mixamo_CMU_Mocap_+_Kokoro-82M_2K_60fps_Renderer.py"


def patch(src: str, old: str, new: str, count: int = 1, label: str = "") -> str:
    n = src.count(old)
    assert n == count, f"[{label}] expected {count} match(es), found {n}:\n{old[:160]}"
    return src.replace(old, new)


TUNING_FN = '''
# =============================================================================
# v3.2 REPO UPGRADES: RENDER TUNING, SHOT-SHEET QA & FRAMES-ONLY OUTPUT
# =============================================================================
def apply_v32_render_tuning(scene, preset: str):
    """AgX Punchy grade + EEVEE-legacy bloom/GTAO (fast on CPU-only llvmpipe VMs)."""
    vs = scene.view_settings
    try:
        looks = [i.identifier for i in vs.bl_rna.properties["look"].enum_items]
        for cand in ("AgX - Punchy", "AgX - Medium High Contrast", "Punchy", "Medium High Contrast"):
            if cand in looks:
                vs.look = cand
                break
    except Exception:
        pass
    vs.exposure = -0.20
    ee = scene.eevee
    fast = preset in ("vm540", "vm720", "preview")
    vfast = (preset == "vm540")
    for attr, val in (
        ("use_gtao", not vfast), ("gtao_distance", 0.9), ("gtao_factor", 1.15),
        ("use_soft_shadows", not fast),
        ("shadow_cube_size", "512" if vfast else "1024"),
        ("shadow_cascade_size", "1024" if vfast else "2048"),
        ("use_shadow_high_bitdepth", True),
        ("use_bloom", True), ("bloom_threshold", 1.25), ("bloom_intensity", 0.045),
        ("bloom_radius", 5.5), ("use_ssr", False),
    ):
        if hasattr(ee, attr):
            try:
                setattr(ee, attr, val)
            except Exception:
                pass
    if fast and scene.render.engine == "BLENDER_EEVEE":
        # EEVEE-legacy bloom replaces the CPU compositor FOG_GLOW (~1.3 s/frame saved on 2 vCPUs)
        scene.use_nodes = False


def render_shot_sheet(scene, out_dir: Path):
    """Render ONE mid-frame per shot as JPG for fast visual QA before the full render."""
    out_dir.mkdir(parents=True, exist_ok=True)
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 92
    fps = scene.render.fps
    for s in SHOTS:
        mid = 0.5 * (s["start"] + s["end"])
        if s["id"] == SHOTS[-1]["id"]:
            mid = s["end"] - 0.50  # last shot: check the hero ending beat
        f = max(1, min(scene.frame_end, int(round(mid * fps)) + 1))
        scene.frame_set(f)
        scene.render.filepath = str(out_dir / f"shot{s['id']:02d}_{s['tag']}_f{f:04d}.jpg")
        bpy.ops.render.render(write_still=True)
        print(f"[SHEET] shot {s['id']:02d} -> frame {f}")
    for bname, bf in (("first", 1), ("last", scene.frame_end)):
        scene.frame_set(bf)
        scene.render.filepath = str(out_dir / f"bridge_{bname}_f{bf:04d}.jpg")
        bpy.ops.render.render(write_still=True)
        print(f"[SHEET] bridge_{bname} -> frame {bf}")

'''

ARGS_ADD = '''    p.add_argument("--frames-only", action="store_true", help="Render frames only (audio/captions/mux via ep_audio_master.py)")
    p.add_argument("--shot-sheet", action="store_true", help="Render one mid-frame JPG per shot for visual QA, then exit")
    p.add_argument("--frame-start", type=int, default=0, help="Optional sub-range start (parallel chunk rendering)")
    p.add_argument("--frame-end", type=int, default=0, help="Optional sub-range end (parallel chunk rendering)")
    return p.parse_args(argv)'''

RENDER_BLOCK_OLD = '''    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(frames_dir / "frame_")
    bpy.ops.render.render(animation=True)
'''
RENDER_BLOCK_NEW = '''    if args.shot_sheet:
        render_shot_sheet(scene, work_dir / "shot_sheet")
        return

    if args.preset == "vm540":
        scene.render.image_settings.file_format = "JPEG"
        scene.render.image_settings.quality = 96
    else:
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.compression = 15
    scene.render.filepath = str(frames_dir / "frame_")
    if args.frame_start:
        scene.frame_start = args.frame_start
    if args.frame_end:
        scene.frame_end = min(scene.frame_end, args.frame_end)
    bpy.ops.render.render(animation=True)
    if args.frames_only:
        print(f"[FRAMES] {scene.frame_start}-{scene.frame_end} rendered to {frames_dir}")
        return
'''

SAVE_BLEND_OUT = '''    if args.preset == "vm540":
        scene.render.image_settings.file_format = "JPEG"
        scene.render.image_settings.quality = 96
    else:
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.compression = 15
    scene.render.filepath = str(frames_dir / "frame_")
    if args.save_blend:'''


def common(src: str, label: str) -> str:
    src = patch(src, 'choices=["preview", "1080p", "2k"]', 'choices=["preview", "vm540", "vm720", "1080p", "2k"]', label=label + ":preset-choice")
    src = patch(src, '"preview": (720, 1280, 30, 16),', '"preview": (720, 1280, 30, 16),\n        "vm540":   (540, 960, 24, 2),\n        "vm720":   (720, 1280, 24, 3),', label=label + ":preset")
    src = patch(src, "    return p.parse_args(argv)", ARGS_ADD, label=label + ":args")
    src = patch(src, "\ndef main():", TUNING_FN + "\ndef main():", label=label + ":tuning-fn")
    src = patch(src, "    if args.save_blend:", SAVE_BLEND_OUT, label=label + ":save-blend-fmt")
    src = patch(src, RENDER_BLOCK_OLD, RENDER_BLOCK_NEW, label=label + ":render-block")
    # Zero-clip: hand box was coplanar with the forearm box (z-fighting stripes at every cuff)
    src = patch(src, 'add_box(f"{name}_Hand_{side}", (0.86, 0.86, 0.30), (0, 0, -0.80), m_skin, el, bevel=0.05)',
                'add_box(f"{name}_Hand_{side}", (0.80, 0.80, 0.30), (0, 0, -0.95), m_skin, el, bevel=0.05)', label=label + ":hand")
    # Hazy, lower, farther mountains (aerial perspective instead of grey pyramids)
    src = patch(src, "36 + (i * 17) % 28", "20 + (i * 17) % 18", label=label + ":mtn-h")
    src = patch(src, "math.cos(ang) * 155.0, 40.0 + math.sin(ang) * 155.0", "math.cos(ang) * 185.0, 40.0 + math.sin(ang) * 185.0", label=label + ":mtn-r")
    src = patch(src, 'make_plastic_mat("MtnRock", "#4B5563", 0.90, 0.02)', 'make_plastic_mat("MtnRock", "#8193AD", 0.95, 0.0)', label=label + ":mtn-col")
    return src


def upgrade_ep1() -> str:
    s = SRC_EP1.read_text(encoding="utf-8")
    s = common(s, "ep1")
    s = patch(s, "scene, world_bg, sun_data = setup_scene_and_lighting(args.preset, args.engine, Path(args.hdri_dir))",
              "scene, world_bg, sun_data = setup_scene_and_lighting(args.preset, args.engine, Path(args.hdri_dir))\n    apply_v32_render_tuning(scene, args.preset)", label="ep1:main")
    # Shot 03: pull back so hat + face + tie aren't cropped
    s = patch(s, '''            vfov = 42.0 - sn * 10.0
            cam_pos = Vector((2.0, y + 4.8 - sn * 0.6, 4.7))
            look_at = Vector((4.0, y, 4.4))''',
              '''            vfov = 42.0 - sn * 6.0
            cam_pos = Vector((1.6, y + 6.4 - sn * 0.6, 4.75))
            look_at = Vector((4.0, y, 4.55))''', label="ep1:shot3")
    # Shot 04: move left-back off Arthur-Cheese line so Arthur + Cheddar Signal both read clearly
    s = patch(s, '''            vfov = 42.0 - sm * 6.0
            cam_pos = Vector((5.4, y - 3.4, 4.8 + sm * 0.5))
            look_at = Vector((1.9, 21.8, 5.8 + sm * 1.4))''',
              '''            vfov = 52.0 - sm * 4.0
            cam_pos = Vector((1.6, y - 8.0, 4.8))
            look_at = Vector((2.6, 20.5, 6.1 + sm * 0.5))''', label="ep1:shot4")
    # Shot 05: pull back so full pigeon + beak + red tie fit
    s = patch(s, '''            vfov = 38.0 - sm * 2.0
            cam_pos = Vector((px - 3.6, 15.4, 1.55))
            look_at = Vector((px, 18.5, 1.30))''',
              '''            vfov = 42.0 - sm * 2.0
            cam_pos = Vector((px - 4.8, 13.8, 1.85))
            look_at = Vector((px - 0.15, 18.5, 1.35))''', label="ep1:shot5")
    # Shot 06: 3/4 view so pigeon head/cap/beak/tie are uncropped
    s = patch(s, '''            vfov = 46.0 - sn * 20.0
            cam_pos = Vector((-0.90, 15.2 + sn * 0.5, 1.85)) + shake(lt, 0.24, 0.08)
            look_at = Vector((-0.85, 18.5, 1.50))''',
              '''            vfov = 44.0 - sn * 8.0
            cam_pos = Vector((-1.6, 12.4 + sn * 0.6, 1.95)) + shake(lt, 0.24, 0.08)
            look_at = Vector((-0.95, 18.5, 1.45))''', label="ep1:shot6")
    # Shot 07: pull back to y=26.0 so full horizontal Arthur + brick wall + SkyDoor fit
    s = patch(s, '''            vfov = 48.0 - sm * 4.0
            cam_pos = Vector((-1.5, 34.0, 2.6 + (t - 13.5) * 0.42)) + shake(lt, 0.26, 0.09)
            look_at = Vector((5.8, 42.0, climb_z + 1.0))''',
              '''            vfov = 52.0 - sm * 4.0
            cam_pos = Vector((3.0, 26.0, 3.0 + (t - 13.5) * 0.45)) + shake(lt, 0.26, 0.09)
            look_at = Vector((5.0, 42.0, climb_z + 2.2))''', label="ep1:shot7")
    # Shot 08: frame full horizontal Arthur climbing toward SkyDoor
    s = patch(s, '''            vfov = 40.0
            cam_pos = Vector((2.6 - sm * 0.8, 32.8, climb_z + 0.45))
            look_at = Vector((5.8, 42.0, climb_z + 0.35))''',
              '''            vfov = 48.0
            cam_pos = Vector((2.0 - sm * 0.6, 29.0, climb_z + 1.2))
            look_at = Vector((5.0, 42.0, climb_z + 1.2))''', label="ep1:shot8")
    # Shot 09: turn Arthur's face toward camera (look_x=-2.2) + above/front-3/4 camera
    s = patch(s, '''            pose_rig(arthur, t, "walk", 7.8, look_x=0.65, mocap_clips=mocap_clips, mocap_blend=mocap_blend)
            vfov = 40.0 - sn * 9.0
            cam_pos = Vector((2.6, 36.2 - sn * 0.4, climb_z - 0.55))
            look_at = Vector((4.1, 42.0, climb_z + 0.05))''',
              '''            pose_rig(arthur, t, "walk", 7.8, look_x=-2.2, mocap_clips=mocap_clips, mocap_blend=mocap_blend)
            vfov = 42.0 - sn * 6.0
            cam_pos = Vector((2.6, 33.8 - sn * 0.5, climb_z + 2.6))
            look_at = Vector((3.8, 42.0, climb_z + 0.1))''', label="ep1:shot9")
    # Shot 10: clean side two-shot showing Mayor Clipboard (left), soup (center), Arthur (right)
    s = patch(s, '''                vfov = 44.0 - sm * 5.0
                cam_pos = Vector((-40.2 - sm * 1.0, 45.8 - sm * 0.9, 4.8))
                look_at = Vector((-46.0, 39.2, 4.05))''',
              '''                vfov = 52.0 - sm * 5.0
                cam_pos = Vector((-36.0 - sm * 0.8, 41.2, 5.4 - sm * 0.3))
                look_at = Vector((-46.0, 39.7, 4.2))''', label="ep1:shot10")
    # Shot 11: clean side-3/4 view of rising glowing soup bowl + Mayor
    s = patch(s, '''                vfov = 39.0 - sm * 4.0
                cam_pos = Vector((-44.1, 44.3, 4.65 + sm * 0.45))
                look_at = Vector((-46.0, 39.2, 3.45 + lt * 0.85))''',
              '''                vfov = 48.0 - sm * 4.0
                cam_pos = Vector((-39.5, 43.2, 4.5 + sm * 0.5))
                look_at = Vector((-46.0, 39.2, 3.6 + lt * 0.75))''', label="ep1:shot11")
    # Shot 12: move out of Arthur's torso to show full Mayor Clipboard
    s = patch(s, '''                vfov = 44.0 - sn * 17.0
                cam_pos = Vector((-45.8, 42.4 - sn * 0.9, 4.70)) + shake(lt, 0.25, 0.10)
                look_at = Vector((-46.0, 37.1, 4.95))''',
              '''                vfov = 52.0 - sn * 8.0
                cam_pos = Vector((-40.8, 45.2 - sn * 0.6, 5.4)) + shake(lt, 0.25, 0.10)
                look_at = Vector((-46.0, 37.1, 4.85))''', label="ep1:shot12")
    # Shot 13: pull back so full upside-down Gus (legs, green torso, mop, cap) fits cleanly
    s = patch(s, '''                vfov = 44.0 - sm * 8.0
                cam_pos = Vector((-44.5, 40.4, 4.5))
                look_at = Vector((-46.0 + assets["gus"]["root"].location.x, 35.4, 6.2 + sm * 2.6))''',
              '''                vfov = 50.0 - sm * 6.0
                cam_pos = Vector((-43.5, 44.5, 4.4))
                look_at = Vector((-46.0 + assets["gus"]["root"].location.x, 35.4, 7.6 + sm * 1.4))''', label="ep1:shot13")
    # Shot 15: pull back slightly so Arthur's hat and frozen T-pose NPCs both read
    s = patch(s, '''            vfov = 40.0 - sm * 6.0
            cam_pos = Vector((1.6, y + 5.7 - sm * 0.65, 4.58))
            look_at = Vector((4.5, y, 4.25))''',
              '''            vfov = 44.0 - sm * 5.0
            cam_pos = Vector((1.2, y + 7.2 - sm * 0.5, 4.6))
            look_at = Vector((4.8, y, 4.25))''', label="ep1:shot15")
    # Shot 16 Ep.2 bridge: pop at lt>4.20, fly to lens over lt=4.55..4.88 -> full pink frame by 41.68s
    s = patch(s, '''                sc = 1.55 if lt > 4.35 else 1.0 + max(0.0, math.sin((t + idx) * 8.0)) * 0.18
                mb.scale = Vector((sc, sc, sc))
                mb.keyframe_insert("rotation_euler", frame=frame)
                mb.keyframe_insert("scale", frame=frame)
            pop_z = ease_out_expo((lt - 4.35) / 0.65) if lt > 4.35 else 0.0
            if assets["permit_flyer"] and lt > 4.35:
                assets["permit_flyer"].hide_render = False
                assets["permit_flyer"].hide_viewport = False
                assets["permit_flyer"].location = Vector((0.0, 0.98 * pop_z, 2.66 + 0.14 * pop_z))
                assets["permit_flyer"].rotation_euler = Euler((-0.22 * pop_z, 0.0, 0.12 * pop_z), "XYZ")
                assets["permit_flyer"].keyframe_insert("hide_render", frame=frame)
                assets["permit_flyer"].keyframe_insert("location", frame=frame)
                assets["permit_flyer"].keyframe_insert("rotation_euler", frame=frame)
            vfov = 48.0 - sm * 4.0 - pop_z * 10.0
            cam_pos = Vector((0.3 - sm * 0.8, y + 9.2 - sm * 1.0, 4.4)) + shake(lt - 4.35, 0.28, 0.12)''',
              '''                sc = 1.55 if lt > 4.20 else 1.0 + max(0.0, math.sin((t + idx) * 8.0)) * 0.18
                mb.scale = Vector((sc, sc, sc))
                mb.keyframe_insert("rotation_euler", frame=frame)
                mb.keyframe_insert("scale", frame=frame)
            pop_z = ease_out_expo(min(1.0, (lt - 4.20) / 0.40)) if lt > 4.20 else 0.0
            if assets["permit_flyer"] and lt > 4.20:
                assets["permit_flyer"].hide_render = False
                assets["permit_flyer"].hide_viewport = False
                assets["permit_flyer"].location = Vector((0.0, 0.98 * pop_z, 2.66 + 0.14 * pop_z))
                assets["permit_flyer"].rotation_euler = Euler((-0.22 * pop_z, 0.0, 0.12 * pop_z), "XYZ")
                fly = ease_in_out_cubic(min(1.0, (lt - 4.55) / 0.33)) if lt > 4.55 else 0.0
                if fly > 0.0:
                    # World-space flight from the mailbox slot to just in front of the lens
                    mb0 = assets["mailboxes"][0]
                    mb_rot = Matrix.Rotation(mb0.rotation_euler.z, 3, "Z")
                    sc = max(0.01, mb0.scale.x)
                    pop_local = Vector((0.0, 0.98, 2.80))
                    start_w = mb0.location + mb_rot @ (pop_local * sc)
                    cam_guess = Vector((0.3 - sm * 0.8, y + 9.2 - sm * 1.0, 4.4))
                    look_guess = Vector((4.4 + pop_z * 2.2, y - 0.5, 3.7))
                    fdir = (look_guess - cam_guess).normalized()
                    target_w = cam_guess + fdir * 1.05
                    w = start_w.lerp(target_w, fly)
                    assets["permit_flyer"].location = mb_rot.inverted() @ (w - mb0.location) / sc
                    q_pop = Euler((-0.22, 0.0, 0.12), "XYZ").to_quaternion()
                    q_face_world = (-fdir).to_track_quat("Z", "Y")  # flyer's flat face (+Z) toward lens
                    q_face_local = mb_rot.inverted().to_quaternion() @ q_face_world
                    assets["permit_flyer"].rotation_euler = q_pop.slerp(q_face_local, fly).to_euler("XYZ")
                    assets["permit_flyer"].scale = Vector((1.0 + 2.0 * fly, 1.0 + 2.0 * fly, 1.0))
                else:
                    assets["permit_flyer"].scale = Vector((1.0, 1.0, 1.0))
                assets["permit_flyer"].keyframe_insert("scale", frame=frame)
                assets["permit_flyer"].keyframe_insert("hide_render", frame=frame)
                assets["permit_flyer"].keyframe_insert("location", frame=frame)
                assets["permit_flyer"].keyframe_insert("rotation_euler", frame=frame)
            vfov = 48.0 - sm * 4.0 - pop_z * 10.0
            cam_pos = Vector((0.3 - sm * 0.8, y + 9.2 - sm * 1.0, 4.4)) + shake(lt - 4.20, 0.28, 0.12)''', label="ep1:flyer")
    return s


def upgrade_ep2() -> str:
    s = SRC_EP2.read_text(encoding="utf-8")
    s = common(s, "ep2")
    s = patch(s, "scene, world_bg, sun_data = setup_scene(args.preset, args.engine, Path(args.hdri_dir))",
              "scene, world_bg, sun_data = setup_scene(args.preset, args.engine, Path(args.hdri_dir))\n    apply_v32_render_tuning(scene, args.preset)", label="ep2:main")
    # Ep.1 bridge: Ep. 2 Shot 01 holds full-pink on lens for lt<0.22, then flutters away up-left over 0.22..0.77
    s = patch(s, '''    # Background Crowd NPCs for Shot 23 Dead-Silence T-Pose Freeze''',
              '''    # Ep. 1 -> Ep. 2 bridge prop: the pink NO FEELINGS PERMIT flyer from Ep. 1 Shot 16
    m_pink = make_plastic_mat("PermitFlyerPink", "#F472B6", 0.28, 0.25, emissive_hex="#EC4899", emissive_strength=1.5)
    bridge_flyer = add_box("BridgePermitFlyer", (0.64 * 3.0, 0.04, 0.88 * 3.0), (0.0, 0.0, 0.0), m_pink, bevel=0.01)

    # Background Crowd NPCs for Shot 23 Dead-Silence T-Pose Freeze''', label="ep2:flyer-prop")
    s = patch(s, '''        "coupons": coupons, "crowd": crowd,
    }''', '''        "coupons": coupons, "crowd": crowd, "bridge_flyer": bridge_flyer,
    }''', label="ep2:flyer-ret")
    s = patch(s, '''            vfov = 48.0 - sm * 4.0
            cam_pos, look_at = Vector((0.3 - sm * 0.8, y + 9.2 - sm * 1.0, 4.4)), Vector((3.6, y - 0.5, 3.7))
        elif sid == 2:''', '''            vfov = 48.0 - sm * 4.0
            cam_pos, look_at = Vector((0.3 - sm * 0.8, y + 9.2 - sm * 1.0, 4.4)), Vector((3.6, y - 0.5, 3.7))
            # Bridge flyer holds full-pink on lens for 0.22s (seamless xfade), then flutters away up-left
            fl = ease_out_expo(min(1.0, max(0.0, lt - 0.22) / 0.55))
            fdir = (look_at - cam_pos).normalized()
            side = fdir.cross(Vector((0, 0, 1))).normalized()
            fpos = cam_pos + fdir * (1.05 + 2.5 * fl) - side * (3.2 * fl) + Vector((0, 0, 2.6 * fl))
            assets["bridge_flyer"].location = fpos
            assets["bridge_flyer"].rotation_euler = Euler((0.6 * fl, 0.9 * fl, math.atan2(-fdir.x, fdir.y) + 1.4 * fl), "XYZ")
            assets["bridge_flyer"].hide_render = lt > 0.80
        elif sid == 2:''', label="ep2:shot1-flyer")
    s = patch(s, '''        # Keyframe goldfish units, lights, Arthur & Camera''', '''        if sid != 1:
            assets["bridge_flyer"].hide_render = True
            assets["bridge_flyer"].location = Vector((0.0, -60.0, -20.0))
        assets["bridge_flyer"].keyframe_insert("location", frame=frame)
        assets["bridge_flyer"].keyframe_insert("rotation_euler", frame=frame)
        assets["bridge_flyer"].keyframe_insert("hide_render", frame=frame)

        # Keyframe goldfish units, lights, Arthur & Camera''', label="ep2:flyer-kf")
    # TaxBucket & rising blue tears: raise bucket clearly above Crying Noob's head
    s = patch(s, 'tax_bucket = add_empty("TaxBucket", (9.8, 8.0, 6.2))',
              'tax_bucket = add_empty("TaxBucket", (10.2, 8.0, 7.45))', label="ep2:tax-bucket")
    s = patch(s, 'tr.location = Vector((10.0 + math.sin(t * 4 + i) * 0.14, 7.9 + (i % 2) * 0.25, 4.6 + cyc * 1.6))',
              'tr.location = Vector((10.0 + math.sin(t * 4 + i) * 0.14, 7.9 + (i % 2) * 0.25, 4.9 + cyc * 2.2))', label="ep2:tears")
    # Shot 02: TAX_BUCKET_MCU - position east of Arthur (x=6.2) so Arthur doesn't block Noob + TaxBucket
    s = patch(s, '''            vfov = 38.0 - sm * 2.0
            cam_pos, look_at = Vector((4.5, 6.2 + sm * 2.2, 5.0)), Vector((10.2, 8.0, 5.2))''',
              '''            vfov = 48.0 - sm * 3.0
            cam_pos, look_at = Vector((6.2, 5.4 + sm * 1.4, 5.4)), Vector((10.3, 8.0, 5.75))''', label="ep2:shot2")
    # Shot 03: PIGEON_STAMP_CU - hover Pigeon beside Noob so both Pigeon and green PAID stamp frame cleanly
    s = patch(s, '''            assets["pigeon"].location = Vector((9.6, 9.2 - sm * 0.5, 1.3 + abs(math.sin(t * 10)) * 0.18))
            assets["pigeon"].rotation_euler = Euler((0, 0, math.pi), "XYZ")
            assets["pigeon"].keyframe_insert("location", frame=frame)
            assets["pigeon"].keyframe_insert("rotation_euler", frame=frame)
            vfov = 42.0 - sn * 12.0
            cam_pos = Vector((6.2, 7.6, 5.1)) + shake(lt - 0.9, 0.22, 0.09)
            look_at = Vector((10.3, 8.2, 5.1))''',
              '''            assets["pigeon"].location = Vector((9.0, 9.4 - sm * 0.4, 3.2 + abs(math.sin(t * 10)) * 0.18))
            assets["pigeon"].rotation_euler = Euler((0, 0, math.pi * 1.25), "XYZ")
            assets["pigeon"].keyframe_insert("location", frame=frame)
            assets["pigeon"].keyframe_insert("rotation_euler", frame=frame)
            vfov = 46.0 - sn * 6.0
            cam_pos = Vector((3.2, 6.2, 4.9)) + shake(lt - 0.9, 0.22, 0.09)
            look_at = Vector((10.0, 8.5, 4.8))''', label="ep2:shot3")
    # Shot 04: SMILE_LICENSE_OTS - clear Arthur's head so Bacon Hair & green badge read cleanly
    s = patch(s, '''            vfov = 40.0
            cam_pos, look_at = Vector((2.2, y - 3.0, 4.7)), Vector((7.6, 15.2, 3.8))''',
              '''            vfov = 44.0
            cam_pos, look_at = Vector((5.8, 8.2 + sm * 0.8, 4.5)), Vector((7.6, 15.2, 3.9))''', label="ep2:shot4")
    # Shot 05: NEUTRAL_HERO_MCU
    s = patch(s, '''            vfov = 38.0 - sm * 4.0
            cam_pos, look_at = Vector((1.6, y + 5.2 - sm * 0.6, 4.65)), Vector((4.0, y, 4.45))''',
              '''            vfov = 42.0 - sm * 4.0
            cam_pos, look_at = Vector((1.5, y + 6.2 - sm * 0.5, 4.7)), Vector((4.0, y, 4.55))''', label="ep2:shot5")
    # Shot 06: ENTER_MART_CU
    s = patch(s, '''            vfov = 33.0
            cam_pos, look_at = Vector((-47.6, 10.6 - lt * 1.0, 4.6)), Vector((-50.0, 15.5 - lt * 1.4, 4.4))''',
              '''            vfov = 44.0 - sm * 3.0
            cam_pos, look_at = Vector((-46.8, 9.2 - lt * 1.0, 4.7)), Vector((-50.0, 15.5 - lt * 1.4, 4.5))''', label="ep2:shot6")
    # Shot 07: BLOXY_MART_WIDE
    s = patch(s, '''                vfov = 46.0 - sm * 4.0
                cam_pos, look_at = Vector((-44.5 - sm * 1.0, 15.6 - sm * 1.2, 5.2)), Vector((-50.0, 7.6, 3.8))''',
              '''                vfov = 50.0 - sm * 4.0
                cam_pos, look_at = Vector((-42.5 - sm * 0.8, 16.5 - sm * 1.0, 5.2)), Vector((-50.0, 8.2, 4.0))''', label="ep2:shot7")
    # Shot 08: PRINTER_CHECKOUT
    s = patch(s, '''                vfov = 38.0
                cam_pos, look_at = Vector((-51.8, 12.2, 4.6)), Vector((-49.4, 7.1, 3.1))''',
              '''                vfov = 42.0
                cam_pos, look_at = Vector((-46.2, 11.2, 3.8)), Vector((-49.7, 7.3, 2.9))''', label="ep2:shot8")
    # Shot 09: PRE_SNEEZE_CU (X=-47.4, Y=6.2 clears ReceiptRibbon by 0.94m and gives full fedora headroom)
    s = patch(s, '''                vfov = 35.0 - sm * 3.0
                cam_pos, look_at = Vector((-48.8, 7.4, 4.65)), Vector((-50.0, 10.6, 4.55))''',
              '''                vfov = 46.0 - sm * 4.0
                cam_pos, look_at = Vector((-47.4, 6.2, 4.95)), Vector((-50.0, 10.6, 4.75))''', label="ep2:shot9")
    # Shot 10: BLESS_ME_SNAP (X=-47.4, Y=6.2 clears ReceiptRibbon with full headroom)
    s = patch(s, '''                vfov = 42.0 - sn * 14.0
                cam_pos, look_at = Vector((-48.9, 7.4, 4.65)), Vector((-50.0, 10.6, 4.55))''',
              '''                vfov = 48.0 - sn * 6.0
                cam_pos, look_at = Vector((-47.4, 6.2, 4.95)), Vector((-50.0, 10.6, 4.75))''', label="ep2:shot10")
    # Shot 12: PRINTER_ALARM_ZOOM (clear of Arthur)
    s = patch(s, '''                vfov = 46.0 - sn * 20.0
                cam_pos = Vector((-49.4, 11.0, 3.6)) + shake(lt, 0.26, 0.11)
                look_at = Vector((-49.4, 7.1, 3.3 + sn * 0.9))''',
              '''                vfov = 48.0 - sn * 10.0
                cam_pos = Vector((-45.6, 11.4, 4.1)) + shake(lt, 0.26, 0.11)
                look_at = Vector((-49.4, 7.1, 3.4 + sn * 0.9))''', label="ep2:shot12")
    # Shot 14: GOLDFISH_DUTCH (keep Goldfish glass-bowl heads uncropped)
    s = patch(s, '''                vfov = 44.0
                cam_pos, look_at = Vector((1.8, y - 0.5, 2.2)), Vector((-3.2, y - 7.2, 2.6))''',
              '''                vfov = 52.0
                cam_pos, look_at = Vector((3.2, y + 1.8, 3.0)), Vector((-2.8, y - 6.8, 3.3))''', label="ep2:shot14")
    # Shot 15: CHASE_PROFILE
    s = patch(s, '''                vfov = 38.0
                cam_pos, look_at = Vector((-2.4, y + 1.8, 3.9)), Vector((4.0, y, 3.5))''',
              '''                vfov = 46.0
                cam_pos, look_at = Vector((-3.6, y + 2.4, 4.0)), Vector((3.6, y, 3.7))''', label="ep2:shot15")
    # Shot 17: CONE_JUDGE_ZOOM (dead center in open aisle Y=25.8 strictly ahead of Arthur, between Goldfish)
    s = patch(s, '''                vfov = 46.0 - sn * 19.0
                cam_pos = Vector((-3.8, 23.2, 3.2)) + shake(lt, 0.24, 0.10)
                look_at = Vector((-3.8, 30.4, 2.8))''',
              '''                vfov = 54.0 - sn * 6.0
                cam_pos = Vector((-3.8, 25.8, 3.1)) + shake(lt, 0.24, 0.10)
                look_at = Vector((-3.8, 30.4, 2.55))''', label="ep2:shot17")
    # Shot 18: SHOELACE_MACRO (south of CourtPodium Y=28.2 tilting onto Arthur's shoes & white left shoelace)
    s = patch(s, '''                vfov = 30.0
                cam_pos, look_at = Vector((-1.4, 27.8, 3.4 - sm * 2.4)), Vector((-4.2, 25.0, 3.2 - sm * 2.8))''',
              '''                vfov = 52.0
                cam_pos, look_at = Vector((-3.4, 28.2, 2.2 - sm * 1.4)), Vector((-4.0, 25.6, 1.5 - sm * 1.1))''', label="ep2:shot18")
    # Shot 19: ANNOYED_PUSH_CU
    s = patch(s, '''                vfov = 35.0 - sm * 5.0
                cam_pos, look_at = Vector((-1.9, 29.4 - sm * 0.5, 4.4)), Vector((-3.8, 25.0, 4.4))''',
              '''                vfov = 42.0 - sm * 5.0
                cam_pos, look_at = Vector((-1.6, 30.6 - sm * 0.5, 4.65)), Vector((-3.8, 25.0, 4.65))''', label="ep2:shot19")
    # Shot 20: VERTIGO_AURA (front-3/4 above Judge's wig Z=4.95 looking straight at Arthur's face)
    s = patch(s, '''                base_fov, end_fov = 34.0, 62.0
                vfov = base_fov + sm * (end_fov - base_fov)
                dist = 7.2 * (math.tan(math.radians(base_fov / 2)) / math.tan(math.radians(vfov / 2)))
                cam_pos = Vector((-3.8 + dist * 0.24, 25.0 - dist * 0.97, 4.35))
                look_at = Vector((-3.8, 25.0, 4.25))''',
              '''                base_fov, end_fov = 38.0, 62.0
                vfov = base_fov + sm * (end_fov - base_fov)
                dist = 5.4 * (math.tan(math.radians(base_fov / 2)) / math.tan(math.radians(vfov / 2)))
                cam_pos = Vector((-3.8 + dist * 0.20, 25.0 + dist * 0.98, 4.95))
                look_at = Vector((-3.8, 25.0, 4.55))''', label="ep2:shot20")
    # Shot 21: REFUND_HERO_CRANE (open street crane south of TrafficPole y=28.8 & Goldfish 1)
    s = patch(s, '''                vfov = 44.0
                ang = -0.4 + sm * 0.9
                cam_pos = Vector((-3.8 + math.sin(ang) * 9.5, 25.0 - math.cos(ang) * 9.5, 2.6 + sm * 3.2))
                look_at = Vector((-3.8, 26.2, 3.6))''',
              '''                vfov = 48.0
                cam_pos = Vector((4.5 - sm * 0.3, 23.8 + sm * 2.7, 4.8 + sm * 2.4))
                look_at = Vector((-4.2, 26.6, 3.6))''', label="ep2:shot21")
    # Shot 22: MAYOR_JUDGE_CU (high central-east vantage clearing Arthur & Goldfish to show Mayor + Cone Judge)
    s = patch(s, '''                vfov = 36.0 - sn * 8.0
                cam_pos, look_at = Vector((-4.8, 23.6, 4.2)), Vector((-5.4, 30.5, 3.9))''',
              '''                vfov = 50.0 - sn * 5.0
                cam_pos, look_at = Vector((-2.6, 22.0, 7.6)), Vector((-5.5, 30.5, 4.0))''', label="ep2:shot22")
    # Shot 23: TPOSE_SILENCE
    s = patch(s, '''            vfov = 40.0 - sm * 6.0
            cam_pos, look_at = Vector((1.6, y + 5.7 - sm * 0.6, 4.55)), Vector((4.6, y, 4.25))''',
              '''            vfov = 44.0 - sm * 5.0
            cam_pos, look_at = Vector((1.2, y + 7.2 - sm * 0.5, 4.6)), Vector((4.8, y, 4.25))''', label="ep2:shot23")
    # Shot 25: MICRO_SMILE_CU (extra headroom over hat brim)
    s = patch(s, '''            vfov = 34.0 - sn * 7.0
            cam_pos, look_at = Vector((2.8, y + 3.8, 4.55)), Vector((4.0, y, 4.50))''',
              '''            vfov = 46.0 - sn * 6.0
            cam_pos, look_at = Vector((2.2, y + 6.2 - sn * 0.4, 4.75)), Vector((4.0, y, 4.72))''', label="ep2:shot25")
    return s


if __name__ == "__main__":
    out1 = HERE / "ep1_gravity_optional_v3_2.py"
    out2 = HERE / "ep2_feelings_permit_v3_2.py"
    out1.write_text(upgrade_ep1(), encoding="utf-8")
    out2.write_text(upgrade_ep2(), encoding="utf-8")
    print("wrote", out1)
    print("wrote", out2)
