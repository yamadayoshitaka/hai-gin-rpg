"""P450: patch P449 only; source alpha, depth correction, local thickness,
and debris rejection before and after assembling independent image cards."""
from pathlib import Path
import py_compile
p=Path("tools/face-reconstruction/p449_independent_planes.py")
s=p.read_text()
def replace(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a))
    s=s.replace(a,b,1)
# Clean foreground while keeping large connected locks and supported thin tips.
replace('    parts=[];records=[]','''    parts=[];records=[];cleanup={}
    def clean_mask(m,rgb,n):
        m=m.copy()
        green=(rgb[:,:,1]-np.maximum(rgb[:,:,0],rgb[:,:,2]))>.065
        m &= ~green
        lab,num=ndi.label(m,structure=np.ones((3,3),int))
        cnt=np.bincount(lab.ravel());cnt[0]=0
        keep=cnt>=max(16,int(m.size*.00009))
        keep[0]=False
        out=keep[lab]
        # Fill enclosed tiny holes only: never close the open face aperture.
        holes=ndi.binary_fill_holes(out)&~out
        hl,hn=ndi.label(holes);hc=np.bincount(hl.ravel());hc[0]=m.size
        out |= holes&(hc[hl]<=max(12,int(m.size*.00025)))
        cleanup[n]={"source_pixels":int(m.sum()),"clean_pixels":int(out.sum()),"removed_pixels":int((m&~out).sum())}
        return out
    # Do not use the cleaned mask as a substitute for original regression evidence.
    original_sources=dict(sources)
    for n,(v,d,m,rgb,pol) in list(sources.items()):
        sources[n]=(v,d,clean_mask(m,rgb,n),rgb,pol)''')
# Store true alpha, keep RGB edge bleed solely to avoid sampling halos.
replace('Image.fromarray(np.uint8(np.clip(color*255,0,255))).save(f)','''alpha=np.uint8(mask)*255
        Image.fromarray(np.dstack((np.uint8(np.clip(color*255,0,255)),alpha)),"RGBA").save(f)''')
replace('nodes.active=t;mat.node_tree.links.new(t.outputs["Color"],bs.inputs["Base Color"])','''nodes.active=t;mat.node_tree.links.new(t.outputs["Color"],bs.inputs["Base Color"])
        mat.node_tree.links.new(t.outputs["Alpha"],bs.inputs["Alpha"])
        if hasattr(mat,"blend_method"):mat.blend_method="CLIP";mat.alpha_threshold=.5
        if hasattr(mat,"surface_render_method"):mat.surface_render_method="DITHERED"''')
# Gold ornament confined to rear bow rather than entire yellow-blonde region.
replace('bow=ndi.binary_closing(blue|(gold&roi&views["back"]["mask"]),iterations=2)','''bow=ndi.binary_closing(blue|(gold&roi&ndi.binary_dilation(blue,iterations=pad)&views["back"]["mask"]),iterations=2)
    bow=clean_mask(bow,raw,"ribbon")''')
# Crown height bounded by independent upper silhouette curves, not uppermost
# intersection across unrelated full silhouettes (the P449 flat floating cap).
replace('''            levels=np.linspace(z0+.68*H,z0+1.22*H,70)
            best=np.full(len(q),z0+.72*H)
            for z in levels:
                test=q.copy();test[:,2]=z
                votes=np.zeros(len(q))
                for sn in ("front","back","left90","right90"):
                    sv,sd,sm,_,_=sources[sn];votes+=sample(sv,sm,test,False)>.35
                best[votes>=2]=z
            q[:,2]=best''','''            ceilings=[]
            for sn in ("front","back","left90","right90"):
                sv,sd,sm,_,_=sources[sn]
                cols=np.where(sm.any(axis=0))[0]
                top=np.argmax(sm[:,cols],axis=0)
                heights=1-(top-sv["top"])/sv["h"]
                heights=ndi.gaussian_filter1d(heights,2.)
                x=sv["cx"]+sv["h"]*(q@sv["axis"])
                ceilings.append(np.interp(x,cols,heights,left=z0+.70*H,right=z0+.70*H))
            q[:,2]=np.min(np.stack(ceilings),axis=0)
            q[:,2]=np.clip(q[:,2],z0+.65*H,z0+1.10*H)''')
# restrict bow to actual rear depth measured from side masks, not varying
# entire rear envelope across every row.
replace('z=q[:,2];b=row_bounds(1,z);q[:,1]=b[:,1]+.018*H','''z=q[:,2]
            center_z=1-(float(np.median(np.where(bow)[0]))-v["top"])/v["h"]
            b=row_bounds(1,np.array([center_z]))
            q[:,1]=float(b[0,1])+.012*H
            q[:,1]-=.025*H*np.clip(abs(q[:,0]-mid[0])/(.20*H),0,1)**2''')
