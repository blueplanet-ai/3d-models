"""
Export this model to web/model.glb for the site.

    blender -b <model>.blend --python-exit-code 1 -P scripts/export_web.py

Object names are kept: the site finds parts, hotspots and timeline objects by name, so keep the
naming convention in docs/adding-a-model.md. Cameras and lights are left out; the site adds its own.
The site compresses the file when it builds (npm run build), so export it uncompressed.
The .blend file is never saved.
"""

import bpy

OUTPUT = "//web/model.glb"


def main() -> None:
    bpy.ops.object.select_all(action='DESELECT')
    meshes = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render]
    for obj in meshes:
        obj.hide_set(False)
        obj.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.export_scene.gltf(
        filepath=bpy.path.abspath(OUTPUT),
        export_format='GLB',
        use_selection=True,
        export_apply=True,
        export_animations=True,
    )


if __name__ == "__main__":
    main()
