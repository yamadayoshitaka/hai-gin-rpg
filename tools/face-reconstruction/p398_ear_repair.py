"""Local pinna repair on the actual Blender topology; no donor ear."""
import bpy,math,json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def repair_geometry(head,target,O):
    # Count intersections between non-adjacent ear triangles, never mistake
    # the normal back of a pinna or its concha for a duplicate ear.
    V=np.array([tuple(head.matrix_world@p.co) for p in head.data.vertices])
    head.data.calc_loop_triangles()
    F=np.array([tuple(t.vertices) for t in head.data.loop_triangles],int)
    C=V[F].mean(axis=1)
    lo=float(target[152,1]+.045);hi=float(target[168,1]+.065)
    limit=float(np.quantile(abs(V[:,0]),.865))
    sel=(abs(C[:,0])>limit)&(C[:,2]>lo)&(C[:,2]<hi)&(C[:,1]>-.08)
    loc=F[sel]
    assert len(loc)>40,"ear geometry ROI missing"
    face_sets=[set(row) for row in loc]
    def intersections(P):
        bt=BVHTree.FromPolygons([Vector(p) for p in P],loc.tolist(),all_triangles=True)
        return [(i,j) for i,j in bt.overlap(bt) if i<j and not face_sets[i].intersection(face_sets[j])]
    edges=np.array([tuple(x.vertices) for x in head.data.edges],int)
    a,b=np.concatenate((edges,edges[:,::-1]),axis=0).T
    deg=np.maximum(1,np.bincount(a,minlength=len(V)))[:,None]
    def avg(P):
        q=np.zeros_like(P);np.add.at(q,a,P[b]);return q/deg
    def span(P):
        return np.array([np.ptp(P[np.unique(loc[C[sel,0]*sgn>0])],axis=0) for sgn in (-1,1)])
    ref=span(V);pairs=intersections(V);initial=len(pairs);P=V.copy();trials=[]
    # The mesh has no duplicate ear object. Repair only actual intersecting
    # patches; otherwise retain anatomical outer/back ear surfaces.
    for it in range(4):
        if not pairs:break
        bad=np.unique(loc[np.array(pairs).ravel()])
        w=np.zeros(len(V));w[bad]=1.
        for _ in range(3):w=np.maximum(w,.65*avg(w[:,None])[:,0])
        w*=np.clip((abs(V[:,0])-limit+.015)/.022,0,1)
        w*=np.clip((V[:,2]-lo)/.025,0,1)*np.clip((hi-V[:,2])/.025,0,1)
        best=None
        for strength in (.30,.55,.8):
            q=P.copy()
            for _ in range(7):
                q+=strength*w[:,None]*(avg(q)-q)
            delta=q-V;ln=np.linalg.norm(delta,axis=1)
            q=V+delta*np.minimum(1,.018/np.maximum(1e-8,ln))[:,None]
            pp=intersections(q);err=float(np.max(abs(span(q)-ref)/np.maximum(ref,.015)))
            trials.append({"iteration":it+1,"strength":strength,"nonadjacent_intersections":len(pp),"extent_change":err})
            if err<=.06 and len(pp)<len(pairs) and (best is None or len(pp)<len(best[1])):best=(q,pp)
        if best is None:break
        P,pairs=best
    inv=head.matrix_world.inverted()
    for i,p in enumerate(head.data.vertices):p.co=inv@Vector(P[i])
    head.data.update()
    result={"method":"local actual Blender BVH triangle intersection regression","before":initial,"after":len(pairs),"trials":trials,"max_displacement":float(np.linalg.norm(P-V,axis=1).max()),"normal_pinna_back_preserved":True,"blind_face_deletion":False,"passed_proxy":not pairs}
    (O/"p398_ear_geometry_audit.json").write_text(json.dumps(result,indent=2))
    return result

