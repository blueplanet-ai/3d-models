# Golden Gate Bridge — Animated Construction Sequence (Blender)

A 1:10 scale (`1 BU = 10 m`, Z-up) Blender replica of the Golden Gate Bridge set in a golden-hour San Francisco Bay environment, built for educational construction-history video production.

![Golden Gate Bridge Opening Day](./renders/hero_opening_day.png)

## Scene Organization

- `01_Environment` — San Francisco Bay water, Marin Headlands, Presidio Bluffs, and historic Fort Point
- `02_Piers_And_Anchorages` — North & South piers, elliptical fender, concrete pylons, and anchorage housings
- `03_Towers` — Both Art Deco towers split into 6 chronological tiers (`01_Lower_Bracing` through `06_Aviation_Beacons`)
- `04_Cables_And_Suspenders` — Main suspension cables, cable bands, and vertical suspender ropes
- `05_Deck_And_Truss` — Stiffening truss, roadway asphalt, sidewalks, center median, lane markings, Art Deco railings, and lampposts
- `06_Approaches` — South Fort Point steel arch, viaduct piers, and North Marin approach girders
- `07_Lighting_And_Cameras` — Golden-hour sun & sky fill, 4 static cameras, and `Cam_Timeline_Animated` tracking `Cam_Target_Animated`
- `08_Construction_Props` — Chronological sub-collections for the South access trestle, 3 derrick barges, climbing creeper cranes, temporary catwalks, aerial spinning wheels, 4 deck traveler cranes, suspended safety net, and painting gantries

## Keyframed Timeline (Frames 1–720 @ 30 fps)

| Frames | Timeline Marker | Construction Milestone |
| :--- | :--- | :--- |
| **1–90** | `P1_1933_Trestle_Piers` | North Pier, South Access Trestle, and bobbing Derrick Barges |
| **91–180** | `P2_1934_Fender_Anchorages` | Elliptical Fender, South Pier, Concrete Pylons, and Anchorages |
| **181–320** | `P3_1935_Towers_Rise` | Tier-by-tier tower erection with climbing Creeper Cranes |
| **321–430** | `P4_1935-36_Cable_Spinning` | Temporary Catwalks, shuttling Spinning Wheels, and Main Cables |
| **431–540** | `P5_1936_Truss_SafetyNet` | Suspenders, Stiffening Truss, Safety Net, and 4 advancing Deck Traveler Cranes |
| **541–620** | `P6_1937_Arch_Paving_Paint` | Fort Point Arch, Approaches, Paving, Railings, Lampposts, Beacons, and Paint Gantries |
| **621–720** | `P7_May1937_OpeningDay` | Paint Gantries hidden for the completed Golden-Hour Opening Day finale |

### Construction Previews

| Phase 3: Towers Rising & Creeper Cranes | Phase 5: Stiffening Truss & Safety Net |
| :---: | :---: |
| ![Phase 3 Towers](./renders/phase3_towers_creeper_cranes.png) | ![Phase 5 Truss](./renders/phase5_truss_safety_net.png) |

## Usage

### Blender Scene & Animation Script
1. Open `golden_gate_bridge.blend` in Blender 5.2+ (EEVEE).
2. Press **Spacebar** in Camera View (`Cam_Timeline_Animated`) to preview the 24-second construction sequence, or click any Timeline marker to jump directly to a milestone.
3. To customize pacing, FPS, or camera angles for voiceover narration, edit and run [`scripts/setup_animation.py`](./scripts/setup_animation.py) inside Blender's **Scripting** workspace.
4. To render video, set Output Properties to **FFmpeg Video (MPEG-4 / H.264)** and press **Cmd + F12** (macOS) or **Ctrl + F12** (Windows/Linux).

### Interactive Three.js Web Timeline
Open [`web/index.html`](./web/index.html) via a local server (for example, `python3 -m http.server 8000` from `golden-gate-bridge/`, then visit `http://localhost:8000/web/`) to explore the clickable 7-phase timeline, Auto Play mode, 3D callout labels, and phase preview images.
