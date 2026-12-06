"""P390: continuous exported skin, smooth high-resolution iris, spherical blink fit.
All mesh generation and changes run inside Blender. Inferred details remain unapproved."""
import bpy, math,json
import numpy as np
from PIL import Image
from mathutils import Vector
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
def eyes(headV,lm3,lm,h,upperL,lowerL,upperR,lowerR,N,O,material):
    result={};records={}
    source=np.asarray(Image.open(N/"bald_front.png").convert("RGB"),float)/255.
    for side,up,dn,ir in (("L",upperL,lowerL,468),("R",upperR,lowerR,473)):
        old=bpy.data.objects.get("Character_eye_"+side)
        assert old is not None,"missing old globe"
        center=np.array(old.location);radius=float(max(v.co.length for v in old.data.vertices))
        assert radius>0
        lid=lm3[up+dn];corners=lm3[[up[0],up[-1]]]
        # Keep scleral surface tangent to the observed lid aperture. Negative Y is forward.
        depths=lid[:,1]+np.sqrt(np.maximum(radius**2-(lid[:,0]-center[0])**2-(lid[:,2]-center[2])**2,0))
        desired=float(np.quantile(depths,.35)-radius*.025)
        before=float(center[1]);center[1]=min(before, max(before-radius*.40,desired))
        iris_radius=float(np.clip(np.mean(np.linalg.norm(lm[ir+1:ir+5,:2]-lm[ir,:2],axis=1))/h,radius*.20,radius*.48))
        # Sample the source iris ring hue, not the pupil or white sclera.
        ix,iy=lm[ir,:2];rr=max(1.2,iris_radius*h)
        yy,xx=np.indices(source.shape[:2]);r=np.hypot(xx-ix,yy-iy);sel=(r>rr*.45)&(r<rr*.95)
        rgb=source[sel];base=np.median(rgb,axis=0) if len(rgb)>=4 else np.array([.27,.39,.40])
        base=np.clip(base,.12,.65)
        # Smooth synthetic radial microtexture informed by original hue.
        # High texture pixel count is not native captured iris detail.
        size=1024;yy,xx=np.mgrid[0:size,0:size];x=(xx+.5-size/2)/(size/2);z=(yy+.5-size/2)/(size/2)
        rr=np.hypot(x,z);a=np.arctan2(z,x);q=rr/(iris_radius/radius)
        rng=np.random.default_rng(390)
        noise=ndi.gaussian_filter(rng.normal(0,1,(size,size)),.85)
        pattern=.92+.12*np.sin(91*a+9*q)+.08*np.sin(147*a-13*q)+.04*noise
        iris=np.clip(base[None,None,:]*pattern[:,:,None],0,1)
        lim=np.clip((q-.78)/.22,0,1);iris*=1-.50*lim[:,:,None]
        pupil=np.clip((q-.34)/.06,0,1);iris=iris*pupil[:,:,None]+np.array([.025,.027,.029])*(1-pupil[:,:,None])
        sclera=np.array([.88,.84,.81]);alpha=np.clip((1.02-q)/.045,0,1)
        tex=np.clip(iris*alpha[:,:,None]+sclera*(1-alpha[:,:,None]),0,1)
        path=O/("iris_"+side+"_1024.png");Image.fromarray(np.uint8(tex*255)).save(path)
        bpy.data.objects.remove(old,do_unlink=True)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=96,ring_count=64,radius=radius,location=tuple(center))
        ob=bpy.context.object;ob.name="Character_eye_"+side
        mat=material("P390 eye UV "+side,(.72,.72,.70));plain=material("P390 sclera "+side,(.72,.68,.64))
        bs=mat.node_tree.nodes.get("Principled BSDF");bs.inputs["Roughness"].default_value=.28
        tx=mat.node_tree.nodes.new("ShaderNodeTexImage");tx.image=bpy.data.images.load(str(path.resolve()));tx.image.pack();tx.interpolation="Linear"
        mat.node_tree.links.new(tx.outputs["Color"],bs.inputs["Base Color"]);mat.node_tree.nodes.active=tx
        ob.data.materials.append(mat);ob.data.materials.append(plain)
        uv=ob.data.uv_layers.active
        for p in ob.data.polygons:
            p.use_smooth=True;p.material_index=0 if p.center.y<0 else 1
            for li in p.loop_indices:
                v=ob.data.vertices[ob.data.loops[li].vertex_index].co
                uv.data[li].uv=(.5+.5*v.x/radius,.5+.5*v.z/radius)
        result[side]=(center,radius);records[side]={"old_depth":before,"new_depth":float(center[1]),"forward_shift":before-float(center[1]),"radius":radius,"iris_radius":iris_radius,"source_iris_color":base.tolist(),"texture_size":size,"inferred_texture":True}
    (O/"p390_eye_geometry.json").write_text(json.dumps(records,indent=2))
    return result
