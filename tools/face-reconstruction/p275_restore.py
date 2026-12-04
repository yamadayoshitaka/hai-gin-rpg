"""P275: reconstruct P226/P235 described process from exact P224 inputs.
Original P226/P235 source code was not accessible; this is a specification-based reimplementation.
No P271-P274 geometry or donor GLB is used."""
from pathlib import Path
import sys,json,hashlib,zipfile
import numpy as np
from scipy.ndimage import gaussian_filter,distance_transform_edt,map_coordinates
from scipy.spatial import cKDTree
root=Path("work/p275").resolve();root.mkdir(parents=True,exist_ok=True)
data=b"".join((Path("face-source-transfer/p275")/f"iris-{i}.bin").read_bytes() for i in range(9))
assert hashlib.sha256(data).hexdigest()=="c600cec7b3f84471052d87e27d9c19415fc4fa28b141486a503bbeebb21007c2"
with zipfile.ZipFile(__import__("io").BytesIO(data)) as z:
    assert z.testzip() is None;z.extractall(root)
sys.path.insert(0,str(root))
import core as c
from refs import load
from run import support
_,ss=load("iris");g=np.load(root/"iris_P224_grid.npz")["grid"]
cc=c.setup(ss);base=c.measure(g,ss,cc,True);bv=c.vals(base)
bi=np.array([x["iou"] for x in base]);br=np.array(c.rough(g));best=(1.,g,base,None);trials=[]
prot=support(g,ss,5)
for sy,sx in [(1.,1.),(2.,1.5),(3.,2.),(4.,3.)]:
    sm=g.copy()
    for k in (0,2):sm[:,:,k]=gaussian_filter(g[:,:,k],(sy,sx),mode=("nearest","wrap"))
    for strength in [.2,.4,.6,.8,1.]:
        h=g+(sm-g)*prot[:,:,None]*strength
        mm=c.measure(h,ss,cc,True);vv=c.vals(mm)
        ii=np.array([x["iou"] for x in mm]);ratio=float(np.mean(np.array(c.rough(h))/br))
        ok=bool(np.all(vv>=bv-.025) and vv.mean()>=bv.mean()-.006 and np.all(ii>=bi-.008))
        trials.append(dict(sigma=[sy,sx],strength=strength,accepted=ok,roughness_ratio=ratio,metrics=mm))
        if ok and ratio<best[0]:best=(ratio,h,mm,[sy,sx,strength])
ratio,h,metrics,params=best
m,_=c.make(h);m.merge_vertices();m.fix_normals()
v=m.vertices;norm=m.vertex_normals;acc=np.zeros((len(v),3));weight=np.zeros(len(v));usage=[]
for d in ss:
    t=d["theta"];right=np.array([np.cos(t),0,np.sin(t)]);cam=np.array([-np.sin(t),0,np.cos(t)])
    xy=np.c_[160+v@right*c.S,c.CY-v[:,1]*c.S]
    dep=v@cam;zb,ix,_=c.raster(xy,dep,m.faces,c.N,c.N)
    x,y=xy.T;px=np.clip(np.rint(x).astype(int),0,c.N-1);py=np.clip(np.rint(y).astype(int),0,c.N-1)
    good=(x>=0)&(x<c.N)&(y>=0)&(y<c.N)&(ix[py,px]>=0)&(dep>=zb[py,px]-3/c.S)
    known=(d["mask"]>0)&d["original"]&d["known"][:,None]
    good&=known[py,px]
    boundary=distance_transform_edt(known)
    w=np.maximum(norm@cam,0)**7*good*np.clip(boundary[py,px]/6,0,1)
    if abs(t)<1e-6:
        central=np.exp(-((x-160)/44)**4-((y-154)/48)**4)
        w*=1+15*central
    rgb=np.stack([map_coordinates(d["img"][:,:,k].astype(float),[y,x],order=1,mode="nearest") for k in range(3)],axis=1)
    acc+=rgb*w[:,None];weight+=w
    usage.append({"angle":int(round(np.rad2deg(t))),"weighted_vertices":int((w>0).sum()),"reference_sha256":hashlib.sha256(d["img"].tobytes()).hexdigest()})
good=weight>1e-12
assert good.any()
rgb=np.zeros_like(acc);rgb[good]=acc[good]/weight[good,None]
rgb[~good]=rgb[good][cKDTree(v[good]).query(v[~good])[1]]
# Save selected grid-derived geometry only as intermediate for Blender.
np.savez_compressed(root/"selected.npz",vertices=v,faces=m.faces,rgb=rgb,grid=h)
report={"stage":"P275_SPEC_REIMPLEMENTATION","source_archive_sha256":hashlib.sha256(data).hexdigest(),"selected_params":params,"baseline_metrics":base,"selected_metrics":metrics,"roughness_reduction_percent":100*(1-ratio),"trials":trials,"vertices":len(v),"faces":len(m.faces),"watertight_precheck":bool(m.is_watertight),"direct_color_fraction":float(good.mean()),"used_images":usage,"releaseApproved":False,"limitations":["P226/P235 exact scripts unavailable; restored P224 original core and calibrated input, reimplemented registered specifications","vertex colors retain source lighting, not UV/PBR","neutral head only; anatomical openings, independent hair and actions not yet integrated"]}
(root/"audit.json").write_text(json.dumps(report,indent=2));print(json.dumps({k:report[k] for k in ["selected_params","roughness_reduction_percent","vertices","faces","direct_color_fraction"]}),flush=True)
