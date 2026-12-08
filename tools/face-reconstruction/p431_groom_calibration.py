"""P431: reuse the verified head/face checkpoint and register hair in its coordinate system.
All existing release and collision thresholds stay unchanged. Review-only."""
from pathlib import Path
import py_compile
D=Path("tools/face-reconstruction")
p=D/"p417_groom_trial.py"
s=p.read_text()
def replace(old,new):
    global s
    assert s.count(old)==1,(old[:150],s.count(old))
    s=s.replace(old,new,1)
replace('    return ~background', '''    m=~background
    # Match P429 source divider handling; retain disconnected hair tips.
    bright=x.min(axis=2)>180
    h,w=m.shape
    for k in range(min(8,h//10,w//10)):
        for line,b in ((m[:,k],bright[:,k]),(m[:,-1-k],bright[:,-1-k]),(m[k,:],bright[k,:]),(m[-1-k,:],bright[-1-k,:])):
            if float(b.mean())>.65:line[:]=False
    labels,count=ndi.label(m);sizes=np.bincount(labels.ravel());sizes[0]=0
    return np.isin(labels,np.flatnonzero(sizes>=max(4,round(m.size*.000015))))''')
replace('    views={};pics=[];polar={}', '''    anatomy=json.loads(Path("work/p379/audit.json").read_text())
    assert anatomy["geometry_gate"] and anatomy["p413_source_sha256"]==source["source_sha256"]
    assert min(v["iou"] for v in anatomy["actual_render_silhouettes"].values())>=.90
    calibrated={}
    for pair in ("front_back","left90_right90"):
        rec=anatomy["p428_opposite_view_calibration"][pair]
        calibrated.update(zip(pair.split("_"),rec["calibrated_centers_px"]))
    assert set(calibrated)==set(VIEWS)
    A["p431_calibration"]={"head_source_sha256":source["source_sha256"],"head_centers_native_px":calibrated,"head_render_iou":anatomy["actual_render_silhouettes"],"checkpoint_reused":True}
    views={};pics=[];polar={}''')
replace('cx=float(np.median(q["center"][145:365]));top=float(q["top"])','cx=float(calibrated[n]);top=float(q["top"])')
# Use matched local gradients as well as intensity, to avoid bright flat matches.
replace('        target=cv2.cvtColor(attached,cv2.COLOR_RGB2GRAY).astype(np.float32)', '''        target=cv2.cvtColor(attached,cv2.COLOR_RGB2GRAY).astype(np.float32)
        def gradient(x):
            return cv2.magnitude(cv2.Sobel(x,cv2.CV_32F,1,0,ksize=3),cv2.Sobel(x,cv2.CV_32F,0,1,ksize=3))
        ggrad=gradient(gray);tgrad=gradient(target)''')
replace('t=np.pad(target,pad,mode="edge")','t=np.pad(target,pad,mode="edge");tg=np.pad(tgrad,pad,mode="edge")')
replace('            out=np.nan_to_num(out,nan=-1,posinf=-1,neginf=-1)', '''            out=np.nan_to_num(out,nan=-1,posinf=-1,neginf=-1)
            gt0=cv2.resize(ggrad[y0:y1,x0:x1],(w,hh))
            gg=cv2.matchTemplate(tg,gt0,cv2.TM_CCORR_NORMED,mask=m)
            gg=np.nan_to_num(gg,nan=-1,posinf=-1,neginf=-1)
            # Intensity still dominates; gradient reduces translation ambiguity.
            out=.85*out+.15*gg''')
# Threshold stays as original. Separate diagnostics for incompatible opaque
# isolated silhouettes; do not change quality gate or treat proxy as truth.
replace('    A["opposite_source_consistency"]=consistency', '''    A["opposite_source_consistency"]=consistency
    A["p431_reference_limit"]={"isolated_hair_pair_can_share_95_percent_projection":all(v["max_possible_min_iou_bound"]>=.95 for v in consistency.values()),"note":"Opposite opaque silhouettes must be mutually compatible. Attached visibility is a separate observation, not an isolated silhouette. No acceptance threshold changed."}
    print("P431_REGISTRATION="+json.dumps({"calibration":A["p431_calibration"],"registration":A["registration"],"opposite_source_consistency":consistency}),flush=True)''')
replace('            for _ in range(4):\n                for f,tr in trees:', '            for _ in range(8):\n                for f,tr in trees:')
replace('p=p0+delta*min(1.,.020/max(1e-8,np.linalg.norm(delta)))','p=p0+delta*min(1.,.030/max(1e-8,np.linalg.norm(delta)))')
p.write_text(s);py_compile.compile(str(p),doraise=True)
print("P431 shared head/groom registration, divider cleanup and bounded contact retry installed")
