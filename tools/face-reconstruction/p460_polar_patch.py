"""P460 controlled polar-view ablation, same 4K recognition/registration.
Apply only in the P460 workflow; the baseline files remain unchanged.
"""
from pathlib import Path
import py_compile
D=Path("tools/face-reconstruction")
def edit(name,changes):
    p=D/name;s=p.read_text()
    for a,b in changes:
        assert s.count(a)==1,(name,a,s.count(a))
        s=s.replace(a,b,1)
    p.write_text(s);py_compile.compile(str(p),doraise=True)
edit("p455_adaptive_volume.py",[
('    config=config or {};feedback=feedback or {}','''    config=config or {};feedback=feedback or {}
    mode=config.get("polar_mode","legacy")
    weights={"legacy":(1.,1.),"full6":(1.,1.),"no_bottom":(1.,0.),"polar_aux":(.30,.10)}[mode]
    active={n:1. for n in ("front","left90","right90","back","top","underside")}
    active["top"],active["underside"]=weights'''),
('    hp=[];fp=[]\n    for a,b in (("front","back"),("left90","right90"),("top","underside")):\n        hp.append(np.maximum(lookup(a,fields[a]),lookup(b,fields[b])))\n        fp.append(np.maximum(lookup(a,fullfields[a]),lookup(b,fullfields[b])))',
'''    hp=[];fp=[]
    for a,b in (("front","back"),("left90","right90")):
        hp.append(np.maximum(lookup(a,fields[a]),lookup(b,fields[b])))
        fp.append(np.maximum(lookup(a,fullfields[a]),lookup(b,fullfields[b])))
    if mode=="legacy":
        hp.append(np.maximum(lookup("top",fields["top"]),lookup("underside",fields["underside"])))
        fp.append(np.maximum(lookup("top",fullfields["top"]),lookup("underside",fullfields["underside"])))
    else:
        # No underside evidence can create volume in no_bottom. In aux,
        # polar evidence contributes bounded support, never an independent
        # full-strength generator or a hard clipping plane.
        ph=lookup("top",fields["top"]);pf=lookup("top",fullfields["top"])
        if weights[1]>0:
            bh=lookup("underside",fields["underside"]);bf=lookup("underside",fullfields["underside"])
            if mode=="full6":ph=np.maximum(ph,bh);pf=np.maximum(pf,bf)
            else:
                ph=np.maximum(ph,ph+weights[1]*np.clip(bh-ph,0,.035*H))
                pf=np.maximum(pf,pf+weights[1]*np.clip(bf-pf,0,.035*H))
            del bh,bf
        if mode=="polar_aux":
            horizontal=np.minimum(hp[0],hp[1])
            hp.append(horizontal+weights[0]*np.clip(ph-horizontal,-.025*H,.025*H))
            full_horizontal=np.minimum(fp[0],fp[1])
            fp.append(full_horizontal+weights[0]*np.clip(pf-full_horizontal,-.025*H,.025*H))
        else:hp.append(ph);fp.append(pf)
        del ph,pf'''),
('    del grid,q,hp,fp,hair,outer',
'''    if mode!="legacy":
        # Fit the upper scalp envelope from the actual bald head, not an
        # arbitrary bounding cube. The soft ellipsoid cap acts only on the
        # upper cranium; low braids, bun and free locks are not forced onto it.
        crown=head[head[:,2]>z0+.60*H]
        assert len(crown)>30
        a0=np.quantile(crown,.015,axis=0);a1=np.quantile(crown,.985,axis=0)
        center=(a0+a1)/2
        center[2]=z0+.70*H
        radii=np.maximum((a1-a0)/2,.08*H)
        radii[2]=max(.12*H,float(head[:,2].max()-center[2]))
        # Quantile fit rescale horizontal axes using actual crown surface.
        r=np.sqrt(np.sum(((crown-center)/radii)**2,axis=1))
        radii*=max(1.,float(np.quantile(r,.90)))
        # Estimate allowance from the source silhouette measurements; cap
        # excessive box corners but allow actual hairstyle thickness.
        allowance=[]
        for n in ("front","left90","right90","back","top"):
            v,d,m,rgb,pol=sources[n]
            yy,xx=np.where(smooth[n])
            if len(xx)<3:continue
            if pol:
                allowance.append(max(0.,(xx.max()-xx.min())/(2*v["sx"])-radii[0]))
            else:
                ax=int(np.argmax(abs(v["axis"][:2])))
                allowance.append(max(0.,(xx.max()-xx.min())/(2*v["h"])-radii[ax]))
        pad=float(np.clip(np.median(allowance) if allowance else .035*H,.025*H,.095*H))
        cap_r=radii+pad
        ell=(1.-np.sqrt(np.sum(((q-center)/cap_r)**2,axis=1))).reshape(tuple(dims))*float(min(cap_r))
        blend=np.clip((grid[...,2]-(z0+.73*H))/(.15*H),0,1)
        field=(1-blend)*field+blend*np.minimum(field,ell)
        A["p460_scalp_envelope"]={"mode":mode,"center":center.tolist(),"radii":radii.tolist(),"source_allowance":pad,"upper_cranium_only":True}
        del ell,blend
    del grid,q,hp,fp,hair,outer'''),
('        if sl and counts[i]>=8 and max(x.stop-x.start for x in sl)>=8:keep[i]=True','        if mode=="legacy" and sl and counts[i]>=8 and max(x.stop-x.start for x in sl)>=8:keep[i]=True'),
('    positive=np.zeros(len(ff));facing=np.zeros(len(ff))','    positive=np.zeros(len(ff));facing=np.zeros(len(ff));votes=np.zeros(len(ff),int);horizontal_votes=np.zeros(len(ff),int)'),
('        positive+=w*sample(v,smooth[n],centers,pol);facing+=w','''        evidence=sample(v,smooth[n],centers,pol)
        positive+=active[n]*w*evidence;facing+=active[n]*w
        if active[n]>.2:votes+=evidence>.55
        if not pol:horizontal_votes+=evidence>.55'''),
('    # Suppress long flat artifacts whose outward-facing source is absent.','''    if mode!="legacy":
        # A polar-only candidate is never enough. Protect face and neck by
        # requiring stronger horizontal confirmation below the local roots.
        accepted &= (votes>=2)&(horizontal_votes>=1)
        lower=centers[:,2]<rz-.025*H
        accepted &= ~lower | (horizontal_votes>=2)
        accepted &= ~((dist<.009*H)&lower&(confidence<.65))
    # Suppress long flat artifacts whose outward-facing source is absent.'''),
('    removed_faces=int(drop.sum());ff=ff[~drop]','''    if mode!="legacy":drop|=(size[labels_f]<max(32,int(len(ff)*.0012)))&(mean[labels_f]<.68)
    removed_faces=int(drop.sum());ff=ff[~drop]'''),
('        valid=sample(v,m,centers,pol)>.5;sc=normals@d+2*valid','''        valid=sample(v,m,centers,pol)>.5;sc=normals@d+2*valid
        if mode!="legacy":
            sc-=2*(1-active[n])
            if active[n]==0:sc[:]=-1000'''),
('    save();print("P453_CONTOUR",','    A["p454_contour"]["polar_mode"]=mode;A["p454_contour"]["polar_weights"]=weights;A["p454_contour"]["scalp_constraint"]=mode!="legacy"\n    save();print("P453_CONTOUR",')
])
# Keep free-lock generation from interpreting polar sources as independent
# geometry. Original helper already builds only horizontal free meshes;
# raise its perpendicular support and component quality for experimental modes.
edit("p455_mesh_rebuild.py",[
('            good=valid[F].all(axis=1)&(edge<.045*H)&((votes>0)|attached[F].any(axis=1))','''            good=valid[F].all(axis=1)&(edge<.045*H)&((votes>0)|attached[F].any(axis=1))
            if config.get("polar_mode","legacy")!="legacy":
                good &= (votes>0)&(edge<.035*H)''')
])
edit("p455_regression.py",[
('    def measure(tag):','''    # Bare-head projection identifies false-positive hair on protected skin.
    skin_masks={}
    face_mats={o:list(o.data.materials) for o in faces}
    try:
        for o,ms in face_mats.items():
            for i in range(len(ms)):o.data.materials[i]=white
        scene.view_settings.exposure=0
        for n in order:skin_masks[n]=np.asarray(render(n,"p460_skin",faces,"MATERIAL")).mean(axis=2)>170
    finally:
        for o,ms in face_mats.items():
            for i,m in enumerate(ms):o.data.materials[i]=m
        scene.view_settings.exposure=-.35
    def measure(tag):'''),
('                details[n]={"iou":scores[n],"missing_pixels":int(miss.sum()),"extra_pixels":int(extra.sum()),"missing_regions":regions(miss),"extra_regions":regions(extra)}','''                protected=skin_masks[n]&~ndi.binary_dilation(tar,iterations=3)
                details[n]={"iou":scores[n],"missing_pixels":int(miss.sum()),"extra_pixels":int(extra.sum()),"unexpected_on_skin":int((got&protected).sum()),"missing_regions":regions(miss),"extra_regions":regions(extra)}'''),
('    def objective(scores):return .7*np.mean(list(scores.values()))+.3*min(scores.values())','''    def objective(scores):
        return float((sum(scores[n] for n in order[:4])+.6*scores["top"]+.25*scores["underside"])/4.85)
    def noise(detail):return sum(detail[n]["unexpected_on_skin"] for n in order)
    def board(tag,detail):
        pics=[(render(n,"p460_"+tag,faces+parts),n+" "+tag+" IoU "+str(round(100*detail[n]["iou"],1))) for n in order]
        montage(pics,"p460_"+tag+"_review.jpg",cols=3,cell=640)'''),
('    best=base;best_detail=detail','    best=base;best_detail=detail;board("legacy",detail)'),
('    for iteration in range(4):\n        if min(best.values())>=.95 or time.monotonic()-start>900:break\n        missing=sum(v["missing_pixels"] for v in best_detail.values());extra=sum(v["extra_pixels"] for v in best_detail.values())\n        ranked=["missing","extra","balanced","fine"] if missing>=extra else ["extra","missing","balanced","fine"]\n        mode=next((n for n in ranked if n not in strategies),None)\n        if mode is None:break\n        strategies.add(mode)\n        configs={\n          "missing":{"expand":.026,"shrink":.004,"base_thickness":.010,"support":.32,"field_smooth":1.0,"strip_width":.23,"outer_slack":.006,"root_shift":-.015},\n          "extra":{"expand":.005,"shrink":.032,"base_thickness":.001,"support":.48,"field_smooth":1.45,"strip_width":.16,"outer_slack":0.,"root_shift":.012},\n          "balanced":{"expand":.015,"shrink":.019,"base_thickness":.005,"support":.37,"field_smooth":1.18,"strip_width":.20,"outer_slack":.003,"root_shift":0.},\n          "fine":{"expand":.012,"shrink":.012,"base_thickness":.003,"support":.35,"field_smooth":.8,"strip_width":.25,"outer_slack":.002,"root_shift":-.006}\n        }\n        cfg=configs[mode]',
'''    for iteration,mode in enumerate(("full6","no_bottom","polar_aux")):
        # Identical geometry parameters and no error feedback between arms.
        # Isolate polar weighting from the shared new cleanup/scalp constraints.
        cfg={"polar_mode":mode,"base_thickness":.004,"support":.44,"field_smooth":1.8,"fairing":.48,"strip_width":.18}'''),
('            rebuild(cfg,feedback(masks))','            rebuild(cfg,{})'),
('            accepted=bool(objective(scores)>objective(best)+.0003 and all(scores[n]>=best[n]-.012 for n in order) and cost_ok and geom_ok)','''            board(mode,cd)
            # Noise improvement is required; avoid hollowing the hairstyle
            # just to remove artifacts. Below-view IoU is a diagnostic, not
            # a primary selection driver, but remains visible in all reports.
            noise_ok=noise(cd)<noise(best_detail) and all(scores[n]>=base[n]-.05 for n in order[:5])
            accepted=bool(noise_ok and objective(scores)>=objective(best)-.015 and cost_ok and geom_ok)'''),
('            trials.append({"iteration":iteration+1,"strategy":mode,"parameters":cfg,"scores":scores,"accepted":accepted,"cleanup":repairs,"geometry":cg,"cost_ok":bool(cost_ok),"geometry_ok":bool(geom_ok),"regions":cd})','''            trials.append({"iteration":iteration+1,"strategy":mode,"parameters":cfg,"scores":scores,"accepted":accepted,"cleanup":repairs,"geometry":cg,"cost_ok":bool(cost_ok),"geometry_ok":bool(geom_ok),"regions":cd,"unexpected_on_skin":noise(cd),"baseline_unexpected_on_skin":noise(detail),"scalp_envelope":copy.deepcopy(A.get("p460_scalp_envelope"))})'''),
('    assert parts\n    rootfile.write_bytes(selected_root)','''    assert parts
    A["p460_selected_mode"]=selected_contour.get("polar_mode","legacy")
    A["p460_baseline_unexpected_on_skin"]=noise(detail)
    A["p460_selected_unexpected_on_skin"]=noise(best_detail)
    rootfile.write_bytes(selected_root)''')
])
# The guide generator also respects the selected polar source policy.
# It must not reintroduce bottom-only shards after the ablation.
edit("p459_guided_hair.py",[
('    for n in ORDER:\n        v,d,m,rgb,pol=sources[n];label=LABEL[n]','''    selected_mode=A.get("p460_selected_mode","legacy")
    for n in ORDER:
        if n=="underside" or (n=="top" and selected_mode=="polar_aux"):
            report["views"][n]={"candidate_meshes":0,"centerline_samples":0,"rejected_paths":0,"diagnostic_only":True};write();continue
        v,d,m,rgb,pol=sources[n];label=LABEL[n]'''),
('            if sn==n:continue','            if sn==n or sn=="underside" or (sn=="top" and A.get("p460_selected_mode")=="polar_aux"):continue'),
('                    good[i]=safe(q) and supports(n,d,q)[0]>=1','                    good[i]=safe(q) and supports(n,d,q)[0]>=2')
])
print("P460: controlled six-view / no-bottom / polar-aux arms installed")
