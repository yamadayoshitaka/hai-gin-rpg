"""Anatomical quad cage prototype. All geometry creation and subdivision run inside Blender.
No imported donor mesh, voxel hull, marching cubes, or generated ring topology.
The hidden surfaces and regional depth remain estimates.
"""
import bpy,bmesh,math,json
import numpy as np
from scipy.interpolate import PchipInterpolator, UnivariateSpline
from scipy.ndimage import gaussian_filter1d
from pathlib import Path

def sculpt_head(zz,xmin,xmax,front,back,lm,out,budget):
    budget()
    # Sparse anatomical height stations; not raw scanline-by-scanline geometry.
    eyez=(lm["eye_L"][1]+lm["eye_R"][1])/2
    nz=lm["nose"][1];mz=lm["lip"][1];cz=lm["chin"][1]
    stations=np.unique(np.clip([.035,.17,.32,.46,cz-.06,cz, mz, nz,eyez,eyez+.13,1.66,1.82,1.93,1.985],.025,1.985))
    # C2 continuous regularized splines: prevent each native scanline or ear/jaw
    # station from imposing a hard transverse ridge. Retain central profile separately.
    def curve(a,blur=3.5,tol=.018):
        vals=np.interp(stations,zz,gaussian_filter1d(a,blur,mode="nearest"))
        return UnivariateSpline(stations,vals,k=3,s=len(stations)*tol**2,ext=3)
    cx=curve((xmin+xmax)/2,5,.012);rx=curve(np.maximum(.025,(xmax-xmin)/2),5,.020)
    fy=curve(front,2,.010);by=curve(back,7,.023)
    broad=curve(front,12,.024)
    # Create a closed, entirely new six-patch quad control mesh; shared border vertices.
    N=20;verts=[];faces=[];lookup={}
    def vi(key):
        if key not in lookup:
            lookup[key]=len(verts);verts.append(np.asarray(key,dtype=float)/N*2-1)
        return lookup[key]
    for axis in range(3):
        other=[k for k in range(3) if k!=axis]
        for side in (0,N):
            for i in range(N):
                for j in range(N):
                    face=[]
                    for u,v in ((i,j),(i+1,j),(i+1,j+1),(i,j+1)):
                        key=[0,0,0];key[axis]=side;key[other[0]]=u;key[other[1]]=v;face.append(vi(tuple(key)))
                    faces.append(face)
    # Spherified cube parameterization distributes the quads over cranial, face and neck patches.
    q=np.asarray(verts);x,y,z=q.T
    u=np.c_[x*np.sqrt(1-y*y/2-z*z/2+y*y*z*z/3),
            y*np.sqrt(1-z*z/2-x*x/2+z*z*x*x/3),
            z*np.sqrt(1-x*x/2-y*y/2+x*x*y*y/3)]
    # Truncated neck base is flat; retain distinct points inside the bottom patch.
    Z=np.clip((u[:,2]+.82)/1.82*2,0,2)
    zk=np.clip(Z,stations[0],stations[-1])
    h=np.sqrt(u[:,0]**2+u[:,1]**2)
    ax=u[:,0]/np.maximum(h,.60);ay=u[:,1]/np.maximum(h,.60)
    X=cx(zk)+np.maximum(.015,rx(zk))*ax
    # Side profile provides sparse sagittal targets. Face shape is broader than an ellipsoid.
    F=fy(zk);S=broad(zk);B=np.maximum(by(zk),S+.08);C=(S+B)/2;R=np.maximum(.04,(B-S)/2)
    anterior=np.maximum(-ay,0)
    # Restrict sagittal nose/lip/chin depth to the anterior midline instead of extruding it across cheeks.
    mid=np.exp(-(ax/.37)**2)*anterior**3
    Y=C+R*ay+np.clip(F-S,-.13,.13)*mid
    # Explicit regional sculpt layers in the anatomical cage, independent of silhouette edges.
    # Gaussian falloffs correspond to broad Grab/Inflate/Draw-like vertex displacements,
    # not simulated interactive brush strokes.
    frontal=np.clip(anterior,0,1)**2
    regions={}
    def layer(name,xc,zc,wx,wz,depth):
        w=np.exp(-((X-xc)/wx)**2-((Z-zc)/wz)**2)*frontal
        regions[name]=w;return depth*w
    for side in ("L","R"):
        ex,ez=lm["eye_"+side];bx,bz=lm["brow_"+side]
        Y+=layer("orbit_"+side,ex,ez,.110,.080,.075)
        Y+=layer("brow_"+side,bx,bz,.135,.060,-.028)
        Y+=layer("zygoma_"+side,ex*1.20,ez-.19,.155,.125,-.052)
        Y+=layer("temple_"+side,ex*1.55,ez+.04,.13,.19,.022)
    nx,nz=lm["nose"];mx,mz=lm["lip"];jx,jz=lm["chin"]
    Y+=layer("nasal_bridge",nx,nz+.11,.050,.135,-.035)
    Y+=layer("nasal_tip",nx,nz,.073,.054,-.020)
    for sign in (-1,1):Y+=layer("nasal_ala_"+str(sign),nx+sign*.066,nz-.018,.037,.033,-.035)
    Y+=layer("philtrum",mx,mz+.055,.038,.046,.012)
    Y+=layer("orbicularis_oris",mx,mz,.155,.068,-.040)
    Y+=layer("mentolabial_fold",mx,mz-.07,.12,.04,.024)
    Y+=layer("chin",jx,jz,.15,.09,-.030)
    # Preserve continuous neck and jaw rather than repeating bands.
    v=np.c_[X,Y,Z]
    # Keep the chin/neck transition smooth without flattening the central nose and lips.
    me=bpy.data.meshes.new("Lucia anatomical control topology");me.from_pydata(v.tolist(),[],faces);me.validate(verbose=False);me.update()
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    ob=bpy.data.objects.new("Lucia_anatomical_quad_sculpt",me);bpy.context.collection.objects.link(ob)
    for name,w in regions.items():
        vg=ob.vertex_groups.new(name=name)
        for i in np.flatnonzero(w>.025):vg.add([int(i)],float(w[i]),"REPLACE")
    bpy.ops.object.select_all(action="DESELECT");ob.select_set(True);bpy.context.view_layer.objects.active=ob
    for p in me.polygons:p.use_smooth=True
    # Store genuine cage for editable sculpt and topology review, before applying subdivision.
    audit={"control_vertices":len(me.vertices),"control_quads":sum(len(p.vertices)==4 for p in me.polygons),"anatomical_regions":list(regions),"height_stations":stations.tolist(),"donor_mesh":False,"interactive_sculpt_brush_used":False,"explicit_eye_mouth_edge_loops":False,"inferred_depth":True,"profile_model":"regularized C2 cubic splines with independent localized facial relief"}
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(out)/"anatomical_control_cage.blend"),compress=True)
    sub=ob.modifiers.new("Anatomical surface subdivision","SUBSURF");sub.subdivision_type="CATMULL_CLARK";sub.levels=2;sub.render_levels=2
    bpy.ops.object.modifier_apply(modifier=sub.name)
    for p in ob.data.polygons:p.use_smooth=True
    ob.data.update()
    audit.update(subdivision_levels=2,sculpt_vertices=len(ob.data.vertices),sculpt_quads=sum(len(p.vertices)==4 for p in ob.data.polygons))
    (Path(out)/"anatomical_sculpt_audit.json").write_text(json.dumps(audit,indent=2))
    budget()
    return ob,audit
