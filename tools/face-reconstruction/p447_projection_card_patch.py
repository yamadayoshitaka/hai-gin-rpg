"""P447: restrained source-sized hair cards, direct image UV, local ear texture repair.
Applied to the checked-out P444 trial, before actual Blender runs."""
from pathlib import Path
import py_compile

D=Path("tools/face-reconstruction")
def change(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b,1)

p=D/"p444_groom.py"
s=p.read_text()
for a,b in [
    ('((0,.008*H),(1,.034*H))','((0,.004*H),(1,.014*H))'),
    ('np.clip(thick_at(i,t)*.84,.018*H,.115*H)','np.clip(thick_at(i,t)*.30,.009*H,.026*H)'),
    ('float(np.clip(.32*observed if observed else rd[i],.0016*H,min(.044*H,max(.003*H,rw[i]*.9))))','float(np.clip(.14*observed if observed else rd[i]*.50,.0009*H,min(.013*H,max(.0016*H,rw[i]*.36))))'),
    ('ey*max(rd[i],thick*.7)*(1-u*u)','ey*min(max(rd[i]*.55,thick*.7),.012*H)*(1-u*u)'),
    ('for j in ((-.48,0,.48) if kind=="fringe" else (-.27,.27)):','for j in (0.,):'),
    ('width*(.60 if kind=="fringe" else .74),np.maximum(width*.24,.0011*H)','width,np.maximum(width*.10,.0009*H)'),
    ('for j in (-.34,.34):','for j in (0.,):'),
    ('width*.72,np.maximum(width*.22,.001*H)','width,np.maximum(width*.10,.0009*H)'),
    ('shell(a,b,.040*H)','shell(a,b,.016*H)'),
    ('(.018+.012*np.sin(math.pi*t))*H','(.004+.003*np.sin(math.pi*t))*H'),
    ('shell(a,b,.052*H)','shell(a,b,.021*H)'),
    ('(.028*H)*(a*math.cos(phase)+b*math.sin(phase))','(.010*H)*(a*math.cos(phase)+b*math.sin(phase))'),
    ('sweep(data,pts,.038*taper,.028*taper,radial=True)','card(data,pts,.024*taper,.008*taper,radial=True)'),
    ('sweep(data,pts,(.017+.015*np.sin(math.pi*t))*H,(.018+.010*np.sin(math.pi*t))*H,radial=True)','card(data,pts,(.012+.010*np.sin(math.pi*t))*H,(.004+.003*np.sin(math.pi*t))*H,radial=True)'),
    ('"revision":"P444"','"revision":"P447"'),
]:
    s=change(s,a,b)
p.write_text(s)

p=D/"p444_projector.py"
s=p.read_text()
marker="    def finish(self,parts,O,A):"
assert s.count(marker)==1
s=s[:s.index(marker)]+'''    def finish(self,parts,O,A):
        # Use the calibrated image itself as texture, rather than the
        # earlier low-detail per-face color interpolation. A single owner
        # per polygon; retain the existing fiber UV on unsupported surfaces.
        materials=[]
        for name,v,d,m,rgb,polar in self.sources:
            path=O/("p447_projection_"+name+".png")
            Image.fromarray(np.uint8(np.clip(rgb*255,0,255))).save(path)
            im=bpy.data.images.load(str(path.resolve()));im.pack()
            mat=bpy.data.materials.new("P447 direct source "+name)
            mat.use_nodes=True
            bs=mat.node_tree.nodes.get("Principled BSDF")
            bs.inputs["Roughness"].default_value=.48
            node=mat.node_tree.nodes.new("ShaderNodeTexImage");node.image=im
            node.extension="EXTEND";mat.node_tree.nodes.active=node
            mat.node_tree.links.new(node.outputs["Color"],bs.inputs["Base Color"])
            materials.append(mat)
        for ob in parts:
            name=ob.name.removeprefix("Character_hair_")
            if name=="ribbon":continue
            me=ob.data;me.update()
            p=np.array([tuple(ob.matrix_world@v.co) for v in me.vertices])
            centers=np.array([tuple(ob.matrix_world@f.center) for f in me.polygons])
            normals=unit_rows(np.array([tuple(ob.matrix_world.to_3x3()@f.normal) for f in me.polygons]))
            best=np.full(len(me.polygons),-1e9);owner=np.zeros(len(me.polygons),np.int32)
            uvs=[]
            for j,(n,v,d,m,rgb,pol) in enumerate(self.sources):
                def project(q):
                    if pol:
                        return v["cx"]+v["sx"]*q[:,0],v["cy"]-v["sign"]*v["sy"]*q[:,1]
                    return v["cx"]+v["h"]*(q@v["axis"]),v["top"]+v["h"]*(1-q[:,2])
                x,y=project(centers)
                valid=ndi.map_coordinates(m,[y,x],order=1,mode="constant",cval=0)
                facing=normals@d
                score=facing+.18*valid
                take=(valid>.65)&(facing>.15)&(score>best)
                best[take]=score[take];owner[take]=j+1
                x,y=project(p);h,w=m.shape
                uvs.append(np.column_stack(((x+.5)/w,1-(y+.5)/h)))
                me.materials.append(materials[j])
            uv=me.uv_layers.active
            assert uv is not None
            for f in me.polygons:
                j=int(owner[f.index])
                if j==0:continue
                f.material_index=j
                for li in f.loop_indices:
                    uv.data[li].uv=uvs[j-1][me.loops[li].vertex_index]
            uv.active_render=True;me.update()
            A["parts"][name]["p447_direct_uv_faces"]=int((owner>0).sum())
            A["parts"][name]["p447_hidden_fiber_faces"]=int((owner==0).sum())
        A["p447_direct_uv"]={"six_calibrated_source_images":len(materials),"tiny_face_atlas_removed":True,"hidden_surfaces_use_existing_fiber_uv":True,"geometry_quality_verified":False}
'''
p.write_text(s)

