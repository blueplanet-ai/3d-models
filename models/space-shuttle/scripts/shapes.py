"""
Shape data for the Space Shuttle model, measured from the Historic American Engineering Record
drawings of orbiter Discovery (HAER TX-116-A, sheets 4, 5, 7 and 10) and the full stack
(HAER TX-116, sheet 3). Those drawings are works of the US government (National Park Service).

Orbiter drawing coordinates, in meters:
    x  aft from the nose tip (the tail tip is at 37.04)
    y  toward port (left wing), 0 on the centerline
    z  up from the ground, with the orbiter standing on its landing gear

build_model.py turns these into Blender coordinates (X forward, Y port, Z up).
"""

# --- Fuselage (side and top views) ---------------------------------------------------------
# Top of the fuselage: nose cap, windshield, then the closed payload bay doors.
FUS_TOP = [(0.0, 4.65), (0.1, 4.95), (0.25, 5.2), (0.5, 5.55), (1.0, 5.98), (1.5, 6.2), (2.0, 6.36),
           (3.0, 6.66), (4.0, 6.98), (5.0, 7.3), (5.3, 7.44), (5.6, 7.74), (6.0, 8.15), (6.5, 8.55),
           (7.0, 8.72), (7.5, 8.75), (40.0, 8.75)]
# Belly (lowest line in the side view).
FUS_BOTTOM = [(0.0, 4.65), (0.1, 4.38), (0.25, 4.22), (0.5, 4.12), (1.0, 4.0), (2.0, 3.85), (4.0, 3.6),
              (6.0, 3.36), (8.0, 3.15), (10.0, 2.97), (12.0, 2.82), (16.0, 2.66), (20.0, 2.58),
              (26.0, 2.55), (30.5, 2.56), (32.0, 2.72), (33.0, 2.86)]  # the belly sweeps up to the body flap
# Half width (top view). Payload bay: 17 ft wide; aft fuselage: 22 ft wide at the base.
FUS_HALF_WIDTH = [(0.0, 0.0), (0.05, 0.3), (0.1, 0.42), (0.25, 0.62), (0.5, 0.85), (1.0, 1.12),
                  (1.5, 1.37), (2.0, 1.6), (3.0, 1.95), (4.0, 2.2), (5.0, 2.4), (6.0, 2.54), (7.0, 2.62),
                  (8.0, 2.65), (27.2, 2.65), (28.2, 2.95), (32.6, 3.0)]
# Where the sides stop being vertical-ish and the roof (or the door arc) begins.
FUS_SHOULDER = [(0.0, 4.65), (0.5, 4.75), (1.0, 4.97), (2.0, 5.3), (3.0, 5.6), (4.0, 5.85), (5.0, 6.05),
                (6.0, 6.3), (7.0, 6.38), (8.0, 6.4), (27.2, 6.4), (28.5, 6.8), (32.6, 7.0)]

STATION_CREW_MODULE = (3.9, 8.65)  # Xo 389 to Xo 576
STATION_PAYLOAD_BAY = (8.8, 27.2)  # Xo 582 to Xo 1307: 60 ft
STATION_AFT_END = 32.5

# --- Wing (top view) -----------------------------------------------------------------------
# Leading edge, (y, x): the 81 degree glove, then the 45 degree main wing, then the tip.
WING_LE = [(2.65, 7.0), (3.05, 10.0), (3.68, 14.0), (4.15, 17.0), (4.3, 18.0), (4.55, 19.0),
           (4.9, 20.0), (5.3, 20.6), (5.9, 21.2), (11.2, 26.5), (11.55, 27.2), (11.8, 28.0),
           (11.92, 28.9)]
WING_TE_ROOT = (4.15, 31.9)  # elevon trailing edge meets the aft fuselage
WING_TE_TIP = (11.92, 30.7)  # trailing edge sweeps forward about 8 degrees
WING_TIP_Y = 11.92  # 78 ft 1 in span
WING_THICKNESS = [(1.6, 1.9), (2.65, 1.85), (4.15, 1.5), (5.9, 1.1), (8.5, 0.8), (11.2, 0.48), (11.92, 0.38)]
WING_DIHEDRAL_DEG = 6.0

# --- Vertical tail (side view) ---------------------------------------------------------------
TAIL_ROOT_Z = 8.75
TAIL_TIP_Z = 16.62  # 54 ft 3.75 in above the ground
TAIL_LE = [(8.75, 27.05), (9.0, 27.35), (9.3, 27.6), (16.62, 34.95)]  # (z, x): 45 degree sweep
TAIL_TE = [(8.75, 33.5), (10.6, 34.4), (16.2, 37.04), (16.62, 37.0)]
TAIL_THICKNESS = [(8.75, 0.8), (16.62, 0.3)]

