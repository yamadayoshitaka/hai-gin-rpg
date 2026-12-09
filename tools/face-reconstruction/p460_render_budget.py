"""P460 retry: reduce repeated actual render cost without reducing input or final resolution."""
from pathlib import Path
import py_compile
D=Path("tools/face-reconstruction")
def edit(name,changes):
    p=D/name;s=p.read_text()
    for a,b in changes:
        assert s.count(a)==1,(name,a,s.count(a))
        s=s.replace(a,b,1)
    p.write_text(s);py_compile.compile(str(p),doraise=True)
# Single-sample masks are better suited to categorical overlap; FXAA
# texture review at actual 768/4096 pixels avoids multipass Workbench AA.
edit("p449_independent_planes.py",[
('        sh.color_type=mode;sh.light="FLAT" if mode=="MATERIAL" else "STUDIO"','''        sh.color_type=mode;sh.light="FLAT" if mode=="MATERIAL" else "STUDIO"
        aa=scene.display.bl_rna.properties["render_aa"]
        allowed={item.identifier for item in aa.enum_items}
        wanted="OFF" if mode=="MATERIAL" else "FXAA"
        scene.display.render_aa=wanted if wanted in allowed else "OFF"
        A["p460_render_budget"]={"mask_aa":"OFF","texture_aa":scene.display.render_aa if mode!="MATERIAL" else "FXAA requested","actual_raster_resolution_preserved":True}''')
])
# Reuse exact already measured candidate when accepted or baseline mask
# scores if rolled back; only re-render texture if the selected state
# has not been drawn. No score from a different geometry is substituted.
edit("p459_guided_hair.py",[
('    final,pics=measure(list(parts),"selected",True)\n    montage(pics,"../p459/p459_selected_review.jpg",cols=3,cell=640)','''    final=candidate if accepted else baseline
    if not accepted:
        pics=[(render(n,"p459_selected_texture",faces+list(parts)),n+" selected rollback") for n in ORDER]
    montage(pics,"../p459/p459_selected_review.jpg",cols=3,cell=640)''')
])
# Reuse P456 bare-head masks within its own trial: the head is unchanged.
# P457 still performs its own independent full 4K skin-mask measurement.
edit("p456_noise_audit.py",[
('    def measure(tag):','    skin_cache={}\n    def measure(tag):'),
('            for o in faces:\n                for i in range(len(mats[o])):o.data.materials[i]=white\n            for n in order:\n                skin[n]=np.asarray(render(n,tag+"_skinmask",faces,"MATERIAL")).mean(axis=2)>170','''            if skin_cache:
                skin=dict(skin_cache)
            else:
                for o in faces:
                    for i in range(len(mats[o])):o.data.materials[i]=white
                for n in order:
                    skin[n]=np.asarray(render(n,tag+"_skinmask",faces,"MATERIAL")).mean(axis=2)>170
                skin_cache.update(skin)''')
])
# Avoid silently reintroducing the disabled underside as a volume bound
# or as a vote for filling small holes.
edit("p455_adaptive_volume.py",[
('    for n in order:\n        v,d,m,rgb,pol=sources[n];yy,xx=np.where(smooth[n])','    for n in order:\n        if active[n]==0:continue\n        v,d,m,rgb,pol=sources[n];yy,xx=np.where(smooth[n])'),
('        votes=sum(float(sample(v,m,c[None,:],pol)[0])>.5 for v,d,m,rgb,pol in sources.values())','        votes=sum(float(sample(v,m,c[None,:],pol)[0])>.5 for n,(v,d,m,rgb,pol) in sources.items() if active[n]>.2)')
])
print("P460 retry: single-pass Workbench review, exact render reuse, no resolution reduction")