p=D/"p438_face_surface.py"
s=p.read_text()
s=change(s,'observed=np.zeros((W,W),bool)','observed=np.zeros((W,W),bool);ear_weight=np.zeros((W,W),np.float32)')
s=change(s,'    for t in m.loop_triangles:', '''    # Prefer actual anatomical ear vertex groups. No arbitrary whitened
    # image region is accepted as an ear without a spatial constraint.
    ear=np.zeros(len(verts),np.float32)
    for vg in skin.vertex_groups:
        if "ear" in vg.name.lower():
            for v in m.vertices:
                for g in v.groups:
                    if g.group==vg.index:ear[v.index]=max(ear[v.index],g.weight)
    for t in m.loop_triangles:''')
s=change(s,'covered[pt[:,1],pt[:,0]]=True;observed[pt[hit,1],pt[hit,0]]=True','''covered[pt[:,1],pt[:,0]]=True;observed[pt[hit,1],pt[hit,0]]=True
        local=w@ear[ii]
        ear_weight[pt[hit,1],pt[hit,0]]=np.maximum(ear_weight[pt[hit,1],pt[hit,0]],local[hit])''')
s=change(s,'    # Before/candidate clay render diagnoses geometry or normal artifacts','''    # P447: if whole-face reprojection was rejected, preserve the old
    # texture and repair only observed, anomalously pale ear-group texels.
    # Use the original UV layout; do not recolor independent eyes/lips.
    repair={"status":"not_needed_global_candidate_selected" if accepted else "not_applied","texels":0}
    if not accepted and ear_weight.max()>.1:
        originals=[]
        for mat in old:
            bs=next((n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED"),None) if mat.use_nodes else None
            links=list(bs.inputs["Base Color"].links) if bs else []
            node=links[0].from_node if links else None
            originals.append(node.image if node and node.type=="TEX_IMAGE" else None)
        if originals and originals[0] is not None and all(x==originals[0] for x in originals):
            original=originals[0]
            ow,oh=original.size
            raw=np.empty(ow*oh*4,np.float32);original.pixels.foreach_get(raw)
            rgb=raw.reshape(oh,ow,4)[::-1,:,:3]
            # Blender image pixels are scene-linear; encode an sRGB PNG.
            rgb=np.clip(rgb,0,1)
            if original.colorspace_settings.name=="sRGB":
                rgb=np.where(rgb<=.0031308,12.92*rgb,1.055*np.power(rgb,1/2.4)-.055)
            base=np.asarray(Image.fromarray(np.uint8(np.clip(rgb*255,0,255))).resize((W,W),Image.Resampling.LANCZOS),dtype=np.float32)
            delta=base.mean(axis=2)-atlas.mean(axis=2)
            region=(ear_weight>.1)&observed&(delta>18)&(base.mean(axis=2)>190)
            if region.any():
                alpha=ndi.gaussian_filter(np.clip(ear_weight,0,1)*region,1.5)*observed
                patched=base*(1-alpha[:,:,None])+atlas*alpha[:,:,None]
                repaired=O/"p447_ear_local_texture.png"
                Image.fromarray(np.uint8(np.clip(patched,0,255))).save(repaired)
                ri=bpy.data.images.load(str(repaired.resolve()));ri.pack()
                for i,mat in enumerate(old):
                    q=mat.copy();q.name="P447 localized ear "+mat.name
                    nodes=q.node_tree.nodes;bs=next(n for n in nodes if n.type=="BSDF_PRINCIPLED")
                    node=nodes.new("ShaderNodeTexImage");node.image=ri;nodes.active=node
                    q.node_tree.links.new(node.outputs["Color"],bs.inputs["Base Color"])
                    m.materials[i]=q
                metrics["ear_local_candidate"]=render_set("ear_local")
                repair={"status":"local_candidate_applied_review_required","texels":int(region.sum()),"mean_source_luma_error_before":float(np.mean(abs(delta[region]))),"mean_source_luma_error_after":float(np.mean(abs(patched.mean(axis=2)[region]-atlas.mean(axis=2)[region])))}
            else:repair["status"]="no_observed_abnormally_pale_ear_texels"
        else:repair["status"]="original_base_color_not_single_direct_image"
    elif not accepted:repair["status"]="ear_vertex_groups_unavailable"
    A["p447_ear_texture"]=repair
    print("P447_EAR_TEXTURE="+json.dumps(repair),flush=True)
    # Before/candidate clay render diagnoses geometry or normal artifacts''')
p.write_text(s)
for f in (D/"p444_groom.py",D/"p444_projector.py",D/"p438_face_surface.py"):
    py_compile.compile(str(f),doraise=True)
print("P447 source-sized curved cards, direct source UV and local ear texture candidate installed")