replace('q[:,axis]=ndi.gaussian_filter(q[:,axis].reshape(U.shape),1.0).ravel()','''valid=mask[V,U].astype(float)
        dep=q[:,axis].reshape(U.shape)
        den=ndi.gaussian_filter(valid,1.4)
        avg=ndi.gaussian_filter(dep*valid,1.4)/np.maximum(den,1e-6)
        q[:,axis]=np.where(den>.05,avg,dep).ravel()
        # Reject unsupported outgrowths BEFORE clearance can push them away.
        support=np.zeros(len(q),int)
        for sn,(sv,sd,sm,srgb,spol) in sources.items():
            if sn==n or np.dot(sd,d)<-.9:continue
            support+=sample(sv,ndi.binary_dilation(sm,iterations=4),q,spol)>.35
        unsupported=(support==0)&(q[:,2]>z0+.56*H)
        if bow_card:unsupported[:]=False''')
replace('adjusted=clearance(q,d,.008 if bow_card else .005)','''adjusted=clearance(q,d,.010 if bow_card else .012)
        # Cap excessive correction: a giant jump creates a floating sheet.
        # Compare neighboring depth gradients later at quad construction.''')
replace('dominant=abs(norm[:,axis])>=.80*abs(norm[:,1-axis])','dominant=abs(norm[:,axis])>=.68*abs(norm[:,1-axis])')
replace('dominant &= (~crown)|(abs(norm[:,axis])>.65*abs(norm[:,2]))','dominant &= (~crown)|(abs(norm[:,axis])>.50*abs(norm[:,2]))')
replace('dominant=(norm[:,2]>0)&(norm[:,2]>=.80*np.maximum(abs(norm[:,0]),abs(norm[:,1])))','dominant=(norm[:,2]>0)&(norm[:,2]>=.70*np.maximum(abs(norm[:,0]),abs(norm[:,1])))')
replace('grid=mask[V,U]&dominant.reshape(U.shape)','grid=mask[V,U]&dominant.reshape(U.shape)&~unsupported.reshape(U.shape)')
replace('if votes.sum()<3:continue','if votes.sum()!=4:continue')
replace('if not mask[cy,cx]:continue','''if not mask[cy,cx]:continue
                # Eliminate stretched/folded quads and spike-like scraps.
                edges=np.linalg.norm(q[idx]-q[np.roll(idx,-1)],axis=1)
                if edges.max()>max(.038*H,5*step/(v["h"] if not pol else min(v["sx"],v["sy"]))):continue''')
replace('if len(comp)<5:continue','''if len(comp)<max(8,int(mask.sum()/(step*step)*.0015)):continue''')
replace('sol.thickness=(.0028 if bow_card else .0022)*H;sol.offset=1;sol.use_even_offset=False;sol.use_rim=True','''# A local extra layer only on crown/braid/rear, not free tips.
                thick=.0035 if bow_card else (.011 if region.startswith(("crown","rear","side_braid")) else .004)
                sol.thickness=thick*H;sol.offset=0;sol.use_even_offset=False;sol.use_rim=True
                # Evaluate the actual thickness rather than claiming gap-free.
                bpy.context.view_layer.update()''')
# use original mask for comparisons; avoid optimistic cleaned-source scores
replace('v,d,m,rgb,pol=sources[n]\n            if n=="back":m=m|bow;rgb=raw','v,d,m,rgb,pol=original_sources[n]\n            if n=="back":m=m|bow;rgb=raw')
replace('A["p449"]={"method":','A["p450_cleanup"]={"source_masks":cleanup,"alpha_png_and_shader":True,"strict_quad_mask":True,"crown_height_from_four_upper_contours":True,"local_thickness":True,"original_reference_retained":True,"actual_transparency_render_mode":"Workbench geometry clipped; RGBA material saved","quality_not_assumed":True}\n        A["p449"]={"method":')
# Rename all generated files / objects except audit contract field.
s=s.replace('p449_source_', 'p450_source_').replace('p449_"+tag','p450_"+tag').replace('p449_textured_assembly_review.jpg','p450_textured_assembly_review.jpg').replace('p449_hair_only_review.jpg','p450_hair_only_review.jpg').replace('p449_source_comparison_review.jpg','p450_source_comparison_review.jpg').replace('p449_overlap_review.jpg','p450_overlap_review.jpg')
p.write_text(s)
py_compile.compile(str(p),doraise=True)
print("P450 mesh cleanup and local thickness patch installed")