# --- OMS pods --------------------------------------------------------------------------------
POD_X = (27.0, 32.45)
POD_OUTER_Y = [(27.0, 2.4), (27.4, 2.95), (27.9, 3.3), (28.5, 3.54), (29.0, 3.65), (29.5, 3.77), (30.0, 3.84),
               (31.0, 3.9), (32.45, 3.95)]
POD_TOP_Z = [(27.0, 8.7), (27.5, 8.88), (28.0, 9.18), (28.5, 9.33), (29.0, 9.43), (30.0, 9.55), (31.5, 9.6),
             (32.45, 9.6)]
POD_BOTTOM_Z = [(27.0, 7.6), (27.5, 7.25), (28.5, 7.1), (32.45, 7.08)]
# Aft RCS housing: the lower outboard corner of the pod carries on aft, rounding off at x 34.25.
# (x, inner y, outer y, bottom z, top z), measured on the scan.
RCS_AFT = [(32.3, 2.85, 3.95, 7.08, 8.5), (33.0, 2.85, 3.96, 7.08, 8.45), (33.6, 2.9, 3.95, 7.15, 8.35),
           (34.0, 3.0, 3.9, 7.27, 7.95), (34.2, 3.15, 3.75, 7.4, 7.75)]

# --- Engines (aft view and side view) --------------------------------------------------------
# Main engines: nozzle exit 7.8 ft (2.39 m) across; (y, z) of the exit centers, and exit x.
# Resting angles, measured on the Smithsonian's 3D scan of Discovery: the bells point up as well
# as aft (the thrust line ran through the whole stack's center of mass, below the orbiter), and the
# lower two splay outward. pitch > 0 tips the exhaust up; yaw > 0 turns it toward starboard.
SSME = [("SSME_1_Center", 0.0, 8.1, 34.55, 20.0, 0.0),
        ("SSME_2_Left", 1.57, 5.2, 35.25, 9.0, -3.5),
        ("SSME_3_Right", -1.57, 5.2, 35.25, 9.0, 3.5)]  # name, y, z, exit x, pitch, yaw (deg)
SSME_EXIT_R = 1.195
SSME_NOZZLE_LEN = 3.1
OMS_ENGINES = [("OMS_Engine_Left", 2.35, 8.6), ("OMS_Engine_Right", -2.35, 8.6)]  # exit at x 34.05
OMS_PITCH, OMS_YAW_OUT = 15.8, 6.5  # the OMS nozzles point up and outboard

# --- Body flap (side view) -------------------------------------------------------------------
# A thin plate, 2.25 m deep, angled down; its trailing edge is under the lower nozzles' exits.
BODY_FLAP = {"x": (32.55, 34.9), "top": (3.45, 2.55), "bottom": (2.86, 2.32), "half_width": (3.2, 3.05)}

# --- Landing gear ----------------------------------------------------------------------------
# The drawings show the orbiter level with its nose wheels 1.1 m up: on the ground it sits
# about 3 degrees nose-down (LANDED_PITCH_DEG), pivoting on the main wheels.
LANDED_PITCH_DEG = 3.07
MAIN_GEAR = {"x": 23.86, "y": 3.48, "wheel_r": 0.565, "wheel_w": 0.4, "top_z": 2.75}
NOSE_GEAR = {"x": 3.54, "axle_z": 1.49, "wheel_r": 0.405, "wheel_w": 0.3, "top_z": 3.55}

# --- Payload bay doors and robot arm ---------------------------------------------------------
DOOR_HINGE = (2.65, 6.4)  # (y, z) of the hinge lines; doors open 175.5 degrees
ARM_SHOULDER = (11.3, 2.45, 6.75)  # x, y, z of the shoulder joint on the port sill
ARM_UPPER = 6.37  # 20 ft 11 in
ARM_LOWER = 7.06  # 23 ft 2 in
ARM_WRIST = 1.85  # wrist joints and end effector
ARM_RADIUS = 0.165  # 13 in booms

# --- External tank and boosters --------------------------------------------------------------
ET_LENGTH = 46.9
ET_RADIUS = 4.2  # 27.6 ft across
SRB_RADIUS = 1.855  # 12.2 ft across
SRB_LENGTH = 45.5
SRB_OFFSET_Y = 6.36  # 20 ft 10.5 in from the tank's axis
ET_BOTTOM_ABOVE_SRB = 9.7
ORBITER_TAIL_ABOVE_SRB = 2.8
ORBITER_BELLY_GAP = 0.9
