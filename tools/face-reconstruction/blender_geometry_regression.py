"""Native Blender geometric regression, preserving nonzero action amplitudes.
Geometric diagnostics are not independent source or P245 visual certification."""
import bpy, math,time,os
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def tree(obj):
    dep=bpy.context.evaluated_depsgraph_get();ev=obj.evaluated_get(dep);m=ev.to_mesh()
    try:
        return BVHTree.FromPolygons([ev.matrix_world@v.co for v in m.vertices],[list(p.vertices) for p in m.polygons],all_triangles=False)
    finally:ev.to_mesh_clear()
def eye_fit(head,created,report):
    ht=tree(head);data={}
    for label in ("R","L"):
        globe=next((o for o in created if o.name=="sclera_"+label),None)
        lids=[o for o in created if o.name in ("upper_lid_"+label,"lower_lid_"+label)]
        if globe is None or len(lids)!=2:continue
        iris=next((o for o in globe.children if o.name.startswith("iris_")),None)
        if iris is None:continue
        def probe():
            bpy.context.view_layer.update()
            pts=[iris.matrix_world@v.co for v in iris.data.vertices]
            c=sum(pts,Vector())/len(pts)
            test=[c]+[c+Vector((x,0,z)) for x,z in ((.001,0),(-.001,0),(0,.001),(0,-.001))]
            distances=[]
            for q in test:
                hit,n,idx,d=ht.ray_cast(Vector((q.x,-1,q.z)),Vector((0,1,0)),2.)
                distances.append(float(hit.y-q.y) if hit is not None else .02)
            return min(distances),sum(d>=-.0003 for d in distances)/len(distances)
        lids += [o for o in created if o.name=="upper_lid_"+label+"_lashes"]
        original=globe.location.copy();lid_orig=[x.location.copy() for x in lids]
        best=probe();history=[{"shift_m":0.,"front_clearance_m":best[0],"visible_sample_fraction":best[1]}];bestshift=0.
        # Bound displacement. Preserve eye/lid closure geometry with rigid shift.
        for shift in (.0015,.003,.0045,.006,-.0015):
            if best[1]>=1:break
            globe.location=original+Vector((0,-shift,0))
            for o,loc in zip(lids,lid_orig):o.location=loc+Vector((0,-shift,0))
            val=probe();history.append({"shift_m":shift,"front_clearance_m":val[0],"visible_sample_fraction":val[1]})
            if (val[1],val[0])>(best[1],best[0]):best=val;bestshift=shift
        globe.location=original+Vector((0,-bestshift,0))
        for o,loc in zip(lids,lid_orig):o.location=loc+Vector((0,-bestshift,0))
        data[label]={"selected_shift_m":bestshift,"front_clearance_m":best[0],"visible_sample_fraction":best[1],"history":history,"seam_certified":False}
    report["eye_visibility_regression"]=data
def run(head,keys,lo,jaw_home,specs,teeth,hair,report,save):
    deadline=float(os.environ.get("FACE_DEADLINE_MONOTONIC",time.monotonic()+180))
    base=head.data.shape_keys.key_blocks["Basis"]
    def reset():
        for k in keys.values():k.value=0
        lo.location=jaw_home
        for ob in hair:
            if ob.data.shape_keys:
                for k in list(ob.data.shape_keys.key_blocks)[1:]:k.value=0
        bpy.context.view_layer.update()
    def collision(h,items):
        # Count objects with intersecting triangle pairs, not number of pairs
        # (tessellation density differs). Mouth seam may be intentionally open.
        return sum(bool(h.overlap(tree(ob))) for ob in items)
    reset();neutral=tree(head)
    base_teeth=collision(neutral,teeth)
    report["geometric_regression"]={"neutral_dental_intersecting_objects":base_teeth,"viseme_trials":{},"hair_trials":{},"combined_poses":[],"full_quality_pass":False}
    audit=report["geometric_regression"]
    # For each vowel choose highest retained motion amplitude with no worse
    # surface collision count. Do not accept an invisible zero motion.
    amp={}
    for n,v in specs.items():
        if time.monotonic()+100>deadline:break
        k=keys[n];history=[];best=None;stall=0;method=0;gain=1.
        while time.monotonic()+100<deadline and gain>=.55:
            reset();k.value=gain;lo.location=jaw_home+Vector((0,0,-v[0]*.75*gain))
            if method%2:lo.location.y+=.003*(1-gain)
            bpy.context.view_layer.update();count=collision(tree(head),teeth)
            row={"amplitude":gain,"method":method,"intersecting_objects":count};history.append(row)
            if best is None or (count,-gain)<(best["intersecting_objects"],-best["amplitude"]):best=row;stall=0
            else:stall+=1
            if count<=base_teeth:break
            if stall>=3:method+=1;stall=0
            gain-=.075
        amp[n]=best["amplitude"] if best else 1.
        audit["viseme_trials"][n]={"trials":history,"chosen":best,"neutral_intersections":base_teeth}
        save()
    reset()
    # Hair contact: only compare new collisions during motion to neutral.
    # Root overlap is intentional and cannot by itself count as failure.
    for ob in hair:
        if not ob.data.shape_keys:continue
        k=ob.data.shape_keys.key_blocks["HairSway"]
        opposite=ob.data.shape_keys.key_blocks["HairSwayOpposite"]
        baseline=len(neutral.overlap(tree(ob)));history=[];best=None
        for gain in (1.,.85,.70,.55):
            if time.monotonic()+100>deadline:break
            k.value=gain;opposite.value=0;bpy.context.view_layer.update();a=len(neutral.overlap(tree(ob)))
            k.value=0;opposite.value=gain;bpy.context.view_layer.update();b=len(neutral.overlap(tree(ob)))
            opposite.value=0;bpy.context.view_layer.update()
            score=max(a,b)-baseline;row={"amplitude":gain,"additional_triangle_contacts":score,"baseline_contacts":baseline};history.append(row)
            if best is None or (score,-gain)<(best["additional_triangle_contacts"],-best["amplitude"]):best=row
            if score<=0:break
        if best:
            basis=ob.data.shape_keys.key_blocks["Basis"]
            for key in (k,opposite):
                for v,basev in zip(key.data,basis.data):v.co=basev.co+(v.co-basev.co)*best["amplitude"]
        audit["hair_trials"][ob.name]={"trials":history,"chosen":best};save()
    # Measure 12 emotion x 5 vowel geometry combinations. Never assert
    # full validation when skipped or existing neutral collision remains.
    for emotion in [n for n in keys if n not in specs]:
        for vowel,v in specs.items():
            if time.monotonic()+100>deadline:break
            reset();keys[emotion].value=1;keys[vowel].value=amp.get(vowel,1.)
            lo.location=jaw_home+Vector((0,0,-v[0]*.75*amp.get(vowel,1.)))
            bpy.context.view_layer.update()
            count=collision(tree(head),teeth)
            audit["combined_poses"].append({"emotion":emotion,"vowel":vowel,"dental_intersecting_objects":count})
        if time.monotonic()+100>deadline:break
        save()
    reset();audit["combined_pose_count"]=len(audit["combined_poses"])
    audit["amplitude_selected"]=amp
    audit["dental_surface_gate"]=base_teeth==0 and len(audit["combined_poses"])==60 and all(x["dental_intersecting_objects"]==0 for x in audit["combined_poses"])
    save();return amp
