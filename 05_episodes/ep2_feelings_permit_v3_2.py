#!/usr/bin/env python3
"""
In This Town Ep. 2 ("Feelings Need a Permit") — 72.0s Blender 4.x 2K 60fps Master Pipeline
==========================================================================================
Direct sequel to `render_in_this_town_blender_v3.py`, implementing all 26 shots of
`in_this_town_ep2_feelings_permit_72s.md` under `roblox-ultra-studio-v3`:
  1. Shared Universe Sets + New Ep. 2 Locations:
     - Sunlit Craftsman suburban boulevard, glowing Cheddar Traffic Signal, 4:12 PM Clock Tower,
       and snow-capped mountains (consistent with Ep. 1).
     - Hovering Municipal Tax Bucket + rising blue teardrop cubes + glowing green PAID stamp.
     - Full Bloxy Mart Supermarket interior (cereal aisles, conveyor belt, loaf of damp bread,
       sentient Cashier Printer with shooting receipt ribbon, red Optimism Meter & alarm strobe,
       plus Gus cameo mopping the ceiling upside-down).
     - Goldfish Bailiffs in tailored business suits sitting cleanly on rolling office chairs.
     - Emergency Crosswalk Court under the Cheddar Signal with Traffic Cone Judge (powdered wig
       + animated gavel), returning Mayor Clipboard (`AURA: 497%`), untying shoelace macro props,
       and Golden 400% Vibe Refund Aura Ring + falling coupon rain.
  2. Mixamo / CMU `.bvh` & `.fbx` Motion-Capture Retargeter:
     - Supports `walk`, `run`, and `idle` mocap clips (`--mocap-walk`, `--mocap-run`, `--mocap-idle`,
       or auto-discovery inside `03_assets_3d/mocap_cmu_mixamo/`), with exact facing alignment,
       60fps quaternion slerp, coffee-mug arm protection, and seamless procedural fallback.
  3. 26-Shot Telephoto Camera Grammar (`26°–62°` Vertical FOV):
     - Front-3/4 opening hook, `easeOutExpo` punch-zooms, impact shakes, Dutch `-5°` chase angle,
       true optical Hitchcock Vertigo dolly-zoom (Shot 20), and seamless Shot 26 → Shot 01 loop.
  4. 6-Voice Neural Cast (Kokoro-82M / Edge-TTS) + Foley + Hard 0 dB Dead-Silence Twist + MP4 Mux:
     - Synthesizes all 26 lines across 6 distinct neural voices, mixes score + foley with hard
       `0 dB` silence on Shot 23 (`61.0–63.0s`), normalizes to `-14 LUFS`, burns in 2–4 word
       pop-highlighted ASS captions at `70%` Y, and muxes a 2K 60fps H.264 `.mp4`.

Usage:
  blender --background --python render_ep2_feelings_permit_blender.py -- --preset preview --engine eevee
  blender --background --python render_ep2_feelings_permit_blender.py -- --preset 2k --engine eevee
"""

import argparse
import asyncio
import math
import shutil
import struct
import subprocess
import sys
import wave
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import bpy
import bmesh
from mathutils import Euler, Matrix, Quaternion, Vector


# =============================================================================
# 1. EPISODE 2 MASTER TIMELINE (72.0s • 26 SHOTS • 6 NEURAL VOICES)
# =============================================================================
DURATION_SEC = 72.0

SHOTS = [
    {"id": 1,  "start": 0.0,  "end": 2.4,  "tag": "FRONT_WIDE"},
    {"id": 2,  "start": 2.4,  "end": 5.4,  "tag": "TAX_BUCKET_MCU"},
    {"id": 3,  "start": 5.4,  "end": 8.2,  "tag": "PIGEON_STAMP_CU"},
    {"id": 4,  "start": 8.2,  "end": 11.2, "tag": "SMILE_LICENSE_OTS"},
    {"id": 5,  "start": 11.2, "end": 13.8, "tag": "NEUTRAL_HERO_MCU"},
    {"id": 6,  "start": 13.8, "end": 16.5, "tag": "ENTER_MART_CU"},
    {"id": 7,  "start": 16.5, "end": 19.4, "tag": "BLOXY_MART_WIDE"},
    {"id": 8,  "start": 19.4, "end": 22.2, "tag": "PRINTER_CHECKOUT"},
    {"id": 9,  "start": 22.2, "end": 24.8, "tag": "PRE_SNEEZE_CU"},
    {"id": 10, "start": 24.8, "end": 27.0, "tag": "BLESS_ME_SNAP"},
    {"id": 11, "start": 27.0, "end": 29.6, "tag": "OPTIMISM_METER"},
    {"id": 12, "start": 29.6, "end": 32.5, "tag": "PRINTER_ALARM_ZOOM"},
    {"id": 13, "start": 32.5, "end": 35.4, "tag": "CHASE_WIDE"},
    {"id": 14, "start": 35.4, "end": 38.4, "tag": "GOLDFISH_DUTCH"},
    {"id": 15, "start": 38.4, "end": 41.2, "tag": "CHASE_PROFILE"},
    {"id": 16, "start": 41.2, "end": 44.2, "tag": "CHEDDAR_COURT_CRANE"},
    {"id": 17, "start": 44.2, "end": 47.0, "tag": "CONE_JUDGE_ZOOM"},
    {"id": 18, "start": 47.0, "end": 49.6, "tag": "SHOELACE_MACRO"},
    {"id": 19, "start": 49.6, "end": 52.0, "tag": "ANNOYED_PUSH_CU"},
    {"id": 20, "start": 52.0, "end": 55.2, "tag": "VERTIGO_AURA"},
    {"id": 21, "start": 55.2, "end": 58.2, "tag": "REFUND_HERO_CRANE"},
    {"id": 22, "start": 58.2, "end": 61.0, "tag": "MAYOR_JUDGE_CU"},
    {"id": 23, "start": 61.0, "end": 64.6, "tag": "TPOSE_SILENCE"},
    {"id": 24, "start": 64.6, "end": 67.8, "tag": "VICTORY_WALK"},
    {"id": 25, "start": 67.8, "end": 70.2, "tag": "MICRO_SMILE_CU"},
    {"id": 26, "start": 70.2, "end": 72.0, "tag": "PRIDE_SIREN_LOOP"},
]

CAST_VOICES = {
    "narrator": {"kokoro": "am_adam",    "edge": "en-US-ChristopherNeural", "speed": 1.06, "rate": "+5%",  "pitch": "+0Hz",  "hex": "FFE033"},
    "arthur":   {"kokoro": "am_fenrir",  "edge": "en-US-GuyNeural",         "speed": 1.03, "rate": "+3%",  "pitch": "+4Hz",  "hex": "38BDF8"},
    "pigeon":   {"kokoro": "am_puck",    "edge": "en-GB-RyanNeural",        "speed": 1.14, "rate": "+12%", "pitch": "+22Hz", "hex": "FB7185"},
    "printer":  {"kokoro": "am_michael", "edge": "en-US-AndrewNeural",      "speed": 1.12, "rate": "+12%", "pitch": "+16Hz", "hex": "F472B6"},
    "judge":    {"kokoro": "bm_lewis",   "edge": "en-US-DavisNeural",       "speed": 0.90, "rate": "-8%",  "pitch": "-16Hz", "hex": "F97316"},
    "mayor":    {"kokoro": "bm_george",  "edge": "en-GB-ThomasNeural",      "speed": 0.94, "rate": "-6%",  "pitch": "-14Hz", "hex": "FB923C"},
}

LINES = [
    {"key": "e2_01", "at": 0.05,  "end": 2.35,  "speaker": "narrator", "text": "In this town, crying without a permit is a felony."},
    {"key": "e2_02", "at": 2.45,  "end": 5.30,  "speaker": "narrator", "text": "Every tear goes straight into the neighborhood tax bucket."},
    {"key": "e2_03", "at": 5.45,  "end": 8.10,  "speaker": "pigeon",   "text": "Form 4-B verified, citizen. Proceed with your sadness!"},
    {"key": "e2_04", "at": 8.25,  "end": 11.10, "speaker": "narrator", "text": "Happiness requires a license. Nostalgia costs twelve dollars an hour."},
    {"key": "e2_05", "at": 11.25, "end": 13.70, "speaker": "narrator", "text": "After losing his soup at noon, Arthur kept his face legally neutral."},
    {"key": "e2_06", "at": 13.85, "end": 16.35, "speaker": "arthur",   "text": "Zero feelings. Just buying bread."},
    {"key": "e2_07", "at": 16.55, "end": 19.30, "speaker": "narrator", "text": "Everything was going fine at Bloxy Mart."},
    {"key": "e2_08", "at": 19.45, "end": 22.10, "speaker": "printer",  "text": "One damp loaf. That'll be three minutes of mild eye contact."},
    {"key": "e2_09", "at": 22.25, "end": 24.70, "speaker": "narrator", "text": "Then Arthur made one fatal mistake."},
    {"key": "e2_10", "at": 24.85, "end": 26.90, "speaker": "arthur",   "text": "Achoo! Oh—bless me."},
    {"key": "e2_11", "at": 27.05, "end": 29.50, "speaker": "narrator", "text": "Self-blessing violates probation as unlicensed optimism."},
    {"key": "e2_12", "at": 29.65, "end": 32.40, "speaker": "printer",  "text": "Code Yellow! We have a cheerful citizen on Aisle Four!"},
    {"key": "e2_13", "at": 32.55, "end": 35.30, "speaker": "narrator", "text": "In this town, the vibe police don't use sirens or handcuffs."},
    {"key": "e2_14", "at": 35.45, "end": 38.30, "speaker": "narrator", "text": "They send two goldfish in rolling office chairs to repossess your mood."},
    {"key": "e2_15", "at": 38.45, "end": 41.10, "speaker": "arthur",   "text": "I only smiled for half a second!"},
    {"key": "e2_16", "at": 41.25, "end": 44.10, "speaker": "narrator", "text": "Within ten seconds, emergency court was in session under the cheddar."},
    {"key": "e2_17", "at": 44.25, "end": 46.90, "speaker": "judge",    "text": "Guilty of unauthorized cheer! Five seconds of mandatory mild disappointment."},
    {"key": "e2_18", "at": 47.05, "end": 49.50, "speaker": "narrator", "text": "Instantly, his coffee turned lukewarm and his left shoelace untied itself."},
    {"key": "e2_19", "at": 49.65, "end": 51.90, "speaker": "arthur",   "text": "Oh, come on. I just double-knotted that."},
    {"key": "e2_20", "at": 52.05, "end": 55.10, "speaker": "narrator", "text": "Wait—mild annoyance is actually a tax-deductible emotion."},
    {"key": "e2_21", "at": 55.25, "end": 58.10, "speaker": "narrator", "text": "His annoyance was so pure, the mayor owed him a four-hundred-percent vibe refund."},
    {"key": "e2_22", "at": 58.25, "end": 60.90, "speaker": "mayor",    "text": "Aura four hundred ninety-seven percent. Soup debt cleared. Carry on."},
    {"key": "e2_23", "at": 63.05, "end": 64.55, "speaker": "arthur",   "text": "Appreciate it. Don't forget my receipt."},
    {"key": "e2_24", "at": 64.65, "end": 67.70, "speaker": "narrator", "text": "Arthur took one sip of his refunded coffee and felt proud of himself."},
    {"key": "e2_25", "at": 67.85, "end": 70.10, "speaker": "narrator", "text": "Which—unfortunately—counts as pride."},
    {"key": "e2_26", "at": 70.25, "end": 71.90, "speaker": "printer",  "text": "Freeze! Unlicensed pride!"},
]


# =============================================================================
# 2. MIXAMO / CMU MOCAP RETARGETING ENGINE (WALK + RUN + IDLE)
# =============================================================================
BONE_ALIASES: Dict[str, List[str]] = {
    "hips":  ["hips", "root", "pelvis", "hip", "mixamorig:hips"],
    "spine": ["spine1", "spine2", "chest", "spine", "upperback", "lowerback", "thorax"],
    "head":  ["head", "mixamorig:head", "neck1", "neck"],
    "l_sh":  ["leftarm", "leftupperarm", "lhumerus", "l_upperarm", "upperarm_l", "lshldr"],
    "l_el":  ["leftforearm", "lradius", "leftlowerarm", "l_forearm", "lowerarm_l", "lforearm"],
    "r_sh":  ["rightarm", "rightupperarm", "rhumerus", "r_upperarm", "upperarm_r", "rshldr"],
    "r_el":  ["rightforearm", "rradius", "rightlowerarm", "r_forearm", "lowerarm_r", "rforearm"],
    "l_hip": ["leftupleg", "lfemur", "leftthigh", "l_thigh", "thigh_l", "lthigh"],
    "l_kn":  ["leftleg", "ltibia", "leftshin", "leftcalf", "l_calf", "calf_l", "lshin"],
    "r_hip": ["rightupleg", "rfemur", "rightthigh", "r_thigh", "thigh_r", "rthigh"],
    "r_kn":  ["rightleg", "rtibia", "rightshin", "rightcalf", "r_calf", "calf_r", "rshin"],
}

