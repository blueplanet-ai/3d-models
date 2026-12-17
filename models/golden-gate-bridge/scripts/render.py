"""
Render the construction sequence headlessly, using the scene's animated camera.

    blender -b golden_gate_bridge.blend --python-exit-code 1 -P scripts/render.py               # one JPEG per phase
    blender -b golden_gate_bridge.blend --python-exit-code 1 -P scripts/render.py -- --video    # full MP4

Options after `--`:
    --video          render the whole timeline to renders/construction_sequence.mp4
    --phase N        only render the still for phase N (1-7)
    --scale PERCENT  resolution percentage, e.g. 25 for a quick look (default 100)
    --out DIR        output folder (default renders/)
    --samples N      Cycles samples per pixel (default 96)

Still frames and file names come from `phases[].still` and `phases[].image` in timeline.json.
Renders use Cycles. The .blend file is never saved.
"""

import argparse
import os
import runpy
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
setup = runpy.run_path(os.path.join(HERE, "setup_animation.py"), run_name="setup_animation")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="render.py")
    parser.add_argument("--video", action="store_true")
    parser.add_argument("--phase", type=int, choices=range(1, 8))
    parser.add_argument("--scale", type=int, default=100)
    parser.add_argument("--out", default=bpy.path.abspath("//renders"))
    parser.add_argument("--samples", type=int, default=96)
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])


def main() -> None:
    args = parse_args()
    out = os.path.abspath(args.out)
    timeline = setup["load_timeline"]()
    remap, _ = setup["make_remap"](timeline["phases"])
    scene = bpy.context.scene
    scene.render.resolution_percentage = args.scale
    # Cycles, for the haze and the textured paint; it also runs on machines without a GPU.
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    image = scene.render.image_settings

    if args.video:
        image.media_type = 'VIDEO'
        image.file_format = 'FFMPEG'
        scene.render.ffmpeg.format = 'MPEG4'
        scene.render.ffmpeg.codec = 'H264'
        scene.render.ffmpeg.constant_rate_factor = 'HIGH'
        scene.render.filepath = os.path.join(out, "construction_sequence.mp4")
        bpy.ops.render.render(animation=True)
        return

    image.file_format = 'JPEG'
    image.quality = 90
    for number, phase in enumerate(timeline["phases"], start=1):
        if args.phase in (None, number):
            scene.frame_set(round(remap(phase["still"])))
            scene.render.filepath = os.path.join(out, os.path.basename(phase["image"]))
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