def repair_texture(skin,views,render,montage,O):
    # Existing continuous skin UV: use only the directly facing native
    # lateral portrait in the ear ROI. The back of the pinna and concealed
    # skull are blended to adjacent skin rather than projecting a second ear.
    uv=skin.data.uv_layers.active
    assert uv,"missing skin UV"
    V=np.array([tuple(skin.matrix_world@v.co) for v in skin.data.vertices])
    skin.data.calc_loop_triangles()
    F=np.array([tuple(t.vertices) for t in skin.data.loop_triangles],int)
    tree=BVHTree.FromPolygons([Vector(v) for v in V],F.tolist(),all_triangles=True)
    mats={}
    for p in skin.data.polygons:
        mat=skin.data.materials[p.material_index]
        if mat and mat.use_nodes:
            node=next((n for n in mat.node_tree.nodes if n.type=="TEX_IMAGE" and n.image),None)
            if node is not None:mats[p.material_index]=node
    # Retain one image per source atlas, not a second overlaid material.
    groups={}
    for j,node in mats.items():groups.setdefault(node.image.name,{"image":node.image,"nodes":{},"indices":set()});groups[node.image.name]["nodes"][j]=node;groups[node.image.name]["indices"].add(j)
    before=[]
    for n,ang in (("left90",90),("right90",270)):
        before.append((render("p398_ear_before_"+n+".jpg",ang,center=(0,0,.58),zoom=.43),n+" before texture"))
    source={}
    for n,side in (("left90",1),("right90",-1)):
        vg=skin.vertex_groups.get("region_ear_"+("R" if side==1 else "L"))
        assert vg is not None,n
        ids=np.array([x.index for x in skin.data.vertices if any(g.group==vg.index for g in x.groups)],int)
        assert len(ids)>10,n
        v=views[n];q=v["q"];rgb=np.asarray(q["rgb"],float)/255.
        aa=math.radians(v["a"]);ax=np.array([math.cos(aa),math.sin(aa),0.]);dr=np.array([math.sin(aa),-math.cos(aa),0.])
        proj=np.column_stack((V[ids]@ax,V[ids,2]))
        lo=proj.min(axis=0);hi=proj.max(axis=0)
        u0,z0=(lo+hi)/2;ru,rz=np.maximum((hi-lo)/2,.02)+.025
        # Sample nearby observed cheek/temple skin for genuinely hidden
        # surfaces, avoiding the ear's dark painted grooves.
        yy,xx=np.indices(rgb.shape[:2]);u=(xx-v["cx"])/v["h"];z=1-(yy-q["top"])/v["h"]
        rad=((u-u0)/ru)**2+((z-z0)/rz)**2
        valid=(rad>1.05)&(rad<2.1)&q["mask"]&(rgb[:,:,0]>rgb[:,:,2]+.025)&(rgb.mean(axis=2)>.35)
        tone=np.median(rgb[valid],axis=0) if valid.sum()>10 else np.array([.68,.52,.44])
        source[side]=(v,q,rgb,ax,dr,u0,z0,ru,rz,tone)
    info=[]
    for rec in groups.values():
        im=rec["image"];path=Path(bpy.path.abspath(im.filepath_raw))
        if not path.is_file():
            path=O/("p398_ear_input_"+str(len(info))+".png");im.save_render(str(path.resolve()))
        original=np.asarray(Image.open(path).convert("RGB"),np.uint8);out=original.copy();h,w=out.shape[:2];touched=np.zeros((h,w),bool)
        stats={str(side):{"visible_faces":0,"hidden_faces":0,"texels":0} for side in source}
        for tri in skin.data.loop_triangles:
            if skin.data.polygons[tri.polygon_index].material_index not in rec["indices"]:continue
            pts=V[np.array(tri.vertices)];p=pts.mean(axis=0);side=1 if p[0]>0 else -1
            v,q,rgb,ax,dr,u0,z0,ru,rz,tone=source[side]
            u=float(p@ax);z=p[2];rad=((u-u0)/ru)**2+((z-z0)/rz)**2
            if rad>1.5 or side*p[0]<.12:continue
            orig=Vector(ax*u+dr*3+np.array([0.,0.,z]))
            hit,normal,idx,dist=tree.ray_cast(orig,Vector(-dr),6)
            visible=hit is not None and float((Vector(p)-hit).dot(Vector(dr)))>=-.0035
            coords=np.array([tuple(uv.data[j].uv) for j in tri.loops],float)
            coords[:,0]*=w-1;coords[:,1]=(1-coords[:,1])*(h-1)
            lo=np.maximum(0,np.floor(coords.min(axis=0)).astype(int));hi=np.minimum([w-1,h-1],np.ceil(coords.max(axis=0)).astype(int))
            if np.any(hi<lo):continue
            M=np.stack((coords[1]-coords[0],coords[2]-coords[0]),axis=1)
            if abs(np.linalg.det(M))<1e-8:continue
            x,y=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1));xy=np.stack((x.ravel(),y.ravel()),axis=1)
            b=(xy-coords[0])@np.linalg.inv(M).T;b=np.column_stack((1-b.sum(axis=1),b));ok=(b>=-1e-5).all(axis=1)
            if not ok.any():continue
            xy=xy[ok];pos=b[ok]@pts;px,py=xy.T
            uu=pos@ax;zz=pos[:,2];rad=((uu-u0)/ru)**2+((zz-z0)/rz)**2
            mix=np.clip((1.35-rad)/.55,0,1)*np.clip((side*pos[:,0]-.12)/.055,0,1)
            mix=mix*mix*(3-2*mix)
            if visible:
                sx=v["cx"]+uu*v["h"];sy=q["top"]+(1-zz)*v["h"]
                sample=np.stack([ndi.map_coordinates(rgb[:,:,k],[sy,sx],order=1,mode="nearest") for k in range(3)],axis=1)
                valid=ndi.map_coordinates(q["mask"].astype(float),[sy,sx],order=1,mode="constant",cval=0)>.9
                sample[~valid]=tone
                stats[str(side)]["visible_faces"]+=1
            else:
                sample=np.broadcast_to(tone,(len(px),3));stats[str(side)]["hidden_faces"]+=1
            old=original[py,px].astype(float)/255.
            out[py,px]=np.uint8(np.clip((old*(1-mix[:,None])+sample*mix[:,None])*255+.5,0,255))
            touched[py,px]=mix>.01;stats[str(side)]["texels"]+=int((mix>.01).sum())
        if not touched.any():continue
        path=O/("p398_ear_single_projection_"+str(len(info))+".png");Image.fromarray(out).save(path)
        baked=bpy.data.images.load(str(path.resolve()),check_existing=False);baked.pack()
        for node in rec["nodes"].values():node.image=baked
        info.append({"atlas":path.name,"stats":stats,"corrected_texels":int(touched.sum())})
    assert info,"no ear texture correction"
    skin.data.update()
    pics=[]
    for (n,ang),old in zip((("left90",90),("right90",270)),before):
        pics.extend([old,(render("p398_ear_after_"+n+".jpg",ang,center=(0,0,.58),zoom=.43),n+" single projection"),(render("p398_ear_clay_"+n+".jpg",ang,kind="SINGLE",center=(0,0,.58),zoom=.43),n+" geometry")])
    montage(pics,"p398_ear_anatomy_review.jpg",cols=3,cell=512)
    result={"method":"single lateral image projection, occluded region skin tone; existing UV retained","atlases":info,"passed_proxy":all(sum(x["stats"][str(s)]["visible_faces"] for x in info)>0 for s in (-1,1)),"visual_duplicate_ear_verified":False}
    (O/"p398_ear_texture_audit.json").write_text(json.dumps(result,indent=2))
    return result