PARENT_SLOT: Dict[str, Optional[str]] = {
    "hips": None, "spine": "hips", "head": "spine",
    "l_sh": "spine", "l_el": "l_sh", "r_sh": "spine", "r_el": "r_sh",
    "l_hip": "hips", "l_kn": "l_hip", "r_hip": "hips", "r_kn": "r_hip",
}


class MocapClip:
    def __init__(self, name: str, fps: float, frames: List[Dict[str, Quaternion]], hip_dz: List[float]):
        self.name = name
        self.fps = max(1.0, float(fps))
        self.frames = frames
        self.hip_dz = hip_dz
        self.duration = max(0.05, len(frames) / self.fps)

    def sample(self, t_sec: float, speed_mult: float = 1.0, phase_offset: float = 0.0) -> Tuple[Dict[str, Quaternion], float]:
        n = len(self.frames)
        if n == 0:
            return {}, 0.0
        if n == 1:
            return self.frames[0], self.hip_dz[0]
        cyc_t = ((t_sec * speed_mult) + phase_offset) % self.duration
        f_float = cyc_t * self.fps
        i0 = int(math.floor(f_float)) % n
        i1 = (i0 + 1) % n
        alpha = f_float - math.floor(f_float)
        f0, f1 = self.frames[i0], self.frames[i1]
        blended = {slot: f0[slot].slerp(f1[slot], alpha) for slot in f0}
        dz = self.hip_dz[i0] * (1.0 - alpha) + self.hip_dz[i1] * alpha
        return blended, dz


def _norm_bone(name: str) -> str:
    n = name.lower().strip()
    if ":" in n:
        n = n.split(":")[-1]
    return n.replace(" ", "").replace("-", "").replace(".", "")


def _match_mocap_bones(arm_obj) -> Dict[str, str]:
    norm_to_real = {_norm_bone(b.name): b.name for b in arm_obj.data.bones}
    matched: Dict[str, str] = {}
    for slot, aliases in BONE_ALIASES.items():
        found = next((norm_to_real[_norm_bone(a)] for a in aliases if _norm_bone(a) in norm_to_real), None)
        if not found:
            for al in aliases:
                al_n = _norm_bone(al)
                for b_norm, b_real in norm_to_real.items():
                    if al_n in b_norm and not any(bad in b_norm for bad in ("toe", "foot", "hand", "finger", "thumb", "roll", "end", "clavicle")):
                        found = b_real
                        break
                if found:
                    break
        if found:
            matched[slot] = found
    return matched


def load_mocap_clip(filepath: Path, source_fps: float = 30.0) -> Optional[MocapClip]:
    if not filepath or not filepath.exists():
        return None
    ext = filepath.suffix.lower()
    existing = set(bpy.data.objects)
    scene = bpy.context.scene
    prev_frame = scene.frame_current
    try:
        if ext == ".bvh":
            bpy.ops.import_anim.bvh(
                filepath=str(filepath), axis_forward="-Z", axis_up="Y",
                target="ARMATURE", global_scale=1.0, frame_start=1,
                use_fps_scale=False, update_scene_fps=False, update_scene_duration=False,
            )
        elif ext == ".fbx":
            bpy.ops.import_scene.fbx(filepath=str(filepath), automatic_bone_orientation=False)
        else:
            return None
    except Exception as exc:
        print(f"[MOCAP] Failed to load {filepath.name}: {exc}")
        return None

    new_objs = [o for o in bpy.data.objects if o not in existing]
    arm_obj = next((o for o in new_objs if o.type == "ARMATURE"), None)
    if arm_obj is None:
        for o in new_objs:
            bpy.data.objects.remove(o, do_unlink=True)
        return None

    bone_map = _match_mocap_bones(arm_obj)
    f_start, f_end = 1, 60
    if arm_obj.animation_data and arm_obj.animation_data.action:
        r0, r1 = arm_obj.animation_data.action.frame_range
        f_start, f_end = max(1, int(round(r0))), max(2, int(round(r1)))

    depsgraph = bpy.context.evaluated_depsgraph_get()
    R_obj = arm_obj.matrix_world.to_3x3().normalized()
    R_align = Matrix.Identity(3)
    if "l_hip" in bone_map and "r_hip" in bone_map:
        lh = arm_obj.matrix_world @ arm_obj.data.bones[bone_map["l_hip"]].head_local
        rh = arm_obj.matrix_world @ arm_obj.data.bones[bone_map["r_hip"]].head_local
        rv = rh - lh
        rv.z = 0.0
        if rv.length > 1e-4:
            rv.normalize()
            R_align = Matrix.Rotation(-math.atan2(rv.y, rv.x), 3, "Z")

    R_conv = R_align @ R_obj
    R_conv_inv = R_conv.inverted()

    leg_h = 1.0
    if "hips" in bone_map:
        hz0 = (arm_obj.matrix_world @ arm_obj.data.bones[bone_map["hips"]].head_local).z
        if hz0 > 0.15:
            leg_h = hz0

    sampled_frames, hip_z_raw = [], []
    for f in range(f_start, f_end + 1):
        scene.frame_set(f)
        depsgraph.update()
        eval_arm = arm_obj.evaluated_get(depsgraph)
        w_deltas = {}
        for slot, bname in bone_map.items():
            pb = eval_arm.pose.bones[bname]
            delta = pb.matrix.to_3x3().normalized() @ pb.bone.matrix_local.to_3x3().normalized().inverted()
            w_deltas[slot] = R_conv @ delta @ R_conv_inv
        f_quats = {}
        for slot, R_w in w_deltas.items():
            ps = PARENT_SLOT.get(slot)
            R_loc = (w_deltas[ps].inverted() @ R_w) if (ps and ps in w_deltas) else R_w
            f_quats[slot] = R_loc.to_quaternion().normalized()
        sampled_frames.append(f_quats)
        hip_z_raw.append((eval_arm.matrix_world @ eval_arm.pose.bones[bone_map["hips"]].head).z if "hips" in bone_map else 0.0)

    mean_hz = sum(hip_z_raw) / max(1, len(hip_z_raw))
    hip_dz = [max(-0.22, min(0.28, ((z - mean_hz) / max(0.25, leg_h)) * 1.4)) for z in hip_z_raw]

    for o in new_objs:
        bpy.data.objects.remove(o, do_unlink=True)
    scene.frame_set(prev_frame)
    print(f"[MOCAP] Retargeted '{filepath.name}': {len(sampled_frames)} frames ({len(bone_map)}/11 bones).")
    return MocapClip(filepath.stem, source_fps, sampled_frames, hip_dz)


def discover_mocap_library(args) -> Dict[str, Optional[MocapClip]]:
    walk_p = Path(args.mocap_walk) if args.mocap_walk else None
    run_p = Path(args.mocap_run) if args.mocap_run else None
    idle_p = Path(args.mocap_idle) if args.mocap_idle else None
    mdir = Path(args.mocap_dir)
    if mdir.exists():
        all_c = sorted(list(mdir.glob("*.bvh")) + list(mdir.glob("*.fbx")))
        if not walk_p:
            walk_p = next((p for p in all_c if "walk" in p.stem.lower()), None)
        if not run_p:
            run_p = next((p for p in all_c if "run" in p.stem.lower() or "jog" in p.stem.lower()), None)
        if not idle_p:
            idle_p = next((p for p in all_c if "idle" in p.stem.lower()), None)
    return {
        "walk": load_mocap_clip(walk_p, args.mocap_fps) if walk_p else None,
        "run":  load_mocap_clip(run_p, args.mocap_fps) if run_p else None,
        "idle": load_mocap_clip(idle_p, args.mocap_fps) if idle_p else None,
    }


# =============================================================================
# 3. CLI, SHADER & GEOMETRY PRIMITIVES
# =============================================================================
def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(description="Render In This Town Ep. 2 (72s) in Blender 4.x")
    p.add_argument("--preset", choices=["preview", "vm540", "vm720", "1080p", "2k"], default="preview")
    p.add_argument("--engine", choices=["eevee", "cycles"], default="eevee")
    p.add_argument("--out-dir", default="06_renders/shorts_9x16")
    p.add_argument("--hdri-dir", default="03_assets_3d/hdri_polyhaven")
    p.add_argument("--mocap-dir", default="03_assets_3d/mocap_cmu_mixamo")
    p.add_argument("--mocap-walk", default="")
    p.add_argument("--mocap-run", default="")
    p.add_argument("--mocap-idle", default="")
    p.add_argument("--mocap-fps", type=float, default=30.0)
    p.add_argument("--mocap-blend", type=float, default=0.88)
    p.add_argument("--save-blend", action="store_true")
    p.add_argument("--skip-render", action="store_true")
    p.add_argument("--frames-only", action="store_true", help="Render frames only (audio/captions/mux via ep_audio_master.py)")
    p.add_argument("--shot-sheet", action="store_true", help="Render one mid-frame JPG per shot for visual QA, then exit")
    p.add_argument("--frame-start", type=int, default=0, help="Optional sub-range start (parallel chunk rendering)")
    p.add_argument("--frame-end", type=int, default=0, help="Optional sub-range end (parallel chunk rendering)")
    return p.parse_args(argv)


def hex_to_rgba(hex_str: str, alpha: float = 1.0) -> Tuple[float, float, float, float]:
    h = hex_str.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(r), lin(g), lin(b), alpha)


def set_bsdf_input(bsdf, names: List[str], val):
    for n in names:
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = val
            return


def make_plastic_mat(name: str, hex_color: str, roughness: float = 0.34,
                     coat: float = 0.28, metallic: float = 0.03,
                     emissive_hex: Optional[str] = None, emissive_strength: float = 0.0,
                     alpha: float = 1.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = hex_to_rgba(hex_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    set_bsdf_input(bsdf, ["Coat Weight", "Clearcoat"], coat)
    set_bsdf_input(bsdf, ["Coat Roughness", "Clearcoat Roughness"], 0.24)
    if alpha < 1.0:
        set_bsdf_input(bsdf, ["Alpha"], alpha)
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
    if emissive_hex and emissive_strength > 0.0:
        set_bsdf_input(bsdf, ["Emission Color", "Emission"], hex_to_rgba(emissive_hex))
        set_bsdf_input(bsdf, ["Emission Strength"], emissive_strength)
    return mat


def make_brick_mat(name: str, c1: str, c2: str, mortar: str, scale: float = 5.5):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.inputs["Color1"].default_value = hex_to_rgba(c1)
    brick.inputs["Color2"].default_value = hex_to_rgba(c2)
    brick.inputs["Mortar"].default_value = hex_to_rgba(mortar)
    brick.inputs["Scale"].default_value = scale
    brick.inputs["Mortar Size"].default_value = 0.022
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.26
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.72
    return mat


def add_box(name, size, loc, mat, parent=None, bevel=0.0, rot=(0, 0, 0)):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=3, affect="EDGES", clamp_overlap=True)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location, obj.rotation_euler = Vector(loc), Euler(rot, "XYZ")
    obj.data.materials.append(mat)
    if bevel > 0.0:
        for p in obj.data.polygons:
            p.use_smooth = True
    bpy.context.collection.objects.link(obj)
    if parent:
        obj.parent = parent
    return obj


def add_cyl(name, r, d, loc, mat, parent=None, segs=24, rot=(0, 0, 0)):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=d)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location, obj.rotation_euler = Vector(loc), Euler(rot, "XYZ")
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    bpy.context.collection.objects.link(obj)
    if parent:
        obj.parent = parent
    return obj


def add_cone(name, r1, r2, d, loc, mat, parent=None, segs=12, rot=(0, 0, 0)):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=d)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location, obj.rotation_euler = Vector(loc), Euler(rot, "XYZ")
    obj.data.materials.append(mat)
    bpy.context.collection.objects.link(obj)
    if parent:
        obj.parent = parent
    return obj


