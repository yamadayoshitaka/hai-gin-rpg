"""P564 local adapter applied after P562/P563. Unifies face/neck UV
projection and preserves independent bundle cross-sections during rigging.
"""
from pathlib import Path
import ast
ROOT=Path(__file__).resolve().parent
def change(s,a,b):
    assert s.count(a)==1,("P564 anchor",a[:90],s.count(a))
    return s.replace(a,b,1)
def save(n,s):
    ast.parse(s);(ROOT/n).write_text(s)

s=(ROOT/"p562_head.py").read_text()
s=change(s,'atlas=np.zeros((TH,TW,3),np.uint8)',
'''atlas=np.zeros((TH,TW,3),np.uint8)
# Reference the actual skin from each registered source. Normalize
# illumination with robust forehead/neck samples without flattening detail.
skin_reference={}
for name in ("front","back","left_profile","right_profile"):
    vv=views[name];aa=vv["rgb"];mm=vv["mask"];hh,ww=mm.shape
    patch=aa[int(.18*hh):int(.34*hh),int(.37*ww):int(.63*ww)]
    pm=mm[int(.18*hh):int(.34*hh),int(.37*ww):int(.63*ww)]
    assert pm.any(),"no skin reference"
    skin_reference[name]=np.median(patch[pm],axis=0)
front_skin=skin_reference["front"]
skin_offsets={name:np.clip(front_skin-val,-.11,.11) for name,val in skin_reference.items()}
# All four views share one cylindrical atlas and smooth, normalized
# orientation weights. No flat neck fill or abrupt chin-height color switch.
''')
old='''    face=window(zz,-.865,-.22,.055)*np.clip(np.cos(angs)/.48,0,1)*np.clip((1.02-side)/.25,0,1)
    face=face*face*(3-2*face)
    # Fade the photographed neck shadow out rather than baking it onto the mesh.
    if profile and profile.get("jawline_xz"):
        # Preserve chin color down to the measured facial boundary, then
        # blend over a broad neck band instead of a fixed horizontal strip.
        jproj=np.interp(x,jx,jz)
        face*=np.clip((zz-jproj+.075*H)/(.10*H),0,1)
    else:
        face*=np.clip((zz+.85)/.045,0,1)
    base=neutral[None,None,:]*(1-.030*np.exp(-((zz+.58)/.21)**2))[:,:,None]
    rgb=base*(1-face[:,:,None])+rgb*face[:,:,None]'''
next='''    # Same source-backed mapping above and below the jaw. Front face
    # remains authoritative where it is actually visible. Side/back skin
    # supplies the neck instead of a constant-colored material.
    sums=np.zeros((len(z),TW,3),np.float32)
    ww_sum=np.zeros((len(z),TW),np.float32)
    for name in ("front","back","left_profile","right_profile"):
        vv=views[name];a0=angles[name];hh,ww=vv["mask"].shape
        pu=x*np.cos(a0)+y*np.sin(a0)
        ix=(pu-vv["offset"])*1536+(ww-1)/2;iy=-zz*1536
        col=np.stack([ndi.map_coordinates(vv["rgb"][:,:,k],[iy,ix],order=1,mode="nearest",prefilter=False) for k in range(3)],axis=2)
        valid=ndi.map_coordinates(vv["mask"].astype(np.float32),[iy,ix],order=1,mode="constant",cval=0.,prefilter=False)
        # P516 side cameras use +X for left_profile and -X for
        # right_profile. Their source u follows the existing geometry.
        facing=np.clip(np.cos(angs-a0),0,1)[None,:]
        weight=facing**3*valid
        col=np.clip(col+skin_offsets[name],0,1)
        # Outside the facial region, downweight clothing/background/
        # printed labels by distance from the subject's sampled skin.
        # Keep natural face detail and the real chin shadow.
        jawz=float(profile["chin_xz"][1]) if profile and profile.get("chin_xz") else -.875
        neck=np.clip((jawz-zz)/(.08*H),0,1)
        delta=np.linalg.norm(col-front_skin[None,None,:],axis=2)
        plaus=np.clip((.44-delta)/.24,0,1)
        weight*=1-neck+neck*plaus
        sums+=col*weight[:,:,None];ww_sum+=weight
    multi=sums/np.maximum(ww_sum[:,:,None],1e-8)
    base=np.broadcast_to(front_skin,(len(z),TW,3))
    support=np.clip(ww_sum/.14,0,1)[:,:,None]
    rgb=multi*support+base*(1-support)
'''
s=change(s,old,next)
s=change(s,'Image.fromarray(atlas).save(O/"P516_skin_atlas.png")',
'''# Very mild vertical smoothing in the neck only, retaining face
# pores, lips, stubble and chin detail; no hard horizontal mask.
if profile and profile.get("chin_xz"):
    chinz=float(profile["chin_xz"][1])
    az=np.linspace(.02,-1.02,TH)
    w=np.clip((chinz-az)/(.10*H),0,1)[:,None,None]
    w=w*w*(3-2*w)
    smooth=ndi.gaussian_filter(atlas.astype(np.float32),(3.2,1.2,0))
    atlas=np.uint8(np.clip(atlas*(1-w)+smooth*w,0,255))
    row=int(np.argmin(abs(az-chinz)))
    a=atlas[max(0,row-12):row].astype(float)
    b=atlas[row:min(TH,row+12)].astype(float)
    diff=float(np.linalg.norm(a.mean((0,1))-b.mean((0,1)))) if len(a) and len(b) else None
    (O/"P564_skin_continuity.json").write_text(json.dumps({"one_uv_atlas":True,"source_views":list(skin_reference),"flat_neck_fill_removed":True,"chin_band_rgb_mean_delta":diff,"visual_approval":False},indent=2))
Image.fromarray(atlas).save(O/"P516_skin_atlas.png")''')
save("p562_head.py",s)

# Existing hair rig partitions and animates the mesh, but must not
# smooth/decimate the newly modeled individual ribbon sections away.
s=(ROOT/"p527_motion.py").read_text()
s=change(s,'m.ratio=min(1.,300000/max(1,len(ob.data.polygons)))','m.ratio=1. if audit.get("temporary_stock_deleted") else min(1.,300000/max(1,len(ob.data.polygons)))')
s=change(s,'p,zone_gate,zone_report=hair_finish(p,f,mi,materials,hp,H,cfg.get("semantic_preserve_regions"))',
'''if audit.get("temporary_stock_deleted"):
    zone_gate=np.ones(len(p),np.float32)
    zone_report={"method":"preserve explicit P564 bundle geometry","geometry_modified":False}
else:
    p,zone_gate,zone_report=hair_finish(p,f,mi,materials,hp,H,cfg.get("semantic_preserve_regions"))''')
s=change(s,'bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=0.000002*H)','if not audit.get("temporary_stock_deleted"):bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=0.000002*H)')
s=change(s,'norm=motion_normals(norm,f)','norm=norm if audit.get("temporary_stock_deleted") else motion_normals(norm,f)')
save("p527_motion.py",s)
print("P564_SKIN_AND_MOTION_READY",flush=True)
