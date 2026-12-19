"""
Render the MP4/4: the card and hero images, and views matched to the reference photos for checking.

    python -c "exec(open('scripts/render.py').read())" -- --only card,hero
    python -c "exec(open('scripts/render.py').read())" -- --only compare --samples 32 --out /tmp/mp44

The .blend file is never saved.
"""

import argparse
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.path.join(os.getcwd(), "scripts")
MODEL_DIR = os.path.dirname(HERE)

# name: (camera position, target, focal length mm, width, height, frame)
SHOTS = {
    "card": ((5.6, 4.6, 2.3), (0.15, 0.0, 0.35), 50, 1200, 900, 1),
    "hero": ((6.4, 4.4, 1.25), (0.0, 0.0, 0.42), 50, 2000, 900, 1),
}
# Views that match reference photos (see the reference sheet's numbering)
COMPARE = {
    "01-front-straight": ((5.6, 0.0, 1.05), (0.1, 0.0, 0.38), 40, 800, 600, 1),
    "04-front-left-34": ((4.4, 3.2, 2.25), (0.35, 0.10, 0.20), 30, 800, 600, 1),
    "09-front-right-34": ((4.6, -3.9, 1.40), (0.10, 0.0, 0.30), 35, 800, 600, 1),
    "13-side-left": ((-0.1, 17.5, 0.9), (-0.1, 0.0, 0.45), 120, 800, 600, 1),
    "17-rear-right-34": ((-4.6, -2.6, 1.35), (-0.9, 0.0, 0.40), 32, 800, 600, 1),
    "20-rear-high": ((-5.0, 0.0, 2.25), (-0.6, 0.0, 0.40), 32, 800, 600, 1),
    "27-close-bare-chassis": ((-0.35, -1.75, 1.75), (-0.6, -0.15, 0.28), 22, 800, 600, 1),
    "top": ((0.0, 0.0, 14.0), (0.0, 0.0, 0.0), 80, 800, 600, 1),
}


def parse_args():
    p = argparse.ArgumentParser(prog="render.py")
    p.add_argument("--only", default="card,hero")
    p.add_argument("--samples", type=int, default=128)
    p.add_argument("--scale", type=int, default=100)
    p.add_argument("--out", default=os.path.join(MODEL_DIR, "renders"))
    p.add_argument("--frame", type=int, default=0)
    return p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])


def setup_studio():
    scene = bpy.context.scene
    for o in [o for o in bpy.data.objects if o.type in ('LIGHT', 'CAMERA')]:
        bpy.data.objects.remove(o)
    world = bpy.data.worlds.new("Render_World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.62, 0.64, 0.68, 1)
    bg.inputs["Strength"].default_value = 0.55

    def light(name, kind, loc, rot, energy, size=1.0):
        d = bpy.data.lights.new(name, kind)
        d.energy = energy
        if kind == 'AREA':
            d.size = size
        o = bpy.data.objects.new(name, d)
        o.location = loc
        o.rotation_euler = rot
        scene.collection.objects.link(o)
    light("Key", 'AREA', (2.5, 3.0, 4.5), (math.radians(35), 0, math.radians(140)), 900, 4.0)
    light("Fill", 'AREA', (-3.0, -3.5, 3.5), (math.radians(45), 0, math.radians(-40)), 350, 5.0)
    light("Top", 'AREA', (0, 0, 6), (0, 0, 0), 500, 6.0)
    # Floor that catches shadows
    if "Render_Floor" not in bpy.data.objects:
        bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
        f = bpy.context.active_object
        f.name = "Render_Floor"
        m = bpy.data.materials.new("Render_Floor")
        m.use_nodes = True
        p = m.node_tree.nodes["Principled BSDF"]
        p.inputs["Base Color"].default_value = (0.32, 0.33, 0.35, 1)
        p.inputs["Roughness"].default_value = 0.45
        f.data.materials.append(m)


def shoot(name, shot, args):
    scene = bpy.context.scene
    pos, target, lens, w, h, frame = shot
    scene.frame_set(args.frame or frame)
    for o in bpy.data.objects:
        if o.name.startswith("Body_Cover_"):
            o.hide_render = "bare" in name
    bpy.context.view_layer.update()
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    cam = bpy.data.objects.new("Render_Cam_" + name, cam_data)
    scene.collection.objects.link(cam)
    cam.location = pos
    d = Vector(target) - Vector(pos)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.resolution_percentage = args.scale
    scene.render.filepath = os.path.join(args.out, name + ".jpg")
    bpy.ops.render.render(write_still=True)
    print("rendered", scene.render.filepath)


def main():
    args = parse_args()
    if not bpy.data.filepath:
        bpy.ops.wm.open_mainfile(filepath=os.path.join(MODEL_DIR, "mclaren_mp4_4.blend"))
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 90
    scene.view_settings.view_transform = 'AgX'
    for o in bpy.data.objects:
        if o.name.startswith(("Marker_", "Hinge_")):
            o.hide_render = True
    setup_studio()
    os.makedirs(args.out, exist_ok=True)
    only = set(args.only.split(","))
    shots = dict(SHOTS)
    if "compare" in only:
        only |= set(COMPARE)
    shots.update(COMPARE)
    for name, shot in shots.items():
        if name in only:
            shoot(name, shot, args)


main()
