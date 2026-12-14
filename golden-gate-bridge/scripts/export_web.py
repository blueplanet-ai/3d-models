"""
Export the bridge, terrain and construction machinery to web/bridge.glb for the web timeline.

    blender -b golden_gate_bridge.blend --python-exit-code 1 -P scripts/export_web.py

Object names and motion (cranes, barges, wheels) are carried into the file as one animation clip.
glTF cannot carry visibility keyframes, so the page applies those from timeline.json. Cameras,
lights and water are left out; the page supplies its own. The .blend file is never saved.
"""

import bpy

WATER = "Env_SF_Bay_Water"
TERRAIN = ("Env_Marin_Headlands_North", "Env_Presidio_Bluffs_South")
TERRAIN_MATERIAL = "Mat_Coastal_Headlands"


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


def bake_terrain_colors() -> None:
    """Procedural shader colors don't survive glTF export; bake them to vertex colors."""
    scene = bpy.context.scene
    terrain = [bpy.data.objects[name] for name in TERRAIN]
    for obj in terrain:
        obj.data.color_attributes.active_color = obj.data.color_attributes.new("Color", 'BYTE_COLOR', 'POINT')
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 16
    select_only(terrain)
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, target='VERTEX_COLORS')

    tree = bpy.data.materials[TERRAIN_MATERIAL].node_tree
    shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    color = tree.nodes.new('ShaderNodeVertexColor')
    color.layer_name = "Color"
    tree.links.new(color.outputs["Color"], shader.inputs["Base Color"])
    for link in list(shader.inputs["Normal"].links):
        tree.links.remove(link)


def main() -> None:
    scene = bpy.context.scene
    show_everything()
    bake_terrain_colors()
    scene.frame_set(scene.frame_start)
    select_only([o for o in bpy.data.objects if o.type == 'MESH' and o.name != WATER])
    bpy.ops.export_scene.gltf(
        filepath=bpy.path.abspath("//web/bridge.glb"),
        export_format='GLB',
        use_selection=True,
        export_apply=True,
        export_texcoords=False,
        export_animations=True,
        export_animation_mode='SCENE',
        export_anim_scene_split_object=False,
        export_force_sampling=True,
        export_optimize_animation_size=True,
    )


if __name__ == "__main__":
    main()
