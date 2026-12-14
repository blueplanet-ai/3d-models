"""
Golden Gate Bridge — 7-Phase Construction-Sequence Animation Setup (Blender 5.2+)

Rebuilds the timeline markers, visibility keyframes, moving construction machinery, and
choreographed tracking camera (`Cam_Timeline_Animated`). Safe to run any number of times.

Run it from Blender's Scripting workspace with `golden_gate_bridge.blend` open, or headless:

    blender -b golden_gate_bridge.blend --python-exit-code 1 -P scripts/setup_animation.py -- --save

Pacing, visibility and camera moves live in `../timeline.json`, which the web page also reads:

* `phases[].frames`  length of a phase. Change it to fit narration; every keyframe in that phase
                     stretches or shrinks to match and later phases shift along.
* `phases[].start`, `visibility`, `camera.keys[].frame`
                     authored frame numbers (1-720). These stay put when `frames` changes.
* `fps`              playback speed only; it does not move any keyframe.
"""

import json
import math
import sys

import bpy

# Rest poses. Motion is always offset from these, never from an object's current transform,
# so running the script again cannot make the barges or their cranes drift.
# (hull, crane, hull heading in radians, phase offset of the bobbing)
BARGES = [
    ("Prop_Derrick_Barge_South_West_Hull", "Prop_Derrick_Barge_South_West_Crane", -1.65, 0.0),
    ("Prop_Derrick_Barge_South_East_Hull", "Prop_Derrick_Barge_South_East_Crane", 0.85, 2.1),
    ("Prop_Derrick_Barge_North_Hull",      "Prop_Derrick_Barge_North_Crane",      -2.35, 4.2),
]


def load_timeline() -> dict:
    with open(bpy.path.abspath("//timeline.json"), encoding="utf-8") as fh:
        return json.load(fh)


def make_remap(phases: list[dict]):
    """Return a function mapping authored frame numbers to frames after per-phase retiming."""
    spans = []
    out = phases[0]["start"]
    for i, phase in enumerate(phases):
        start = phase["start"]
        # The last phase was authored to end on frame 720.
        length = (phases[i + 1]["start"] if i + 1 < len(phases) else 721) - start
        spans.append((start, out, phase["frames"] / length))
        out += phase["frames"]

    def remap(frame: float) -> float:
        start, new_start, scale = next(s for s in reversed(spans) if frame >= s[0])
        return new_start + (frame - start) * scale

    return remap, out - 1


def deck_z(x: float) -> float:
    ax = abs(x)
    if ax <= 98.3:
        return 7.05 - 0.35 * ((ax / 64.0) ** 2)
    z_p = 7.05 - 0.35 * ((98.3 / 64.0) ** 2)
    return z_p - 0.010 * (ax - 98.3)


def cable_z(x: float) -> float:
    ax = abs(x)
    if ax <= 64.0:
        return 7.45 + (22.95 - 7.45) * ((ax / 64.0) ** 2)
    if ax <= 98.3:
        u = (ax - 64.0) / 34.3
        return 22.95 * (1.0 - u) + 7.35 * u - 2.65 * u * (1.0 - u)
    u = min(1.0, (ax - 98.3) / 6.7)
    return 7.35 * (1.0 - u) + 4.60 * u


def clear_anim(obj) -> None:
    """Drop the object's animation, and its action too once nothing else uses it."""
    if obj.animation_data:
        action = obj.animation_data.action
        obj.animation_data_clear()
        if action and action.users == 0:
            bpy.data.actions.remove(action)


def set_vis(name: str, show_frame: int, hide_frame: int | None = None) -> bool:
    """Key the object visible from show_frame up to (not including) hide_frame."""
    obj = bpy.data.objects.get(name)
    if obj is None:
        return False
    clear_anim(obj)

    def key(frame: int, hidden: bool) -> None:
        obj.hide_viewport = obj.hide_render = hidden
        obj.keyframe_insert(data_path="hide_viewport", frame=frame)
        obj.keyframe_insert(data_path="hide_render", frame=frame)

    if show_frame > 1:
        key(1, True)
        key(show_frame - 1, True)
    key(show_frame, False)
    if hide_frame is not None:
        key(hide_frame - 1, False)
        key(hide_frame, True)
    return True


