#!/usr/bin/env python3
"""
Tier 1A Cinema Renderer — Blender 4.x (Cycles / EEVEE Next) Block World Studio Pipeline
----------------------------------------------------------------------------------------
Imports our reusable binary .glb models from 02_asset_library/glb_models/, lights the exterior with
either a Poly Haven CC0 4K HDRI (--hdri) or physical Nishita Sky (Key:Fill ~ 5:1), configures
2K/4K 60 FPS vertical (9:16) or horizontal (16:9) output, and animates a Frame-0 Character Hook
+ focal-compensated Vertigo Dolly-Zoom camera rig.

Usage (on any local machine with Blender 4.x installed):
  blender --background --python render_block_world_blender.py -- --preset 2k --engine eevee
  blender --background --python render_block_world_blender.py -- --preset 4k --aspect 16:9 --hdri /path/to/polyhaven_4k.exr
"""
import argparse
import math
import sys
from pathlib import Path

try:
    import bpy
    from mathutils import Vector
except ImportError:
    print("Run this script inside Blender 4.x: blender --background --python render_block_world_blender.py -- --preset preview")
    sys.exit(0)


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--glb-dir", default=str(Path(__file__).resolve().parent.parent / "glb_models"))
    ap.add_argument("--out", default="block_world_blender_master.mp4")
    ap.add_argument("--preset", choices=["preview", "1080p", "2k", "4k"], default="2k")
    ap.add_argument("--aspect", choices=["9:16", "16:9"], default="9:16")
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--engine", choices=["eevee", "cycles"], default="eevee")
    ap.add_argument("--hdri", default=None, help="Optional path to Poly Haven CC0 4K .exr/.hdr sky")
    ap.add_argument("--seconds", type=float, default=8.0)
    return ap.parse_args(argv)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def configure_render(scene, preset, aspect, fps, engine, seconds, out_path):
    res_map_916 = {"preview": (720, 1280), "1080p": (1080, 1920), "2k": (1440, 2560), "4k": (2160, 3840)}
    res_map_169 = {"preview": (1280, 720), "1080p": (1920, 1080), "2k": (2560, 1440), "4k": (3840, 2160)}
    w, h = (res_map_169 if aspect == "16:9" else res_map_916)[preset]

    scene.render.engine = "CYCLES" if engine == "cycles" else "BLENDER_EEVEE_NEXT"
    if engine == "cycles":
        scene.cycles.samples = 64 if preset != "preview" else 24
        scene.cycles.use_denoising = True
    else:
        scene.eevee.taa_render_samples = 32 if preset != "preview" else 16

    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.fps = fps
    scene.frame_start = 1
    scene.frame_end = int(round(seconds * fps))
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"

    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.filepath = str(Path(out_path).resolve())


def setup_world_lighting(scene, hdri_path=None):
    world = bpy.data.worlds.new("BlockWorldSky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.0

    if hdri_path and Path(hdri_path).exists():
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(hdri_path)
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    else:
        sky = nt.nodes.new("ShaderNodeTexSky")
        sky.sky_type = "NISHITA"
        sky.sun_elevation = math.radians(24)
        sky.sun_rotation = math.radians(38)
        sky.air_density = 1.2
        nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warm Key Sun (Key:Fill ~ 5:1)
    sun_data = bpy.data.lights.new("SunKey", type="SUN")
    sun_data.energy = 4.5
    sun_data.color = (1.0, 0.92, 0.80)
    sun_data.angle = math.radians(1.2)
    sun_obj = bpy.data.objects.new("SunKey", sun_data)
    sun_obj.rotation_euler = (math.radians(52), 0, math.radians(32))
    scene.collection.objects.link(sun_obj)


def import_glb(path: Path, loc=(0, 0, 0), rot_z=0.0):
    if not path.exists():
        return None
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    added = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in added if o.parent is None]
    for r in roots:
        r.location = loc
        r.rotation_euler.z += rot_z
    return roots[0] if roots else None


def setup_viral_camera(scene):
    cam_data = bpy.data.cameras.new("ViralCam")
    cam_obj = bpy.data.objects.new("ViralCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    target = bpy.data.objects.new("CamTarget", None)
    target.location = (0.0, 0.0, 1.15)
    scene.collection.objects.link(target)

    track = cam_obj.constraints.new(type="TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    # Frame-0 Character Hook -> Pull-Back -> Focal-Compensated Vertigo Dolly-Zoom!
    f_end = scene.frame_end
    f_mid = int(f_end * 0.5)
    for f, loc, lens in [
        (1, (0.6, -2.8, 1.4), 38.0),
        (f_mid, (2.2, -7.2, 3.0), 28.0),
        (f_end, (0.4, -2.5, 1.5), 18.0),
    ]:
        cam_obj.location = loc
        cam_obj.keyframe_insert(data_path="location", frame=f)
        cam_data.lens = lens
        cam_data.keyframe_insert(data_path="lens", frame=f)


def main():
    args = parse_args()
    clear_scene()
    scene = bpy.context.scene
    configure_render(scene, args.preset, args.aspect, args.fps, args.engine, args.seconds, args.out)
    setup_world_lighting(scene, args.hdri)

    gdir = Path(args.glb_dir)
    import_glb(gdir / "classic_town_full.glb", (0, 0, 0))
    import_glb(gdir / "char_hero.glb", (0.0, 0.0, 0.14), math.radians(180))
    import_glb(gdir / "char_sheriff.glb", (1.6, 1.4, 0.14), math.radians(150))
    import_glb(gdir / "char_villain_boss.glb", (-1.4, 5.5, 0.14), math.radians(180))

    setup_viral_camera(scene)
    bpy.ops.render.render(animation=True)
    print(f"Rendered Tier 1A Blender master to {args.out}")


if __name__ == "__main__":
    main()
