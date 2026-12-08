"""Independent hair-part rig and actual animated review poses."""
import bpy,math,json,runpy
import numpy as np
from mathutils import Vector
def run(scene,skin,parts,movable,O,A,save):
    from mathutils.bvhtree import BVHTree
    # All hanging parts including left/right nape and bow are independent.
    for o in parts:
        if o.name.endswith(("bun","ribbon","nape_L","nape_R")):movable[o.name]=True
    rig,chains=runpy.run_path("tools/face-reconstruction/p398_volume.py")["rig"](parts,movable,scene)
    assert chains
    scene.frame_set(1);dg=bpy.context.evaluated_depsgraph_get()
    tree=BVHTree.FromObject(skin,dg)
    # Keep root fixed; choose small nonzero trial. Collision checks are
    # sampling only and do not certify continuous or dialogue clearance.
    def evaluate(a):
        for names,_,_ in chains.values():
            for j,n in enumerate(names):
                b=rig.pose.bones[n];b.rotation_mode="XYZ";b.rotation_euler=(0,0,a*(j+1)/3)
        bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
        hits=0
        for ob in parts:
            eo=ob.evaluated_get(dg);me=eo.to_mesh()
            try:
                stride=int(max(1,len(me.vertices)//1000))
                for vi in range(0,len(me.vertices),stride):
                    v=me.vertices[vi]
                    p=skin.matrix_world.inverted()@(eo.matrix_world@v.co)
                    h,n,_,_=tree.find_nearest(p)
                    if h is not None:hits+=int((p-h).dot(n)<-.003)
            finally:eo.to_mesh_clear()
        return hits
    baseline=evaluate(0);amplitude=0.;trials=[]
    for a in (.035,.018,.008,.004):
        l,r=evaluate(-a),evaluate(a);trials.append([a,l,r])
        if l<=baseline and r<=baseline:amplitude=a;break
    # No candidate that worsens sampled contacts is selected.
    # A zero-amplitude result is not a certified motion success.
    for f,s in ((1,0),(241,0),(249,-1),(257,0),(265,1),(273,0)):
        scene.frame_set(f)
        for names,_,_ in chains.values():
            for j,n in enumerate(names):
                b=rig.pose.bones[n];b.rotation_euler=(0,0,s*amplitude*(j+1)/3)
                b.keyframe_insert(data_path="rotation_euler",frame=f)
    scene.frame_end=max(scene.frame_end,273);scene.frame_set(1)
    A["p442_hair_motion"]={"independent_chains":list(chains),"preview_amplitude":amplitude,"baseline_contacts":baseline,"sampled_trials":trials,"nonzero_preview_motion":bool(amplitude),"continuous_clearance_verified":False,"release_approved":False}
    save()
    bpy.ops.object.select_all(action="DESELECT")
    for ob in parts+[rig]:ob.select_set(True)
    bpy.context.view_layer.objects.active=rig
    bpy.ops.export_scene.gltf(filepath=str((O/"p442_hair_animated_INCOMPLETE.glb").resolve()),export_format="GLB",use_selection=True,export_animations=True)
