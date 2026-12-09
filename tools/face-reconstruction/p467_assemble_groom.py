"""Fit P466 scalp-based hair to actual P430 face checkpoint, review only."""
import bpy, json, math
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image,ImageDraw
O=Path("work/p467").resolve();O.mkdir(parents=True,exist_ok=True)
face=Path("work/p430-restore/p386/complete_candidate_INCOMPLETE.blend").resolve()
groom=Path("work/p466-restore/groom_review.blend").resolve()
assert face.is_file() and groom.is_file()
bpy.ops.wm.open_mainfile(filepath=str(face))
scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
skin=bpy.data.objects["Character_skin_continuous"]
assert skin.type=="MESH"
# Only actual existing face parts, no earlier hairstyle.
faceparts=[o for o in scene.objects if o.type=="MESH" and o.name.startswith("Character_") and not o.name.startswith("Character_hair_")]
assert skin in faceparts
for o in list(scene.objects):
    if o.type=="MESH" and o not in faceparts:o.hide_render=True;o.hide_set(True)
dg=bpy.context.evaluated_depsgraph_get();ev=skin.evaluated_get(dg);me=ev.to_mesh()
head=np.array([tuple(ev.matrix_world@v.co) for v in me.vertices])
tree=BVHTree.FromPolygons([Vector(x) for x in head],[tuple(f.vertices) for f in me.polygons])
ev.to_mesh_clear()
H=float(np.ptp(head[:,2]));top=float(head[:,2].max());assert H>0
# Append editable meshes, including the scalp reference for correspondence.
with bpy.data.libraries.load(str(groom),link=False) as (src,dst):
    dst.objects=[n for n in src.objects if n.startswith(("Scalp conforming hair foundation","Scalp flow lock","Measured lower lock","Measured bald scalp reference"))]
objs=[o for o in dst.objects if o is not None]
ref=next(o for o in objs if o.name.startswith("Measured bald scalp reference"))
for o in objs:scene.collection.objects.link(o)
rh=np.array([tuple(ref.matrix_world@v.co) for v in ref.data.vertices])
# Height scale uses the scalp's retained 78% of full source head height.
sourceH=float(np.ptp(rh[:,2])/.78);sz=H/sourceH
# Fit horizontal scale and center from crown band rather than nose or neck.
def band(p,t,h):
    q=p[(p[:,2]<t-.13*h)&(p[:,2]>t-.34*h)]
    assert len(q)>20
    lo=np.quantile(q[:,:2],.015,axis=0);hi=np.quantile(q[:,:2],.985,axis=0)
    return (lo+hi)/2,hi-lo
sc,sw=band(rh,float(rh[:,2].max()),sourceH);tc,tw=band(head,top,H)
ss=tw/np.maximum(sw,1e-6)
A={"revision":"P467","face_checkpoint":str(face),"groom_checkpoint":str(groom),"registration":"upper head band scale and translation, nearest surface penetration correction","scales":[float(ss[0]),float(ss[1]),float(sz)],"source_center":sc.tolist(),"target_center":tc.tolist(),"hair_objects":[],"releaseApproved":False,"review_only":True}
hair=[o for o in objs if o!=ref and o.type=="MESH"]
assert hair
for o in hair:
    o.hide_render=False;o.hide_set(False)
    inv=o.matrix_world.inverted();count=0
    for v in o.data.vertices:
        p=o.matrix_world@v.co
        x=(p.x-sc[0])*ss[0]+tc[0];y=(p.y-sc[1])*ss[1]+tc[1];z=(p.z-float(rh[:,2].max()))*sz+top
        q=Vector((x,y,z))
        # Correct vertices penetrating near the actual scalp. Leave long
        # strands outside the face alone. This is not full collision testing.
        hit,no,_,dist=tree.find_nearest(q)
        if hit is not None and dist<.14*H and z>top-.65*H:
            sign=(q-hit).dot(no)
            if sign<.004*H:q=hit+no*.004*H;count+=1
        v.co=inv@q
    o.data.update()
    # modifiers were in normalized units: scale the thickness too.
    for mod in o.modifiers:
        if mod.type=="SOLIDIFY":mod.thickness*=float(np.mean([*ss,sz]))
    A["hair_objects"].append({"name":o.name,"vertices":len(o.data.vertices),"clearance_adjustments":count})
bpy.data.objects.remove(ref,do_unlink=True)
for o in faceparts:o.hide_render=False;o.hide_set(False)
# Isolate only requested face+groom in output; no previous hair or unrelated mesh.
for o in list(scene.objects):
    if o.type=="MESH" and o not in faceparts+hair:bpy.data.objects.remove(o,do_unlink=True)
bpy.context.view_layer.update()
coords=np.array([tuple(o.matrix_world@v.co) for o in faceparts+hair for v in o.data.vertices])
center=Vector(tuple((coords.min(0)+coords.max(0))/2));scale=float(max(np.ptp(coords,axis=0))*1.18)
cam=bpy.data.objects.new("P467 review camera",bpy.data.cameras.new("P467 review camera"));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=scale
scene.render.engine="BLENDER_WORKBENCH"
sh=scene.display.shading;sh.light="STUDIO";sh.color_type="TEXTURE";sh.show_shadows=True;sh.show_cavity=True;sh.background_type="WORLD"
if scene.world is None:scene.world=bpy.data.worlds.new("Review")
scene.world.color=(.12,.12,.12)
scene.render.resolution_x=768;scene.render.resolution_y=768;scene.render.resolution_percentage=100;scene.render.image_settings.file_format="JPEG"
def point(d):
    cam.location=center+Vector(d).normalized()*max(3,scale*3);cam.rotation_euler=(center-cam.location).to_track_quat("-Z","Y").to_euler()
point((0,-1,0))
bpy.ops.wm.save_as_mainfile(filepath=str(O/"P467_lucia_assembled.blend"))
views=[("front",(0,-1,0)),("left30",(-.5,-.866,0)),("right30",(.5,-.866,0)),("left",(-1,0,0)),("right",(1,0,0)),("back",(0,1,0)),("top",(0,0,1))]
for name,d in views:
    point(d);scene.render.filepath=str(O/(name+".jpg"));bpy.ops.render.render(write_still=True)
board=Image.new("RGB",(4*512,2*535),(40,40,40));dr=ImageDraw.Draw(board)
for i,(name,_) in enumerate(views):
    im=Image.open(O/(name+".jpg"));im.thumbnail((512,512));x=i%4*512;y=i//4*535;board.paste(im,(x,y));dr.text((x+5,y+513),name,fill="white")
board.save(O/"P467_assembled_review.jpg",quality=94)
A["face_mesh_count"]=len(faceparts);A["hair_mesh_count"]=len(hair);A["rendered_views"]=[n for n,_ in views]
A["limitations"]=["P466 hair shape unchanged except fitting and vertex clearance correction","Approximate registration; not a full penetration or appearance quality gate","No hair dynamics, braid or ribbon implementation","Review only"]
(O/"audit.json").write_text(json.dumps(A,indent=2))
bpy.ops.object.select_all(action="DESELECT")
for o in faceparts+hair:o.select_set(True)
bpy.context.view_layer.objects.active=skin
bpy.ops.export_scene.gltf(filepath=str(O/"P467_lucia_assembled.glb"),export_format="GLB",use_selection=True,export_draco_mesh_compression_enable=False,export_animations=False)
A["completed"]=True;(O/"audit.json").write_text(json.dumps(A,indent=2))
