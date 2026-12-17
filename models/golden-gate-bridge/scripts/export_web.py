"""
Export the bridge, terrain and construction machinery to web/bridge.glb for the web timeline.

    blender -b golden_gate_bridge.blend --python-exit-code 1 -P scripts/export_web.py

Object names and motion (cranes, barges, wheels) are carried into the file as one animation clip.
glTF cannot carry visibility keyframes, so the page applies those from timeline.json. Cameras,
lights, water and the render-only haze (`Render_`) are left out; the page supplies its own.
Textures from scripts/upgrade_realism.py go into the file as JPEGs. The .blend file is never saved.
"""

import os

import bpy

MODEL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WATER = "Env_SF_Bay_Water"


def select_only(objects) -> None:
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]


def show_everything() -> None:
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


def main() -> None:
    if not bpy.data.filepath:  # run with the bpy module rather than inside Blender
        bpy.ops.wm.open_mainfile(filepath=os.path.join(MODEL_DIR, "golden_gate_bridge.blend"))
    scene = bpy.context.scene
    show_everything()
    scene.frame_set(scene.frame_start)
    select_only([o for o in bpy.data.objects if o.type == 'MESH' and o.name != WATER and not o.name.startswith("Render_")])
    bpy.ops.export_scene.gltf(
        filepath=bpy.path.abspath("//web/bridge.glb"),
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


if __name__ == "__main__":
    main()
