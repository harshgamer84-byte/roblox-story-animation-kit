#!/usr/bin/env python3
"""
In This Town Ep. 1 (v3.1 Synced) — Master Blender 4.x + Mixamo/CMU Mocap + Kokoro-82M 2K 60fps Pipeline
=======================================================================================================
Implements `in_this_town_master_script_v3.md` (v3.1) synced word-for-word & visually with Episode 2
(`render_ep2_feelings_permit_blender.py`) under `roblox-ultra-studio-v3`:
     - Loads Poly Haven 4K CC0 HDRI automatically if present in `03_assets_3d/hdri_polyhaven/`,
       otherwise constructs a physically accurate Nishita Sky + Golden-Hour Sun + Twilight switch.
     - Builds Craftsman pitched-gable houses, animated 4:12 PM Town Clock Tower, snow-capped
       mountains, studded baseplate, asphalt road, crosswalk, cheddar signal, 2-story brick wall,
       Neon Retro Diner (with glowing Aura rings & levitating soup), trees, lamps & mailboxes.
  2. Zero-Clipping Micro-Beveled R15 Characters + Mixamo/CMU Mocap Retargeting:
     - Authentic Roblox chamfered limbs (`Bevel` 0.062m), dedicated neck cylinder, smooth head,
       external open-front hair shell (zero forehead clipping), and flush 3D facial features.
     - Series continuity props synced with Ep. 2: glowing green `SMILE PERMIT` badges on Shot 02
       neighbors, pulsing `AURA: 97% • EMOTION PROBATION` stamp on Shot 12, and pink permit flyer
       popping out of the staring mailbox on Shot 16.
     - Automatic `.bvh` and `.fbx` motion-capture retargeting for BOTH Mixamo and CMU bone naming
       conventions (`--mocap-walk`, `--mocap-idle`, or auto-discovery in `--mocap-dir`), with
       exact rest-to-pose relative rotation extraction, facing auto-alignment, 60fps slerp
       interpolation, mug-holding arm protection, and seamless procedural fallback.
  3. 16-Shot Telephoto Camera Grammar (`26°–62°` Vertical FOV):
     - Exact `sensor_fit = 'VERTICAL'` lens math, `easeOutExpo` punch-zooms, impact camera shake,
       Dutch `-5°` wall climb tilt, and true optical Hitchcock Vertigo dolly-zoom.
  4. Real Neural Multi-Character Audio + Pop-Word Captions + Final `.mp4` Assembly:
     - Generates 5 distinct human neural voices via Kokoro-82M (with automatic `edge-tts` fallback).
     - Synthesizes warm Rhodes score + crisp foley SFX with hard 0 dB dead-silence on the T-pose twist.
     - Masters to `-14 LUFS`, burns in 2–4 word pop-highlighted ASS captions at 70% Y, and muxes
       a broadcast-ready H.264 `yuv420p` 60fps `.mp4`.

Usage:
  blender --background --python render_in_this_town_blender_v3.py -- \
    --preset 2k --engine eevee \
    --mocap-walk 03_assets_3d/mocap_cmu_mixamo/walking.bvh \
    --mocap-idle 03_assets_3d/mocap_cmu_mixamo/idle.bvh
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
# 1. MASTER TIMELINE, 16-SHOT GRAMMAR & MULTI-CHARACTER VOICE SCRIPT (42.0s)
# =============================================================================
DURATION_SEC = 42.0

SHOTS = [
    {"id": 1,  "start": 0.0,  "end": 2.4,  "tag": "FRONT_WIDE"},
    {"id": 2,  "start": 2.4,  "end": 4.8,  "tag": "MCU_TRUCK"},
    {"id": 3,  "start": 4.8,  "end": 6.8,  "tag": "SNAP_CU"},
    {"id": 4,  "start": 6.8,  "end": 9.4,  "tag": "OTS_CHEDDAR"},
    {"id": 5,  "start": 9.4,  "end": 11.7, "tag": "LOW_PIGEON"},
    {"id": 6,  "start": 11.7, "end": 13.5, "tag": "WHIP_PIGEON"},
    {"id": 7,  "start": 13.5, "end": 16.2, "tag": "DUTCH_WALL"},
    {"id": 8,  "start": 16.2, "end": 18.8, "tag": "VERT_CRANE"},
    {"id": 9,  "start": 18.8, "end": 20.8, "tag": "SNAP_WALL_CU"},
    {"id": 10, "start": 20.8, "end": 23.4, "tag": "DINER_DOLLY"},
    {"id": 11, "start": 23.4, "end": 25.9, "tag": "OTS_AURA_SOUP"},
    {"id": 12, "start": 25.9, "end": 28.0, "tag": "MAYOR_ZOOM"},
    {"id": 13, "start": 28.0, "end": 30.2, "tag": "CEILING_TILT"},
    {"id": 14, "start": 30.2, "end": 33.4, "tag": "TRUE_VERTIGO"},
    {"id": 15, "start": 33.4, "end": 36.8, "tag": "TPOSE_SILENCE"},
    {"id": 16, "start": 36.8, "end": 42.0, "tag": "GLITCH_LOOP"},
]

CAST_VOICES = {
    "narrator": {"kokoro": "am_adam",    "edge": "en-US-ChristopherNeural", "speed": 1.06, "rate": "+5%",  "pitch": "+0Hz",  "hex": "FFE033"},
    "arthur":   {"kokoro": "am_fenrir",  "edge": "en-US-GuyNeural",         "speed": 1.03, "rate": "+3%",  "pitch": "+4Hz",  "hex": "38BDF8"},
    "pigeon":   {"kokoro": "am_puck",    "edge": "en-GB-RyanNeural",        "speed": 1.14, "rate": "+12%", "pitch": "+22Hz", "hex": "FB7185"},
    "mayor":    {"kokoro": "bm_george",  "edge": "en-GB-ThomasNeural",      "speed": 0.94, "rate": "-6%",  "pitch": "-14Hz", "hex": "FB923C"},
    "gus":      {"kokoro": "am_michael", "edge": "en-US-AndrewNeural",      "speed": 1.10, "rate": "+10%", "pitch": "+12Hz", "hex": "34D399"},
}

LINES = [
    {"key": "l01",  "at": 0.05,  "end": 2.35,  "speaker": "narrator", "text": "In this town, breaking physics is legal. Just don't break traffic law."},
    {"key": "l01b", "at": 2.45,  "end": 4.70,  "speaker": "narrator", "text": "The morning commute is peaceful. Everybody minds their business."},
    {"key": "l02",  "at": 4.85,  "end": 6.65,  "speaker": "arthur",   "text": "Morning, neighborhood."},
    {"key": "l03",  "at": 6.85,  "end": 11.55, "speaker": "narrator", "text": "Especially when the crosswalk tells you to obey the cheddar. Pedestrians always have the right of way."},
    {"key": "l04",  "at": 11.75, "end": 13.40, "speaker": "pigeon",   "text": "Halt, citizen. Obey the cheddar!"},
    {"key": "l05",  "at": 13.55, "end": 18.65, "speaker": "narrator", "text": "Forget your keys? Don't take the stairs. Just disagree with gravity until the door respects your confidence."},
    {"key": "l06",  "at": 18.85, "end": 20.65, "speaker": "arthur",   "text": "Gravity is merely a polite suggestion."},
    {"key": "l07",  "at": 20.85, "end": 25.75, "speaker": "narrator", "text": "At noon, the mayor audits your aura. Three percent off, and your soup floats away out of embarrassment."},
    {"key": "l08",  "at": 25.95, "end": 27.95, "speaker": "mayor",    "text": "Aura ninety-seven percent. Soup revoked. Emotion probation active."},
    {"key": "l09",  "at": 28.05, "end": 30.05, "speaker": "gus",      "text": "Watch your head, fresh wax up here!"},
    {"key": "l10",  "at": 30.25, "end": 34.80, "speaker": "narrator", "text": "Nobody asks why sidewalks breathe, or why time resets every Tuesday at 4:12 PM."},
    {"key": "l11",  "at": 35.10, "end": 36.70, "speaker": "arthur",   "text": "Happy Tuesday. Guess I'm buying bread."},
    {"key": "l12",  "at": 36.85, "end": 41.75, "speaker": "narrator", "text": "Honestly, it's a great place to live. Just don't smile near the mailboxes."},
]


# =============================================================================
# 2. MIXAMO / CMU MOTION CAPTURE RETARGETING ENGINE (.BVH & .FBX)
# =============================================================================
# Maps canonical R15 rig slots to common Mixamo, CMU, and standard humanoid bone names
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
    "hips":  None,
    "spine": "hips",
    "head":  "spine",
    "l_sh":  "spine",
    "l_el":  "l_sh",
    "r_sh":  "spine",
    "r_el":  "r_sh",
    "l_hip": "hips",
    "l_kn":  "l_hip",
    "r_hip": "hips",
    "r_kn":  "r_hip",
}


class MocapClip:
    """
    Lightweight, armature-independent motion-capture clip sampled into canonical R15
    relative quaternions + normalized hip vertical bounce, ready for 60fps slerp playback.
    """

    def __init__(self, name: str, fps: float, frames: List[Dict[str, Quaternion]], hip_dz: List[float]):
        self.name = name
        self.fps = max(1.0, float(fps))
        self.frames = frames
        self.hip_dz = hip_dz
        self.duration = max(0.05, len(frames) / self.fps)

    def sample(self, t_sec: float, speed_mult: float = 1.0, phase_offset: float = 0.0) -> Tuple[Dict[str, Quaternion], float]:
        """Sample looping pose at arbitrary time `t_sec` using smooth quaternion slerp."""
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
        blended: Dict[str, Quaternion] = {}
        for slot in f0:
            blended[slot] = f0[slot].slerp(f1[slot], alpha)
        dz = self.hip_dz[i0] * (1.0 - alpha) + self.hip_dz[i1] * alpha
        return blended, dz


def _normalize_bone_name(name: str) -> str:
    n = name.lower().strip()
    if ":" in n:
        n = n.split(":")[-1]
    return n.replace(" ", "").replace("-", "").replace(".", "")


def _match_mocap_bones(arm_obj) -> Dict[str, str]:
    """Match Mixamo / CMU / humanoid bone names to our canonical R15 slots."""
    norm_to_real = {_normalize_bone_name(b.name): b.name for b in arm_obj.data.bones}
    matched: Dict[str, str] = {}

    for slot, aliases in BONE_ALIASES.items():
        # Pass 1: exact normalized match
        found = None
        for al in aliases:
            al_n = _normalize_bone_name(al)
            if al_n in norm_to_real:
                found = norm_to_real[al_n]
                break
        # Pass 2: substring fallback (avoids matching toe/finger/roll helpers)
        if not found:
            for al in aliases:
                al_n = _normalize_bone_name(al)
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
    """
    Import a Mixamo or CMU `.bvh` / `.fbx` file into a temporary Blender armature,
    extract world-aligned relative bone rotations across the action range, and delete
    the temporary armature so the scene stays clean and fast.
    """
    if not filepath or not filepath.exists():
        return None

    ext = filepath.suffix.lower()
    existing_objs = set(bpy.data.objects)
    scene = bpy.context.scene
    prev_frame = scene.frame_current

    try:
        if ext == ".bvh":
            bpy.ops.import_anim.bvh(
                filepath=str(filepath),
                axis_forward="-Z",
                axis_up="Y",
                target="ARMATURE",
                global_scale=1.0,
                frame_start=1,
                use_fps_scale=False,
                update_scene_fps=False,
                update_scene_duration=False,
            )
        elif ext == ".fbx":
            bpy.ops.import_scene.fbx(filepath=str(filepath), automatic_bone_orientation=False)
        else:
            print(f"[MOCAP] Unsupported format '{ext}' for {filepath.name} (use .bvh or .fbx)")
            return None
    except Exception as exc:
        print(f"[MOCAP] Failed to import {filepath.name}: {exc}")
        return None

    new_objs = [o for o in bpy.data.objects if o not in existing_objs]
    arm_obj = next((o for o in new_objs if o.type == "ARMATURE"), None)
    if arm_obj is None:
        print(f"[MOCAP] No armature found inside {filepath.name}")
        for o in new_objs:
            bpy.data.objects.remove(o, do_unlink=True)
        return None

    bone_map = _match_mocap_bones(arm_obj)
    if len(bone_map) < 5:
        print(f"[MOCAP] Warning: matched only {len(bone_map)} bones in {filepath.name} ({bone_map})")

    # Detect frame range from imported action
    f_start, f_end = 1, 60
    if arm_obj.animation_data and arm_obj.animation_data.action:
        r0, r1 = arm_obj.animation_data.action.frame_range
        f_start = max(1, int(round(r0)))
        f_end = max(f_start + 1, int(round(r1)))

    # Compute facing alignment rotation R_align so rest skeleton faces +Y with right = +X, up = +Z
    depsgraph = bpy.context.evaluated_depsgraph_get()
    R_obj = arm_obj.matrix_world.to_3x3().normalized()
    R_align = Matrix.Identity(3)
    if "l_hip" in bone_map and "r_hip" in bone_map:
        lh = arm_obj.matrix_world @ arm_obj.data.bones[bone_map["l_hip"]].head_local
        rh = arm_obj.matrix_world @ arm_obj.data.bones[bone_map["r_hip"]].head_local
        right_vec = (rh - lh)
        right_vec.z = 0.0
        if right_vec.length > 1e-4:
            right_vec.normalize()
            # Angle to rotate right_vec onto +X=(1,0,0) in XY plane
            yaw = -math.atan2(right_vec.y, right_vec.x)
            R_align = Matrix.Rotation(yaw, 3, "Z")

    R_conv = R_align @ R_obj
    R_conv_inv = R_conv.inverted()

    # Estimate skeleton leg height to normalize hip vertical bounce into Roblox scale (2.0m legs)
    leg_height = 1.0
    if "hips" in bone_map:
        hip_rest_z = (arm_obj.matrix_world @ arm_obj.data.bones[bone_map["hips"]].head_local).z
        if hip_rest_z > 0.15:
            leg_height = hip_rest_z

    sampled_frames: List[Dict[str, Quaternion]] = []
    hip_z_raw: List[float] = []

    for f in range(f_start, f_end + 1):
        scene.frame_set(f)
        depsgraph.update()
        eval_arm = arm_obj.evaluated_get(depsgraph)

        # Compute world-aligned rest->pose delta rotation matrix for each matched slot
        world_deltas: Dict[str, Matrix] = {}
        for slot, bname in bone_map.items():
            pb = eval_arm.pose.bones[bname]
            rest_rot = pb.bone.matrix_local.to_3x3().normalized()
            pose_rot = pb.matrix.to_3x3().normalized()
            # Armature-space delta taking rest bone to posed bone
            delta_arm = pose_rot @ rest_rot.inverted()
            # Express that rotation in our canonical Roblox Z-up / +Y-forward frame
            world_deltas[slot] = R_conv @ delta_arm @ R_conv_inv

        # Convert into local incremental rotations matching our parented R15 pivot hierarchy
        frame_quats: Dict[str, Quaternion] = {}
        for slot, R_w in world_deltas.items():
            p_slot = PARENT_SLOT.get(slot)
            if p_slot and p_slot in world_deltas:
                R_local = world_deltas[p_slot].inverted() @ R_w
            else:
                R_local = R_w
            frame_quats[slot] = R_local.to_quaternion().normalized()
        sampled_frames.append(frame_quats)

        if "hips" in bone_map:
            hz = (eval_arm.matrix_world @ eval_arm.pose.bones[bone_map["hips"]].head).z
            hip_z_raw.append(hz)
        else:
            hip_z_raw.append(0.0)

    # Center hip bounce around 0 and scale gently for Roblox R15 proportions
    mean_hz = sum(hip_z_raw) / max(1, len(hip_z_raw))
    hip_dz = [max(-0.22, min(0.28, ((z - mean_hz) / max(0.25, leg_height)) * 1.4)) for z in hip_z_raw]

    # Clean up temporary imported armature, meshes & orphan action
    for o in new_objs:
        bpy.data.objects.remove(o, do_unlink=True)
    scene.frame_set(prev_frame)

    print(f"[MOCAP] Loaded '{filepath.name}': {len(sampled_frames)} frames, {len(bone_map)}/11 bones retargeted.")
    return MocapClip(filepath.stem, source_fps, sampled_frames, hip_dz)


def discover_mocap_library(args) -> Dict[str, Optional[MocapClip]]:
    """Load explicit --mocap-walk / --mocap-idle files or auto-discover inside --mocap-dir."""
    walk_path = Path(args.mocap_walk) if args.mocap_walk else None
    idle_path = Path(args.mocap_idle) if args.mocap_idle else None
    mdir = Path(args.mocap_dir)

    if mdir.exists():
        all_clips = sorted(list(mdir.glob("*.bvh")) + list(mdir.glob("*.fbx")))
        if not walk_path:
            walk_path = next((p for p in all_clips if "walk" in p.stem.lower()), all_clips[0] if all_clips else None)
        if not idle_path:
            idle_path = next((p for p in all_clips if "idle" in p.stem.lower()), None)

    clips = {
        "walk": load_mocap_clip(walk_path, args.mocap_fps) if walk_path else None,
        "idle": load_mocap_clip(idle_path, args.mocap_fps) if idle_path else None,
    }
    if not clips["walk"]:
        print("[MOCAP] No walk .bvh/.fbx found; using enhanced eased procedural walk cycle.")
    return clips


# =============================================================================
# 3. BLENDER 4.x COMPATIBILITY & MATH HELPERS
# =============================================================================
def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser(description="Render In This Town v3 in Blender 4.x with Mocap Retargeting")
    p.add_argument("--preset", choices=["preview", "vm540", "vm720", "1080p", "2k"], default="preview",
                   help="preview=720x1280@30fps, 1080p=1080x1920@60fps, 2k=1440x2560@60fps")
    p.add_argument("--engine", choices=["eevee", "cycles"], default="eevee")
    p.add_argument("--out-dir", default="06_renders/shorts_9x16")
    p.add_argument("--hdri-dir", default="03_assets_3d/hdri_polyhaven")
    p.add_argument("--mocap-dir", default="03_assets_3d/mocap_cmu_mixamo")
    p.add_argument("--mocap-walk", default="", help="Path to Mixamo/CMU walking .bvh or .fbx")
    p.add_argument("--mocap-idle", default="", help="Path to Mixamo/CMU idle .bvh or .fbx")
    p.add_argument("--mocap-fps", type=float, default=30.0, help="Native FPS of mocap source file")
    p.add_argument("--mocap-blend", type=float, default=0.88, help="Retargeting rotation amplitude (0.0-1.0)")
    p.add_argument("--save-blend", action="store_true", help="Save .blend project file before rendering")
    p.add_argument("--skip-render", action="store_true", help="Only build scene & audio (debug mode)")
    p.add_argument("--frames-only", action="store_true", help="Render frames only (audio/captions/mux via ep_audio_master.py)")
    p.add_argument("--shot-sheet", action="store_true", help="Render one mid-frame JPG per shot for visual QA, then exit")
    p.add_argument("--frame-start", type=int, default=0, help="Optional sub-range start (parallel chunk rendering)")
    p.add_argument("--frame-end", type=int, default=0, help="Optional sub-range end (parallel chunk rendering)")
    return p.parse_args(argv)


def hex_to_rgba(hex_str: str, alpha: float = 1.0) -> Tuple[float, float, float, float]:
    h = hex_str.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(r), lin(g), lin(b), alpha)


def set_bsdf_input(bsdf, candidate_names: List[str], val):
    for name in candidate_names:
        if name in bsdf.inputs:
            bsdf.inputs[name].default_value = val
            return


def make_plastic_mat(name: str, hex_color: str, roughness: float = 0.34,
                     coat: float = 0.28, metallic: float = 0.03,
                     emissive_hex: Optional[str] = None, emissive_strength: float = 0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = hex_to_rgba(hex_color)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    set_bsdf_input(bsdf, ["Coat Weight", "Clearcoat"], coat)
    set_bsdf_input(bsdf, ["Coat Roughness", "Clearcoat Roughness"], 0.25)
    if emissive_hex and emissive_strength > 0.0:
        set_bsdf_input(bsdf, ["Emission Color", "Emission"], hex_to_rgba(emissive_hex))
        set_bsdf_input(bsdf, ["Emission Strength"], emissive_strength)
    return mat


def make_procedural_brick_mat(name: str, c1: str, c2: str, mortar: str, scale: float = 6.0):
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
    bump.inputs["Strength"].default_value = 0.28
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.72
    return mat


def make_checker_sky_mat(name: str = "GlitchCheckerSky"):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    chk = nt.nodes.new("ShaderNodeTexChecker")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    chk.inputs["Color1"].default_value = hex_to_rgba("#E879F9")
    chk.inputs["Color2"].default_value = hex_to_rgba("#111827")
    chk.inputs["Scale"].default_value = 26.0
    em.inputs["Strength"].default_value = 1.25
    nt.links.new(tc.outputs["Generated"], chk.inputs["Vector"])
    nt.links.new(chk.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def add_box(name: str, size: Tuple[float, float, float], loc: Tuple[float, float, float],
            mat, parent=None, bevel: float = 0.0, rot: Tuple[float, float, float] = (0, 0, 0)):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=3, affect="EDGES", clamp_overlap=True)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot, "XYZ")
    obj.data.materials.append(mat)
    if bevel > 0.0:
        for p in obj.data.polygons:
            p.use_smooth = True
    bpy.context.collection.objects.link(obj)
    if parent:
        obj.parent = parent
    return obj


def add_cyl(name: str, radius: float, depth: float, loc: Tuple[float, float, float],
            mat, parent=None, segs: int = 24, rot: Tuple[float, float, float] = (0, 0, 0)):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=depth)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot, "XYZ")
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    bpy.context.collection.objects.link(obj)
    if parent:
        obj.parent = parent
    return obj


def add_cone(name: str, r1: float, r2: float, depth: float, loc: Tuple[float, float, float],
             mat, parent=None, segs: int = 8, rot: Tuple[float, float, float] = (0, 0, 0)):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot, "XYZ")
    obj.data.materials.append(mat)
    bpy.context.collection.objects.link(obj)
    if parent:
        obj.parent = parent
    return obj


def add_sphere(name: str, radius: float, loc: Tuple[float, float, float], mat, parent=None,
               segs: int = 20, scale: Tuple[float, float, float] = (1, 1, 1)):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=max(8, segs // 2), radius=radius)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.scale = Vector(scale)
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    bpy.context.collection.objects.link(obj)
    if parent:
        obj.parent = parent
    return obj


def add_torus(name: str, major_r: float, minor_r: float, loc: Tuple[float, float, float],
              mat, parent=None, rot: Tuple[float, float, float] = (0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major_r, minor_radius=minor_r,
        major_segments=40, minor_segments=14,
        location=loc, rotation=rot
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


def add_empty(name: str, loc: Tuple[float, float, float] = (0, 0, 0), parent=None):
    emp = bpy.data.objects.new(name, None)
    emp.location = Vector(loc)
    bpy.context.collection.objects.link(emp)
    if parent:
        emp.parent = parent
    return emp


def ease_in_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 4 * x * x * x if x < 0.5 else 1 - ((-2 * x + 2) ** 3) / 2


def ease_out_expo(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 if x >= 1.0 else 1.0 - (2.0 ** (-10.0 * x))


def vfov_to_lens_mm(vfov_deg: float, sensor_height_mm: float = 24.0) -> float:
    return (sensor_height_mm / 2.0) / math.tan(math.radians(vfov_deg / 2.0))


# =============================================================================
# 4. RENDER ENGINE, POLY HAVEN HDRI / NISHITA SKY & COMPOSITOR BLOOM
# =============================================================================
def setup_scene_and_lighting(preset: str, engine: str, hdri_dir: Path):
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
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.frame_start = 1
    scene.frame_end = int(DURATION_SEC * fps)

    available_engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    if engine == "cycles":
        scene.render.engine = "CYCLES"
        scene.cycles.samples = samples
        scene.cycles.use_denoising = True
    else:
        scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in available_engines else "BLENDER_EEVEE"
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = samples

    scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    scene.view_settings.exposure = 0.15
    scene.view_settings.gamma = 1.0

    # Compositor soft bloom (works identically in EEVEE Next & Cycles)
    scene.use_nodes = True
    ct = scene.node_tree
    ct.nodes.clear()
    rl = ct.nodes.new("CompositorNodeRLayers")
    glare = ct.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.threshold = 1.15
    glare.size = 7
    glare.mix = -0.35
    comp = ct.nodes.new("CompositorNodeComposite")
    ct.links.new(rl.outputs["Image"], glare.inputs["Image"])
    ct.links.new(glare.outputs["Image"], comp.inputs["Image"])

    # World: auto-load Poly Haven HDRI if available, else Nishita Physical Golden-Hour Sky
    world = bpy.data.worlds.new("TownWorld")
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
        print(f"[HDRI] Loaded Poly Haven HDRI: {hdris[0].name}")
    else:
        sky = wt.nodes.new("ShaderNodeTexSky")
        sky.sky_type = "NISHITA"
        sky.sun_elevation = math.radians(22.0)
        sky.sun_rotation = math.radians(38.0)
        sky.air_density = 1.15
        sky.dust_density = 1.25
        w_bg.inputs["Strength"].default_value = 0.72
        wt.links.new(sky.outputs["Color"], w_bg.inputs["Color"])
        print("[HDRI] Using built-in Nishita Physical Golden-Hour Sky")
    wt.links.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

    # 3-Point Key + Rim Lighting (5:1 viral contrast ratio)
    sun_data = bpy.data.lights.new("SunKey", type="SUN")
    sun_data.energy = 3.8
    sun_data.color = (1.0, 0.90, 0.74)
    sun_data.angle = math.radians(1.4)
    sun_obj = bpy.data.objects.new("SunKey", sun_data)
    sun_obj.rotation_euler = Euler((math.radians(58), math.radians(-18), math.radians(34)), "XYZ")
    bpy.context.collection.objects.link(sun_obj)

    rim_data = bpy.data.lights.new("CoolRim", type="SUN")
    rim_data.energy = 0.85
    rim_data.color = (0.52, 0.78, 1.0)
    rim_obj = bpy.data.objects.new("CoolRim", rim_data)
    rim_obj.rotation_euler = Euler((math.radians(40), math.radians(24), math.radians(-145)), "XYZ")
    bpy.context.collection.objects.link(rim_obj)

    return scene, w_bg, sun_data


# =============================================================================
# 5. ZERO-CLIPPING MICRO-BEVELED ROBLOX R15 CHARACTER BUILDER (Z-UP)
# =============================================================================
def create_roblox_character(name: str, skin="#FDE047", jacket="#2563EB", shirt="#FFFFFF",
                            tie="#EF4444", pants="#1E293B", shoe="#111827", hair="#291D18",
                            has_hat=False, has_mug=False, has_diner_cap=False, has_mop=False,
                            has_smile_badge=False, hair_style="swoop"):
    root = add_empty(f"{name}_Root")
    body = add_empty(f"{name}_Body", (0, 0, 0), root)

    m_skin = make_plastic_mat(f"{name}_Skin", skin, 0.30, 0.30)
    m_jack = make_plastic_mat(f"{name}_Jacket", jacket, 0.38, 0.16)
    m_shirt = make_plastic_mat(f"{name}_Shirt", shirt, 0.42, 0.12)
    m_tie = make_plastic_mat(f"{name}_Tie", tie, 0.28, 0.25)
    m_pants = make_plastic_mat(f"{name}_Pants", pants, 0.48, 0.10)
    m_shoe = make_plastic_mat(f"{name}_Shoe", shoe, 0.32, 0.22)
    m_hair = make_plastic_mat(f"{name}_Hair", hair, 0.38, 0.18)
    m_eye = make_plastic_mat("EyeDark", "#09090B", 0.12, 0.85)
    m_white = make_plastic_mat("EyeWhite", "#FFFFFF", 0.10, 0.90)

    # Torso centered at Z=3.0 (spans Z=2.0..4.0), facing +Y
    add_box(f"{name}_Torso", (1.96, 0.98, 1.98), (0, 0, 3.0), m_jack, body, bevel=0.068)
    add_box(f"{name}_ShirtV", (0.56, 0.08, 1.02), (0, 0.48, 3.40), m_shirt, body, bevel=0.02)
    add_box(f"{name}_Tie", (0.20, 0.08, 0.98), (0, 0.52, 3.24), m_tie, body, bevel=0.02)
    add_box(f"{name}_Belt", (2.00, 1.02, 0.16), (0, 0, 2.12), m_shoe, body, bevel=0.03)

    if has_smile_badge:
        m_badge = make_plastic_mat("SmilePermitBadge", "#22C55E", 0.2, 0.4, emissive_hex="#22C55E", emissive_strength=2.4)
        add_box(f"{name}_SmileBadge", (0.52, 0.08, 0.30), (0.48, 0.52, 3.45), m_badge, body, bevel=0.03)

    # Dedicated Neck Cylinder (bridges Z=3.99 to head base Z=4.14 — ZERO clipping)
    add_cyl(f"{name}_Neck", 0.27, 0.24, (0, 0, 4.08), m_skin, body, segs=18)

    # Head Pivot cleanly above neck
    head_piv = add_empty(f"{name}_HeadPivot", (0, 0, 4.14), body)
    add_cyl(f"{name}_HeadCore", 0.58, 0.92, (0, 0, 0.58), m_skin, head_piv, segs=28)
    add_sphere(f"{name}_HeadTop", 0.58, (0, 0, 0.96), m_skin, head_piv, segs=24, scale=(1, 1, 0.36))
    add_sphere(f"{name}_HeadBot", 0.58, (0, 0, 0.20), m_skin, head_piv, segs=24, scale=(1, 1, 0.34))

    # Crisp 3D Flush Face Features on +Y surface (r=0.585 — zero z-fighting)
    for sx in (-0.21, 0.21):
        add_sphere(f"{name}_EyeW_{sx}", 0.095, (sx, 0.54, 0.62), m_white, head_piv, scale=(1.0, 0.45, 1.25))
        add_sphere(f"{name}_Pupil_{sx}", 0.062, (sx, 0.575, 0.62), m_eye, head_piv, scale=(1.0, 0.45, 1.22))
        add_box(f"{name}_Brow_{sx}", (0.20, 0.04, 0.045), (sx, 0.565, 0.79), m_eye, head_piv, bevel=0.01)
    add_box(f"{name}_Mouth", (0.26, 0.04, 0.045), (0, 0.57, 0.38), m_eye, head_piv, bevel=0.01)

    # External Hair Crown strictly ABOVE eye-line & OUTSIDE r=0.58 (ZERO forehead clipping)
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

    # Articulated Arms (x = ±1.44, 0.01m clean clearance from torso)
    def make_arm(side: str, x_off: float):
        sh = add_empty(f"{name}_Sh_{side}", (x_off, 0, 3.86), body)
        add_box(f"{name}_UA_{side}", (0.88, 0.88, 0.96), (0, 0, -0.46), m_jack, sh, bevel=0.062)
        el = add_empty(f"{name}_El_{side}", (0, 0, -0.92), sh)
        add_box(f"{name}_LA_{side}", (0.86, 0.86, 0.88), (0, 0, -0.42), m_jack, el, bevel=0.058)
        add_box(f"{name}_Hand_{side}", (0.80, 0.80, 0.30), (0, 0, -0.95), m_skin, el, bevel=0.05)
        return sh, el

    l_sh, l_el = make_arm("L", -1.44)
    r_sh, r_el = make_arm("R",  1.44)

    if has_mug:
        m_mug = make_plastic_mat("CoffeeMug", "#FFFFFF", 0.14, 0.75)
        m_brew = make_plastic_mat("CoffeeBrew", "#451A03", 0.15, 0.6)
        add_cyl(f"{name}_Mug", 0.24, 0.44, (0, 0.48, -0.84), m_mug, r_el, segs=18)
        add_cyl(f"{name}_Brew", 0.20, 0.05, (0, 0.48, -0.64), m_brew, r_el, segs=16)

    if has_mop:
        m_wood = make_plastic_mat("MopWood", "#D97706", 0.55, 0.1)
        m_mop = make_plastic_mat("MopHead", "#38BDF8", 0.72, 0.05)
        add_cyl(f"{name}_MopHandle", 0.075, 3.6, (0, 1.15, 1.85), m_wood, body, segs=12, rot=(-0.28, 0, 0))
        add_box(f"{name}_MopPad", (1.45, 0.68, 0.22), (0, 1.65, 0.11), m_mop, body, bevel=0.05)

    # Articulated Legs (shoe sole flush at Z = 0.00)
    def make_leg(side: str, x_off: float):
        hip = add_empty(f"{name}_Hip_{side}", (x_off, 0, 2.00), body)
        add_box(f"{name}_UL_{side}", (0.90, 0.90, 0.96), (0, 0, -0.48), m_pants, hip, bevel=0.062)
        kn = add_empty(f"{name}_Kn_{side}", (0, 0, -0.96), hip)
        add_box(f"{name}_LL_{side}", (0.88, 0.88, 0.84), (0, 0, -0.42), m_pants, kn, bevel=0.058)
        add_box(f"{name}_Shoe_{side}", (0.90, 1.02, 0.22), (0, 0.05, -0.93), m_shoe, kn, bevel=0.05)
        return hip, kn

    l_hip, l_kn = make_leg("L", -0.48)
    r_hip, r_kn = make_leg("R",  0.48)

    return {
        "root": root, "body": body, "head": head_piv, "hat": hat_piv,
        "l_sh": l_sh, "l_el": l_el, "r_sh": r_sh, "r_el": r_el,
        "l_hip": l_hip, "l_kn": l_kn, "r_hip": r_hip, "r_kn": r_kn,
        "has_mug": has_mug,
    }


def _damped_euler(q: Quaternion, blend: float = 0.88, max_rad: float = 1.35) -> Euler:
    """Scale a mocap quaternion toward identity and clamp extreme joint twists for blocky limbs."""
    id_q = Quaternion((1.0, 0.0, 0.0, 0.0))
    e = id_q.slerp(q, max(0.0, min(1.0, blend))).to_euler("XYZ")
    return Euler((
        max(-max_rad, min(max_rad, e.x)),
        max(-max_rad, min(max_rad, e.y)),
        max(-max_rad, min(max_rad, e.z)),
    ), "XYZ")


def pose_rig(rig: Dict, t: float, mode: str = "walk", speed: float = 8.0,
             look_x: float = 0.0, look_z: float = 0.0,
             mocap_clips: Optional[Dict[str, Optional[MocapClip]]] = None,
             mocap_blend: float = 0.88, phase_offset: float = 0.0):
    """Apply Mixamo/CMU mocap retargeting when available, or clean eased procedural poses."""
    if mode == "tpose":
        rig["body"].location.z = 0.06
        rig["body"].rotation_euler = Euler((0, 0, 0), "XYZ")
        rig["head"].rotation_euler = Euler((0, 0, 0), "XYZ")
        rig["l_sh"].rotation_euler = Euler((0, -math.pi / 2, 0), "XYZ")
        rig["l_el"].rotation_euler = Euler((0, 0, 0), "XYZ")
        rig["r_sh"].rotation_euler = Euler((0,  math.pi / 2, 0), "XYZ")
        rig["r_el"].rotation_euler = Euler((0, 0, 0), "XYZ")
        rig["l_hip"].rotation_euler = Euler((0, 0, 0), "XYZ")
        rig["l_kn"].rotation_euler = Euler((0, 0, 0), "XYZ")
        rig["r_hip"].rotation_euler = Euler((0, 0, 0), "XYZ")
        rig["r_kn"].rotation_euler = Euler((0, 0, 0), "XYZ")
        return

    if mode == "sit":
        rig["body"].location.z = -0.34 + math.sin(t * 2.2) * 0.02
        rig["body"].rotation_euler = Euler((0.05, 0, 0), "XYZ")
        rig["head"].rotation_euler = Euler((look_z * 0.2, 0, look_x * 0.3), "XYZ")
        rig["l_hip"].rotation_euler = Euler((1.45, 0, 0), "XYZ")
        rig["l_kn"].rotation_euler = Euler((-1.45, 0, 0), "XYZ")
        rig["r_hip"].rotation_euler = Euler((1.45, 0, 0), "XYZ")
        rig["r_kn"].rotation_euler = Euler((-1.45, 0, 0), "XYZ")
        rig["l_sh"].rotation_euler = Euler((0.65, 0.1, 0), "XYZ")
        rig["l_el"].rotation_euler = Euler((0.55, 0, 0), "XYZ")
        rig["r_sh"].rotation_euler = Euler((0.65, -0.1, 0), "XYZ")
        rig["r_el"].rotation_euler = Euler((0.60, 0, 0), "XYZ")
        return

    # --- RETARGETED MIXAMO / CMU MOCAP BRANCH (for walk & idle) ---
    clip = mocap_clips.get(mode) if mocap_clips else None
    if clip is not None:
        quats, hip_dz = clip.sample(t, speed_mult=(speed / 8.0) if mode == "walk" else 1.0, phase_offset=phase_offset)
        rig["body"].location.z = max(0.0, 0.08 + hip_dz)

        body_q = quats.get("spine", quats.get("hips", Quaternion((1, 0, 0, 0))))
        rig["body"].rotation_euler = _damped_euler(body_q, blend=mocap_blend * 0.55, max_rad=0.45)

        head_e = _damped_euler(quats.get("head", Quaternion((1, 0, 0, 0))), blend=mocap_blend * 0.65, max_rad=0.55)
        rig["head"].rotation_euler = Euler((head_e.x + look_z * 0.20, head_e.y, head_e.z + look_x * 0.34), "XYZ")

        for slot in ("l_hip", "l_kn", "r_hip", "r_kn", "l_sh", "l_el"):
            q = quats.get(slot)
            rig[slot].rotation_euler = _damped_euler(q, blend=mocap_blend, max_rad=1.25) if q else Euler((0, 0, 0), "XYZ")

        # Keep Arthur's right arm gently holding his coffee mug while legs/torso use real mocap!
        if rig.get("has_mug"):
            r_sh_e = _damped_euler(quats.get("r_sh", Quaternion((1, 0, 0, 0))), blend=0.22, max_rad=0.4)
            rig["r_sh"].rotation_euler = Euler((0.36 + r_sh_e.x, 0.06, r_sh_e.z * 0.3), "XYZ")
            rig["r_el"].rotation_euler = Euler((0.68, 0, 0), "XYZ")
        else:
            for slot in ("r_sh", "r_el"):
                q = quats.get(slot)
                rig[slot].rotation_euler = _damped_euler(q, blend=mocap_blend, max_rad=1.25) if q else Euler((0, 0, 0), "XYZ")
        return

    # --- ENHANCED PROCEDURAL FALLBACK ---
    if mode == "idle":
        rig["body"].location.z = math.sin(t * 2.4) * 0.025
        rig["body"].rotation_euler = Euler((0, 0, math.sin(t * 0.8) * 0.04), "XYZ")
        rig["head"].rotation_euler = Euler((look_z * 0.25, 0, look_x * 0.35), "XYZ")
        rig["l_hip"].rotation_euler = Euler((0, 0, 0), "XYZ")
        rig["l_kn"].rotation_euler = Euler((0, 0, 0), "XYZ")
        rig["r_hip"].rotation_euler = Euler((0, 0, 0), "XYZ")
        rig["r_kn"].rotation_euler = Euler((0, 0, 0), "XYZ")
        rig["l_sh"].rotation_euler = Euler((0.05, -0.06, 0), "XYZ")
        rig["l_el"].rotation_euler = Euler((0.15, 0, 0), "XYZ")
        rig["r_sh"].rotation_euler = Euler((0.36, 0.06, 0), "XYZ")
        rig["r_el"].rotation_euler = Euler((0.65, 0, 0), "XYZ")
    else:
        ph = (t + phase_offset) * speed
        sw = math.sin(ph) * 0.68
        rig["body"].location.z = abs(math.sin(ph)) * 0.18
        rig["body"].rotation_euler = Euler((0.04, math.cos(ph) * 0.03, math.sin(ph) * 0.08), "XYZ")
        rig["head"].rotation_euler = Euler((look_z * 0.20, 0, look_x * 0.34 - math.sin(ph) * 0.05), "XYZ")
        rig["l_hip"].rotation_euler = Euler((sw, 0, 0), "XYZ")
        rig["l_kn"].rotation_euler = Euler((-max(0.04, math.cos(ph) * 0.50), 0, 0), "XYZ")
        rig["r_hip"].rotation_euler = Euler((-sw, 0, 0), "XYZ")
        rig["r_kn"].rotation_euler = Euler((-max(0.04, -math.cos(ph) * 0.50), 0, 0), "XYZ")
        rig["l_sh"].rotation_euler = Euler((-sw * 0.80, -0.06, 0), "XYZ")
        rig["l_el"].rotation_euler = Euler((0.18 + max(0.0, sw) * 0.28, 0, 0), "XYZ")
        rig["r_sh"].rotation_euler = Euler((sw * 0.20 + 0.36, 0.06, 0), "XYZ")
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


# =============================================================================
# 6. BUILD SUBURBAN TOWN, 4:12 PM CLOCK TOWER, MOUNTAINS, BRICK WALL & DINER
# =============================================================================
def build_craftsman_house(name: str, loc: Tuple[float, float, float],
                          siding_hex: str, roof_hex: str, door_hex: str, face_neg_x: bool = True):
    root = add_empty(name, loc)
    m_siding = make_plastic_mat(f"{name}_Siding", siding_hex, 0.62, 0.06)
    m_roof = make_plastic_mat(f"{name}_Roof", roof_hex, 0.58, 0.08)
    m_trim = make_plastic_mat("HouseTrim", "#F8FAFC", 0.35, 0.15)
    m_stone = make_plastic_mat("HouseStone", "#64748B", 0.76, 0.04)
    m_door = make_plastic_mat(f"{name}_Door", door_hex, 0.36, 0.25)
    m_glass = make_plastic_mat("WarmGlass", "#93C5FD", 0.08, 0.90, emissive_hex="#FDE68A", emissive_strength=0.45)

    w, d, h = 10.0, 10.4, 7.4
    add_box(f"{name}_Plinth", (w + 0.3, d + 0.3, 0.7), (0, 0, 0.35), m_stone, root)
    add_box(f"{name}_Body", (w, d, h), (0, 0, 0.7 + h / 2), m_siding, root, bevel=0.05)

    # Pitched triangular gable roof
    mesh = bpy.data.meshes.new(f"{name}_GableMesh")
    bm = bmesh.new()
    hw, hd, rh = (w + 1.3) / 2, (d + 1.2) / 2, 3.5
    v = [
        bm.verts.new((-hw, -hd, 0)), bm.verts.new((hw, -hd, 0)), bm.verts.new((0, -hd, rh)),
        bm.verts.new((-hw,  hd, 0)), bm.verts.new((hw,  hd, 0)), bm.verts.new((0,  hd, rh)),
    ]
    bm.faces.new((v[0], v[1], v[2]))
    bm.faces.new((v[5], v[4], v[3]))
    bm.faces.new((v[0], v[2], v[5], v[3]))
    bm.faces.new((v[1], v[4], v[5], v[2]))
    bm.faces.new((v[0], v[3], v[4], v[1]))
    bm.to_mesh(mesh)
    bm.free()
    roof = bpy.data.objects.new(f"{name}_Roof", mesh)
    roof.location = Vector((0, 0, 0.7 + h - 0.04))
    roof.data.materials.append(m_roof)
    bpy.context.collection.objects.link(roof)
    roof.parent = root

    # Front Porch, Door & Mullioned Windows
    sgn = -1.0 if face_neg_x else 1.0
    fx = sgn * (w / 2)
    add_box(f"{name}_Door", (0.24, 1.56, 3.05), (fx + sgn * 0.04, 0, 2.24), m_door, root)
    add_box(f"{name}_Porch", (2.6, 5.4, 0.70), (fx + sgn * 1.3, 0, 0.35), m_stone, root)
    add_box(f"{name}_PorchRoof", (2.9, 5.8, 0.28), (fx + sgn * 1.3, 0, 4.2), m_roof, root)
    for py in (-2.3, 2.3):
        add_box(f"{name}_Col_{py}", (0.30, 0.30, 3.5), (fx + sgn * 2.35, py, 2.45), m_trim, root)
    for wy, wz in [(-3.0, 2.7), (3.0, 2.7), (-2.8, 5.9), (0.0, 5.9), (2.8, 5.9)]:
        add_box(f"{name}_WFrame_{wy}_{wz}", (0.20, 2.0, 2.0), (fx, wy, wz), m_trim, root)
        add_box(f"{name}_WGlass_{wy}_{wz}", (0.24, 1.66, 1.66), (fx, wy, wz), m_glass, root)
    return root


def build_clock_tower(loc: Tuple[float, float, float]):
    root = add_empty("TownClockTower", loc)
    m_stone = make_procedural_brick_mat("TowerStone", "#CBD5E1", "#94A3B8", "#475569", scale=5.0)
    m_slate = make_plastic_mat("TowerSlate", "#1E293B", 0.52, 0.15)
    m_gold = make_plastic_mat("TowerGold", "#F59E0B", 0.24, 0.4, metallic=0.8)
    m_dial = make_plastic_mat("ClockDial", "#FFFBEB", 0.3, 0.2, emissive_hex="#FEF3C7", emissive_strength=0.9)
    m_hand = make_plastic_mat("ClockHand", "#09090B", 0.2, 0.4)

    add_box("CT_Base", (7.4, 7.4, 3.6), (0, 0, 1.8), m_stone, root)
    add_box("CT_Shaft", (5.8, 5.8, 16.0), (0, 0, 11.6), m_stone, root)
    add_box("CT_Housing", (6.4, 6.4, 5.2), (0, 0, 22.2), m_stone, root)
    add_cone("CT_Spire", 4.8, 0.05, 7.5, (0, 0, 28.5), m_slate, root, segs=4, rot=(0, 0, math.pi / 4))
    add_sphere("CT_Finial", 0.50, (0, 0, 32.3), m_gold, root)

    add_torus("CT_Rim", 2.0, 0.18, (0, -3.26, 22.2), m_gold, root, rot=(math.pi / 2, 0, 0))
    add_cyl("CT_Dial", 1.96, 0.10, (0, -3.22, 22.2), m_dial, root, segs=32, rot=(math.pi / 2, 0, 0))

    hour_piv = add_empty("CT_HourPivot", (0, -3.32, 22.2), root)
    add_box("CT_HourHand", (0.18, 0.08, 1.15), (0, 0, 0.48), m_hand, hour_piv)
    min_piv = add_empty("CT_MinPivot", (0, -3.36, 22.2), root)
    add_box("CT_MinHand", (0.12, 0.08, 1.65), (0, 0, 0.72), m_hand, min_piv)

    return {"root": root, "hour": hour_piv, "minute": min_piv}


def build_world():
    m_grass = make_plastic_mat("SuburbanGrass", "#4E9443", 0.84, 0.04)
    m_asphalt = make_plastic_mat("Asphalt", "#303640", 0.78, 0.05)
    m_walk = make_plastic_mat("ConcreteWalk", "#D5DBE3", 0.70, 0.06)
    m_yellow = make_plastic_mat("RoadYellow", "#FACC15", 0.4, 0.1)
    m_white = make_plastic_mat("RoadWhite", "#F8FAFC", 0.4, 0.1)

    add_box("GrassPlane", (320, 360, 0.4), (0, 40, -0.2), m_grass)
    add_box("Road", (12.0, 260, 0.12), (-4.0, 40, 0.06), m_asphalt)
    for y in range(-28, 120, 7):
        add_box(f"Dash_{y}", (0.28, 3.2, 0.03), (-4.0, y, 0.13), m_yellow)
    for sx in [-8.4, -6.9, -5.4, -3.9, -2.4, -0.9, 0.6]:
        add_box(f"Cross_{sx}", (0.88, 4.6, 0.03), (sx, 18.5, 0.135), m_white)

    sidewalk_r = add_box("Sidewalk_R", (7.0, 260, 0.28), (5.5, 40, 0.14), m_walk)
    add_box("Sidewalk_L", (7.0, 260, 0.28), (-13.5, 40, 0.14), m_walk)

    # Snow-Capped Mountains framing the horizon
    m_rock = make_plastic_mat("MtnRock", "#8193AD", 0.95, 0.0)
    m_snow = make_plastic_mat("MtnSnow", "#F1F5F9", 0.60, 0.10)
    for i in range(16):
        ang = (i / 16.0) * math.pi * 2.0
        mh = 20 + (i * 17) % 18
        mr = 24 + (i * 11) % 16
        mx, my = math.cos(ang) * 185.0, 40.0 + math.sin(ang) * 185.0
        add_cone(f"Mtn_{i}", mr, 0.2, mh, (mx, my, mh / 2 - 2), m_rock, segs=7)
        add_cone(f"MtnCap_{i}", mr * 0.35, 0.1, mh * 0.35, (mx, my, mh * 0.82 - 2), m_snow, segs=7)

    # Iconic 4:12 PM Clock Tower at end of Main Street
    clock_tower = build_clock_tower((-4.0, 96.0, 0.0))

    # Suburban Craftsman Houses flanking both sides
    house_specs = [
        (17.8, -10, "#F5EFE6", "#2D3442", "#B91C1C", True),
        (17.8,   6, "#D7E6F0", "#334155", "#1D4ED8", True),
        (17.8,  26, "#F2E5C6", "#3F3F46", "#15803D", True),
        (17.8,  62, "#DCE8DA", "#272E3A", "#B45309", True),
        (-25.8, -8, "#E8DFD5", "#272E3A", "#0F766E", False),
        (-25.8,  8, "#F3E3D3", "#374151", "#C2410C", False),
        (-25.8, 28, "#D5E4D6", "#2D3442", "#1E40AF", False),
        (-25.8, 52, "#F5EFE6", "#334155", "#B91C1C", False),
    ]
    for idx, (hx, hy, sid, rf, dr, neg) in enumerate(house_specs):
        build_craftsman_house(f"House_{idx}", (hx, hy, 0.0), sid, rf, dr, neg)

    # Stylized Trees along sidewalks
    m_trunk = make_plastic_mat("TreeTrunk", "#6B4423", 0.85, 0.02)
    m_leaf = make_plastic_mat("TreeLeaf", "#2F7D3C", 0.72, 0.06)
    for tx, ty in [(11.4, -2), (11.4, 15), (11.4, 52), (-18.8, 0), (-18.8, 20), (-18.8, 42)]:
        add_cyl(f"Trunk_{tx}_{ty}", 0.36, 4.2, (tx, ty, 2.1), m_trunk, segs=8)
        add_sphere(f"LeafA_{tx}_{ty}", 2.0, (tx, ty, 5.2), m_leaf, segs=10)
        add_sphere(f"LeafB_{tx}_{ty}", 1.4, (tx - 1.1, ty + 0.6, 4.5), m_leaf, segs=10)
        add_sphere(f"LeafC_{tx}_{ty}", 1.4, (tx + 1.0, ty - 0.5, 4.7), m_leaf, segs=10)

    # Act 2: Glowing Cheddar Traffic Signal + Officer Pigeon
    m_pole = make_plastic_mat("PoleMetal", "#334155", 0.32, 0.2, metallic=0.7)
    m_box = make_plastic_mat("SignalBox", "#0F172A", 0.38, 0.2)
    m_cheese = make_plastic_mat("GlowCheddar", "#FACC15", 0.25, 0.3, emissive_hex="#F59E0B", emissive_strength=3.2)
    add_cyl("TrafficPole", 0.20, 8.8, (1.8, 21.8, 4.4), m_pole, segs=14)
    add_box("SignalHousing", (1.8, 1.3, 3.0), (1.8, 21.8, 7.3), m_box, bevel=0.12)
    cheese = add_cyl("CheeseWheel", 0.68, 0.44, (1.8, 21.1, 7.3), m_cheese, segs=24, rot=(math.pi / 2, 0, 0))

    pigeon = add_empty("OfficerPigeon", (2.4, 18.5, 0.14))
    pigeon.rotation_euler = Euler((0, 0, math.pi / 2), "XYZ")
    m_p_suit = make_plastic_mat("PigeonSuit", "#1D4ED8", 0.36, 0.2)
    m_p_neck = make_plastic_mat("PigeonNeck", "#10B981", 0.24, 0.6)
    m_p_head = make_plastic_mat("PigeonHead", "#CBD5E1", 0.34, 0.2)
    m_p_beak = make_plastic_mat("PigeonBeak", "#F97316", 0.30, 0.3)
    m_p_tie = make_plastic_mat("PigeonTie", "#EF4444", 0.28, 0.25)
    add_box("P_Body", (1.05, 1.35, 1.0), (0, 0, 0.85), m_p_suit, pigeon, bevel=0.24)
    add_cyl("P_Neck", 0.34, 0.44, (0, 0.28, 1.40), m_p_neck, pigeon, segs=16)
    p_head = add_empty("P_HeadPivot", (0, 0.34, 1.70), pigeon)
    add_sphere("P_Head", 0.38, (0, 0, 0), m_p_head, p_head, segs=18)
    add_cone("P_Beak", 0.14, 0.01, 0.42, (0, 0.46, -0.02), m_p_beak, p_head, segs=12, rot=(-math.pi / 2, 0, 0))
    add_cyl("P_Cap", 0.36, 0.16, (0, 0, 0.36), m_box, p_head, segs=16)
    add_box("P_Tie", (0.22, 0.10, 0.56), (0, 0.72, 0.85), m_p_tie, pigeon, bevel=0.03)

    # Act 3: 2-Story Red Brick House (West Face EXACTLY at X = 8.0)
    m_brick = make_procedural_brick_mat("RedBrick", "#B44335", "#9F3A2E", "#CBD5E1", scale=5.5)
    m_sky_door = make_plastic_mat("SkyDoorBlue", "#2563EB", 0.32, 0.28)
    add_box("BrickHouse", (10.4, 11.6, 17.5), (13.2, 42.0, 8.75), m_brick)
    add_box("SkyDoorFrame", (0.22, 2.7, 4.7), (7.96, 42.0, 13.0), m_white)
    add_box("SkyDoor", (0.26, 2.35, 4.4), (7.92, 42.0, 13.0), m_sky_door, bevel=0.04)

    # Act 4: Neon Retro Diner at (-46, 40, 0) + Glowing Aura Rings + Mayor + Soup + Upside-down Gus
    diner = add_empty("BloxyDiner", (-46.0, 40.0, 0.0))
    m_dark = make_plastic_mat("DinerDark", "#1E293B", 0.45, 0.15)
    m_red = make_plastic_mat("DinerRed", "#DC2626", 0.25, 0.55)
    m_booth = make_plastic_mat("DinerBooth", "#0284C7", 0.40, 0.20)
    m_neon_pink = make_plastic_mat("NeonPink", "#F43F5E", 0.2, 0.5, emissive_hex="#F43F5E", emissive_strength=5.0)
    m_neon_cyan = make_plastic_mat("NeonCyan", "#22D3EE", 0.2, 0.5, emissive_hex="#22D3EE", emissive_strength=5.5)
    m_neon_gold = make_plastic_mat("NeonGold", "#FACC15", 0.2, 0.5, emissive_hex="#FACC15", emissive_strength=4.2)

    add_box("DinerFloor", (22, 22, 0.4), (0, 0, -0.2), m_white, diner)
    add_box("DinerBackWall", (22, 0.6, 11.4), (0, -9.8, 5.7), m_dark, diner)
    add_box("DinerCeiling", (22, 22, 0.4), (0, 0, 11.4), m_white, diner)
    add_box("NeonTubePink", (16, 0.2, 0.2), (0, -9.35, 8.9), m_neon_pink, diner)
    add_box("NeonTubeCyan", (16, 0.18, 0.18), (0, -9.35, 8.2), m_neon_cyan, diner)

    dl = bpy.data.lights.new("DinerKey", type="POINT")
    dl.energy = 850.0
    dl.color = (1.0, 0.96, 0.88)
    dlo = bpy.data.objects.new("DinerKey", dl)
    dlo.location = Vector((-46.0, 42.0, 8.2))
    bpy.context.collection.objects.link(dlo)

    al = bpy.data.lights.new("AuraGlowLight", type="POINT")
    al.energy = 600.0
    al.color = (0.15, 0.85, 1.0)
    alo = bpy.data.objects.new("AuraGlowLight", al)
    alo.location = Vector((-46.0, 39.5, 4.0))
    bpy.context.collection.objects.link(alo)

    add_box("DinerTable", (4.8, 2.6, 0.34), (0, 0, 2.38), m_red, diner, bevel=0.08)
    add_cyl("DinerPedestal", 0.36, 2.25, (0, 0, 1.12), m_pole, diner, segs=16)
    add_box("BoothSeat", (4.8, 1.5, 0.54), (0, 2.65, 1.28), m_booth, diner, bevel=0.10)
    add_box("BoothBack", (4.8, 0.54, 2.2), (0, 3.25, 2.55), m_booth, diner, bevel=0.10)

    mayor = add_empty("MayorClipboard", (0, -2.9, 4.95), diner)
    m_board = make_plastic_mat("BoardWood", "#92400E", 0.38, 0.25)
    m_shades = make_plastic_mat("MayorShades", "#09090B", 0.06, 0.95)
    add_box("BoardBase", (3.5, 0.38, 4.6), (0, 0, 0), m_board, mayor, bevel=0.10)
    add_box("BoardPaper", (2.8, 0.42, 3.7), (0, 0.02, 0), m_white, mayor)
    board_stamp = add_box("BoardStamp", (2.2, 0.44, 0.72), (0, 0.04, -0.55), m_red, mayor)
    add_box("BoardClip", (1.5, 0.58, 0.60), (0, 0, 2.2), m_pole, mayor, bevel=0.06)
    add_box("ShadeL", (1.12, 0.22, 0.74), (-0.74, 0.30, 0.88), m_shades, mayor, bevel=0.08)
    add_box("ShadeR", (1.12, 0.22, 0.74), ( 0.74, 0.30, 0.88), m_shades, mayor, bevel=0.08)
    vibe_ring = add_torus("AuraRingInner", 2.5, 0.08, (0, 0, -2.15), m_neon_cyan, mayor)
    aura_ring = add_torus("AuraRingOuter", 3.15, 0.05, (0, 0, -1.75), m_neon_gold, mayor)

    soup = add_empty("LevitatingSoup", (0, 0.35, 2.84), diner)
    m_soup = make_plastic_mat("TomatoSoup", "#F97316", 0.18, 0.6, emissive_hex="#EA580C", emissive_strength=1.2)
    add_cyl("SoupBowl", 0.68, 0.56, (0, 0, 0), m_white, soup, segs=22)
    add_cyl("SoupLiquid", 0.60, 0.08, (0, 0, 0.24), m_soup, soup, segs=22)
    add_torus("SoupAuraHalo", 0.96, 0.045, (0, 0, 0.0), m_neon_cyan, soup)

    gus = create_roblox_character("Gus", jacket="#10B981", tie="#FBBF24", has_diner_cap=True, has_mop=True)
    gus["root"].parent = diner
    gus["root"].location = Vector((4.2, -4.6, 11.18))
    gus["root"].rotation_mode = "QUATERNION"
    gus["root"].rotation_quaternion = Euler((0, math.pi, 0), "XYZ").to_quaternion()

    m_mb = make_plastic_mat("MailboxBlue", "#1D4ED8", 0.28, 0.35)
    m_pink_flyer = make_plastic_mat("PermitFlyerPink", "#F472B6", 0.28, 0.25, emissive_hex="#EC4899", emissive_strength=1.5)
    mailboxes = []
    permit_flyer = None
    for i in range(4):
        mb = add_empty(f"Mailbox_{i}", (9.2, 4.0 + i * 6.4, 0.28))
        add_box(f"MB_Post_{i}", (0.24, 0.24, 2.5), (0, 0, 1.25), m_white, mb)
        add_box(f"MB_Box_{i}", (0.86, 1.34, 0.78), (0, 0, 2.66), m_mb, mb, bevel=0.12)
        add_box(f"MB_Flag_{i}", (0.08, 0.16, 0.56), (0.46, 0.24, 2.84), m_red, mb)
        if i == 0:
            permit_flyer = add_box("MB_PermitFlyer", (0.64, 0.88, 0.04), (0, 0.0, 2.66), m_pink_flyer, mb)
            permit_flyer.hide_render = True
            permit_flyer.hide_viewport = True
        mailboxes.append(mb)

    # Shot 02 Ep. 2 Foreshadowing Neighbors wearing glowing green SMILE PERMIT badges
    smile_bacon = create_roblox_character(
        "Shot02_BaconPermit", skin="#FDE68A", jacket="#18181B", pants="#1E3A8A",
        hair="#5C3317", has_smile_badge=True
    )
    smile_bacon["root"].location = Vector((7.6, 7.6, 0.28))
    smile_bacon["root"].rotation_mode = "QUATERNION"
    smile_bacon["root"].rotation_quaternion = Euler((0, 0, math.pi * 0.72), "XYZ").to_quaternion()

    smile_skater = create_roblox_character(
        "Shot02_SkaterPermit", skin="#FCD34D", jacket="#DC2626", pants="#0F172A",
        hair="#18181B", has_smile_badge=True
    )
    smile_skater["root"].location = Vector((7.8, 10.6, 0.28))
    smile_skater["root"].rotation_mode = "QUATERNION"
    smile_skater["root"].rotation_quaternion = Euler((0, 0, math.pi * 0.82), "XYZ").to_quaternion()

    glitch_dome = add_sphere("GlitchSkyDome", 210.0, (0, 40, 0), make_checker_sky_mat(), segs=28)
    glitch_dome.hide_render = True
    glitch_dome.hide_viewport = True

    return {
        "sidewalk_r": sidewalk_r,
        "clock_tower": clock_tower,
        "cheese": cheese,
        "pigeon": pigeon,
        "p_head": p_head,
        "mayor": mayor,
        "board_stamp": board_stamp,
        "vibe_ring": vibe_ring,
        "aura_ring": aura_ring,
        "soup": soup,
        "gus": gus,
        "mailboxes": mailboxes,
        "permit_flyer": permit_flyer,
        "smile_npcs": [smile_bacon, smile_skater],
        "glitch_dome": glitch_dome,
    }


# =============================================================================
# 7. ANIMATE ALL 16 SHOTS (MOCAP + EXACT VERTICAL FOV, PUNCH-ZOOMS & VERTIGO)
# =============================================================================
def animate_all_shots(scene, world_bg, sun_data, assets, arthur, crowd_npcs,
                      mocap_clips: Dict[str, Optional[MocapClip]], mocap_blend: float):
    fps = scene.render.fps
    total_frames = scene.frame_end

    cam_data = bpy.data.cameras.new("CinemaCam")
    cam_data.sensor_fit = "VERTICAL"
    cam_data.sensor_height = 24.0
    cam_data.clip_end = 500.0
    cam_obj = bpy.data.objects.new("CinemaCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    wall_mat = Matrix((
        (0.0,  0.0, -1.0),
        (-1.0, 0.0,  0.0),
        (0.0,  1.0,  0.0),
    ))
    wall_quat = wall_mat.to_quaternion()
    id_quat = Quaternion((1, 0, 0, 0))
    diner_quat = Euler((0, 0, math.pi), "XYZ").to_quaternion()

    arthur["root"].rotation_mode = "QUATERNION"
    for npc in crowd_npcs:
        npc["root"].rotation_mode = "QUATERNION"

    step = 2 if fps >= 60 else 1
    for frame in range(1, total_frames + 1, step):
        t = (frame - 1) / float(fps)
        shot = next((s for s in SHOTS if s["start"] <= t < s["end"]), SHOTS[-1])
        lt = max(0.0, t - shot["start"])
        prog = max(0.0, min(1.0, lt / max(0.01, shot["end"] - shot["start"])))
        sm = ease_in_out_cubic(prog)
        sn = ease_out_expo(prog)

        assets["glitch_dome"].hide_render = True
        assets["glitch_dome"].hide_viewport = True
        assets["glitch_dome"].keyframe_insert("hide_render", frame=frame)
        assets["board_stamp"].scale = Vector((1.0, 1.0, 1.0))
        assets["board_stamp"].keyframe_insert("scale", frame=frame)
        if assets["permit_flyer"]:
            assets["permit_flyer"].hide_render = True
            assets["permit_flyer"].hide_viewport = True
            assets["permit_flyer"].location = Vector((0.0, 0.0, 2.66))
            assets["permit_flyer"].rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
            assets["permit_flyer"].keyframe_insert("hide_render", frame=frame)
            assets["permit_flyer"].keyframe_insert("location", frame=frame)
            assets["permit_flyer"].keyframe_insert("rotation_euler", frame=frame)
        for s_idx, s_npc in enumerate(assets["smile_npcs"]):
            pose_rig(
                s_npc, t, "idle", look_x=-0.35,
                mocap_clips=mocap_clips, mocap_blend=mocap_blend, phase_offset=s_idx * 0.4,
            )
            keyframe_rig(s_npc, frame)
        assets["sidewalk_r"].scale.z = 1.0
        assets["sidewalk_r"].keyframe_insert("scale", frame=frame)
        sun_data.energy = 3.8
        world_bg.inputs["Strength"].default_value = 0.72
        if arthur["hat"]:
            arthur["hat"].location = Vector((0, 0, 1.24))
            arthur["hat"].rotation_euler = Euler((0, 0, 0), "XYZ")

        ct_hour_ang = -((4.0 + 12.0 / 60.0) * (math.pi / 6.0))
        ct_min_ang = -(12.0 / 60.0) * math.pi * 2.0
        if shot["id"] == 14:
            ct_min_ang = -((10.0 + sm * 2.0) / 60.0) * math.pi * 2.0
        elif shot["id"] == 15 and lt > 1.8:
            ct_min_ang = -(10.0 / 60.0) * math.pi * 2.0
        assets["clock_tower"]["hour"].rotation_euler = Euler((0, ct_hour_ang, 0), "XYZ")
        assets["clock_tower"]["minute"].rotation_euler = Euler((0, ct_min_ang, 0), "XYZ")
        assets["clock_tower"]["hour"].keyframe_insert("rotation_euler", frame=frame)
        assets["clock_tower"]["minute"].keyframe_insert("rotation_euler", frame=frame)

        vfov = 46.0
        cam_pos = Vector((0, 0, 4))
        look_at = Vector((4, 4, 3.6))
        roll = 0.0

        def shake(local_t, dur=0.25, amp=0.09):
            if 0 <= local_t <= dur:
                d = (1.0 - local_t / dur) ** 2
                return Vector((math.sin(local_t * 95) * amp * d, 0.0, math.cos(local_t * 112) * amp * d))
            return Vector((0, 0, 0))

        if shot["id"] == 1:
            y = t * 2.15
            arthur["root"].location = Vector((4.0, y, 0.28))
            arthur["root"].rotation_quaternion = id_quat
            pose_rig(arthur, t, "walk", 8.0, look_x=-0.1, mocap_clips=mocap_clips, mocap_blend=mocap_blend)
            vfov = 48.0 - sm * 4.0
            cam_pos = Vector((0.3 - sm * 0.8, y + 9.2 - sm * 1.0, 4.4))
            look_at = Vector((3.6, y - 0.5, 3.7))
        elif shot["id"] == 2:
            y = t * 2.15
            arthur["root"].location = Vector((4.0, y, 0.28))
            arthur["root"].rotation_quaternion = id_quat
            pose_rig(arthur, t, "walk", 8.0, look_x=0.2, mocap_clips=mocap_clips, mocap_blend=mocap_blend)
            vfov = 39.0 - sm * 2.0
            cam_pos = Vector((0.9 + sm * 0.4, y + 5.7, 4.5))
            look_at = Vector((4.0, y, 4.15))
        elif shot["id"] == 3:
            y = t * 2.15
            arthur["root"].location = Vector((4.0, y, 0.28))
            arthur["root"].rotation_quaternion = id_quat
            pose_rig(arthur, t, "walk", 7.8, look_x=-0.35, mocap_clips=mocap_clips, mocap_blend=mocap_blend)
            vfov = 42.0 - sn * 6.0
            cam_pos = Vector((1.6, y + 6.4 - sn * 0.6, 4.75))
            look_at = Vector((4.0, y, 4.55))
        elif shot["id"] == 4:
            y = 14.8 + min(lt * 0.35, 0.8)
            arthur["root"].location = Vector((4.0, y, 0.28))
            arthur["root"].rotation_quaternion = id_quat
            pose_rig(arthur, t, "idle", 0, look_x=-0.45, look_z=0.35, mocap_clips=mocap_clips, mocap_blend=mocap_blend)
            assets["cheese"].rotation_euler = Euler((math.pi / 2, 0, t * 2.4), "XYZ")
            assets["cheese"].keyframe_insert("rotation_euler", frame=frame)
            vfov = 52.0 - sm * 4.0
            cam_pos = Vector((1.6, y - 8.0, 4.8))
            look_at = Vector((2.6, 20.5, 6.1 + sm * 0.5))
        elif shot["id"] == 5:
            arthur["root"].location = Vector((4.0, 15.6, 0.28))
            arthur["root"].rotation_quaternion = id_quat
            pose_rig(arthur, t, "idle", mocap_clips=mocap_clips, mocap_blend=mocap_blend)
            px = 2.4 - lt * 1.4
            assets["pigeon"].location = Vector((px, 18.5, 0.14 + abs(math.sin(t * 13)) * 0.10))
            assets["pigeon"].keyframe_insert("location", frame=frame)
            vfov = 42.0 - sm * 2.0
            cam_pos = Vector((px - 4.8, 13.8, 1.85))
            look_at = Vector((px - 0.15, 18.5, 1.35))
        elif shot["id"] == 6:
            arthur["root"].location = Vector((4.0, 15.6, 0.28))
            assets["pigeon"].location = Vector((-0.85, 18.5, 0.14))
            assets["pigeon"].keyframe_insert("location", frame=frame)
            assets["p_head"].rotation_euler = Euler((0, 0, -0.9 + math.sin(t * 18) * 0.12), "XYZ")
            assets["p_head"].keyframe_insert("rotation_euler", frame=frame)
            vfov = 44.0 - sn * 8.0
            cam_pos = Vector((-1.6, 12.4 + sn * 0.6, 1.95)) + shake(lt, 0.24, 0.08)
            look_at = Vector((-0.95, 18.5, 1.45))
        elif shot["id"] == 7:
            climb_z = 0.8 + (t - 13.5) * 1.55
            arthur["root"].location = Vector((7.98, 42.0, climb_z))
            arthur["root"].rotation_quaternion = wall_quat
            pose_rig(arthur, t, "walk", 8.2, mocap_clips=mocap_clips, mocap_blend=mocap_blend)
            roll = math.radians(-5.0) * sm
            vfov = 52.0 - sm * 4.0
            cam_pos = Vector((3.0, 26.0, 3.0 + (t - 13.5) * 0.45)) + shake(lt, 0.26, 0.09)
            look_at = Vector((5.0, 42.0, climb_z + 2.2))
        elif shot["id"] == 8:
            climb_z = 0.8 + (t - 13.5) * 1.55
            arthur["root"].location = Vector((7.98, 42.0, climb_z))
            arthur["root"].rotation_quaternion = wall_quat
            pose_rig(arthur, t, "walk", 8.2, mocap_clips=mocap_clips, mocap_blend=mocap_blend)
            vfov = 48.0
            cam_pos = Vector((2.0 - sm * 0.6, 29.0, climb_z + 1.2))
            look_at = Vector((5.0, 42.0, climb_z + 1.2))
        elif shot["id"] == 9:
            climb_z = 0.8 + (t - 13.5) * 1.55
            arthur["root"].location = Vector((7.98, 42.0, climb_z))
            arthur["root"].rotation_quaternion = wall_quat
            pose_rig(arthur, t, "walk", 7.8, look_x=-2.2, mocap_clips=mocap_clips, mocap_blend=mocap_blend)
            vfov = 42.0 - sn * 6.0
            cam_pos = Vector((2.6, 33.8 - sn * 0.5, climb_z + 2.6))
            look_at = Vector((3.8, 42.0, climb_z + 0.1))
        elif shot["id"] in (10, 11, 12, 13):
            sun_data.energy = 0.6
            world_bg.inputs["Strength"].default_value = 0.18
            arthur["root"].location = Vector((-46.0, 42.35, 0.72))
            arthur["root"].rotation_quaternion = diner_quat
            pose_rig(arthur, t, "sit", look_z=0.45 if shot["id"] == 11 else 0.0)

            assets["mayor"].location.z = 4.95 + math.sin(t * 3.0) * 0.16
            assets["mayor"].keyframe_insert("location", frame=frame)
            assets["vibe_ring"].rotation_euler.z = t * 2.8
            assets["vibe_ring"].keyframe_insert("rotation_euler", frame=frame)
            assets["aura_ring"].rotation_euler.z = -t * 2.1
            assets["aura_ring"].keyframe_insert("rotation_euler", frame=frame)

            soup_z = 2.84 if shot["id"] == 10 else (2.84 + lt * 1.25 if shot["id"] == 11 else 6.2)
            assets["soup"].location.z = soup_z
            assets["soup"].keyframe_insert("location", frame=frame)

            assets["gus"]["root"].location.x = 3.8 + math.sin(t * 3.0) * 1.6
            pose_rig(assets["gus"], t, "walk", 8.6, mocap_clips=mocap_clips, mocap_blend=mocap_blend, phase_offset=0.45)
            keyframe_rig(assets["gus"], frame)

            if shot["id"] == 10:
                vfov = 52.0 - sm * 5.0
                cam_pos = Vector((-36.0 - sm * 0.8, 41.2, 5.4 - sm * 0.3))
                look_at = Vector((-46.0, 39.7, 4.2))
            elif shot["id"] == 11:
                vfov = 48.0 - sm * 4.0
                cam_pos = Vector((-39.5, 43.2, 4.5 + sm * 0.5))
                look_at = Vector((-46.0, 39.2, 3.6 + lt * 0.75))
            elif shot["id"] == 12:
                stamp_pulse = 1.0 + (0.22 * ease_out_expo(min(1.0, lt / 0.35)))
                assets["board_stamp"].scale = Vector((stamp_pulse, 1.0, stamp_pulse))
                assets["board_stamp"].keyframe_insert("scale", frame=frame)
                vfov = 52.0 - sn * 8.0
                cam_pos = Vector((-40.8, 45.2 - sn * 0.6, 5.4)) + shake(lt, 0.25, 0.10)
                look_at = Vector((-46.0, 37.1, 4.85))
            else:
                vfov = 50.0 - sm * 6.0
                cam_pos = Vector((-43.5, 44.5, 4.4))
                look_at = Vector((-46.0 + assets["gus"]["root"].location.x, 35.4, 7.6 + sm * 1.4))
        elif shot["id"] == 14:
            sun_data.energy = 1.6
            world_bg.inputs["Strength"].default_value = 0.28
            y = 54.0 + lt * 1.45
            arthur["root"].location = Vector((3.6, y, 0.28))
            arthur["root"].rotation_quaternion = id_quat
            pose_rig(arthur, t, "walk", 7.8, look_x=0.20, mocap_clips=mocap_clips, mocap_blend=mocap_blend)
            assets["sidewalk_r"].scale.z = 1.0 + math.sin(t * 4.8) * 0.78
            assets["sidewalk_r"].keyframe_insert("scale", frame=frame)
            for idx, npc in enumerate(crowd_npcs):
                npc["root"].location = Vector((7.5, 62.0 + idx * 4.2 - lt * 0.9, 0.28))
                npc["root"].rotation_quaternion = diner_quat
                pose_rig(npc, t, "walk", 7.6, mocap_clips=mocap_clips, mocap_blend=mocap_blend, phase_offset=idx * 0.37)
                keyframe_rig(npc, frame)
            base_fov, end_fov = 34.0, 62.0
            vfov = base_fov + sm * (end_fov - base_fov)
            dist = 7.4 * (math.tan(math.radians(base_fov / 2)) / math.tan(math.radians(vfov / 2)))
            cam_pos = Vector((3.6 - dist * 0.26, y + dist * 0.96, 4.55))
            look_at = Vector((3.8, y, 4.25))
        elif shot["id"] == 15:
            sun_data.energy = 1.5
            world_bg.inputs["Strength"].default_value = 0.26
            y = 58.6 + lt * 1.25
            arthur["root"].location = Vector((3.6, y, 0.28))
            arthur["root"].rotation_quaternion = id_quat
            pose_rig(arthur, t, "walk", 7.4, look_x=-0.25, mocap_clips=mocap_clips, mocap_blend=mocap_blend)
            if lt > 1.2 and arthur["hat"]:
                tip = math.sin(min(1.0, (lt - 1.2) / 1.4) * math.pi)
                arthur["hat"].location.z = 1.24 + 0.28 * tip
                arthur["hat"].rotation_euler = Euler((-0.38 * tip, 0, 0), "XYZ")
            frozen = lt < 2.2
            for idx, npc in enumerate(crowd_npcs):
                ny = 59.0 + idx * 4.2 - (0.0 if frozen else (lt - 2.2) * 0.9)
                npc["root"].location = Vector((7.5, ny, 0.28))
                npc["root"].rotation_quaternion = diner_quat
                pose_rig(
                    npc, t, "tpose" if frozen else "walk", 7.6,
                    mocap_clips=mocap_clips, mocap_blend=mocap_blend, phase_offset=idx * 0.37,
                )
                keyframe_rig(npc, frame)
            vfov = 44.0 - sm * 5.0
            cam_pos = Vector((1.2, y + 7.2 - sm * 0.5, 4.6))
            look_at = Vector((4.8, y, 4.25))
        else:
            assets["glitch_dome"].hide_render = False
            assets["glitch_dome"].hide_viewport = False
            assets["glitch_dome"].rotation_euler.z = t * 0.14
            assets["glitch_dome"].keyframe_insert("hide_render", frame=frame)
            assets["glitch_dome"].keyframe_insert("rotation_euler", frame=frame)
            y = lt * 2.15
            arthur["root"].location = Vector((4.0, y, 0.28))
            arthur["root"].rotation_quaternion = id_quat
            pose_rig(arthur, t, "walk", 8.0, look_x=0.60, mocap_clips=mocap_clips, mocap_blend=mocap_blend)
            for idx, mb in enumerate(assets["mailboxes"]):
                ang = math.atan2(y - mb.location.y, 4.0 - mb.location.x)
                mb.rotation_euler.z = ang - math.pi / 2
                sc = 1.55 if lt > 4.20 else 1.0 + max(0.0, math.sin((t + idx) * 8.0)) * 0.18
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
            cam_pos = Vector((0.3 - sm * 0.8, y + 9.2 - sm * 1.0, 4.4)) + shake(lt - 4.20, 0.28, 0.12)
            look_at = Vector((4.4 + pop_z * 2.2, y - 0.5, 3.7))

        keyframe_rig(arthur, frame)
        sun_data.keyframe_insert("energy", frame=frame)
        world_bg.inputs["Strength"].keyframe_insert("default_value", frame=frame)

        cam_obj.location = cam_pos
        direction = look_at - cam_pos
        rot_quat = direction.to_track_quat("-Z", "Y")
        if roll != 0.0:
            rot_quat = rot_quat @ Quaternion((0, 0, 1), roll)
        cam_obj.rotation_mode = "QUATERNION"
        cam_obj.rotation_quaternion = rot_quat
        cam_data.lens = vfov_to_lens_mm(vfov, cam_data.sensor_height)

        cam_obj.keyframe_insert("location", frame=frame)
        cam_obj.keyframe_insert("rotation_quaternion", frame=frame)
        cam_data.keyframe_insert("lens", frame=frame)


# =============================================================================
# 8. NEURAL MULTI-CHARACTER VOICES (KOKORO-82M / EDGE-TTS) + AUDIO + ASS CAPTIONS
# =============================================================================
def synthesize_voice_clips(work_dir: Path) -> List[Tuple[float, Path]]:
    clips_dir = work_dir / "voice_clips"
    clips_dir.mkdir(parents=True, exist_ok=True)
    generated = []

    kokoro_pipe = None
    try:
        from kokoro import KPipeline
        import soundfile as sf  # noqa: F401
        kokoro_pipe = KPipeline(lang_code="a")
        print("[VOICE] Using Kokoro-82M Neural TTS!")
    except Exception:
        print("[VOICE] Kokoro-82M not installed; trying edge-tts neural voices...")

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

        async def _gen_all():
            for line in LINES:
                prof = CAST_VOICES[line["speaker"]]
                out_mp3 = clips_dir / f"{line['key']}.mp3"
                comm = edge_tts.Communicate(line["text"], prof["edge"], rate=prof["rate"], pitch=prof["pitch"])
                await comm.save(str(out_mp3))
                generated.append((line["at"], out_mp3))

        asyncio.run(_gen_all())
        print(f"[VOICE] Generated all {len(LINES)} character lines with edge-tts Neural Voices!")
        return generated
    except Exception as exc:
        print(f"[VOICE] Warning: Install `pip install kokoro soundfile` or `pip install edge-tts` for neural voices ({exc}).")
        return []


def synthesize_bgm_and_sfx_wav(out_wav: Path, sample_rate: int = 48000):
    total_samples = int(DURATION_SEC * sample_rate)
    buf = [0.0] * total_samples
    chords = [
        (261.63, 329.63, 392.00, 493.88),
        (220.00, 261.63, 329.63, 392.00),
        (174.61, 220.00, 261.63, 329.63),
        (196.00, 246.94, 293.66, 392.00),
    ]

    step_sec = 1.68
    idx = 0
    t_cur = 0.0
    while t_cur < DURATION_SEC - 0.5:
        if not (33.4 <= t_cur <= 35.8):
            ch = chords[idx % len(chords)]
            start_i = int(t_cur * sample_rate)
            dur_n = int(1.55 * sample_rate)
            for n in range(min(dur_n, total_samples - start_i)):
                dt = n / sample_rate
                env = min(1.0, dt / 0.05) * math.exp(-dt * 2.1)
                s = sum(math.sin(2.0 * math.pi * f * dt) for f in ch) * 0.025 * env
                buf[start_i + n] += s
        idx += 1
        t_cur += step_sec

    def add_tone(at_s, dur_s, f0, f1, amp):
        si = int(at_s * sample_rate)
        dn = int(dur_s * sample_rate)
        ph = 0.0
        for n in range(min(dn, total_samples - si)):
            p = n / max(1, dn)
            f = f0 + (f1 - f0) * p
            ph += 2.0 * math.pi * f / sample_rate
            buf[si + n] += math.sin(ph) * amp * (1.0 - p)

    add_tone(6.85, 0.45, 880.0, 880.0, 0.16)
    add_tone(7.05, 0.50, 1318.5, 1318.5, 0.16)
    add_tone(13.50, 0.85, 140.0, 36.0, 0.30)
    add_tone(41.15, 0.14, 260.0, 1120.0, 0.28)

    with wave.open(str(out_wav), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        pcm = bytearray()
        for v in buf:
            clamped = max(-0.98, min(0.98, v))
            pcm += struct.pack("<h", int(clamped * 32767))
        wf.writeframes(pcm)


def write_pop_word_ass(out_ass: Path, width: int, height: int):
    font_size = int(round(height * 0.036))
    margin_v = int(round(height * 0.27))

    def fmt_ts(sec: float) -> str:
        h = int(sec // 3600)
        m = int((sec % 3600) // 60)
        s = sec % 60.0
        return f"{h}:{m:02d}:{s:05.2f}"

    def ass_bgr(hex_rgb: str) -> str:
        return f"&H00{hex_rgb[4:6]}{hex_rgb[2:4]}{hex_rgb[0:2]}&"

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
        dur = max(0.4, line["end"] - line["at"])
        per_w = dur / max(1, len(words))
        col = ass_bgr(CAST_VOICES[line["speaker"]]["hex"])
        for i, _ in enumerate(words):
            chunk_start = (i // 3) * 3
            chunk = words[chunk_start:chunk_start + 3]
            local_i = i - chunk_start
            t0 = line["at"] + i * per_w
            t1 = line["at"] + (i + 1) * per_w
            styled = []
            for j, w in enumerate(chunk):
                if j == local_i:
                    styled.append(f"{{\\c{col}\\fscx113\\fscy113}}{w}{{\\r}}")
                else:
                    styled.append(w)
            events.append(f"Dialogue: 0,{fmt_ts(t0)},{fmt_ts(t1)},ViralPop,,0,0,0,,{' '.join(styled)}")

    out_ass.write_text(header + "\n".join(events) + "\n", encoding="utf-8")


def master_final_mp4(frames_pattern: str, fps: int, width: int, height: int,
                     work_dir: Path, final_mp4: Path):
    bgm_wav = work_dir / "bgm_sfx.wav"
    synthesize_bgm_and_sfx_wav(bgm_wav)
    voice_clips = synthesize_voice_clips(work_dir)

    ass_path = work_dir / "captions_pop.ass"
    write_pop_word_ass(ass_path, width, height)

    master_wav = work_dir / "master_audio_14lufs.wav"
    cmd = ["ffmpeg", "-y", "-i", str(bgm_wav)]
    filter_parts = ["[0:a]volume=0.85[bgm]"]
    mix_inputs = ["[bgm]"]

    for idx, (at_sec, clip_path) in enumerate(voice_clips, start=1):
        cmd += ["-i", str(clip_path)]
        delay_ms = int(round(at_sec * 1000))
        filter_parts.append(f"[{idx}:a]adelay={delay_ms}|{delay_ms},volume=1.35[v{idx}]")
        mix_inputs.append(f"[v{idx}]")

    amix = f"{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:duration=first:normalize=0,loudnorm=I=-14:TP=-1.0:LRA=9[aout]"
    filter_parts.append(amix)
    cmd += ["-filter_complex", ";".join(filter_parts), "-map", "[aout]", "-ar", "48000", "-ac", "2", str(master_wav)]
    subprocess.run(cmd, check=True)

    ass_escaped = str(ass_path).replace("\\", "/").replace(":", "\\:")
    mux_cmd = [
        "ffmpeg", "-y",
        "-framerate", str(fps),
        "-i", frames_pattern,
        "-i", str(master_wav),
        "-vf", f"ass='{ass_escaped}'",
        "-c:v", "libx264", "-profile:v", "high", "-crf", "17", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart",
        "-shortest",
        str(final_mp4),
    ]
    subprocess.run(mux_cmd, check=True)
    print(f"\n[SUCCESS] Viral Master MP4 exported to: {final_mp4}")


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
    work_dir = out_dir / "_build_v3"
    frames_dir = work_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    scene, world_bg, sun_data = setup_scene_and_lighting(args.preset, args.engine, Path(args.hdri_dir))
    apply_v32_render_tuning(scene, args.preset)

    # Load Mixamo / CMU .bvh or .fbx mocap clips BEFORE building main scene geometry
    mocap_clips = discover_mocap_library(args)

    assets = build_world()
    arthur = create_roblox_character("Arthur", jacket="#2563EB", tie="#EF4444", has_hat=True, has_mug=True)
    crowd_cfgs = [
        ("#DC2626", "#FDE047", "#451A03"),
        ("#7C3AED", "#38BDF8", "#18181B"),
        ("#EA580C", "#FFFFFF", "#713F12"),
        ("#0891B2", "#FB7185", "#09090B"),
    ]
    crowd_npcs = [
        create_roblox_character(f"Crowd_{i}", jacket=j, tie=t, hair=h)
        for i, (j, t, h) in enumerate(crowd_cfgs)
    ]

    animate_all_shots(scene, world_bg, sun_data, assets, arthur, crowd_npcs, mocap_clips, args.mocap_blend)

    if args.preset == "vm540":
        scene.render.image_settings.file_format = "JPEG"
        scene.render.image_settings.quality = 96
    else:
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.compression = 15
    scene.render.filepath = str(frames_dir / "frame_")
    if args.save_blend:
        blend_path = work_dir / "in_this_town_ep1_v3_1.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
        print(f"[SAVED] Blender project saved to {blend_path}")

    if args.skip_render:
        print("[INFO] --skip-render enabled; scene built cleanly.")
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
        final_mp4 = out_dir / f"in_this_town_ep1_v3_1_{args.preset}_{scene.render.fps}fps.mp4"
        master_final_mp4(
            str(frames_dir / "frame_%04d.png"),
            scene.render.fps,
            scene.render.resolution_x,
            scene.render.resolution_y,
            work_dir,
            final_mp4,
        )
    else:
        print("[WARN] FFmpeg not found on PATH; PNG sequence saved in:", frames_dir)


if __name__ == "__main__":
    main()