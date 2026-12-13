"""
Golden Gate Bridge — 7-Phase Construction-Sequence Animation Setup (Blender 5.2+)

Run this script inside Blender's Scripting workspace with `golden_gate_bridge.blend` open
to regenerate or customize the timeline markers, visibility keyframes, moving construction
machinery, and choreographed tracking camera (`Cam_Timeline_Animated`).

Adjust `FPS`, `PHASE_FRAMES`, or `CAMERA_CHOREOGRAPHY` below to slow down or speed up
individual phases for voiceover narration.
"""

import bpy
import math

FPS = 30
FRAME_START = 1
FRAME_END = 720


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
    if obj and obj.animation_data:
        obj.animation_data_clear()


def set_vis(name: str, show_frame: int, hide_frame: int | None = None) -> bool:
    obj = bpy.data.objects.get(name)
    if obj is None:
        return False
    clear_anim(obj)
    if show_frame > 1:
        obj.hide_viewport = True
        obj.hide_render = True
        obj.keyframe_insert(data_path="hide_viewport", frame=1)
        obj.keyframe_insert(data_path="hide_render", frame=1)
        obj.keyframe_insert(data_path="hide_viewport", frame=show_frame - 1)
        obj.keyframe_insert(data_path="hide_render", frame=show_frame - 1)
    obj.hide_viewport = False
    obj.hide_render = False
    obj.keyframe_insert(data_path="hide_viewport", frame=show_frame)
    obj.keyframe_insert(data_path="hide_render", frame=show_frame)
    if hide_frame is not None:
        obj.keyframe_insert(data_path="hide_viewport", frame=hide_frame - 1)
        obj.keyframe_insert(data_path="hide_render", frame=hide_frame - 1)
        obj.hide_viewport = True
        obj.hide_render = True
        obj.keyframe_insert(data_path="hide_viewport", frame=hide_frame)
        obj.keyframe_insert(data_path="hide_render", frame=hide_frame)
    return True


