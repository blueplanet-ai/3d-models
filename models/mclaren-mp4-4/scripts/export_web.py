"""
Export the McLaren MP4/4 model and its moving parts to web/model.glb for the site.

    python scripts/export_web.py      (with the `bpy` module), or
    blender -b mclaren_mp4_4.blend --python-exit-code 1 -P scripts/export_web.py

Object names are kept: the site finds parts, hotspots and timeline objects by name (see
docs/adding-a-model.md). glTF cannot carry visibility keyframes, so the page applies those from
timeline.json. Cameras and lights are left out; the site adds its own. The site compresses the
file when it builds, so it is exported uncompressed. The .blend file is never saved.
"""

import os

import bpy

MODEL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) if "__file__" in globals() else os.getcwd()


def show_everything():
    """Hidden objects can't be selected or exported, so drop the visibility keyframes."""
    for obj in bpy.data.objects:
        anim = obj.animation_data
        if anim and anim.action:
            for layer in anim.action.layers:
                for strip in layer.strips:
                    for bag in strip.channelbags:
                        for curve in [c for c in bag.fcurves if c.data_path.startswith("hide_")]:
                            bag.fcurves.remove(curve)
        obj.hide_viewport = obj.hide_render = False
        obj.hide_set(False)


def main():
    if not bpy.data.filepath:
        bpy.ops.wm.open_mainfile(filepath=os.path.join(MODEL_DIR, "mclaren_mp4_4.blend"))
    scene = bpy.context.scene
    show_everything()
    scene.frame_set(scene.frame_start)
    bpy.ops.object.select_all(action='DESELECT')
    objects = [o for o in bpy.data.objects if o.type in ('MESH', 'EMPTY') and not o.name.startswith("Render_")]
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    os.makedirs(os.path.join(MODEL_DIR, "web"), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(MODEL_DIR, "web", "model.glb"),
        export_format='GLB',
        use_selection=True,
        export_apply=True,
        export_texcoords=True,
        export_image_format='AUTO',
        export_animations=True,
        export_animation_mode='SCENE',
        export_anim_scene_split_object=False,
        export_force_sampling=True,
        export_optimize_animation_size=True,
    )
    print("Exported web/model.glb")


if __name__ == "__main__":
    main()
