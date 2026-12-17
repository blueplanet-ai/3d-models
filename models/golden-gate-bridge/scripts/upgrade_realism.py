"""
Make the bridge look like painted steel and poured concrete instead of plastic.

    blender -b golden_gate_bridge.blend --python-exit-code 1 -P scripts/upgrade_realism.py -- --save
    python scripts/upgrade_realism.py --save      (with the `bpy` module)

What it does, in order:

1. Paints the textures into `textures/` from seeded noise, so they are the same on every run:
   International Orange paint with plate seams, rivet rows, grime under each seam and rust-brown
   streaks; plain paint for the cables and ropes; board-formed concrete with water stains; asphalt.
2. Gives every structural mesh world-scale box-projected UVs, so the texture size stays the same
   on big and small parts and the seams on the towers run level.
3. Rebuilds the materials as physically based paint, concrete and asphalt. Painted steel is not
   metal, so metallic is 0 and roughness varies across the surface.
4. Adds detail to the Marin Headlands and the Presidio bluffs (ridges and gullies, never at the
   shoreline) and bakes grass, coastal scrub, cypress groves and red chert cliffs into a texture.
5. Chamfers the edges of the towers, piers, pylons and anchorages so they catch the light.

Object names, visibility keys and animation are not touched, so the timeline, Inside view and
hotspots keep working. The script only changes a file that has not been upgraded yet, so running
it twice is safe.
"""

import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.dirname(HERE)
TEX_DIR = os.path.join(MODEL_DIR, "textures")
MARK = "realism_upgrade"  # scene property set once the file is upgraded

SIZE = 1024
PAINT_TILE = 1.6     # Blender units (16 m) covered by one repeat of the paint texture
CONCRETE_TILE = 1.2
ASPHALT_TILE = 0.8

TERRAIN = ("Env_Marin_Headlands_North", "Env_Presidio_Bluffs_South")

# Which material each structural mesh gets, by name prefix. Props keep their own flat colours.
PAINT_SEAMED = ("Tower_", "Deck_Stiffening_Truss", "Approach_South_FortPoint_Arch", "Approach_North_Marin_Girders")
PAINT_PLAIN = ("Cable_", "Suspenders_", "Deck_ArtDeco_")
CONCRETE = ("Pier_", "Pylon_", "Anchorage_", "Approach_South_Viaduct_Piers", "Approach_North_Marin_Piers", "Deck_Sidewalk_")
ASPHALT = ("Deck_Roadway_Asphalt",)
CHAMFER = ("Tower_South_0", "Tower_North_0", "Pier_", "Pylon_", "Anchorage_")


# ---------------------------------------------------------------- texture painting (numpy)