def blink(headV,lm3,upper,lower,globe):
    center,radius=globe
    u=lm3[upper].copy();l=lm3[lower].copy();mid=.28*u+.72*l
    # A closure arc over the front globe, with anchored eye corners.
    for i in range(1,len(mid)-1):
        x,z=mid[i,[0,2]];dy=math.sqrt(max(0,radius**2-(x-center[0])**2-(z-center[2])**2))
        mid[i,1]=min(mid[i,1],center[1]-dy-.0015)
    pts=np.concatenate((u,l));delta=np.concatenate((mid-u,mid-l))
    ds,ix=cKDTree(pts).query(headV,k=4);w=np.exp(-.5*(ds/.011)**2)
    d=np.sum(delta[ix]*w[:,:,None],axis=1)/np.maximum(w.sum(axis=1),.22)[:,None]
    return d
def smooth_morph(headV,headF,d,protected,seam):
    # Topology-aware bounded displacement smoothing, not smoothing the neutral likeness.
    a=[];b=[]
    for f in headF:
        for i,v in enumerate(f):
            t=f[(i+1)%len(f)];a.extend([v,t]);b.extend([t,v])
    a=np.asarray(a);b=np.asarray(b);deg=np.maximum(1,np.bincount(a,minlength=len(d)))[:,None]
    out=d.copy();keep=np.zeros(len(d),bool);keep[np.asarray(protected,int)]=True
    for _ in range(3):
        mean=np.zeros_like(out);np.add.at(mean,a,out[b]);mean/=deg
        out[~keep]=.68*out[~keep]+.32*mean[~keep]
    w=np.clip((headV[:,2]-seam)/.10,0,1);w=w*w*(3-2*w)
    return out*w[:,None]
def weld_skin(pieces,neck,morphs,mesh,O):
    # Reassemble independently fitted regions on one shared render topology.
    # Preserve UV loops/materials and the morph vector on each original vertex.
    verts=[];faces=[];uvs=[];mats=[];material_list=[];index={};groups={};morphdata={n:[] for n in morphs}
    for name,ob in [(n,p[0]) for n,p in pieces.items()]+[("neck",neck)]:
        uv=ob.data.uv_layers.active
        mapping={};ids=[]
        for v in ob.data.vertices:
            world=ob.matrix_world@v.co;key=tuple(round(float(x),6) for x in world)
            if key not in index:
                index[key]=len(verts);verts.append(tuple(world))
                for n in morphs:
                    kb=ob.data.shape_keys.key_blocks.get(n) if ob.data.shape_keys else None
                    p=ob.matrix_world@kb.data[v.index].co if kb else world
                    morphdata[n].append(tuple(p))
            mapping[v.index]=index[key];ids.append(index[key])
        groups[name]=sorted(set(ids))
        for p in ob.data.polygons:
            face=tuple(mapping[i] for i in p.vertices)
            if len(set(face))<3:continue
            faces.append(face);uvs.append([tuple(uv.data[i].uv) for i in p.loop_indices] if uv else [(0.,0.)]*len(face))
            m=ob.data.materials[p.material_index]
            if m not in material_list:material_list.append(m)
            mats.append(material_list.index(m))
    ob=mesh("Character_skin_continuous",verts,faces)
    for m in material_list:ob.data.materials.append(m)
    uv=ob.data.uv_layers.new(name="Skin UV")
    for p,uvface,mi in zip(ob.data.polygons,uvs,mats):
        p.material_index=mi
        for li,xy in zip(p.loop_indices,uvface):uv.data[li].uv=xy
        # Flat shade underside only; avoid fan normals bleeding onto neck side.
        p.use_smooth=not all(verts[i][2]<.012 for i in p.vertices)
    for name,ids in groups.items():
        vg=ob.vertex_groups.new(name="region_"+name);vg.add(ids,1.0,"REPLACE")
    ob.shape_key_add(name="Basis")
    for n,pts in morphdata.items():
        kb=ob.shape_key_add(name=n)
        for v,p in zip(kb.data,pts):v.co=Vector(p)
    # Mark cap rim sharp (also exported normals at this intentional border).
    ob.data.update()
    for e in ob.data.edges:
        if all(verts[i][2]<.012 for i in e.vertices):e.use_edge_sharp=True
    old_count=sum(len(p[0].data.vertices) for p in pieces.values())+len(neck.data.vertices)
    for o in [p[0] for p in pieces.values()]+[neck]:bpy.data.objects.remove(o,do_unlink=True)
    rec={"vertices_before":old_count,"vertices_after":len(verts),"merged":old_count-len(verts),"regions":{k:len(v) for k,v in groups.items()},"continuous_skin":True,"morphs_preserved":list(morphs),"visual_seams_verified":False}
    (O/"p390_skin_weld.json").write_text(json.dumps(rec,indent=2))
    return rec