def build_animation() -> None:
    scene = bpy.context.scene
    scene.frame_start = FRAME_START
    scene.frame_end = FRAME_END
    scene.render.fps = FPS

    # 1. Timeline Markers
    scene.timeline_markers.clear()
    markers = [
        (1,   "P1_1933_Trestle_Piers"),
        (91,  "P2_1934_Fender_Anchorages"),
        (181, "P3_1935_Towers_Rise"),
        (321, "P4_1935-36_Cable_Spinning"),
        (431, "P5_1936_Truss_SafetyNet"),
        (541, "P6_1937_Arch_Paving_Paint"),
        (621, "P7_May1937_OpeningDay"),
    ]
    for frame, label in markers:
        scene.timeline_markers.new(label, frame=frame)

    # 2. Visibility Schedule
    visibility_schedule = [
        # Environment (always visible)
        ("Env_Fort_Point_Historic", 1, None),
        ("Env_SF_Bay_Water", 1, None),
        ("Env_Marin_Headlands_North", 1, None),
        ("Env_Presidio_Bluffs_South", 1, None),

        # Phase 1 (1-90): 1933 - North Pier, South Access Trestle & Derrick Barges
        ("Pier_North_Tower", 1, None),
        ("Prop_Access_Trestle_South", 1, 181),
        ("Prop_Derrick_Barge_South_East_Hull", 1, 181),
        ("Prop_Derrick_Barge_South_East_Crane", 1, 181),
        ("Prop_Derrick_Barge_South_West_Hull", 1, 181),
        ("Prop_Derrick_Barge_South_West_Crane", 1, 181),
        ("Prop_Derrick_Barge_North_Hull", 1, 181),
        ("Prop_Derrick_Barge_North_Crane", 1, 181),

        # Phase 2 (91-180): 1934 - Elliptical Fender, South Pier, Pylons & Anchorages
        ("Pier_South_Elliptical_Fender", 91, None),
        ("Pier_South_Tower", 118, None),
        ("Pylon_South_Concrete", 136, None),
        ("Pylon_North_Concrete", 136, None),
        ("Anchorage_South_Housing", 154, None),
        ("Anchorage_North_Housing", 154, None),

        # Phase 3 (181-320): 1934-1935 - Towers Rise Tier-by-Tier + Climbing Creeper Cranes
        ("Prop_Creeper_Crane_North", 181, 321),
        ("Prop_Creeper_Crane_South", 189, 321),
        ("Tower_North_01_Lower_Bracing", 181, None),
        ("Tower_South_01_Lower_Bracing", 189, None),
        ("Tower_North_02_Tier1", 208, None),
        ("Tower_South_02_Tier1", 216, None),
        ("Tower_North_03_Tier2", 235, None),
        ("Tower_South_03_Tier2", 243, None),
        ("Tower_North_04_Tier3", 262, None),
        ("Tower_South_04_Tier3", 270, None),
        ("Tower_North_05_Tier4_Crown", 289, None),
        ("Tower_South_05_Tier4_Crown", 297, None),

        # Phase 4 (321-430): 1935-1936 - Temporary Catwalks & Aerial Cable Spinning
        ("Prop_Temporary_Catwalks", 321, 431),
        ("Prop_Spinning_Wheel_West", 328, 431),
        ("Prop_Spinning_Wheel_East", 328, 431),
        ("Cable_Main_West", 355, None),
        ("Cable_Main_East", 355, None),

        # Phase 5 (431-540): 1936 - Cable Bands, Suspenders, Truss, Travelers & Safety Net
        ("Cable_Bands_Collars", 431, None),
        ("Suspenders_Vertical_Ropes", 444, None),
        ("Prop_Suspended_Safety_Net", 448, 541),
        ("Deck_Stiffening_Truss", 455, None),
        ("Prop_Deck_Traveler_Crane_1", 455, 541),
        ("Prop_Deck_Traveler_Crane_2", 455, 541),
        ("Prop_Deck_Traveler_Crane_3", 455, 541),
        ("Prop_Deck_Traveler_Crane_4", 455, 541),

        # Phase 6 (541-620): Early 1937 - Approaches, Arch, Paving, Fixtures & Paint Gantries
        ("Prop_Painting_Gantries", 541, 621),
        ("Approach_South_Viaduct_Piers", 541, None),
        ("Approach_North_Marin_Piers", 541, None),
        ("Approach_South_FortPoint_Arch", 554, None),
        ("Approach_North_Marin_Girders", 554, None),
        ("Deck_Roadway_Asphalt", 564, None),
        ("Deck_Sidewalk_West", 574, None),
        ("Deck_Sidewalk_East", 574, None),
        ("Deck_Center_Median", 574, None),
        ("Deck_Lane_Markings", 584, None),
        ("Deck_ArtDeco_Railings", 584, None),
        ("Deck_ArtDeco_Lampposts", 596, None),
        ("Deck_Lamppost_Luminaires", 596, None),
        ("Tower_South_06_Aviation_Beacons", 605, None),
        ("Tower_North_06_Aviation_Beacons", 605, None),
    ]

    for name, sf, hf in visibility_schedule:
        set_vis(name, sf, hf)

    # 3A. Derrick Barges: gentle wave bobbing & crane boom swing
    barges = [
        ("Prop_Derrick_Barge_South_East_Hull", "Prop_Derrick_Barge_South_East_Crane", 0.0),
        ("Prop_Derrick_Barge_South_West_Hull", "Prop_Derrick_Barge_South_West_Crane", 2.1),
        ("Prop_Derrick_Barge_North_Hull",      "Prop_Derrick_Barge_North_Crane",      4.2),
    ]
    for hull_name, crane_name, phase in barges:
        hull = bpy.data.objects.get(hull_name)
        crane = bpy.data.objects.get(crane_name)
        if hull:
            base_loc = hull.location.copy()
            base_rot = hull.rotation_euler.copy()
            for f in range(1, 182, 15):
                t = (f / 30.0) * 1.4 + phase
                hull.location.z = base_loc.z + 0.12 * math.sin(t)
                hull.rotation_euler.x = base_rot.x + 0.025 * math.sin(t * 0.9)
                hull.rotation_euler.y = base_rot.y + 0.020 * math.cos(t * 1.1)
                hull.keyframe_insert(data_path="location", index=2, frame=f)
                hull.keyframe_insert(data_path="rotation_euler", frame=f)
        if crane:
            base_crot = crane.rotation_euler.copy()
            for f in range(1, 182, 30):
                t = (f / 60.0) * math.pi + phase
                crane.rotation_euler.z = base_crot.z + 0.35 * math.sin(t)
                crane.keyframe_insert(data_path="rotation_euler", index=2, frame=f)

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
                obj.keyframe_insert(data_path="location", index=2, frame=f)

    # 3C. Aerial Spinning Wheels: shuttle along catenary curve
    for wname, y_pos, direction in [
        ("Prop_Spinning_Wheel_West", -1.62,  1.0),
        ("Prop_Spinning_Wheel_East",  1.62, -1.0),
    ]:
        obj = bpy.data.objects.get(wname)
        if obj:
            for f in range(328, 431, 4):
                u = (f - 328) / (430 - 328)
                x_val = direction * 98.0 * math.cos(u * math.pi * 2.0)
                z_val = cable_z(x_val) + 0.35
                obj.location = (x_val, y_pos, z_val)
                obj.rotation_euler.y = u * math.pi * 16.0 * direction
                obj.keyframe_insert(data_path="location", frame=f)
                obj.keyframe_insert(data_path="rotation_euler", index=1, frame=f)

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
                obj.keyframe_insert(data_path="location", frame=f)

    # 4. Choreographed Animated Camera
    cam_col = bpy.data.collections.get("07_Lighting_And_Cameras") or scene.collection
    for old_name in ("Cam_Timeline_Animated", "Cam_Target_Animated"):
        old_obj = bpy.data.objects.get(old_name)
        if old_obj:
            bpy.data.objects.remove(old_obj, do_unlink=True)

    hero_cam = bpy.data.objects.get("Cam_Hero_ThreeQuarter")
    if hero_cam:
        hero_loc = tuple(hero_cam.location)
        sy = -1.0 if hero_loc[1] < 0 else 1.0
        hero_lens = hero_cam.data.lens
    else:
        hero_loc = (-112.0, -76.0, 26.0)
        sy = -1.0
        hero_lens = 35.0

    target_empty = bpy.data.objects.new("Cam_Target_Animated", None)
    target_empty.empty_display_type = 'PLAIN_AXES'
    target_empty.empty_display_size = 2.0
    cam_col.objects.link(target_empty)

    cam_data = bpy.data.cameras.new("Cam_Timeline_Animated")
    cam_data.lens = hero_lens
    cam_data.clip_start = 0.5
    cam_data.clip_end = 5000.0
    cam_obj = bpy.data.objects.new("Cam_Timeline_Animated", cam_data)
    cam_col.objects.link(cam_obj)

    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = target_empty
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

    camera_choreography = [
        (1,   (-96.0, sy * 36.0, 11.0), (-68.0, 0.0,  2.0)),
        (90,  (-86.0, sy * 42.0, 14.5), (-65.0, 0.0,  2.8)),
        (175, (-90.0, sy * 54.0, 19.0), (-42.0, 0.0,  4.5)),
        (200, (-34.0, sy * 38.0,  9.5), (-64.0, 0.0,  7.5)),
        (315, (-22.0, sy * 46.0, 24.0), (-64.0, 0.0, 19.0)),
        (345, ( 12.0, sy * 50.0, 22.0), (  0.0, 0.0, 13.5)),
        (425, (-16.0, sy * 56.0, 19.0), (  0.0, 0.0, 11.0)),
        (470, (-28.0, sy * 36.0, 11.5), (-14.0, 0.0,  6.8)),
        (540, (-52.0, sy * 46.0, 14.5), (-32.0, 0.0,  7.0)),
        (585, (-118.0, sy * 42.0, 16.5), (-82.0, 0.0, 6.8)),
        (645, hero_loc,                  (  0.0, 0.0,  9.5)),
        (720, (hero_loc[0] + 10.0, hero_loc[1] * 0.94, hero_loc[2] + 2.5), (0.0, 0.0, 9.5)),
    ]

    for f, cloc, tloc in camera_choreography:
        cam_obj.location = cloc
        cam_obj.keyframe_insert(data_path="location", frame=f)
        target_empty.location = tloc
        target_empty.keyframe_insert(data_path="location", frame=f)

    scene.camera = cam_obj
    scene.frame_set(FRAME_START)


if __name__ == "__main__":
    build_animation()