def field(seed, beta=1.8, stretch=(1.0, 1.0), low=1.0, n=SIZE):
    """Tileable fractal noise, zero mean and unit spread. `stretch` makes features long in u or v."""
    rng = np.random.default_rng(seed)
    white = np.fft.fft2(rng.standard_normal((n, n)))
    fy = np.fft.fftfreq(n)[:, None] * n * stretch[1]
    fx = np.fft.fftfreq(n)[None, :] * n * stretch[0]
    f = np.sqrt(fx * fx + fy * fy)
    f[0, 0] = 1.0
    amp = 1.0 / np.maximum(f, low) ** beta
    amp[0, 0] = 0.0
    out = np.real(np.fft.ifft2(white * amp))
    return (out - out.mean()) / (out.std() + 1e-9)


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def normal_from_height(h, strength):
    """OpenGL-style tangent-space normal map (as glTF and Blender expect) from a tileable height."""
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5 * strength
    n = np.stack([-dx, -dy, np.ones_like(h)], axis=-1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * 0.5 + 0.5


def srgb(c):
    """Linear colour to sRGB, for albedo textures."""
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def save_image(name, rgb, non_color, half=False):
    """Rows of `rgb` run bottom to top, as Blender stores pixels. Returns the loaded image.
    `half` saves it at half size, for detail that only shows up close."""
    if half:
        rgb = 0.25 * (rgb[0::2, 0::2] + rgb[1::2, 0::2] + rgb[0::2, 1::2] + rgb[1::2, 1::2])
    os.makedirs(TEX_DIR, exist_ok=True)
    path = os.path.join(TEX_DIR, name + ".jpg")
    h, w = rgb.shape[:2]
    old = bpy.data.images.get(name)
    if old:
        bpy.data.images.remove(old)
    img = bpy.data.images.new(name, w, h, alpha=False)
    rgba = np.concatenate([np.clip(rgb, 0, 1), np.ones((h, w, 1))], axis=-1).astype(np.float32)
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = path
    img.file_format = 'JPEG'
    scene = bpy.context.scene
    settings = scene.render.image_settings
    settings.file_format, settings.quality, settings.color_mode = 'JPEG', 88, 'RGB'
    img.save(filepath=path, quality=88)
    bpy.data.images.remove(img)
    img = bpy.data.images.load(path)
    img.name = name
    img.filepath = bpy.path.relpath(path)
    img.colorspace_settings.name = 'Non-Color' if non_color else 'sRGB'
    return img


def plate_layout(n=SIZE, rows=8, cols=4):
    """Steel plates in a running bond: horizontal splices every row, staggered vertical seams."""
    v, u = np.mgrid[0:n, 0:n].astype(np.float64)
    ph = n / rows
    pw = n / cols
    row = np.floor(v / ph)
    du = (u + (row % 2) * pw * 0.5) % pw
    dv = v % ph
    seam_h = np.minimum(dv, ph - dv)          # distance to the nearest horizontal splice
    seam_v = np.minimum(du, pw - du)          # distance to the nearest vertical seam
    below = (ph - dv)                          # distance down from the splice above (rows run upward)
    # Two rows of rivets on each side of a horizontal splice, one row along vertical seams.
    pitch = 9.0
    rivet = np.zeros_like(u)
    for off in (-9.0, -4.5, 4.5, 9.0):
        dvv = (dv - (ph if off < 0 else 0) - off)
        ruu = (u % pitch) - pitch / 2
        rivet = np.maximum(rivet, np.clip(1 - (ruu ** 2 + dvv ** 2) / 4.0, 0, 1))
    rvv = (v % pitch) - pitch / 2
    for off in (-4.0, 4.0):
        duu = du - (pw if off < 0 else 0) - off
        rivet = np.maximum(rivet, np.clip(1 - (rvv ** 2 + duu ** 2) / 4.0, 0, 1))
    return seam_h, seam_v, below, rivet, row


def paint_textures(seamed):
    """International Orange on riveted steel. Linear base colour from the paint's sRGB #C0362C."""
    base = np.array([0.45, 0.032, 0.021])   # a little darker than new paint: sun and salt fade it
    big = field(11, beta=2.2)                   # broad fading of the paint
    mid = field(12, beta=1.6)
    grain = field(13, beta=0.6)                 # orange peel
    streak = field(14, beta=1.5, stretch=(1.0, 14.0))   # long vertical runs
    patches = np.zeros((SIZE, SIZE))
    rng = np.random.default_rng(15)
    for _ in range(9):                          # touch-up patches, slightly newer paint
        x, y = rng.integers(0, SIZE, 2)
        w, h = rng.integers(60, 260, 2)
        yy, xx = np.ogrid[0:SIZE, 0:SIZE]
        inside = (((xx - x) % SIZE) < w) & (((yy - y) % SIZE) < h)
        patches[inside] += rng.uniform(-1, 1)

    value = 1 + 0.06 * big + 0.03 * mid + 0.012 * grain + 0.035 * patches
    dirt = np.clip(0.5 + 0.5 * streak, 0, 1) ** 3 * 0.22
    height = 0.15 * grain
    if seamed:
        seam_h, seam_v, below, rivet, _ = plate_layout()
        grime = np.exp(-below / 22.0) * (0.55 + 0.45 * np.clip(streak, -1, 2)) * 0.5
        grime += np.exp(-below / 90.0) * np.clip(streak, 0, 3) * 0.12
        dirt = np.clip(dirt + grime, 0, 0.75)
        groove = np.exp(-(np.minimum(seam_h, seam_v) ** 2) / 1.2)
        height += -1.6 * groove + 1.2 * rivet
        value -= 0.12 * groove
    rust = np.array([0.16, 0.05, 0.022])        # brown-black runoff
    albedo = base[None, None, :] * value[..., None]
    albedo = albedo * (1 - dirt[..., None]) + rust * dirt[..., None]
    rough = np.clip(0.5 + 0.06 * mid + 0.04 * grain + 0.25 * dirt, 0.3, 0.9)
    orm = np.stack([np.ones_like(rough), rough, np.zeros_like(rough)], axis=-1)
    return srgb(albedo), orm, normal_from_height(height, 1.4 if seamed else 0.6)


def concrete_textures():
    big = field(21, beta=2.0)
    mid = field(22, beta=1.4)
    grain = field(23, beta=0.4)
    stain = field(24, beta=1.6, stretch=(1.0, 10.0))
    v = np.mgrid[0:SIZE, 0:SIZE][0].astype(np.float64)
    lift = v % (SIZE / 6)                        # formwork lift lines, every 2 m
    lift_line = np.exp(-(np.minimum(lift, SIZE / 6 - lift) ** 2) / 2.0)
    value = 1 + 0.08 * big + 0.05 * mid + 0.05 * grain - 0.15 * lift_line
    stains = np.clip(stain, 0, 3) * 0.12 + np.exp(-lift / 30.0) * np.clip(stain + 0.5, 0, 2) * 0.08
    base = np.array([0.42, 0.40, 0.36])
    albedo = base[None, None, :] * value[..., None] * (1 - np.clip(stains, 0, 0.5))[..., None]
    rough = np.clip(0.86 + 0.05 * mid - 0.1 * stains, 0.6, 0.97)
    orm = np.stack([np.ones_like(rough), rough, np.zeros_like(rough)], axis=-1)
    height = 0.6 * grain + 0.3 * mid - 1.0 * lift_line
    return srgb(albedo), orm, normal_from_height(height, 0.9)


def asphalt_textures():
    big = field(31, beta=2.0)
    grain = field(32, beta=0.1)
    rng = np.random.default_rng(33)
    stones = (rng.random((SIZE, SIZE)) > 0.985).astype(np.float64)
    value = 1 + 0.12 * big + 0.18 * grain + 0.6 * stones
    base = np.array([0.045, 0.047, 0.05])
    albedo = base[None, None, :] * value[..., None]
    rough = np.clip(0.9 - 0.05 * big, 0.7, 1.0)
    orm = np.stack([np.ones_like(rough), rough, np.zeros_like(rough)], axis=-1)
    return srgb(albedo), orm, normal_from_height(0.8 * grain + stones, 0.8)


# ---------------------------------------------------------------- UVs

def box_uvs(obj, tile):
    """World-scale box projection: walls get (horizontal, height), floors get (x, y)."""
    me = obj.data
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    me.uv_layers.new(name="UVMap")
    bm = bmesh.new()
    bm.from_mesh(me)
    uv = bm.loops.layers.uv.active
    mw = obj.matrix_world
    rot = mw.to_3x3()
    for face in bm.faces:
        n = (rot @ face.normal)
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            p = mw @ loop.vert.co
            if az >= ax and az >= ay:
                u, v = p.x, p.y
            elif ax >= ay:
                u, v = (p.y if n.x > 0 else -p.y), p.z
            else:
                u, v = (-p.x if n.y > 0 else p.x), p.z
            loop[uv].uv = (u / tile, v / tile)
    bm.to_mesh(me)
    bm.free()


# ---------------------------------------------------------------- materials

def pbr_material(name, albedo, orm, normal, normal_strength=1.0):
    """Principled BSDF wired the way the glTF exporter understands: one image per channel group."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bsdf.outputs[0], out.inputs['Surface'])
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = albedo
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    t_orm = nt.nodes.new('ShaderNodeTexImage')
    t_orm.image = orm
    sep = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(t_orm.outputs['Color'], sep.inputs['Color'])
    nt.links.new(sep.outputs['Green'], bsdf.inputs['Roughness'])
    nt.links.new(sep.outputs['Blue'], bsdf.inputs['Metallic'])
    t_n = nt.nodes.new('ShaderNodeTexImage')
    t_n.image = normal
    nmap = nt.nodes.new('ShaderNodeNormalMap')
    nmap.inputs['Strength'].default_value = normal_strength
    nt.links.new(t_n.outputs['Color'], nmap.inputs['Color'])
    nt.links.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])
    for i, node in enumerate((tex, t_orm, sep, t_n, nmap)):
        node.location = (-700 + 120 * (i % 2), 300 - 220 * i)
    out.location = (300, 0)
    return mat


def tune_flat(name, roughness=None, metallic=None):
    mat = bpy.data.materials.get(name)
    if not mat:
        return
    bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    if roughness is not None:
        bsdf.inputs['Roughness'].default_value = roughness
    if metallic is not None:
        bsdf.inputs['Metallic'].default_value = metallic


def assign(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)


# ---------------------------------------------------------------- terrain

def terrain_detail(obj):
    """Subdivide once and carve ridges and gullies above the waterline."""
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
    for v in bm.verts:
        p = obj.matrix_world @ v.co
        land = 1.0 - math.exp(-max(p.z, 0.0) / 6.0)
        ridges = noise.ridged_multi_fractal(Vector((p.x * 0.035, p.y * 0.035, 0.0)), 0.9, 2.1, 5, 1.0, 2.0)
        fine = noise.fractal(Vector((p.x * 0.12, p.y * 0.12, 3.0)), 0.7, 2.0, 4)
        v.co.z += land * (1.6 * (ridges - 0.9) + 0.45 * fine)
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = True


def terrain_material(name, south):
    """Procedural land cover, later baked to an image. Positions are in Blender units (10 m)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    N = nt.nodes.new
    L = nt.links.new
    out = N('ShaderNodeOutputMaterial')
    bsdf = N('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = 0.95
    L(bsdf.outputs[0], out.inputs['Surface'])
    geo = N('ShaderNodeNewGeometry')
    sep_p = N('ShaderNodeSeparateXYZ')
    L(geo.outputs['Position'], sep_p.inputs[0])
    sep_n = N('ShaderNodeSeparateXYZ')
    L(geo.outputs['Normal'], sep_n.inputs[0])

    def noise_tex(scale, detail, rough=0.6, w=0.0):
        t = N('ShaderNodeTexNoise')
        t.noise_dimensions = '3D'
        t.inputs['Scale'].default_value = scale
        t.inputs['Detail'].default_value = detail
        t.inputs['Roughness'].default_value = rough
        L(geo.outputs['Position'], t.inputs['Vector'])
        return t

    def ramp(src, stops):
        r = N('ShaderNodeValToRGB')
        r.color_ramp.elements[0].position, r.color_ramp.elements[0].color = stops[0]
        r.color_ramp.elements[1].position, r.color_ramp.elements[1].color = stops[-1]
        for pos, col in stops[1:-1]:
            e = r.color_ramp.elements.new(pos)
            e.color = col
        L(src, r.inputs['Fac'])
        return r

    def mix(fac, a, b):
        m = N('ShaderNodeMix')
        m.data_type = 'RGBA'
        L(fac, m.inputs['Factor'])
        if isinstance(a, tuple):
            m.inputs['A'].default_value = a
        else:
            L(a, m.inputs['A'])
        if isinstance(b, tuple):
            m.inputs['B'].default_value = b
        else:
            L(b, m.inputs['B'])
        return m.outputs['Result']

    def math_node(op, a, b=None, clamp=False):
        m = N('ShaderNodeMath')
        m.operation = op
        m.use_clamp = clamp
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                m.inputs[i].default_value = x
            else:
                L(x, m.inputs[i])
        return m.outputs[0]

    # Grass: green in hollows, gold on the open slopes (opening day was late May).
    patches = noise_tex(0.02, 6)
    grass = ramp(patches.outputs['Fac'], [
        (0.30, (0.050, 0.060, 0.018, 1)), (0.48, (0.115, 0.098, 0.035, 1)),
        (0.62, (0.260, 0.195, 0.075, 1)), (0.80, (0.320, 0.250, 0.110, 1))])
    fine = noise_tex(0.35, 8, 0.7)
    grass_c = mix(math_node('MULTIPLY', fine.outputs['Fac'], 0.35), grass.outputs['Color'], (0.07, 0.06, 0.03, 1))

    # Scrub and trees: dark green, thicker in gullies and on slopes facing away from the sun.
    scrub_n = noise_tex(0.06, 6, 0.65)
    scrub_bias = math_node('ADD', scrub_n.outputs['Fac'], math_node('MULTIPLY', sep_n.outputs['X'], -0.25 if south else 0.25))
    scrub_mask = ramp(math_node('ADD', scrub_bias, 0.12 if south else 0.0),
                      [(0.58, (0, 0, 0, 1)), (0.64, (1, 1, 1, 1))])
    tree_tex = noise_tex(1.1, 3, 0.5)
    scrub_c = mix(tree_tex.outputs['Fac'], (0.018, 0.030, 0.012, 1), (0.040, 0.055, 0.020, 1))
    land = mix(scrub_mask.outputs['Color'], grass_c, scrub_c)

    # Rock: steep faces and the wave-cut shore. Marin's cliffs are red chert, the Presidio's grey serpentine.
    steep = math_node('SUBTRACT', 1.0, sep_n.outputs['Z'])
    rock_n = noise_tex(0.25, 6, 0.6)
    steep_mask = math_node('ADD', steep, math_node('MULTIPLY', rock_n.outputs['Fac'], 0.25))
    shore = math_node('LESS_THAN', sep_p.outputs['Z'], 1.4)
    rock_mask = ramp(math_node('MAXIMUM', steep_mask, math_node('MULTIPLY', shore, 0.8)),
                     [(0.48, (0, 0, 0, 1)), (0.6, (1, 1, 1, 1))])
    rock_col = (0.15, 0.14, 0.12, 1) if south else (0.20, 0.085, 0.050, 1)
    rock_c = mix(rock_n.outputs['Fac'], rock_col, (0.10, 0.095, 0.085, 1))
    color = mix(rock_mask.outputs['Color'], land, rock_c)
    L(color, bsdf.inputs['Base Color'])
    return mat


def bake_terrain(obj, name, south):
    """Top-down UVs, then bake the procedural colour into a JPEG the web viewer can use."""
    me = obj.data
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    me.uv_layers.new(name="UVMap")
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    uv = me.uv_layers.active.data
    for loop in me.loops:
        co = me.vertices[loop.vertex_index].co
        uv[loop.index].uv = ((co.x - x0) / (x1 - x0), (co.y - y0) / (y1 - y0))

    w, h = 1024, 2048
    img = bpy.data.images.new(name, w, h, alpha=False, float_buffer=True)  # linear
    mat = terrain_material("Bake_" + name, south)
    node = mat.node_tree.nodes.new('ShaderNodeTexImage')
    node.image = img
    mat.node_tree.nodes.active = node
    assign(obj, mat)

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 4
    scene.render.bake.margin = 4
    bpy.ops.object.select_all(action='DESELECT')
    obj.hide_set(False)
    obj.hide_render = False
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, target='IMAGE_TEXTURES')
    pixels = np.array(img.pixels[:], dtype=np.float64).reshape(h, w, 4)[..., :3]
    bpy.data.images.remove(img)
    bpy.data.materials.remove(mat)
    return save_image(name, srgb(pixels), non_color=False)


def terrain_final_material(name, albedo):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Roughness'].default_value = 0.95
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = albedo
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    return mat


# ---------------------------------------------------------------- water, haze and lights

def water_and_air():
    """Choppier water, a thin golden haze over the strait, and no mirror image of the fill light."""
    mat = bpy.data.materials["Mat_SF_Bay_Water"]
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = 0.04
    swell = next(n for n in nt.nodes if n.type == 'TEX_NOISE')
    bump = next(n for n in nt.nodes if n.type == 'BUMP')
    bump.inputs['Strength'].default_value = 0.07
    chop = nt.nodes.new('ShaderNodeTexNoise')
    chop.inputs['Scale'].default_value = 1100.0
    chop.inputs['Detail'].default_value = 4.0
    nt.links.new(swell.inputs['Vector'].links[0].from_socket, chop.inputs['Vector'])
    add = nt.nodes.new('ShaderNodeMath')
    add.operation = 'MULTIPLY_ADD'
    nt.links.new(chop.outputs['Fac'], add.inputs[0])
    add.inputs[1].default_value = 0.5
    nt.links.new(swell.outputs['Fac'], add.inputs[2])
    nt.links.new(add.outputs[0], bump.inputs['Height'])

    # A world volume would also swallow the sun, so the haze fills a box over the strait instead.
    # Render_ objects are for renders only and are not exported to the web.
    haze_mat = bpy.data.materials.new("Mat_Render_Haze")
    haze_mat.use_nodes = True
    nt = haze_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    haze = nt.nodes.new('ShaderNodeVolumePrincipled')
    haze.inputs['Color'].default_value = (1.0, 0.82, 0.66, 1.0)
    haze.inputs["Density"].default_value = 0.0006   # per 10 m: about 20% haze across the strait
    haze.inputs['Anisotropy'].default_value = 0.55  # forward scattering glows around the sun
    nt.links.new(haze.outputs['Volume'], out.inputs['Volume'])
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    me = bpy.data.meshes.new("Render_Haze")
    bm.to_mesh(me)
    bm.free()
    box = bpy.data.objects.new("Render_Haze", me)
    box.scale = (1800.0, 1800.0, 160.0)
    box.location = (0.0, 0.0, 79.0)
    me.materials.append(haze_mat)
    bpy.context.scene.collection.objects.link(box)

    for obj in bpy.data.objects:
        if obj.type == 'LIGHT':
            obj.visible_glossy = obj.name != "Sun_Bay_SkyFill"


# ---------------------------------------------------------------- main

def chamfer(obj):
    if any(m.type == 'BEVEL' for m in obj.modifiers):
        return
    mod = obj.modifiers.new("Chamfer", 'BEVEL')
    mod.width = 0.035          # 35 cm
    mod.segments = 1
    mod.limit_method = 'ANGLE'
    mod.angle_limit = math.radians(40)
    mod.harden_normals = False


def starts(name, prefixes):
    return any(name.startswith(p) for p in prefixes)


def main():
    if not bpy.data.filepath:
        bpy.ops.wm.open_mainfile(filepath=os.path.join(MODEL_DIR, "golden_gate_bridge.blend"))
    scene = bpy.context.scene
    if scene.get(MARK):
        print("Already upgraded; nothing to do.")
        return
    scene.frame_set(scene.frame_end)

    print("Painting textures")
    imgs = {}
    for key, (alb, orm, nrm) in {
        "paint": paint_textures(seamed=True),
        "paint_plain": paint_textures(seamed=False),
        "concrete": concrete_textures(),
        "asphalt": asphalt_textures(),
    }.items():
        imgs[key] = (save_image(f"{key}_color", alb, False),
                     save_image(f"{key}_orm", orm, True, half=True),
                     save_image(f"{key}_normal", nrm, True, half=key != "paint"))

    paint = pbr_material("Mat_International_Orange", *imgs["paint"])
    paint_plain = pbr_material("Mat_Cable_Orange", *imgs["paint_plain"], normal_strength=0.6)
    concrete = pbr_material("Mat_Concrete_Structural", *imgs["concrete"])
    asphalt = pbr_material("Mat_Roadway_Asphalt", *imgs["asphalt"], normal_strength=0.7)

    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    for obj in meshes:
        n = obj.name
        if n.startswith("Tower_") and "Beacons" in n:
            continue
        if starts(n, PAINT_SEAMED):
            box_uvs(obj, PAINT_TILE)
            assign(obj, paint)
        elif starts(n, PAINT_PLAIN):
            box_uvs(obj, PAINT_TILE)
            assign(obj, paint_plain)
        elif starts(n, CONCRETE):
            box_uvs(obj, CONCRETE_TILE)
            assign(obj, concrete)
        elif starts(n, ASPHALT):
            box_uvs(obj, ASPHALT_TILE)
            assign(obj, asphalt)
        if starts(n, CHAMFER) and "Beacons" not in n:
            chamfer(obj)

    # Painted steel and concrete are not metals; the old values made the bridge look like plastic.
    for name in ("Mat_International_Orange_Shadow", "Mat_Suspender_Steel"):
        if name in bpy.data.materials and not bpy.data.materials[name].users:
            bpy.data.materials.remove(bpy.data.materials[name])
    tune_flat("Mat_Prop_Crane_Yellow", roughness=0.6, metallic=0.0)
    tune_flat("Mat_Prop_Barge_Hull", roughness=0.75, metallic=0.0)
    tune_flat("Mat_Prop_Catwalk_Mesh", metallic=0.0)
    tune_flat("Mat_Concrete_Weathered", roughness=0.92)
    tune_flat("Mat_Lane_White", roughness=0.7)
    tune_flat("Mat_Median_Yellow", roughness=0.6, metallic=0.0)

    print("Carving and baking the terrain")
    for name in TERRAIN:
        obj = bpy.data.objects[name]
        south = "South" in name
        terrain_detail(obj)
        img = bake_terrain(obj, "terrain_south_color" if south else "terrain_north_color", south)
        assign(obj, terrain_final_material("Mat_Terrain_South" if south else "Mat_Terrain_North", img))
    old = bpy.data.materials.get("Mat_Coastal_Headlands")
    if old and not old.users:
        bpy.data.materials.remove(old)

    water_and_air()
    scene[MARK] = 1
    if "--save" in sys.argv:
        bpy.ops.wm.save_mainfile()
        print("Saved", bpy.data.filepath)


if __name__ == "__main__":
    main()