def build_animation() -> None:
    timeline = load_timeline()
    phases = timeline["phases"]
    remap, frame_end = make_remap(phases)

    scene = bpy.context.scene
    scene.frame_start = phases[0]["start"]
    scene.frame_end = frame_end
    scene.render.fps = timeline["fps"]

    # 1. Timeline Markers
    scene.timeline_markers.clear()
    for phase in phases:
        scene.timeline_markers.new(phase["marker"], frame=round(remap(phase["start"])))

    # 2. Visibility Schedule
    missing = [
        name
        for name, show, hide in timeline["visibility"]
        if not set_vis(name, round(remap(show)), None if hide is None else round(remap(hide)))
    ]
    if missing:
        print(f"WARNING: {len(missing)} object(s) in timeline.json are not in the scene: {', '.join(missing)}")

    # 3A. Derrick Barges: gentle wave bobbing & crane boom swing
    for hull_name, crane_name, heading, phase in BARGES:
        hull = bpy.data.objects.get(hull_name)
        crane = bpy.data.objects.get(crane_name)
        if hull:
            for f in range(1, 182, 15):
                t = (f / 30.0) * 1.4 + phase
                hull.location.z = 0.12 * math.sin(t)
                hull.rotation_euler = (0.025 * math.sin(t * 0.9), 0.020 * math.cos(t * 1.1), heading)
                hull.keyframe_insert(data_path="location", index=2, frame=remap(f))
                hull.keyframe_insert(data_path="rotation_euler", frame=remap(f))
        if crane:
            for f in range(1, 182, 30):
                t = (f / 60.0) * math.pi + phase
                crane.rotation_euler.z = 0.35 * math.sin(t)
                crane.keyframe_insert(data_path="rotation_euler", index=2, frame=remap(f))

    # 3B. Creeper Cranes: climb both towers alongside each rising tier
    creeper_paths = [
        ("Prop_Creeper_Crane_North", [(181, 4.2), (208, 8.6), (235, 13.0), (262, 17.2), (289, 21.0), (318, 21.6)]),
        ("Prop_Creeper_Crane_South", [(189, 4.2), (216, 8.6), (243, 13.0), (270, 17.2), (297, 21.0), (320, 21.6)]),
    ]
    for cname, keys in creeper_paths:
        obj = bpy.data.objects.get(cname)
        if obj:
            for f, zval in keys:
                obj.location.z = zval
                obj.keyframe_insert(data_path="location", index=2, frame=remap(f))

    # 3C. Aerial Spinning Wheels: shuttle along catenary curve
    for wname, y_pos, direction in [
        ("Prop_Spinning_Wheel_East", -1.62,  1.0),
        ("Prop_Spinning_Wheel_West",  1.62, -1.0),
    ]:
        obj = bpy.data.objects.get(wname)
        if obj:
            for f in range(328, 431, 4):
                u = (f - 328) / (430 - 328)
                x_val = direction * 98.0 * math.cos(u * math.pi * 2.0)
                z_val = cable_z(x_val) + 0.35
                obj.location = (x_val, y_pos, z_val)
                obj.rotation_euler.y = u * math.pi * 16.0 * direction
                obj.keyframe_insert(data_path="location", frame=remap(f))
                obj.keyframe_insert(data_path="rotation_euler", index=1, frame=remap(f))

    # 3D. Deck Traveler Cranes: roll outward along deck camber
    traveler_paths = [
        ("Prop_Deck_Traveler_Crane_1", -60.0,  -4.0),
        ("Prop_Deck_Traveler_Crane_2", -68.0, -95.0),
        ("Prop_Deck_Traveler_Crane_3",  60.0,   4.0),
        ("Prop_Deck_Traveler_Crane_4",  68.0,  95.0),
    ]
    for tname, x_start, x_end in traveler_paths:
        obj = bpy.data.objects.get(tname)
        if obj:
            for f in range(455, 541, 8):
                u = (f - 455) / (540 - 455)
                s = u * u * (3.0 - 2.0 * u)
                x_val = x_start + (x_end - x_start) * s
                z_val = deck_z(x_val) + 0.15
                obj.location = (x_val, 0.0, z_val)
                obj.keyframe_insert(data_path="location", frame=remap(f))

    # 4. Choreographed Animated Camera
    cam_col = bpy.data.collections.get("07_Lighting_And_Cameras") or scene.collection
    for old_name in ("Cam_Timeline_Animated", "Cam_Target_Animated"):
        old_obj = bpy.data.objects.get(old_name)
        if old_obj:
            clear_anim(old_obj)
            old_data = old_obj.data
            bpy.data.objects.remove(old_obj, do_unlink=True)
            if old_data and old_data.users == 0:
                bpy.data.cameras.remove(old_data)

    target_empty = bpy.data.objects.new("Cam_Target_Animated", None)
    target_empty.empty_display_type = 'PLAIN_AXES'
    target_empty.empty_display_size = 2.0
    cam_col.objects.link(target_empty)

    cam_data = bpy.data.cameras.new("Cam_Timeline_Animated")
    cam_data.lens = timeline["camera"]["lens"]
    cam_data.clip_start = 0.5
    cam_data.clip_end = 5000.0
    cam_obj = bpy.data.objects.new("Cam_Timeline_Animated", cam_data)
    cam_col.objects.link(cam_obj)

    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = target_empty
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

    for key in timeline["camera"]["keys"]:
        frame = remap(key["frame"])
        cam_obj.location = key["position"]
        cam_obj.keyframe_insert(data_path="location", frame=frame)
        target_empty.location = key["target"]
        target_empty.keyframe_insert(data_path="location", frame=frame)

    scene.camera = cam_obj
    scene.frame_set(scene.frame_start)


if __name__ == "__main__":
    build_animation()
    if "--save" in sys.argv:
        bpy.ops.wm.save_mainfile()