def add_sphere(name, r, loc, mat, parent=None, segs=20, scale=(1, 1, 1)):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=max(8, segs // 2), radius=r)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location, obj.scale = Vector(loc), Vector(scale)
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    bpy.context.collection.objects.link(obj)
    if parent:
        obj.parent = parent
    return obj


def add_torus(name, major_r, minor_r, loc, mat, parent=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major_r, minor_radius=minor_r,
        major_segments=40, minor_segments=14, location=loc, rotation=rot,
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    if parent:
        obj.parent = parent
        obj.location = Vector(loc)
    return obj


def add_empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None)
    e.location = Vector(loc)
    bpy.context.collection.objects.link(e)
    if parent:
        e.parent = parent
    return e


def ease_in_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 4 * x * x * x if x < 0.5 else 1 - ((-2 * x + 2) ** 3) / 2


def ease_out_expo(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 if x >= 1.0 else 1.0 - (2.0 ** (-10.0 * x))


def vfov_to_lens_mm(vfov_deg: float, sensor_h: float = 24.0) -> float:
    return (sensor_h / 2.0) / math.tan(math.radians(vfov_deg / 2.0))


# =============================================================================
# 4. RENDER ENGINE, HDRI LIGHTING & COMPOSITOR BLOOM
# =============================================================================
def setup_scene(preset: str, engine: str, hdri_dir: Path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    presets = {
        "preview": (720, 1280, 30, 16),
        "vm540":   (540, 960, 24, 2),
        "vm720":   (720, 1280, 24, 3),
        "1080p":   (1080, 1920, 60, 32),
        "2k":      (1440, 2560, 60, 48),
    }
    w, h, fps, samples = presets[preset]
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.frame_start = 1
    scene.frame_end = int(DURATION_SEC * fps)

    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    if engine == "cycles":
        scene.render.engine = "CYCLES"
        scene.cycles.samples = samples
        scene.cycles.use_denoising = True
    else:
        scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = samples

    vt_items = [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
    scene.view_settings.view_transform = "AgX" if "AgX" in vt_items else "Filmic"
    scene.view_settings.exposure = 0.15

    # Soft bloom compositor pass
    scene.use_nodes = True
    ct = scene.node_tree
    ct.nodes.clear()
    rl = ct.nodes.new("CompositorNodeRLayers")
    glare = ct.nodes.new("CompositorNodeGlare")
    glare.glare_type, glare.quality = "FOG_GLOW", "HIGH"
    glare.threshold, glare.size, glare.mix = 1.15, 7, -0.35
    comp = ct.nodes.new("CompositorNodeComposite")
    ct.links.new(rl.outputs["Image"], glare.inputs["Image"])
    ct.links.new(glare.outputs["Image"], comp.inputs["Image"])

    # World: Poly Haven HDRI or Nishita Golden Hour
    world = bpy.data.worlds.new("TownWorldEp2")
    scene.world = world
    world.use_nodes = True
    wt = world.node_tree
    wt.nodes.clear()
    w_out = wt.nodes.new("ShaderNodeOutputWorld")
    w_bg = wt.nodes.new("ShaderNodeBackground")
    hdris = list(hdri_dir.glob("*.exr")) + list(hdri_dir.glob("*.hdr")) if hdri_dir.exists() else []
    if hdris:
        env = wt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(hdris[0]))
        w_bg.inputs["Strength"].default_value = 1.0
        wt.links.new(env.outputs["Color"], w_bg.inputs["Color"])
    else:
        sky = wt.nodes.new("ShaderNodeTexSky")
        sky.sky_type = "NISHITA"
        sky.sun_elevation = math.radians(22.0)
        sky.sun_rotation = math.radians(38.0)
        w_bg.inputs["Strength"].default_value = 0.72
        wt.links.new(sky.outputs["Color"], w_bg.inputs["Color"])
    wt.links.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

    sun_data = bpy.data.lights.new("SunKey", type="SUN")
    sun_data.energy, sun_data.color = 3.8, (1.0, 0.90, 0.74)
    sun_obj = bpy.data.objects.new("SunKey", sun_data)
    sun_obj.rotation_euler = Euler((math.radians(58), math.radians(-18), math.radians(34)), "XYZ")
    bpy.context.collection.objects.link(sun_obj)

    rim_data = bpy.data.lights.new("CoolRim", type="SUN")
    rim_data.energy, rim_data.color = 0.85, (0.52, 0.78, 1.0)
    rim_obj = bpy.data.objects.new("CoolRim", rim_data)
    rim_obj.rotation_euler = Euler((math.radians(40), math.radians(24), math.radians(-145)), "XYZ")
    bpy.context.collection.objects.link(rim_obj)

    return scene, w_bg, sun_data


# =============================================================================
# 5. ZERO-CLIPPING CHARACTERS (R15 RIG, GOLDFISH BAILIFFS, PRINTER & CONE JUDGE)
# =============================================================================
def create_roblox_character(name: str, skin="#FDE047", jacket="#2563EB", shirt="#FFFFFF",
                            tie="#EF4444", pants="#1E293B", shoe="#111827", hair="#291D18",
                            has_hat=False, has_mug=False, has_diner_cap=False, has_mop=False,
                            has_smile_badge=False, hair_style="swoop", goldfish_head=False):
    root = add_empty(f"{name}_Root")
    body = add_empty(f"{name}_Body", (0, 0, 0), root)

    m_skin = make_plastic_mat(f"{name}_Skin", skin, 0.30, 0.30)
    m_jack = make_plastic_mat(f"{name}_Jack", jacket, 0.38, 0.16)
    m_shirt = make_plastic_mat(f"{name}_Shirt", shirt, 0.42, 0.12)
    m_tie = make_plastic_mat(f"{name}_Tie", tie, 0.28, 0.25)
    m_pants = make_plastic_mat(f"{name}_Pants", pants, 0.48, 0.10)
    m_shoe = make_plastic_mat(f"{name}_Shoe", shoe, 0.32, 0.22)
    m_hair = make_plastic_mat(f"{name}_Hair", hair, 0.38, 0.18)
    m_eye = make_plastic_mat("EyeDark", "#09090B", 0.12, 0.85)
    m_white = make_plastic_mat("EyeWhite", "#FFFFFF", 0.10, 0.90)

    add_box(f"{name}_Torso", (1.96, 0.98, 1.98), (0, 0, 3.0), m_jack, body, bevel=0.068)
    add_box(f"{name}_ShirtV", (0.56, 0.08, 1.02), (0, 0.48, 3.40), m_shirt, body, bevel=0.02)
    add_box(f"{name}_Tie", (0.20, 0.08, 0.98), (0, 0.52, 3.24), m_tie, body, bevel=0.02)
    add_box(f"{name}_Belt", (2.00, 1.02, 0.16), (0, 0, 2.12), m_shoe, body, bevel=0.03)

    if has_smile_badge:
        m_badge = make_plastic_mat("SmileBadge", "#22C55E", 0.2, 0.4, emissive_hex="#22C55E", emissive_strength=2.4)
        add_box(f"{name}_Badge", (0.52, 0.08, 0.30), (0.48, 0.52, 3.45), m_badge, body, bevel=0.03)

    # Neck cylinder bridges torso top (3.99) to head base (4.14) cleanly
    add_cyl(f"{name}_Neck", 0.27, 0.24, (0, 0, 4.08), m_skin, body, segs=18)
    head_piv = add_empty(f"{name}_HeadPivot", (0, 0, 4.14), body)
    mouth_obj = None

    if goldfish_head:
        # Tailored Goldfish Bailiff: Glass Bowl + Glowing Orange Goldfish inside!
        m_glass = make_plastic_mat("BowlGlass", "#BAE6FD", 0.06, 0.95, alpha=0.35)
        m_fish = make_plastic_mat("GoldfishOrange", "#F97316", 0.22, 0.5, emissive_hex="#EA580C", emissive_strength=0.45)
        add_sphere(f"{name}_FishBody", 0.30, (0, 0.05, 0.68), m_fish, head_piv, scale=(0.65, 1.3, 0.85))
        add_cone(f"{name}_FishTail", 0.24, 0.02, 0.32, (0, -0.34, 0.68), m_fish, head_piv, segs=6, rot=(math.pi / 2, 0, 0))
        add_sphere(f"{name}_Bowl", 0.72, (0, 0, 0.70), m_glass, head_piv, segs=24)
    else:
        add_cyl(f"{name}_HeadCore", 0.58, 0.92, (0, 0, 0.58), m_skin, head_piv, segs=28)
        add_sphere(f"{name}_HeadTop", 0.58, (0, 0, 0.96), m_skin, head_piv, segs=24, scale=(1, 1, 0.36))
        add_sphere(f"{name}_HeadBot", 0.58, (0, 0, 0.20), m_skin, head_piv, segs=24, scale=(1, 1, 0.34))
        for sx in (-0.21, 0.21):
            add_sphere(f"{name}_EyeW_{sx}", 0.095, (sx, 0.54, 0.62), m_white, head_piv, scale=(1.0, 0.45, 1.25))
            add_sphere(f"{name}_Pupil_{sx}", 0.062, (sx, 0.575, 0.62), m_eye, head_piv, scale=(1.0, 0.45, 1.22))
            add_box(f"{name}_Brow_{sx}", (0.20, 0.04, 0.045), (sx, 0.565, 0.79), m_eye, head_piv, bevel=0.01)
        mouth_obj = add_box(f"{name}_Mouth", (0.26, 0.04, 0.045), (0, 0.57, 0.38), m_eye, head_piv, bevel=0.01)

        if hair_style != "none":
            add_sphere(f"{name}_HairCrown", 0.64, (0, -0.02, 0.95), m_hair, head_piv, scale=(1.0, 1.0, 0.42))
            add_box(f"{name}_HairBack", (1.22, 0.46, 0.76), (0, -0.44, 0.62), m_hair, head_piv, bevel=0.14)
            if hair_style == "swoop":
                add_box(f"{name}_Bang", (0.72, 0.24, 0.20), (0.08, 0.48, 1.04), m_hair, head_piv, bevel=0.06, rot=(0.15, -0.15, 0.12))

    hat_piv = None
    if has_hat:
        hat_piv = add_empty(f"{name}_Hat", (0, 0, 1.24), head_piv)
        m_hat = make_plastic_mat("FedoraDark", "#18181B", 0.42, 0.12)
        m_gold = make_plastic_mat("FedoraGold", "#FACC15", 0.22, 0.5, metallic=0.6)
        add_cyl(f"{name}_Brim", 1.02, 0.07, (0, 0, 0), m_hat, hat_piv, segs=28)
        add_cyl(f"{name}_Crown", 0.64, 0.52, (0, 0, 0.28), m_hat, hat_piv, segs=28)
        add_cyl(f"{name}_Band", 0.67, 0.12, (0, 0, 0.10), m_gold, hat_piv, segs=28)

    if has_diner_cap:
        add_box(f"{name}_DinerCap", (0.74, 1.12, 0.36), (0, 0, 1.32), m_white, head_piv, bevel=0.06)

    def make_arm(side: str, x_off: float):
        sh = add_empty(f"{name}_Sh_{side}", (x_off, 0, 3.86), body)
        add_box(f"{name}_UA_{side}", (0.88, 0.88, 0.96), (0, 0, -0.46), m_jack, sh, bevel=0.062)
        el = add_empty(f"{name}_El_{side}", (0, 0, -0.92), sh)
        add_box(f"{name}_LA_{side}", (0.86, 0.86, 0.88), (0, 0, -0.42), m_jack, el, bevel=0.058)
        add_box(f"{name}_Hand_{side}", (0.80, 0.80, 0.30), (0, 0, -0.95), m_skin, el, bevel=0.05)
        return sh, el

    l_sh, l_el = make_arm("L", -1.44)
    r_sh, r_el = make_arm("R",  1.44)

    mug_brew = None
    if has_mug:
        m_mug = make_plastic_mat("CoffeeMug", "#FFFFFF", 0.14, 0.75)
        m_brew = make_plastic_mat(f"{name}_CoffeeBrew", "#451A03", 0.15, 0.6, emissive_hex="#FACC15", emissive_strength=0.0)
        add_cyl(f"{name}_Mug", 0.24, 0.44, (0, 0.48, -0.84), m_mug, r_el, segs=18)
        mug_brew = add_cyl(f"{name}_Brew", 0.20, 0.05, (0, 0.48, -0.64), m_brew, r_el, segs=16)

    if has_mop:
        m_wood = make_plastic_mat("MopWood", "#D97706", 0.55, 0.1)
        m_mop = make_plastic_mat("MopHead", "#38BDF8", 0.72, 0.05)
        add_cyl(f"{name}_MopHandle", 0.075, 3.6, (0, 1.15, 1.85), m_wood, body, segs=12, rot=(-0.28, 0, 0))
        add_box(f"{name}_MopPad", (1.45, 0.68, 0.22), (0, 1.65, 0.11), m_mop, body, bevel=0.05)

    def make_leg(side: str, x_off: float):
        hip = add_empty(f"{name}_Hip_{side}", (x_off, 0, 2.00), body)
        add_box(f"{name}_UL_{side}", (0.90, 0.90, 0.96), (0, 0, -0.48), m_pants, hip, bevel=0.062)
        kn = add_empty(f"{name}_Kn_{side}", (0, 0, -0.96), hip)
        add_box(f"{name}_LL_{side}", (0.88, 0.88, 0.84), (0, 0, -0.42), m_pants, kn, bevel=0.058)
        add_box(f"{name}_Shoe_{side}", (0.90, 1.02, 0.22), (0, 0.05, -0.93), m_shoe, kn, bevel=0.05)
        return hip, kn

    l_hip, l_kn = make_leg("L", -0.48)
    r_hip, r_kn = make_leg("R",  0.48)

    # Untying shoelace prop attached to Arthur's left shoe
    lace_obj = None
    if name == "Arthur":
        m_lace = make_plastic_mat("ShoelaceWhite", "#F8FAFC", 0.45, 0.1)
        lace_obj = add_box("Arthur_LeftLace", (0.55, 0.14, 0.08), (0, 0.54, -0.86), m_lace, l_kn, bevel=0.02)

    return {
        "root": root, "body": body, "head": head_piv, "hat": hat_piv,
        "l_sh": l_sh, "l_el": l_el, "r_sh": r_sh, "r_el": r_el,
        "l_hip": l_hip, "l_kn": l_kn, "r_hip": r_hip, "r_kn": r_kn,
        "has_mug": has_mug, "mug_brew": mug_brew, "mouth": mouth_obj, "lace": lace_obj,
    }


def _damped_euler(q: Quaternion, blend: float = 0.88, max_rad: float = 1.35) -> Euler:
    e = Quaternion((1.0, 0.0, 0.0, 0.0)).slerp(q, max(0.0, min(1.0, blend))).to_euler("XYZ")
    return Euler((max(-max_rad, min(max_rad, e.x)), max(-max_rad, min(max_rad, e.y)), max(-max_rad, min(max_rad, e.z))), "XYZ")


def pose_rig(rig: Dict, t: float, mode: str = "walk", speed: float = 8.0,
             look_x: float = 0.0, look_z: float = 0.0,
             mocap_clips: Optional[Dict[str, Optional[MocapClip]]] = None,
             mocap_blend: float = 0.88, phase_offset: float = 0.0):
    if mode == "tpose":
        rig["body"].location.z = 0.06
        rig["body"].rotation_euler = Euler((0, 0, 0), "XYZ")
        rig["head"].rotation_euler = Euler((0, 0, 0), "XYZ")
        rig["l_sh"].rotation_euler = Euler((0, -math.pi / 2, 0), "XYZ")
        rig["l_el"].rotation_euler = Euler((0, 0, 0), "XYZ")
        rig["r_sh"].rotation_euler = Euler((0,  math.pi / 2, 0), "XYZ")
        rig["r_el"].rotation_euler = Euler((0, 0, 0), "XYZ")
        for k in ("l_hip", "l_kn", "r_hip", "r_kn"):
            rig[k].rotation_euler = Euler((0, 0, 0), "XYZ")
        return

    if mode == "sit":
        rig["body"].location.z = -0.34
        rig["body"].rotation_euler = Euler((0.05, 0, 0), "XYZ")
        rig["head"].rotation_euler = Euler((look_z * 0.2, 0, look_x * 0.28), "XYZ")
        rig["l_hip"].rotation_euler = Euler((1.45, 0, 0), "XYZ")
        rig["l_kn"].rotation_euler = Euler((-1.45, 0, 0), "XYZ")
        rig["r_hip"].rotation_euler = Euler((1.45, 0, 0), "XYZ")
        rig["r_kn"].rotation_euler = Euler((-1.45, 0, 0), "XYZ")
        rig["l_sh"].rotation_euler = Euler((0.68, 0.1, 0), "XYZ")
        rig["l_el"].rotation_euler = Euler((0.52, 0, 0), "XYZ")
        rig["r_sh"].rotation_euler = Euler((0.68, -0.1, 0), "XYZ")
        rig["r_el"].rotation_euler = Euler((0.52, 0, 0), "XYZ")
        return

    clip = mocap_clips.get(mode) if mocap_clips else None
    if clip is not None:
        quats, hip_dz = clip.sample(t, speed_mult=(speed / 8.0) if mode in ("walk", "run") else 1.0, phase_offset=phase_offset)
        rig["body"].location.z = max(0.0, 0.08 + hip_dz)
        rig["body"].rotation_euler = _damped_euler(quats.get("spine", quats.get("hips", Quaternion((1, 0, 0, 0)))), mocap_blend * 0.55, 0.45)
        he = _damped_euler(quats.get("head", Quaternion((1, 0, 0, 0))), mocap_blend * 0.65, 0.55)
        rig["head"].rotation_euler = Euler((he.x + look_z * 0.22, he.y, he.z + look_x * 0.34), "XYZ")
        for slot in ("l_hip", "l_kn", "r_hip", "r_kn", "l_sh", "l_el"):
            q = quats.get(slot)
            rig[slot].rotation_euler = _damped_euler(q, mocap_blend, 1.25) if q else Euler((0, 0, 0), "XYZ")
        if rig.get("has_mug"):
            rse = _damped_euler(quats.get("r_sh", Quaternion((1, 0, 0, 0))), 0.22, 0.4)
            rig["r_sh"].rotation_euler = Euler((0.36 + rse.x, 0.06, rse.z * 0.3), "XYZ")
            rig["r_el"].rotation_euler = Euler((0.68, 0, 0), "XYZ")
        else:
            for slot in ("r_sh", "r_el"):
                q = quats.get(slot)
                rig[slot].rotation_euler = _damped_euler(q, mocap_blend, 1.25) if q else Euler((0, 0, 0), "XYZ")
        return

    # Procedural fallback for walk / run / idle
    if mode == "idle":
        rig["body"].location.z = math.sin(t * 2.4) * 0.025
        rig["body"].rotation_euler = Euler((0, 0, math.sin(t * 0.8) * 0.04), "XYZ")
        rig["head"].rotation_euler = Euler((look_z * 0.28, 0, look_x * 0.35), "XYZ")
        for k in ("l_hip", "l_kn", "r_hip", "r_kn"):
            rig[k].rotation_euler = Euler((0, 0, 0), "XYZ")
        rig["l_sh"].rotation_euler = Euler((0.06, -0.06, 0), "XYZ")
        rig["l_el"].rotation_euler = Euler((0.15, 0, 0), "XYZ")
        rig["r_sh"].rotation_euler = Euler((0.36, 0.06, 0), "XYZ")
        rig["r_el"].rotation_euler = Euler((0.65, 0, 0), "XYZ")
    else:
        is_run = (mode == "run")
        amp = 0.96 if is_run else 0.68
        ph = (t + phase_offset) * (speed * (1.45 if is_run else 1.0))
        sw = math.sin(ph) * amp
        rig["body"].location.z = abs(math.sin(ph)) * (0.28 if is_run else 0.18)
        rig["body"].rotation_euler = Euler((0.14 if is_run else 0.04, math.cos(ph) * 0.04, math.sin(ph) * 0.09), "XYZ")
        rig["head"].rotation_euler = Euler((look_z * 0.20, 0, look_x * 0.34), "XYZ")
        rig["l_hip"].rotation_euler = Euler((sw, 0, 0), "XYZ")
        rig["l_kn"].rotation_euler = Euler((-max(0.06, math.cos(ph) * (0.82 if is_run else 0.50)), 0, 0), "XYZ")
        rig["r_hip"].rotation_euler = Euler((-sw, 0, 0), "XYZ")
        rig["r_kn"].rotation_euler = Euler((-max(0.06, -math.cos(ph) * (0.82 if is_run else 0.50)), 0, 0), "XYZ")
        rig["l_sh"].rotation_euler = Euler((-sw * 0.85, -0.06, 0), "XYZ")
        rig["l_el"].rotation_euler = Euler((0.45 if is_run else 0.22, 0, 0), "XYZ")
        rig["r_sh"].rotation_euler = Euler((sw * 0.18 + 0.36, 0.06, 0), "XYZ")
        rig["r_el"].rotation_euler = Euler((0.68, 0, 0), "XYZ")


def keyframe_rig(rig: Dict, frame: int):
    rig["root"].keyframe_insert("location", frame=frame)
    rig["root"].keyframe_insert("rotation_quaternion", frame=frame)
    rig["body"].keyframe_insert("location", frame=frame)
    rig["body"].keyframe_insert("rotation_euler", frame=frame)
    for k in ("head", "l_sh", "l_el", "r_sh", "r_el", "l_hip", "l_kn", "r_hip", "r_kn"):
        rig[k].keyframe_insert("rotation_euler", frame=frame)
    if rig["hat"]:
        rig["hat"].keyframe_insert("location", frame=frame)
        rig["hat"].keyframe_insert("rotation_euler", frame=frame)
    if rig["mouth"]:
        rig["mouth"].keyframe_insert("scale", frame=frame)
    if rig["lace"]:
        rig["lace"].keyframe_insert("location", frame=frame)
        rig["lace"].keyframe_insert("rotation_euler", frame=frame)


# =============================================================================
# 6. BUILD SHARED TOWN + EP. 2 SETS (TAX BUCKET, BLOXY MART, GOLDFISH, COURT)
# =============================================================================
def build_craftsman_house(name: str, loc, siding_hex: str, roof_hex: str, door_hex: str, face_neg_x: bool = True):
    root = add_empty(name, loc)
    m_sid = make_plastic_mat(f"{name}_Sid", siding_hex, 0.62, 0.06)
    m_rf = make_plastic_mat(f"{name}_Rf", roof_hex, 0.58, 0.08)
    m_tr = make_plastic_mat("HouseTrim", "#F8FAFC", 0.35, 0.15)
    m_st = make_plastic_mat("HouseStone", "#64748B", 0.76, 0.04)
    m_dr = make_plastic_mat(f"{name}_Dr", door_hex, 0.36, 0.25)
    m_gl = make_plastic_mat("WarmGlass", "#93C5FD", 0.08, 0.90, emissive_hex="#FDE68A", emissive_strength=0.45)

    w, d, h = 10.0, 10.4, 7.4
    add_box(f"{name}_Plinth", (w + 0.3, d + 0.3, 0.7), (0, 0, 0.35), m_st, root)
    add_box(f"{name}_Body", (w, d, h), (0, 0, 0.7 + h / 2), m_sid, root, bevel=0.05)

    mesh = bpy.data.meshes.new(f"{name}_Gable")
    bm = bmesh.new()
    hw, hd, rh = (w + 1.3) / 2, (d + 1.2) / 2, 3.5
    v = [
        bm.verts.new((-hw, -hd, 0)), bm.verts.new((hw, -hd, 0)), bm.verts.new((0, -hd, rh)),
        bm.verts.new((-hw,  hd, 0)), bm.verts.new((hw,  hd, 0)), bm.verts.new((0,  hd, rh)),
    ]
    for f in ((v[0], v[1], v[2]), (v[5], v[4], v[3]), (v[0], v[2], v[5], v[3]), (v[1], v[4], v[5], v[2]), (v[0], v[3], v[4], v[1])):
        bm.faces.new(f)
    bm.to_mesh(mesh)
    bm.free()
    roof = bpy.data.objects.new(f"{name}_Roof", mesh)
    roof.location = Vector((0, 0, 0.7 + h - 0.04))
    roof.data.materials.append(m_rf)
    bpy.context.collection.objects.link(roof)
    roof.parent = root

    sgn = -1.0 if face_neg_x else 1.0
    fx = sgn * (w / 2)
    add_box(f"{name}_Door", (0.24, 1.56, 3.05), (fx + sgn * 0.04, 0, 2.24), m_dr, root)
    add_box(f"{name}_Porch", (2.6, 5.4, 0.70), (fx + sgn * 1.3, 0, 0.35), m_st, root)
    add_box(f"{name}_PRoof", (2.9, 5.8, 0.28), (fx + sgn * 1.3, 0, 4.2), m_rf, root)
    for py in (-2.3, 2.3):
        add_box(f"{name}_Col_{py}", (0.30, 0.30, 3.5), (fx + sgn * 2.35, py, 2.45), m_tr, root)
    for wy, wz in [(-3.0, 2.7), (3.0, 2.7), (-2.8, 5.9), (0.0, 5.9), (2.8, 5.9)]:
        add_box(f"{name}_WF_{wy}_{wz}", (0.20, 2.0, 2.0), (fx, wy, wz), m_tr, root)
        add_box(f"{name}_WG_{wy}_{wz}", (0.24, 1.66, 1.66), (fx, wy, wz), m_gl, root)
    return root


def build_ep2_world():
    m_grass = make_plastic_mat("SuburbanGrass", "#4E9443", 0.84, 0.04)
    m_asphalt = make_plastic_mat("Asphalt", "#303640", 0.78, 0.05)
    m_walk = make_plastic_mat("ConcreteWalk", "#D5DBE3", 0.70, 0.06)
    m_yellow = make_plastic_mat("RoadYellow", "#FACC15", 0.4, 0.1)
    m_white = make_plastic_mat("RoadWhite", "#F8FAFC", 0.4, 0.1)
    m_red = make_plastic_mat("AlertRed", "#EF4444", 0.25, 0.4, emissive_hex="#EF4444", emissive_strength=2.8)
    m_cyan = make_plastic_mat("AuraCyan", "#22D3EE", 0.2, 0.5, emissive_hex="#22D3EE", emissive_strength=5.2)
    m_gold = make_plastic_mat("AuraGold", "#FACC15", 0.2, 0.5, emissive_hex="#FACC15", emissive_strength=5.5)
    m_green = make_plastic_mat("StampGreen", "#22C55E", 0.25, 0.3, emissive_hex="#22C55E", emissive_strength=3.0)
    m_metal = make_plastic_mat("MetalGray", "#64748B", 0.28, 0.3, metallic=0.75)

    # Street, baseplate, mountains & 4:12 PM Clock Tower
    add_box("GrassPlane", (320, 360, 0.4), (0, 40, -0.2), m_grass)
    add_box("Road", (12.0, 260, 0.12), (-4.0, 40, 0.06), m_asphalt)
    for y in range(-24, 120, 7):
        add_box(f"Dash_{y}", (0.28, 3.2, 0.03), (-4.0, y, 0.13), m_yellow)
    for sx in [-8.4, -6.9, -5.4, -3.9, -2.4, -0.9, 0.6]:
        add_box(f"Cross_{sx}", (0.88, 4.6, 0.03), (sx, 26.0, 0.135), m_white)

    sidewalk_r = add_box("Sidewalk_R", (7.0, 260, 0.28), (5.5, 40, 0.14), m_walk)
    add_box("Sidewalk_L", (7.0, 260, 0.28), (-13.5, 40, 0.14), m_walk)

    # Snow-capped mountain ring
    m_rock = make_plastic_mat("MtnRock", "#8193AD", 0.95, 0.0)
    m_snow = make_plastic_mat("MtnSnow", "#F1F5F9", 0.60, 0.10)
    for i in range(16):
        ang = (i / 16.0) * math.pi * 2.0
        mh, mr = 20 + (i * 17) % 18, 24 + (i * 11) % 16
        mx, my = math.cos(ang) * 185.0, 40.0 + math.sin(ang) * 185.0
        add_cone(f"Mtn_{i}", mr, 0.2, mh, (mx, my, mh / 2 - 2), m_rock, segs=7)
        add_cone(f"MtnCap_{i}", mr * 0.35, 0.1, mh * 0.35, (mx, my, mh * 0.82 - 2), m_snow, segs=7)

    # Iconic 4:12 PM Clock Tower
    ct_root = add_empty("TownClockTower", (-4.0, 96.0, 0.0))
    m_stone = make_brick_mat("TowerStone", "#CBD5E1", "#94A3B8", "#475569", 5.0)
    m_slate = make_plastic_mat("TowerSlate", "#1E293B", 0.52, 0.15)
    m_dial = make_plastic_mat("ClockDial", "#FFFBEB", 0.3, 0.2, emissive_hex="#FEF3C7", emissive_strength=0.9)
    m_hand = make_plastic_mat("ClockHand", "#09090B", 0.2, 0.4)
    add_box("CT_Base", (7.4, 7.4, 3.6), (0, 0, 1.8), m_stone, ct_root)
    add_box("CT_Shaft", (5.8, 5.8, 16.0), (0, 0, 11.6), m_stone, ct_root)
    add_box("CT_House", (6.4, 6.4, 5.2), (0, 0, 22.2), m_stone, ct_root)
    add_cone("CT_Spire", 4.8, 0.05, 7.5, (0, 0, 28.5), m_slate, ct_root, segs=4, rot=(0, 0, math.pi / 4))
    add_cyl("CT_Dial", 1.96, 0.10, (0, -3.22, 22.2), m_dial, ct_root, segs=32, rot=(math.pi / 2, 0, 0))
    ct_hour = add_empty("CT_Hour", (0, -3.32, 22.2), ct_root)
    add_box("CT_HH", (0.18, 0.08, 1.15), (0, 0, 0.48), m_hand, ct_hour)
    ct_min = add_empty("CT_Min", (0, -3.36, 22.2), ct_root)
    add_box("CT_MH", (0.12, 0.08, 1.65), (0, 0, 0.72), m_hand, ct_min)

    # Craftsman Suburban Houses + Trees
    for idx, (hx, hy, sid, rf, dr, neg) in enumerate([
        (17.8, -8, "#F5EFE6", "#2D3442", "#B91C1C", True),
        (17.8,  8, "#D7E6F0", "#334155", "#1D4ED8", True),
        (17.8, 42, "#F2E5C6", "#3F3F46", "#15803D", True),
        (17.8, 62, "#DCE8DA", "#272E3A", "#B45309", True),
        (-25.8, -6, "#E8DFD5", "#272E3A", "#0F766E", False),
        (-25.8, 12, "#F3E3D3", "#374151", "#C2410C", False),
        (-25.8, 36, "#D5E4D6", "#2D3442", "#1E40AF", False),
        (-25.8, 56, "#F5EFE6", "#334155", "#B91C1C", False),
    ]):
        build_craftsman_house(f"House_{idx}", (hx, hy, 0.0), sid, rf, dr, neg)

    m_trunk = make_plastic_mat("TreeTrunk", "#6B4423", 0.85, 0.02)
    m_leaf = make_plastic_mat("TreeLeaf", "#2F7D3C", 0.72, 0.06)
    for tx, ty in [(11.4, 0), (11.4, 18), (11.4, 52), (-18.8, 4), (-18.8, 24), (-18.8, 46)]:
        add_cyl(f"Trunk_{tx}_{ty}", 0.36, 4.2, (tx, ty, 2.1), m_trunk, segs=8)
        add_sphere(f"LeafA_{tx}_{ty}", 2.0, (tx, ty, 5.2), m_leaf, segs=10)
        add_sphere(f"LeafB_{tx}_{ty}", 1.4, (tx - 1.1, ty + 0.6, 4.5), m_leaf, segs=10)

    # ACT 1 SET: Crying Classic Noob + Hovering Tax Bucket + Floating Blue Tears + Officer Pigeon
    noob = create_roblox_character("CryingNoob", skin="#FDE047", jacket="#2563EB", pants="#22C55E", shoe="#22C55E", hair_style="none")
    noob["root"].location = Vector((10.6, 8.0, 0.72))
    noob["root"].rotation_mode = "QUATERNION"
    noob["root"].rotation_quaternion = Euler((0, 0, math.pi / 2), "XYZ").to_quaternion()

    paid_stamp = add_box("PaidStampMark", (0.48, 0.06, 0.18), (0, 0.59, 0.86), m_green, noob["head"], bevel=0.02)
    paid_stamp.hide_render = True

    tax_bucket = add_empty("TaxBucket", (10.2, 8.0, 7.45))
    add_cyl("BucketBody", 0.75, 1.15, (0, 0, 0), m_metal, tax_bucket, segs=18)
    m_tear = make_plastic_mat("TearBlue", "#38BDF8", 0.12, 0.8, emissive_hex="#38BDF8", emissive_strength=2.2)
    tears = [add_box(f"Tear_{i}", (0.18, 0.18, 0.24), (10.0, 8.0, 4.8 + i * 0.3), m_tear, bevel=0.04) for i in range(6)]

    # Returning Officer Pigeon (from Ep. 1!)
    pigeon = add_empty("OfficerPigeon", (9.6, 9.8, 0.72))
    m_ps = make_plastic_mat("PigeonSuit", "#1D4ED8", 0.36, 0.2)
    m_pn = make_plastic_mat("PigeonNeck", "#10B981", 0.24, 0.6)
    m_ph = make_plastic_mat("PigeonHead", "#CBD5E1", 0.34, 0.2)
    m_pb = make_plastic_mat("PigeonBeak", "#F97316", 0.30, 0.3)
    add_box("P_Body", (1.0, 1.3, 0.96), (0, 0, 0.82), m_ps, pigeon, bevel=0.22)
    add_cyl("P_Neck", 0.32, 0.42, (0, 0.26, 1.36), m_pn, pigeon, segs=16)
    p_head = add_empty("P_Head", (0, 0.32, 1.66), pigeon)
    add_sphere("P_HeadSphere", 0.36, (0, 0, 0), m_ph, p_head, segs=16)
    add_cone("P_Beak", 0.13, 0.01, 0.40, (0, 0.44, -0.02), m_pb, p_head, segs=12, rot=(-math.pi / 2, 0, 0))
    add_cyl("P_Cap", 0.34, 0.15, (0, 0, 0.34), m_slate, p_head, segs=16)

    # Smiling Bacon Hair with glowing green Smile License Badge
    bacon = create_roblox_character("SmileBacon", skin="#FDE68A", jacket="#18181B", pants="#1E3A8A", hair="#5C3317", has_smile_badge=True)
    bacon["root"].location = Vector((7.8, 15.2, 0.28))
    bacon["root"].rotation_mode = "QUATERNION"
    bacon["root"].rotation_quaternion = Euler((0, 0, math.pi * 0.72), "XYZ").to_quaternion()

    # ACT 2 SET: BLOXY MART INTERIOR at (-50, 10, 0) + CASHIER PRINTER + OPTIMISM METER + GUS CAMEO
    mart = add_empty("BloxyMart", (-50.0, 10.0, 0.0))
    m_mart_floor = make_plastic_mat("MartFloor", "#F1F5F9", 0.24, 0.55)
    m_mart_wall = make_plastic_mat("MartWall", "#DBEAFE", 0.55, 0.1)
    m_shelf = make_plastic_mat("ShelfBlue", "#2563EB", 0.38, 0.2)
    m_belt = make_plastic_mat("BeltDark", "#1E293B", 0.52, 0.1)
    m_bread = make_plastic_mat("DampBread", "#D97706", 0.65, 0.08)
    m_beige = make_plastic_mat("PrinterBeige", "#E7E0C9", 0.36, 0.24)

    add_box("MartFloor", (24, 24, 0.4), (0, 0, -0.2), m_mart_floor, mart)
    add_box("MartBackWall", (24, 0.6, 11.4), (0, -9.8, 5.7), m_mart_wall, mart)
    add_box("MartCeiling", (24, 24, 0.4), (0, 0, 11.4), m_white, mart)
    # Colorful grocery shelves
    for sx, col in [(-6.5, "#EF4444"), (-6.5, "#22C55E"), (6.5, "#F59E0B")]:
        add_box(f"Shelf_{sx}_{col}", (2.2, 10.0, 4.6), (sx, -2.5, 2.3), m_shelf, mart)
        m_box_c = make_plastic_mat(f"Cereal_{col}", col, 0.35, 0.2)
        for by in (-5.5, -3.5, -1.5, 0.5):
            add_box(f"Box_{sx}_{by}_{col}", (0.7, 0.9, 1.1), (sx + (0.9 if sx < 0 else -0.9), by, 3.2), m_box_c, mart, bevel=0.04)

    # Checkout Counter + Conveyor + Damp Loaf of Bread
    add_box("CheckoutCounter", (5.4, 2.2, 2.1), (0, -2.4, 1.05), m_belt, mart, bevel=0.06)
    add_box("DampBreadLoaf", (0.78, 1.35, 0.65), (-0.8, -2.1, 2.42), m_bread, mart, bevel=0.14)

    # Sentient Cashier Printer + Shooting Receipt Ribbon
    printer = add_empty("CashierPrinter", (0.6, -2.9, 2.12), mart)
    add_box("Pr_Body", (1.9, 1.6, 1.5), (0, 0, 0.75), m_beige, printer, bevel=0.12)
    add_box("Pr_Bowtie", (0.68, 0.14, 0.28), (0, 0.84, 0.36), m_red, printer, bevel=0.03)
    for px in (-0.42, 0.42):
        add_sphere(f"Pr_EyeW_{px}", 0.22, (px, 0.80, 1.05), m_white, printer)
        add_sphere(f"Pr_Pup_{px}", 0.11, (px, 0.98, 1.05), m_hand, printer)
    receipt_ribbon = add_box("ReceiptRibbon", (0.76, 0.04, 1.0), (0, 0.25, 1.95), m_white, printer)

    # Wall-Mounted Optimism Meter + Red Alarm Light
    meter = add_empty("OptimismMeter", (0, -9.35, 7.2), mart)
    add_box("MeterCase", (4.6, 0.4, 2.6), (0, 0, 0), m_slate, meter, bevel=0.10)
    add_box("MeterGreenZone", (2.0, 0.44, 1.4), (-1.0, 0.04, 0), m_green, meter)
    add_box("MeterRedZone", (2.0, 0.44, 1.4), (1.0, 0.04, 0), m_red, meter)
    meter_needle = add_empty("MeterNeedle", (0, 0.26, -0.55), meter)
    add_box("NeedleBlade", (0.14, 0.08, 1.65), (0, 0, 0.78), m_white, meter_needle)

    mart_key = bpy.data.lights.new("MartKey", type="POINT")
    mart_key.energy, mart_key.color = 1100.0, (1.0, 0.98, 0.94)
    mk_o = bpy.data.objects.new("MartKey", mart_key)
    mk_o.location = Vector((-50.0, 10.0, 8.8))
    bpy.context.collection.objects.link(mk_o)

    alarm_light = bpy.data.lights.new("MartAlarm", type="POINT")
    alarm_light.energy, alarm_light.color = 0.0, (1.0, 0.12, 0.12)
    al_o = bpy.data.objects.new("MartAlarm", alarm_light)
    al_o.location = Vector((-50.0, 6.0, 7.2))
    bpy.context.collection.objects.link(al_o)

    # Gus Cameo mopping Bloxy Mart ceiling upside-down!
    gus = create_roblox_character("GusCameo", jacket="#10B981", tie="#FBBF24", has_diner_cap=True, has_mop=True)
    gus["root"].parent = mart
    gus["root"].location = Vector((4.0, -5.5, 11.18))
    gus["root"].rotation_mode = "QUATERNION"
    gus["root"].rotation_quaternion = Euler((0, math.pi, 0), "XYZ").to_quaternion()

    # ACT 3 SET: GOLDFISH BAILIFFS ON ROLLING OFFICE CHAIRS + CHEDDAR CROSSWALK COURT + CONE JUDGE
    goldfish_units = []
    for idx in range(2):
        chair_root = add_empty(f"GoldfishUnit_{idx}", (-4.0 + idx * 3.0, 18.0, 0.14))
        add_cyl(f"ChairBase_{idx}", 0.95, 0.14, (0, 0, 0.14), m_slate, chair_root, segs=12)
        add_cyl(f"ChairStem_{idx}", 0.14, 0.95, (0, 0, 0.65), m_metal, chair_root, segs=12)
        add_box(f"ChairSeat_{idx}", (1.9, 1.9, 0.24), (0, 0, 1.18), m_slate, chair_root, bevel=0.06)
        add_box(f"ChairBack_{idx}", (1.9, 0.26, 2.2), (0, -0.88, 2.25), m_slate, chair_root, bevel=0.06)
        gf = create_roblox_character(f"Goldfish_{idx}", jacket="#0F172A", tie="#38BDF8", pants="#0F172A", goldfish_head=True)
        gf["root"].parent = chair_root
        gf["root"].location = Vector((0, 0.10, 0.55))
        gf["root"].rotation_mode = "QUATERNION"
        goldfish_units.append({"chair": chair_root, "rig": gf})

    # Glowing Cheddar Signal over Crosswalk Court (Y = 26.0)
    m_cheese = make_plastic_mat("GlowCheddar", "#FACC15", 0.25, 0.3, emissive_hex="#F59E0B", emissive_strength=3.2)
    add_cyl("TrafficPole", 0.20, 9.2, (1.8, 28.8, 4.6), m_metal, segs=14)
    add_box("SignalHousing", (1.8, 1.3, 3.0), (1.8, 28.8, 7.6), m_slate, bevel=0.12)
    cheese = add_cyl("CheeseWheel", 0.68, 0.44, (1.8, 28.1, 7.6), m_cheese, segs=24, rot=(math.pi / 2, 0, 0))

    # Emergency Crosswalk Court Props + Traffic Cone Judge + Returning Mayor Clipboard
    court = add_empty("CrosswalkCourt", (-3.8, 26.0, 0.14))
    m_wood = make_plastic_mat("CourtWood", "#92400E", 0.45, 0.2)
    m_cone = make_plastic_mat("JudgeConeOrange", "#F97316", 0.28, 0.4, emissive_hex="#EA580C", emissive_strength=0.35)
    add_box("CourtPodium", (2.6, 1.6, 2.2), (0, 3.2, 1.1), m_wood, court, bevel=0.06)
    court_aura_cyan = add_torus("CourtBarrier", 4.8, 0.08, (0, -0.8, 0.35), m_cyan, court)

    judge = add_empty("TrafficConeJudge", (0, 4.4, 0.0), court)
    add_box("ConeBase", (2.2, 2.2, 0.26), (0, 0, 0.13), m_cone, judge, bevel=0.05)
    add_cone("ConeBody", 0.96, 0.22, 3.6, (0, 0, 1.95), m_cone, judge, segs=24)
    add_cyl("ConeStripe1", 0.68, 0.45, (0, 0, 1.65), m_white, judge, segs=24)
    add_cyl("ConeStripe2", 0.48, 0.38, (0, 0, 2.55), m_white, judge, segs=24)
    # Powdered white judge wig!
    for wx, wz in [(0, 3.85), (-0.52, 3.55), (0.52, 3.55), (-0.58, 3.15), (0.58, 3.15)]:
        add_sphere(f"Wig_{wx}_{wz}", 0.32, (wx, 0, wz), m_white, judge, segs=12)
    gavel = add_empty("JudgeGavel", (1.25, -0.75, 2.6), judge)
    add_cyl("GavelHdl", 0.07, 1.1, (0, 0, 0), m_wood, gavel, segs=10, rot=(math.pi / 2, 0, 0))
    add_cyl("GavelHead", 0.20, 0.56, (0, -0.45, 0), m_wood, gavel, segs=12, rot=(0, math.pi / 2, 0))

    # Returning Mayor Clipboard (`AURA: 497%`)
    mayor = add_empty("MayorClipboardEp2", (-3.2, 4.6, 4.8), court)
    m_shades = make_plastic_mat("MayorShades", "#09090B", 0.06, 0.95)
    add_box("M_Board", (3.2, 0.36, 4.2), (0, 0, 0), m_wood, mayor, bevel=0.10)
    add_box("M_Paper", (2.6, 0.40, 3.4), (0, -0.02, 0), m_white, mayor)
    add_box("M_RefundStamp", (2.1, 0.44, 0.72), (0, -0.04, -0.45), m_green, mayor)
    add_box("M_ShadeL", (1.0, 0.20, 0.68), (-0.68, -0.28, 0.80), m_shades, mayor, bevel=0.07)
    add_box("M_ShadeR", (1.0, 0.20, 0.68), ( 0.68, -0.28, 0.80), m_shades, mayor, bevel=0.07)
    mayor_ring = add_torus("MayorGoldRing", 2.4, 0.07, (0, 0, -2.0), m_gold, mayor)
    mayor.hide_render = True

    # Golden 400% Vibe Refund Aura Explosion + Falling Coupon Rain
    refund_ring = add_torus("RefundGoldAura", 2.8, 0.14, (-3.8, 25.0, 0.45), m_gold)
    refund_ring.hide_render = True
    coupons = []
    for i in range(18):
        cp = add_box(f"Coupon_{i}", (0.65, 0.38, 0.03), (-6.5 + (i % 6) * 1.1, 22.5 + (i // 6) * 2.2, 10.0), m_green if i % 2 == 0 else m_gold)
        cp.hide_render = True
        coupons.append(cp)

    # Ep. 1 -> Ep. 2 bridge prop: the pink NO FEELINGS PERMIT flyer from Ep. 1 Shot 16
    m_pink = make_plastic_mat("PermitFlyerPink", "#F472B6", 0.28, 0.25, emissive_hex="#EC4899", emissive_strength=1.5)
    bridge_flyer = add_box("BridgePermitFlyer", (0.64 * 3.0, 0.04, 0.88 * 3.0), (0.0, 0.0, 0.0), m_pink, bevel=0.01)

    # Background Crowd NPCs for Shot 23 Dead-Silence T-Pose Freeze
    crowd = [
        create_roblox_character(f"Townsfolk_{i}", jacket=c, tie="#FFE033", hair="#18181B")
        for i, c in enumerate(["#DC2626", "#7C3AED", "#0891B2", "#EA580C"])
    ]

    return {
        "sidewalk_r": sidewalk_r, "ct_hour": ct_hour, "ct_min": ct_min,
        "noob": noob, "paid_stamp": paid_stamp, "tax_bucket": tax_bucket, "tears": tears,
        "pigeon": pigeon, "p_head": p_head, "bacon": bacon, "gus": gus,
        "printer": printer, "receipt": receipt_ribbon, "meter_needle": meter_needle,
        "alarm_light": alarm_light, "goldfish": goldfish_units, "cheese": cheese,
        "court": court, "court_aura": court_aura_cyan, "judge": judge, "gavel": gavel,
        "mayor": mayor, "mayor_ring": mayor_ring, "refund_ring": refund_ring,
        "coupons": coupons, "crowd": crowd, "bridge_flyer": bridge_flyer,
    }


# =============================================================================
# 7. ANIMATE ALL 26 SHOTS (72.0s • MOCAP + OPTICAL VERTIGO + SEAMLESS LOOP)
# =============================================================================
def animate_ep2(scene, world_bg, sun_data, assets, arthur, mocap_clips, mocap_blend: float):
    fps = scene.render.fps
    total_frames = scene.frame_end

    cam_data = bpy.data.cameras.new("Ep2Cam")
    cam_data.sensor_fit, cam_data.sensor_height, cam_data.clip_end = "VERTICAL", 24.0, 500.0
    cam_obj = bpy.data.objects.new("Ep2Cam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    id_q = Quaternion((1, 0, 0, 0))
    back_q = Euler((0, 0, math.pi), "XYZ").to_quaternion()
    arthur["root"].rotation_mode = "QUATERNION"
    for npc in assets["crowd"]:
        npc["root"].rotation_mode = "QUATERNION"

    # Street alarm strobe for Shot 26 loop!
    street_alarm = bpy.data.lights.new("StreetAlarmLoop", type="POINT")
    street_alarm.energy, street_alarm.color = 0.0, (1.0, 0.1, 0.1)
    sa_obj = bpy.data.objects.new("StreetAlarmLoop", street_alarm)
    sa_obj.location = Vector((4.0, 4.0, 7.5))
    bpy.context.collection.objects.link(sa_obj)

    step = 2 if fps >= 60 else 1
    for frame in range(1, total_frames + 1, step):
        t = (frame - 1) / float(fps)
        shot = next((s for s in SHOTS if s["start"] <= t < s["end"]), SHOTS[-1])
        lt = max(0.0, t - shot["start"])
        prog = max(0.0, min(1.0, lt / max(0.01, shot["end"] - shot["start"])))
        sm, sn = ease_in_out_cubic(prog), ease_out_expo(prog)

        def shake(local_t, dur=0.25, amp=0.09):
            if 0 <= local_t <= dur:
                d = (1.0 - local_t / dur) ** 2
                return Vector((math.sin(local_t * 95) * amp * d, 0.0, math.cos(local_t * 112) * amp * d))
            return Vector((0, 0, 0))

        # Per-frame clean defaults
        sun_data.energy = 3.8
        world_bg.inputs["Strength"].default_value = 0.72
        assets["alarm_light"].energy = 0.0
        street_alarm.energy = 0.0
        assets["paid_stamp"].hide_render = (t < 6.4)
        assets["paid_stamp"].keyframe_insert("hide_render", frame=frame)
        assets["court"].hide_render = (t < 41.2 or t >= 64.6)
        assets["court"].keyframe_insert("hide_render", frame=frame)
        assets["mayor"].hide_render = (t < 55.2 or t >= 64.6)
        assets["mayor"].keyframe_insert("hide_render", frame=frame)
        assets["refund_ring"].hide_render = (t < 52.0 or t >= 61.0)
        assets["refund_ring"].keyframe_insert("hide_render", frame=frame)
        assets["sidewalk_r"].rotation_euler.y = 0.0
        assets["sidewalk_r"].keyframe_insert("rotation_euler", frame=frame)
        if arthur["mouth"]:
            arthur["mouth"].scale = Vector((1.0, 1.0, 1.0))
        if arthur["lace"]:
            arthur["lace"].location = Vector((0, 0.54, -0.86))
            arthur["lace"].rotation_euler = Euler((0, 0, 0), "XYZ")

        # Animate Clock Tower (ticks to 4:12 PM at Shot 23 T-pose freeze!)
        ct_h = -((4.0 + 12.0 / 60.0) * (math.pi / 6.0))
        ct_m = -(11.0 / 60.0) * math.pi * 2.0 if t < 61.0 else -(12.0 / 60.0) * math.pi * 2.0
        assets["ct_hour"].rotation_euler = Euler((0, ct_h, 0), "XYZ")
        assets["ct_min"].rotation_euler = Euler((0, ct_m, 0), "XYZ")
        assets["ct_hour"].keyframe_insert("rotation_euler", frame=frame)
        assets["ct_min"].keyframe_insert("rotation_euler", frame=frame)

        # Spinning Cheddar Signal + Floating Tears
        assets["cheese"].rotation_euler = Euler((math.pi / 2, 0, t * 2.4), "XYZ")
        assets["cheese"].keyframe_insert("rotation_euler", frame=frame)
        for i, tr in enumerate(assets["tears"]):
            cyc = (t * 0.9 + i * 0.16) % 1.0
            tr.location = Vector((10.0 + math.sin(t * 4 + i) * 0.14, 7.9 + (i % 2) * 0.25, 4.9 + cyc * 2.2))
            tr.keyframe_insert("location", frame=frame)

        # Falling coupons (active Shots 21–22)
        for i, cp in enumerate(assets["coupons"]):
            show_cp = (55.2 <= t < 61.0)
            cp.hide_render = not show_cp
            cp.keyframe_insert("hide_render", frame=frame)
            if show_cp:
                cy = ((t - 55.2) * 1.4 + i * 0.21) % 1.0
                cp.location = Vector((-6.5 + (i % 6) * 1.1, 22.5 + (i // 6) * 2.2, 10.5 - cy * 9.5))
                cp.rotation_euler = Euler((t * 3 + i, t * 2, i), "XYZ")
                cp.keyframe_insert("location", frame=frame)
                cp.keyframe_insert("rotation_euler", frame=frame)

        # Default Goldfish hidden off-road until chase / court / final loop
        for idx, gf in enumerate(assets["goldfish"]):
            gf["chair"].location = Vector((-5.5 + idx * 3.0, -35.0, 0.14))
            gf["chair"].rotation_euler = Euler((0, 0, 0), "XYZ")
            pose_rig(gf["rig"], t, "sit")

        vfov, cam_pos, look_at, roll = 46.0, Vector((0, 9, 4.4)), Vector((4, 0, 3.7)), 0.0
        sid = shot["id"]

        if sid == 1:
            y = t * 2.15
            arthur["root"].location, arthur["root"].rotation_quaternion = Vector((4.0, y, 0.28)), id_q
            pose_rig(arthur, t, "walk", 8.0, look_x=-0.1, mocap_clips=mocap_clips, mocap_blend=mocap_blend)
            vfov = 48.0 - sm * 4.0
            cam_pos, look_at = Vector((0.3 - sm * 0.8, y + 9.2 - sm * 1.0, 4.4)), Vector((3.6, y - 0.5, 3.7))
            # Bridge flyer holds full-pink on lens for 0.22s (seamless xfade), then flutters away up-left
            fl = ease_out_expo(min(1.0, max(0.0, lt - 0.22) / 0.55))
            fdir = (look_at - cam_pos).normalized()
            side = fdir.cross(Vector((0, 0, 1))).normalized()
            fpos = cam_pos + fdir * (1.05 + 2.5 * fl) - side * (3.2 * fl) + Vector((0, 0, 2.6 * fl))
            assets["bridge_flyer"].location = fpos
            assets["bridge_flyer"].rotation_euler = Euler((0.6 * fl, 0.9 * fl, math.atan2(-fdir.x, fdir.y) + 1.4 * fl), "XYZ")
            assets["bridge_flyer"].hide_render = lt > 0.80
        elif sid == 2:
            arthur["root"].location, arthur["root"].rotation_quaternion = Vector((4.0, 5.2 + lt * 1.2, 0.28)), id_q
            pose_rig(arthur, t, "walk", 7.6, look_x=0.35, mocap_clips=mocap_clips, mocap_blend=mocap_blend)
            pose_rig(assets["noob"], t, "idle", look_z=-0.2)
            keyframe_rig(assets["noob"], frame)
            vfov = 48.0 - sm * 3.0
            cam_pos, look_at = Vector((6.2, 5.4 + sm * 1.4, 5.4)), Vector((10.3, 8.0, 5.75))
        elif sid == 3:
            assets["pigeon"].location = Vector((9.0, 9.4 - sm * 0.4, 3.2 + abs(math.sin(t * 10)) * 0.18))
            assets["pigeon"].rotation_euler = Euler((0, 0, math.pi * 1.25), "XYZ")
            assets["pigeon"].keyframe_insert("location", frame=frame)
            assets["pigeon"].keyframe_insert("rotation_euler", frame=frame)
            vfov = 46.0 - sn * 6.0
            cam_pos = Vector((3.2, 6.2, 4.9)) + shake(lt - 0.9, 0.22, 0.09)
            look_at = Vector((10.0, 8.5, 4.8))
        elif sid == 4:
            y = 11.0 + lt * 1.4
            arthur["root"].location, arthur["root"].rotation_quaternion = Vector((4.0, y, 0.28)), id_q
            pose_rig(arthur, t, "walk", 7.8, look_x=0.4, mocap_clips=mocap_clips, mocap_blend=mocap_blend)
            pose_rig(assets["bacon"], t, "idle", look_x=-0.3)
            keyframe_rig(assets["bacon"], frame)
            vfov = 44.0
            cam_pos, look_at = Vector((5.8, 8.2 + sm * 0.8, 4.5)), Vector((7.6, 15.2, 3.9))
        elif sid == 5:
            y = 15.2 + lt * 1.4
            arthur["root"].location, arthur["root"].rotation_quaternion = Vector((4.0, y, 0.28)), id_q
            pose_rig(arthur, t, "walk", 7.6, mocap_clips=mocap_clips, mocap_blend=mocap_blend)
            vfov = 42.0 - sm * 4.0
            cam_pos, look_at = Vector((1.5, y + 6.2 - sm * 0.5, 4.7)), Vector((4.0, y, 4.55))
        elif sid == 6:
            arthur["root"].location, arthur["root"].rotation_quaternion = Vector((-50.0, 15.5 - lt * 1.4, 0.28)), back_q
            pose_rig(arthur, t, "walk", 7.5, mocap_clips=mocap_clips, mocap_blend=mocap_blend)
            sun_data.energy, world_bg.inputs["Strength"].default_value = 0.4, 0.15
            vfov = 44.0 - sm * 3.0
            cam_pos, look_at = Vector((-46.8, 9.2 - lt * 1.0, 4.7)), Vector((-50.0, 15.5 - lt * 1.4, 4.5))
        elif sid in (7, 8, 9, 10, 11, 12):
            sun_data.energy, world_bg.inputs["Strength"].default_value = 0.4, 0.15
            arthur["root"].location, arthur["root"].rotation_quaternion = Vector((-50.0, 10.6, 0.28)), back_q
            pose_rig(arthur, t, "idle", look_z=(0.35 if sid == 9 else 0.0), mocap_clips=mocap_clips, mocap_blend=mocap_blend)
            assets["gus"]["root"].location.x = 3.6 + math.sin(t * 3.0) * 1.8
            pose_rig(assets["gus"], t, "walk", 8.4, mocap_clips=mocap_clips, mocap_blend=mocap_blend)
            keyframe_rig(assets["gus"], frame)

            # Receipt ribbon & Optimism Meter animation
            assets["receipt"].scale.z = 1.0 + (lt * 4.2 if sid == 12 else 0.4)
            assets["receipt"].location.z = 1.95 + (lt * 2.1 if sid == 12 else 0.1)
            assets["receipt"].keyframe_insert("scale", frame=frame)
            assets["receipt"].keyframe_insert("location", frame=frame)

            needle_ang = 0.55 if sid < 11 else (0.55 - sn * 1.35)
            assets["meter_needle"].rotation_euler = Euler((0, needle_ang, 0), "XYZ")
            assets["meter_needle"].keyframe_insert("rotation_euler", frame=frame)
            if sid in (11, 12):
                assets["alarm_light"].energy = 1600.0 * (0.5 + 0.5 * math.sin(t * 22.0))

            if sid == 7:
                vfov = 50.0 - sm * 4.0
                cam_pos, look_at = Vector((-42.5 - sm * 0.8, 16.5 - sm * 1.0, 5.2)), Vector((-50.0, 8.2, 4.0))
            elif sid == 8:
                vfov = 42.0
                cam_pos, look_at = Vector((-46.2, 11.2, 3.8)), Vector((-49.7, 7.3, 2.9))
            elif sid == 9:
                vfov = 46.0 - sm * 4.0
                cam_pos, look_at = Vector((-47.4, 6.2, 4.95)), Vector((-50.0, 10.6, 4.75))
            elif sid == 10:
                if arthur["mouth"]:
                    arthur["mouth"].scale = Vector((1.55, 1.0, 1.35))
                vfov = 48.0 - sn * 6.0
                cam_pos, look_at = Vector((-47.4, 6.2, 4.95)), Vector((-50.0, 10.6, 4.75))
            elif sid == 11:
                vfov = 44.0 - sm * 14.0
                cam_pos, look_at = Vector((-49.6, 7.2, 4.8)), Vector((-50.0, 0.8, 7.2))
            else:
                vfov = 48.0 - sn * 10.0
                cam_pos = Vector((-45.6, 11.4, 4.1)) + shake(lt, 0.26, 0.11)
                look_at = Vector((-49.4, 7.1, 3.4 + sn * 0.9))
        elif sid in (13, 14, 15):
            y = 14.0 + (t - 32.5) * 4.2
            arthur["root"].location, arthur["root"].rotation_quaternion = Vector((4.0, y, 0.28)), id_q
            pose_rig(arthur, t, "run", 8.6, look_x=-0.45, mocap_clips=mocap_clips, mocap_blend=mocap_blend)
            for idx, gf in enumerate(assets["goldfish"]):
                gy = y - 6.2 - idx * 2.2
                gf["chair"].location = Vector((-1.8 - idx * 2.8 + math.sin(t * 6 + idx) * 0.35, gy, 0.14))
                gf["chair"].rotation_euler = Euler((0, 0, math.sin(t * 7 + idx) * 0.28), "XYZ")
            if sid == 13:
                vfov = 46.0
                cam_pos, look_at = Vector((0.8, y + 9.4, 3.2)), Vector((3.2, y, 3.2))
            elif sid == 14:
                roll = math.radians(-5.0)
                vfov = 52.0
                cam_pos, look_at = Vector((3.2, y + 1.8, 3.0)), Vector((-2.8, y - 6.8, 3.3))
            else:
                assets["sidewalk_r"].rotation_euler.y = math.radians(10.0 * math.sin(sm * math.pi))
                assets["sidewalk_r"].keyframe_insert("rotation_euler", frame=frame)
                vfov = 46.0
                cam_pos, look_at = Vector((-3.6, y + 2.4, 4.0)), Vector((3.6, y, 3.7))
        elif sid in (16, 17, 18, 19, 20, 21, 22):
            arthur["root"].location, arthur["root"].rotation_quaternion = Vector((-3.8, 25.0, 0.14)), id_q
            pose_rig(arthur, t, "idle", look_z=(-0.45 if sid in (18, 19) else 0.1), mocap_clips=mocap_clips, mocap_blend=mocap_blend)
            for idx, gf in enumerate(assets["goldfish"]):
                gf["chair"].location = Vector((-7.2 + idx * 6.8, 27.6, 0.14))
                gf["chair"].rotation_euler = Euler((0, 0, math.pi), "XYZ")

            assets["court_aura"].rotation_euler.z = t * 2.6
            assets["court_aura"].keyframe_insert("rotation_euler", frame=frame)
            assets["gavel"].rotation_euler = Euler((math.sin(t * 16) * 0.45 if sid == 17 else 0.0, 0, 0), "XYZ")
            assets["gavel"].keyframe_insert("rotation_euler", frame=frame)
            assets["judge"].rotation_euler = Euler((-0.25 * sm if sid == 22 else 0.0, 0, 0), "XYZ")
            assets["judge"].keyframe_insert("rotation_euler", frame=frame)

            if sid >= 18 and arthur["lace"]:
                arthur["lace"].location = Vector((0.18, 0.85, -0.94))
                arthur["lace"].rotation_euler = Euler((0, 0, 0.55), "XYZ")
            if sid in (20, 21, 22):
                assets["refund_ring"].scale = Vector((1.0 + sm * 1.4, 1.0 + sm * 1.4, 1.0))
                assets["refund_ring"].rotation_euler.z = t * 4.0
                assets["refund_ring"].keyframe_insert("scale", frame=frame)
                assets["refund_ring"].keyframe_insert("rotation_euler", frame=frame)
                assets["mayor"].location.z = 4.8 + math.sin(t * 3.0) * 0.18
                assets["mayor"].keyframe_insert("location", frame=frame)
                assets["mayor_ring"].rotation_euler.z = t * 3.6
                assets["mayor_ring"].keyframe_insert("rotation_euler", frame=frame)

            if sid == 16:
                vfov = 48.0 - sm * 8.0
                cam_pos, look_at = Vector((4.8, 17.5, 9.5 - sm * 3.5)), Vector((-3.8, 27.2, 2.8))
            elif sid == 17:
                vfov = 54.0 - sn * 6.0
                cam_pos = Vector((-3.8, 25.8, 3.1)) + shake(lt, 0.24, 0.10)
                look_at = Vector((-3.8, 30.4, 2.55))
            elif sid == 18:
                vfov = 52.0
                cam_pos, look_at = Vector((-3.4, 28.2, 2.2 - sm * 1.4)), Vector((-4.0, 25.6, 1.5 - sm * 1.1))
            elif sid == 19:
                sun_data.energy, world_bg.inputs["Strength"].default_value = 2.0, 0.36
                vfov = 42.0 - sm * 5.0
                cam_pos, look_at = Vector((-1.6, 30.6 - sm * 0.5, 4.65)), Vector((-3.8, 25.0, 4.65))
            elif sid == 20:
                # EXACT OPTICAL VERTIGO DOLLY-ZOOM!
                base_fov, end_fov = 38.0, 62.0
                vfov = base_fov + sm * (end_fov - base_fov)
                dist = 5.4 * (math.tan(math.radians(base_fov / 2)) / math.tan(math.radians(vfov / 2)))
                cam_pos = Vector((-3.8 + dist * 0.20, 25.0 + dist * 0.98, 4.95))
                look_at = Vector((-3.8, 25.0, 4.55))
            elif sid == 21:
                vfov = 48.0
                cam_pos = Vector((4.5 - sm * 0.3, 23.8 + sm * 2.7, 4.8 + sm * 2.4))
                look_at = Vector((-4.2, 26.6, 3.6))
            else:
                vfov = 50.0 - sn * 5.0
                cam_pos, look_at = Vector((-2.6, 22.0, 7.6)), Vector((-5.5, 30.5, 4.0))
        elif sid == 23:
            # DEAD-SILENCE T-POSE FREEZE (61.0–63.0s)
            sun_data.energy, world_bg.inputs["Strength"].default_value = 1.6, 0.28
            y = 32.0 + lt * 1.4
            arthur["root"].location, arthur["root"].rotation_quaternion = Vector((3.8, y, 0.28)), id_q
            pose_rig(arthur, t, "walk", 7.4, look_x=-0.25, mocap_clips=mocap_clips, mocap_blend=mocap_blend)
            frozen = (lt < 2.0)
            for idx, npc in enumerate(assets["crowd"]):
                ny = 36.0 + idx * 4.0 - (0.0 if frozen else (lt - 2.0) * 1.0)
                npc["root"].location, npc["root"].rotation_quaternion = Vector((7.5, ny, 0.28)), back_q
                pose_rig(npc, t, "tpose" if frozen else "walk", 7.6, mocap_clips=mocap_clips, mocap_blend=mocap_blend, phase_offset=idx * 0.35)
                keyframe_rig(npc, frame)
            vfov = 44.0 - sm * 5.0
            cam_pos, look_at = Vector((1.2, y + 7.2 - sm * 0.5, 4.6)), Vector((4.8, y, 4.25))
        elif sid == 24:
            y = (t - 64.6) * 2.15
            arthur["root"].location, arthur["root"].rotation_quaternion = Vector((4.0, y, 0.28)), id_q
            pose_rig(arthur, t, "walk", 8.0, look_x=-0.1, mocap_clips=mocap_clips, mocap_blend=mocap_blend)
            vfov = 46.0
            cam_pos, look_at = Vector((0.3, y + 9.2, 4.4)), Vector((3.6, y - 0.5, 3.7))
        elif sid == 25:
            y = 6.9 + lt * 1.6
            arthur["root"].location, arthur["root"].rotation_quaternion = Vector((4.0, y, 0.28)), id_q
            pose_rig(arthur, t, "walk", 7.6, mocap_clips=mocap_clips, mocap_blend=mocap_blend)
            if arthur["mouth"]:
                arthur["mouth"].scale = Vector((1.65, 1.0, 1.25))
            vfov = 46.0 - sn * 6.0
            cam_pos, look_at = Vector((2.2, y + 6.2 - sn * 0.4, 4.75)), Vector((4.0, y, 4.72))
        else:
            # SHOT 26: SIREN WHIP-OUT BACK TO SHOT 01 FRAMING + GOLDFISH DRIFT IN!
            y = lt * 1.4
            arthur["root"].location, arthur["root"].rotation_quaternion = Vector((4.0, y, 0.28)), id_q
            pose_rig(arthur, t, "walk", 8.0, look_x=-0.1, mocap_clips=mocap_clips, mocap_blend=mocap_blend)
            street_alarm.energy = 1800.0 * (0.5 + 0.5 * math.sin(t * 24.0))
            for idx, gf in enumerate(assets["goldfish"]):
                gf["chair"].location = Vector((1.0 - idx * 2.4, y - 3.5 + sn * 1.8, 0.14))
                gf["chair"].rotation_euler = Euler((0, 0, -0.35 + idx * 0.2), "XYZ")
            vfov = 27.0 + sn * 21.0  # Snaps cleanly right back to Shot 01's 48° framing!
            cam_pos = Vector((0.3, y + 9.2, 4.4)) + shake(lt, 0.28, 0.12)
            look_at = Vector((3.6, y - 0.5, 3.7))

        if sid != 1:
            assets["bridge_flyer"].hide_render = True
            assets["bridge_flyer"].location = Vector((0.0, -60.0, -20.0))
        assets["bridge_flyer"].keyframe_insert("location", frame=frame)
        assets["bridge_flyer"].keyframe_insert("rotation_euler", frame=frame)
        assets["bridge_flyer"].keyframe_insert("hide_render", frame=frame)

        # Keyframe goldfish units, lights, Arthur & Camera
        for gf in assets["goldfish"]:
            gf["chair"].keyframe_insert("location", frame=frame)
            gf["chair"].keyframe_insert("rotation_euler", frame=frame)
            keyframe_rig(gf["rig"], frame)
        keyframe_rig(arthur, frame)
        sun_data.keyframe_insert("energy", frame=frame)
        world_bg.inputs["Strength"].keyframe_insert("default_value", frame=frame)
        assets["alarm_light"].keyframe_insert("energy", frame=frame)
        street_alarm.keyframe_insert("energy", frame=frame)

        cam_obj.location = cam_pos
        rot_q = (look_at - cam_pos).to_track_quat("-Z", "Y")
        if roll != 0.0:
            rot_q = rot_q @ Quaternion((0, 0, 1), roll)
        cam_obj.rotation_mode = "QUATERNION"
        cam_obj.rotation_quaternion = rot_q
        cam_data.lens = vfov_to_lens_mm(vfov, cam_data.sensor_height)
        cam_obj.keyframe_insert("location", frame=frame)
        cam_obj.keyframe_insert("rotation_quaternion", frame=frame)
        cam_data.keyframe_insert("lens", frame=frame)


# =============================================================================
# 8. NEURAL VOICES (KOKORO-82M / EDGE-TTS), SCORE/FOLEY & POP-WORD ASS CAPTIONS
# =============================================================================
def synthesize_voices(work_dir: Path) -> List[Tuple[float, Path]]:
    clips_dir = work_dir / "voice_clips_ep2"
    clips_dir.mkdir(parents=True, exist_ok=True)
    generated = []

    kokoro_pipe = None
    try:
        from kokoro import KPipeline
        import soundfile as sf  # noqa: F401
        kokoro_pipe = KPipeline(lang_code="a")
        print("[VOICE] Synthesizing 26 lines across 6 characters via Kokoro-82M!")
    except Exception:
        print("[VOICE] Kokoro-82M unavailable; trying edge-tts...")

    if kokoro_pipe is not None:
        import numpy as np
        import soundfile as sf
        for line in LINES:
            prof = CAST_VOICES[line["speaker"]]
            out_wav = clips_dir / f"{line['key']}.wav"
            chunks = [audio for _, _, audio in kokoro_pipe(line["text"], voice=prof["kokoro"], speed=prof["speed"])]
            if chunks:
                sf.write(str(out_wav), np.concatenate(chunks), 24000)
                generated.append((line["at"], out_wav))
        return generated

    try:
        import edge_tts

        async def _run():
            for line in LINES:
                prof = CAST_VOICES[line["speaker"]]
                out_mp3 = clips_dir / f"{line['key']}.mp3"
                await edge_tts.Communicate(line["text"], prof["edge"], rate=prof["rate"], pitch=prof["pitch"]).save(str(out_mp3))
                generated.append((line["at"], out_mp3))

        asyncio.run(_run())
        print("[VOICE] Generated all 26 character lines via edge-tts!")
        return generated
    except Exception as exc:
        print(f"[VOICE] Warning: Install `pip install kokoro soundfile` or `pip install edge-tts` ({exc})")
        return []


def synthesize_ep2_score_and_sfx(out_wav: Path, sr: int = 48000):
    total = int(DURATION_SEC * sr)
    buf = [0.0] * total
    chords = [
        (261.63, 329.63, 392.00, 493.88),
        (220.00, 261.63, 329.63, 392.00),
        (174.61, 220.00, 261.63, 329.63),
        (196.00, 246.94, 293.66, 392.00),
    ]

    t_cur, idx = 0.0, 0
    while t_cur < DURATION_SEC - 0.5:
        # HARD 0 dB DEAD SILENCE on Shot 23 T-pose freeze (61.0s – 63.0s)!
        if not (61.0 <= t_cur <= 63.0):
            ch = chords[idx % len(chords)]
            si, dn = int(t_cur * sr), int(1.5 * sr)
            gain = 0.032 if (32.5 <= t_cur <= 41.2) else 0.024
            for n in range(min(dn, total - si)):
                dt = n / sr
                env = min(1.0, dt / 0.05) * math.exp(-dt * 2.2)
                buf[si + n] += sum(math.sin(2.0 * math.pi * f * dt) for f in ch) * gain * env
        idx += 1
        t_cur += (0.84 if (32.5 <= t_cur <= 41.2) else 1.68)

    def add_tone(at_s, dur_s, f0, f1, amp):
        si, dn = int(at_s * sr), int(dur_s * sr)
        ph = 0.0
        for n in range(min(dn, total - si)):
            p = n / max(1, dn)
            ph += 2.0 * math.pi * (f0 + (f1 - f0) * p) / sr
            buf[si + n] += math.sin(ph) * amp * (1.0 - p)

    # Key Ep. 2 Foley Hits
    add_tone(6.40, 0.25, 130.0, 48.0, 0.30)   # PAID Stamp Thunk
    add_tone(13.85, 0.35, 880.0, 880.0, 0.14) # Bloxy Mart Door Ding
    add_tone(19.50, 0.14, 1520.0, 1520.0, 0.18) # Barcode Beep
    add_tone(27.05, 0.90, 520.0, 880.0, 0.22) # Optimism Siren Klaxon
    add_tone(44.30, 0.22, 160.0, 55.0, 0.32)  # Judge Gavel Bang
    add_tone(52.10, 1.80, 220.0, 660.0, 0.16) # Golden 400% Aura Swell
    add_tone(69.50, 0.25, 1046.0, 1046.0, 0.18) # Micro-smile Ding
    add_tone(70.25, 0.75, 520.0, 920.0, 0.26) # Final Unlicensed Pride Siren

    with wave.open(str(out_wav), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        pcm = bytearray()
        for v in buf:
            pcm += struct.pack("<h", int(max(-0.98, min(0.98, v)) * 32767))
        wf.writeframes(pcm)


def write_pop_ass(out_ass: Path, width: int, height: int):
    font_size = int(round(height * 0.036))
    margin_v = int(round(height * 0.27))
    fmt_ts = lambda s: f"{int(s // 3600)}:{int((s % 3600) // 60):02d}:{(s % 60.0):05.2f}"
    ass_bgr = lambda h: f"&H00{h[4:6]}{h[2:4]}{h[0:2]}&"

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: ViralPop,Montserrat ExtraBold,{font_size},&H00FFFFFF,&H0000FFFF,&H0009090B,&H80000000,-1,0,0,0,100,100,0,0,1,8,4,2,60,60,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    for line in LINES:
        words = line["text"].upper().split()
        per_w = max(0.4, line["end"] - line["at"]) / max(1, len(words))
        col = ass_bgr(CAST_VOICES[line["speaker"]]["hex"])
        for i in range(len(words)):
            cs = (i // 3) * 3
            chunk = words[cs:cs + 3]
            li = i - cs
            styled = [f"{{\\c{col}\\fscx113\\fscy113}}{w}{{\\r}}" if j == li else w for j, w in enumerate(chunk)]
            events.append(f"Dialogue: 0,{fmt_ts(line['at'] + i * per_w)},{fmt_ts(line['at'] + (i + 1) * per_w)},ViralPop,,0,0,0,,{' '.join(styled)}")
    out_ass.write_text(header + "\n".join(events) + "\n", encoding="utf-8")


def master_ep2_mp4(frames_pattern: str, fps: int, width: int, height: int, work_dir: Path, final_mp4: Path):
    bgm_wav = work_dir / "ep2_bgm_sfx.wav"
    synthesize_ep2_score_and_sfx(bgm_wav)
    voice_clips = synthesize_voices(work_dir)
    ass_path = work_dir / "ep2_captions_pop.ass"
    write_pop_ass(ass_path, width, height)

    master_wav = work_dir / "ep2_master_14lufs.wav"
    cmd = ["ffmpeg", "-y", "-i", str(bgm_wav)]
    f_parts, mix_in = ["[0:a]volume=0.85[bgm]"], ["[bgm]"]
    for idx, (at_s, cp) in enumerate(voice_clips, start=1):
        cmd += ["-i", str(cp)]
        d_ms = int(round(at_s * 1000))
        f_parts.append(f"[{idx}:a]adelay={d_ms}|{d_ms},volume=1.35[v{idx}]")
        mix_in.append(f"[v{idx}]")
    f_parts.append(f"{''.join(mix_in)}amix=inputs={len(mix_in)}:duration=first:normalize=0,loudnorm=I=-14:TP=-1.0:LRA=9[aout]")
    cmd += ["-filter_complex", ";".join(f_parts), "-map", "[aout]", "-ar", "48000", "-ac", "2", str(master_wav)]
    subprocess.run(cmd, check=True)

    ass_esc = str(ass_path).replace("\\", "/").replace(":", "\\:")
    subprocess.run([
        "ffmpeg", "-y", "-framerate", str(fps), "-i", frames_pattern, "-i", str(master_wav),
        "-vf", f"ass='{ass_esc}'",
        "-c:v", "libx264", "-profile:v", "high", "-crf", "17", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-shortest",
        str(final_mp4),
    ], check=True)
    print(f"\n[SUCCESS] Ep. 2 Master MP4 exported to: {final_mp4}")


# =============================================================================
# 9. MAIN ENTRYPOINT
# =============================================================================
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


def main():
    args = parse_args()
    out_dir = Path(args.out_dir).resolve()
    work_dir = out_dir / "_build_ep2"
    frames_dir = work_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    scene, world_bg, sun_data = setup_scene(args.preset, args.engine, Path(args.hdri_dir))
    apply_v32_render_tuning(scene, args.preset)
    mocap_clips = discover_mocap_library(args)
    assets = build_ep2_world()
    arthur = create_roblox_character("Arthur", jacket="#2563EB", tie="#EF4444", has_hat=True, has_mug=True)

    animate_ep2(scene, world_bg, sun_data, assets, arthur, mocap_clips, args.mocap_blend)

    if args.preset == "vm540":
        scene.render.image_settings.file_format = "JPEG"
        scene.render.image_settings.quality = 96
    else:
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.compression = 15
    scene.render.filepath = str(frames_dir / "frame_")
    if args.save_blend:
        bp = work_dir / "in_this_town_ep2_72s.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(bp))
        print(f"[SAVED] {bp}")

    if args.skip_render:
        print("[INFO] --skip-render active; Ep. 2 scene built cleanly.")
        return

    if args.shot_sheet:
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

    if shutil.which("ffmpeg"):
        final_mp4 = out_dir / f"in_this_town_ep2_feelings_permit_{args.preset}_{scene.render.fps}fps.mp4"
        master_ep2_mp4(
            str(frames_dir / "frame_%04d.png"),
            scene.render.fps, scene.render.resolution_x, scene.render.resolution_y,
            work_dir, final_mp4,
        )
    else:
        print("[WARN] FFmpeg not found on PATH; PNG sequence saved in:", frames_dir)


if __name__ == "__main__":
    main()