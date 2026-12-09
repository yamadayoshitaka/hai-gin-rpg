"""P461: actual rendered blue pixel -> visible base polygon -> deletion.
4K masks remain the input. A sparse regular sample controls CPU cost.
Ray casting uses base hair polygons and evaluated facial occluders; modifiers
can differ from base geometry, so unmatched hits are counted, not guessed.
"""
import bpy,bmesh,cv2,json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ORDER=("front","left90","right90","back","top","underside")
def prune(scene,parts,faces,H,original_sources,targets,base,skin_masks,R,W):
    bpy.context.view_layer.update()
    verts=[];tris=[];owners=[];offsets=[];total=0
    dg=bpy.context.evaluated_depsgraph_get()
    for ob in parts+faces:
        hair=ob in parts
        if hair:
            me=ob.data;matrix=ob.matrix_world;start=total
            offsets.append((ob,start,len(me.polygons)));total+=len(me.polygons)
        else:
            ev=ob.evaluated_get(dg);me=ev.to_mesh();matrix=ev.matrix_world;start=-1
        try:
            off=len(verts);verts.extend(matrix@v.co for v in me.vertices)
            me.calc_loop_triangles()
            for t in me.loop_triangles:
                tris.append(tuple(off+int(i) for i in t.vertices))
                owners.append(start+t.polygon_index if hair else -1)
        finally:
            if not hair:ev.to_mesh_clear()
    assert total and tris
    bvh=BVHTree.FromPolygons(verts,tris,all_triangles=True)
    owners=np.asarray(owners,dtype=np.int32)
    blue=np.zeros((6,total),np.int32);grey=np.zeros_like(blue);protected=np.zeros_like(blue)
    counts={"sampled_pixels":0,"blue_face_hits":0,"grey_face_hits":0,"unattributed_pixels":0,"views":{},"hair_geometry":"base polygons, not applied modifiers","ray_visibility":"nearest triangle including evaluated face occluders","sample_stride":10}
    # Reproduce the actual orthographic camera orientation for all views.
    # Categorical masks come from actual 4096 Blender render, not colors
    # inferred from screenshots. Front/side blue near protected skin has
    # priority; bottom alone cannot veto a supported lock.
    c=np.array([0.,0.,.55]);stride=10
    for j,n in enumerate(ORDER):
        d=np.asarray(original_sources[n][1],float);d/=np.linalg.norm(d)
        right=np.array([1.,0.,0.]) if abs(d[2])>.9 else np.array([-d[1],d[0],0.])
        up=np.cross(d,right);direction=Vector(-d)
        t=targets[n];g=base[n]
        # Exclude 4 px of ambiguous reference boundary; blue elsewhere is
        # directly actionable. Preserve true hair evidenced by grey pixels.
        near=cv2.dilate(t.astype(np.uint8),np.ones((9,9),np.uint8))>0
        extra=g&~near;match=g&t;protect=skin_masks[n]&extra
        vc={"blue_samples":0,"grey_samples":0,"blue_hits":0,"grey_hits":0,"unattributed":0}
        for kind,mask,dest in (("blue",extra,blue),("grey",match,grey)):
            # Stagger sample offsets to avoid repeatedly landing on one
            # grid line. Sparse attribution does not claim every pixel hit.
            sx=(3+j*3)%stride;sy=(5+j*2)%stride
            ys,xs=np.nonzero(mask[sy::stride,sx::stride]);ys=ys*stride+sy;xs=xs*stride+sx
            vc[kind+"_samples"]=len(xs);counts["sampled_pixels"]+=len(xs)
            hitids=[];protids=[]
            for x,y in zip(xs,ys):
                u=(float(x)+.5-R/2)*W/R;v=(R/2-float(y)-.5)*W/R
                origin=Vector(c+3*d+right*u+up*v)
                loc,no,idx,dist=bvh.ray_cast(origin,direction,6.)
                if idx is None or owners[idx]<0:
                    vc["unattributed"]+=1;continue
                k=int(owners[idx]);hitids.append(k)
                if kind=="blue" and protect[y,x]:protids.append(k)
            if hitids:np.add.at(dest[j],np.asarray(hitids,dtype=int),1)
            if protids:np.add.at(protected[j],np.asarray(protids,dtype=int),1)
            vc[kind+"_hits"]=len(hitids)
        counts["blue_face_hits"]+=vc["blue_hits"];counts["grey_face_hits"]+=vc["grey_hits"];counts["unattributed_pixels"]+=vc["unattributed"]
        counts["views"][n]=vc
    # Require actual visible blue evidence. A second horizontal view or
    # protected-skin evidence can justify removal despite sparse sampling.
    # Grey from another primary direction protects the correct hair.
    primary=blue[:5].sum(axis=0);bviews=(blue[:5]>0).sum(axis=0)
    good=grey[:5].sum(axis=0);goodviews=(grey[:5]>0).sum(axis=0)
    onskin=protected[:4].sum(axis=0)
    ratio=primary/np.maximum(1,primary+good)
    drop=(primary>=2)&(ratio>=.78)&((bviews>=2)|(goodviews==0))
    drop|=(onskin>=1)&(good==0)&(primary>=1)
    drop|=(primary>=1)&(blue[5]>=2)&(good==0)
    drop&=~((goodviews>=2)&(good>=primary))
    removed=0;removed_objects=[];per=[]
    for ob,start,num in offsets:
        # Leave independently identified ornaments to their own fit test.
        if "ribbon" in ob.name.lower():continue
        local=drop[start:start+num];ids=np.flatnonzero(local)
        if not len(ids):continue
        me=ob.data
        if len(ids)==num:
            if "whole_hair" in ob.name:continue
            parts.remove(ob);removed_objects.append(ob.name)
            removed+=num;per.append({"object":ob.name,"faces":num,"whole_object":True});continue
        bm=bmesh.new();bm.from_mesh(me);bm.faces.ensure_lookup_table()
        for f in [bm.faces[int(i)] for i in ids]:
            if f.is_valid:bm.faces.remove(f)
        # Remove loose edges and vertices from actual mesh, not texture.
        for e in list(bm.edges):
            if not e.link_faces:bm.edges.remove(e)
        for v in list(bm.verts):
            if not v.link_edges:bm.verts.remove(v)
        bm.normal_update();bm.to_mesh(me);bm.free();me.update()
        removed+=len(ids);per.append({"object":ob.name,"faces":len(ids),"whole_object":False})
    bpy.context.view_layer.update()
    return removed,removed_objects,{"ray_attribution":counts,"affected":per,"candidate_face_flags":int(drop.sum()),"whole_objects_removed":removed_objects}
def review(path,targets,base,candidate,selected):
    from PIL import Image,ImageDraw
    cell=512;board=Image.new("RGB",(3*cell,6*(cell+26)),(35,35,39));d=ImageDraw.Draw(board)
    for j,n in enumerate(ORDER):
        t=targets[n]
        for i,(tag,g) in enumerate((("before",base[n]),("candidate",candidate[n]),("selected",selected[n]))):
            pic=np.full((*t.shape,3),45,np.uint8);pic[t&g]=(165,165,165);pic[t&~g]=(235,60,55);pic[g&~t]=(60,165,230)
            im=Image.fromarray(pic).resize((cell,cell))
            x=i*cell;y=j*(cell+26);board.paste(im,(x,y))
            d.text((x+5,y+cell+5),n+" "+tag+" blue "+str(int((g&~t).sum()))+" red "+str(int((t&~g).sum())),fill="white")
    board.save(path,quality=94)
