"""Blender helpers for authored architectural components."""
import bpy, math
from mathutils import Vector
def animate(obj,name,poses):
    obj.animation_data_create()
    action=bpy.data.actions.new(name)
    obj.animation_data.action=action
    for frame,location,rotation in poses:
        obj.location=location;obj.rotation_euler=rotation
        obj.keyframe_insert(data_path="location",frame=frame)
        obj.keyframe_insert(data_path="rotation_euler",frame=frame)
    track=obj.animation_data.nla_tracks.new();track.name=name
    strip=track.strips.new(name,int(action.frame_range[0]),action)
    track.mute=True
    obj.animation_data.action=None
    obj.location=poses[0][1];obj.rotation_euler=poses[0][2]
def add_parts(spec,groups,cube):
    for floor in spec["floors"]:
        parent=groups[floor["level"]]
        for part in floor.get("parts",[]):
            kind=part["kind"]
            if kind not in {"partition","ceiling","roof","stair","furniture","door","window","decoration"}:raise ValueError("Unknown part "+kind)
            center=tuple(map(float,part["center"]));size=tuple(map(float,part["size"]))
            if len(center)!=3 or len(size)!=3 or not all(math.isfinite(v) for v in center+size) or min(size)<=0:raise ValueError("Invalid part dimensions")
            if kind=="stair":
                steps=int(part["steps"])
                if not 1<=steps<=128:raise ValueError("Invalid step count")
                for i in range(steps):
                    height=size[2]*(i+1)/steps
                    cube(part["id"]+f"_step_{i}",(center[0],center[1]-size[1]/2+size[1]*(i+.5)/steps,center[2]-size[2]/2+height/2),(size[0],size[1]/steps,height),parent)
                continue
            obj=cube(part["id"],center,size,parent)
            if kind in {"door","window"}:
                # Hinge is an explicitly measured world-space coordinate.
                hinge=Vector(part["hinge"]);pivot=bpy.data.objects.new(part["id"]+"_hinge",None);bpy.context.collection.objects.link(pivot);pivot.parent=parent;pivot.location=hinge
                obj.parent=pivot;obj.location=Vector(center)-hinge
                angle=math.radians(float(part.get("open_degrees",90)))
                animate(pivot,part["id"]+"_open",[(1,hinge,(0,0,0)),(30,hinge,(0,0,angle))])
                animate(pivot,part["id"]+"_close",[(1,hinge,(0,0,angle)),(30,hinge,(0,0,0))])
            if part.get("collapse_offset") is not None:
                start=obj.location.copy();end=start+Vector(part["collapse_offset"])
                animate(obj,part["id"]+"_collapse",[(1,start,(0,0,0)),(45,end,(math.pi/2,0,0))])
