"""
Measure the wing skin on the Smithsonian's 3D scan of Discovery and write scripts/wing_scan.json,
which build_model.py builds the wings from. Run once, after texture.py, with the scan at
scan/discovery_scan.glb (see scan_bake.py):

    python scripts/measure_wing.py      (with the `bpy` module)

The upper skin is sampled with vertical rays, both wings averaged and smoothed along the span; the
lower skin is a smooth fitted surface, because rays there catch the open wheel wells and gear doors.
"""
import os
import bpy, sys, json, math
import numpy as np
import warnings
warnings.filterwarnings("ignore")  # empty means where neither wing was hit
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scan_bake as SB
import shapes as S
bpy.ops.wm.open_mainfile(filepath=SB.BLEND)
bpy.context.scene.frame_set(720)
scan=SB.import_scan()
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
Mi=bpy.data.objects["Orbiter"].matrix_world.inverted()
V=[];P=[]
for o in scan:
    e=o.evaluated_get(dg); m=e.to_mesh(); b=len(V)
    V+=[Mi@(e.matrix_world@v.co) for v in m.vertices]; P+=[[b+i for i in p.vertices] for p in m.polygons]; e.to_mesh_clear()
T=BVHTree.FromPolygons(V,P)
def lerp_table(table, x):
    if x <= table[0][0]: return table[0][1]
    for (x0, y0), (x1, y1) in zip(table, table[1:]):
        if x <= x1: return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return table[-1][1]
def wing_le_x(y): return S.WING_LE[0][1] if y <= S.WING_LE[0][0] else lerp_table(S.WING_LE, y)
def wing_te_x(y):
    (y0, x0), (y1, x1) = S.WING_TE_ROOT, S.WING_TE_TIP
    return x0 if y <= y0 else x0 + (x1 - x0) * (y - y0) / (y1 - y0)
ns={"wing_le_x":wing_le_x,"wing_te_x":wing_te_x}
ys=[3.35,3.68,3.9,4.15,4.3,4.42,4.55,4.72,4.9,5.1,5.3,5.6,5.9,6.2,6.5,7.0,7.5,8.0,8.5,9.0,9.5,10.0,10.5,10.85,11.2,11.4,11.55,11.68,11.8]
ss=[i/40 for i in range(41)]
NX=18.52
out={"y":ys,"s":ss,"top":{}, "bottom":{}}
for side,sg in (("left",1),("right",-1)):
    top=np.full((len(ys),len(ss)),np.nan); bot=top.copy()
    for i,y in enumerate(ys):
        xl,xt=ns["wing_le_x"](y),ns["wing_te_x"](y)
        for j,s in enumerate(ss):
            x=xl+(xt-xl)*min(max(s,0.004),0.996)
            h=T.ray_cast(Vector((NX-x,sg*y,6.5)),Vector((0,0,-1)),5)[0]
            g=T.ray_cast(Vector((NX-x,sg*y,h.z-0.02)),Vector((0,0,-1)),3)[0] if h else None
            if h and g and h.z>g.z: top[i,j]=h.z; bot[i,j]=g.z
    out["top"][side]=top; out["bottom"][side]=bot
# average the two sides (the orbiter is symmetric), fill gaps, smooth
top=np.nanmean([out["top"]["left"],out["top"]["right"]],0)
bot=np.nanmean([out["bottom"]["left"],out["bottom"]["right"]],0)
print("missing", np.isnan(top).sum(), "of", top.size)
def fill(a):
    a=a.copy()
    for _ in range(50):
        m=np.isnan(a)
        if not m.any(): break
        p=np.pad(a,1,constant_values=np.nan)
        nb=np.stack([p[:-2,1:-1],p[2:,1:-1],p[1:-1,:-2],p[1:-1,2:]])
        av=np.nanmean(nb,0)
        a[m]=av[m]
    return a
def smooth(a,k=2):
    p=np.pad(a,k,mode='edge'); o=np.zeros_like(a)
    w=0
    for dy in range(-k,k+1):
        for dx in range(-k,k+1):
            o+=p[k+dy:k+dy+a.shape[0],k+dx:k+dx+a.shape[1]]; w+=1
    return o/w
top=smooth(fill(top),1)
# The lower skin is near flat, but rays there catch the open wheel wells and gear doors: fit a
# smooth surface z = a + b*y + c*x + d*x^2 to the clean outboard samples instead.
X=np.array([[wing_le_x(y)+(wing_te_x(y)-wing_le_x(y))*s_ for s_ in ss] for y in ys])
Y=np.array([[y]*len(ss) for y in ys])
S_=np.array([ss]*len(ys))
ok=(~np.isnan(bot))&(Y>=5.3)&(S_>=0.12)&(S_<=0.97)
A=np.stack([np.ones(ok.sum()),Y[ok],X[ok],X[ok]**2],1)
coef=np.linalg.lstsq(A,bot[ok],rcond=None)[0]
for it in range(3):
    r=bot[ok]-A@coef; keep=np.abs(r)<2.5*np.std(r)
    coef=np.linalg.lstsq(A[keep],bot[ok][keep],rcond=None)[0]
print("bottom fit", coef, "rms", np.std(bot[ok]-A@coef))
fitb=coef[0]+coef[1]*Y+coef[2]*X+coef[3]*X**2
# near the leading edge keep the scan (the rounded nose), blending into the fit by s = 0.12
bfill=fill(bot)
w=np.clip((S_-0.04)/0.08,0,1)
bot=(1-w)*bfill+w*fitb
# Upper skin: along the span, fit each chord station with a smooth curve (outboard of the glove),
# so spanwise lines come out straight instead of following the scan's ripples.
yv=np.array(ys); out_=yv>=4.42
for j in range(len(ss)):
    c=np.polyfit(yv[out_],top[out_,j],2)
    top[out_,j]=np.polyval(c,yv[out_])
bot=np.minimum(bot, top-0.06)
th=top-bot
print("thickness min", th.min())
json.dump({"y":ys,"s":ss,"top":np.round(top,3).tolist(),"bottom":np.round(bot,3).tolist(),
           "note":"Wing upper and lower surface heights (drawing z, m) at span y and chord fraction s, sampled on the Smithsonian 3D scan of Discovery (both wings averaged, gaps filled, 3x3 smoothed)."},
          open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "wing_scan.json"), "w"))
for i in range(0,len(ys),5): print(ys[i], np.round(top[i,::8],2), np.round(bot[i,::8],2))
