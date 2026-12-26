#!/usr/bin/env python3
"""Isolated shape-only Blender/Cycles evidence for the NEW water topology.
Never register, approve, or place generated assets. PBR photo gate remains open.
"""
import argparse, importlib.util, json, math, sys
from pathlib import Path
import bpy
from mathutils import Vector

ap=argparse.ArgumentParser()
ap.add_argument("--output",required=True)
ap.add_argument("--sources",type=Path,required=True)
args=ap.parse_args(sys.argv[sys.argv.index("--")+1:])
out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
source=Path(__file__).with_name("water_structural_redesign.py")
spec=importlib.util.spec_from_file_location("water_topology",source)
topo=importlib.util.module_from_spec(spec);spec.loader.exec_module(topo)
assert topo.validate()

def material(name,color,rough=.55,alpha=1,transmission=0):
    mat=bpy.data.materials.new(name);mat.diffuse_color=(*color,alpha)
    mat.use_nodes=True;bs=mat.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value=(*color,1)
    bs.inputs["Roughness"].default_value=rough
    bs.inputs["Alpha"].default_value=alpha
    bs.inputs["Transmission Weight"].default_value=transmission
    if alpha<1:mat.surface_render_method="DITHERED"
    return mat

def photo_pbr(asset,name):
    folder=args.sources/asset
    report=folder/"source.json"
    if not report.is_file():raise FileNotFoundError(f"Verified CC0 provenance missing: {report}")
    data=json.loads(report.read_text())
    if data.get("license")!="CC0-1.0" or data.get("asset")!=asset:
        raise ValueError(f"Unverified CC0 provenance: {asset}")
    import hashlib
    for kind in ("color","normal","roughness"):
        row=data["images"][kind]
        image=folder/row["file"]
        if not image.is_file() or hashlib.sha256(image.read_bytes()).hexdigest()!=row["sha256"]:
            raise ValueError(f"CC0 digest mismatch: {image}")
    mat=material(name,(.5,.5,.5))
    nodes=mat.node_tree.nodes;links=mat.node_tree.links
    bs=nodes.get("Principled BSDF")
    for kind,input_name in (("color","Base Color"),("roughness","Roughness")):
        node=nodes.new("ShaderNodeTexImage")
        node.image=bpy.data.images.load(str(folder/data["images"][kind]["file"]),check_existing=True)
        if kind!="color":node.image.colorspace_settings.name="Non-Color"
        links.new(node.outputs["Color"],bs.inputs[input_name])
    normal=nodes.new("ShaderNodeTexImage")
    normal.image=bpy.data.images.load(str(folder/data["images"]["normal"]["file"]),check_existing=True)
    normal.image.colorspace_settings.name="Non-Color"
    converter=nodes.new("ShaderNodeNormalMap")
    links.new(normal.outputs["Color"],converter.inputs["Color"])
    links.new(converter.outputs["Normal"],bs.inputs["Normal"])
    return mat

bed=photo_pbr("Ground021","CC0_Ground021_Riverbed")
bank=photo_pbr("Rock051","CC0_Rock051_WetBank")
water=material("PROTOTYPE_Water_Alpha",(.24,.48,.52),.055,.72,.88)
foam=material("PROTOTYPE_Foam",(.77,.87,.88),.42,.46)
ribbon=material("PROTOTYPE_Flow",(.32,.58,.63),.09,.24,.82)
# Unapproved optical experiment: real near/mid/far images must determine quality.
def add(data,mat):
    m=bpy.data.meshes.new(data["name"])
    m.from_pydata(data["vertices"],[],data["faces"]);m.update()
    ob=bpy.data.objects.new(data["name"],m);bpy.context.collection.objects.link(ob)
    m.materials.append(mat)
    # glTF requires UV coordinates for photo textures. Without UVs the CC0
    # images are embedded but sample as an almost uniform dark patch.
    if mat in (bed,bank):
        uv=m.uv_layers.new(name="CC0_PBR_UV")
        is_cliff=data["name"]=="PhotoPBR_RockCliff" or data["name"].startswith("CliffShoulder_")
        for poly in m.polygons:
            for li in poly.loop_indices:
                vertex=m.vertices[m.loops[li].vertex_index].co
                uv.data[li].uv=(vertex.x*.72,vertex.z*.72 if is_cliff else vertex.y*.72)
    for face in m.polygons:face.use_smooth=True
    return ob

def scene(key):
    bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
    if key=="shallows":
        group=topo.shallows()
        for name,mat in (("bed",bed),("water",water),("left_bank",bank),("right_bank",bank)):
            add(group[name],mat)
        # Broad terrain shoulders continue the banks beyond the river channel.
        # The water object must not look like a free-standing canal slab.
        for side in (-1,1):
            vertices=[];faces=[]
            for j in range(33):
                v=j/32
                y=4*(v-.5)
                center=.30*math.sin(1.8*math.pi*v)+.045*math.sin(13*v)
                width=1.15*(.82+.17*math.sin(2*math.pi*v))*(.78+.22*math.sin(math.pi*(.04+.92*v))**.6)
                for i in range(9):
                    u=i/8
                    x=center+side*(width*1.55+u*2.15)
                    z=.21+.15*u+.028*math.sin(v*18+u*8)*u+.02*math.sin(x*7+y*5)*u+.06*u*u*math.sin(v*9+side*1.8)
                    vertices.append((x,y,z))
            for j in range(32):
                for i in range(8):
                    a=j*9+i
                    faces.append((a,a+1,a+10,a+9) if side==1 else (a+1,a,a+9,a+10))
            add({"name":"TerrainShoulder_%s"%("Right" if side==1 else "Left"),
                 "vertices":vertices,"faces":faces},bank)
            # Give each shoulder a visible soil/rock cross-section, rather than
            # leaving a paper-thin silhouette at the outer terrain boundary.
            edge=[vertices[j*9+8] for j in range(33)]
            skirt_vertices=edge+[(x,y,z-.32-.04*math.sin(j*.7)) for j,(x,y,z) in enumerate(edge)]
            skirt_faces=[(j,j+1,j+34,j+33) for j in range(32)]
            add({"name":"BankOuterSkirt_%s"%("Right" if side==1 else "Left"),
                 "vertices":skirt_vertices,"faces":skirt_faces},bank)
        # A single connected shoulder surface spans the full river length.
        # End vertices are part of the same mesh rather than detached aprons.
        for side in (-1,1):
            verts=[];faces=[]
            for j in range(41):
                v=j/40
                y=5.2*(v-.5)
                base_v=max(0.0,min(1.0,(y+2)/4))
                center=.30*math.sin(1.8*math.pi*base_v)+.045*math.sin(13*base_v)
                width=1.15*(.82+.17*math.sin(2*math.pi*base_v))*(.78+.22*math.sin(math.pi*(.04+.92*base_v))**.6)
                for i in range(13):
                    u=i/12
                    x=center+side*(width*1.55+u*3.1)
                    z=.21+.15*u+.03*math.sin(v*18+u*8)*u
                    z+=.035*u*math.sin(x*3.7+y*2.9)
                    verts.append((x,y,z))
            for j in range(40):
                for i in range(12):
                    a=j*13+i
                    faces.append((a,a+1,a+14,a+13) if side==1 else (a+1,a,a+13,a+14))
            add({"name":f"ConnectedBank_{side}",
                 "vertices":verts,"faces":faces},bank)
        # End aprons removed: disconnected planar strips created dark gaps.
        # Terrain continuity must be solved in the canonical 2D terrain mesh.
    else:
        group=topo.waterfall()
        # Legacy cliff-hugging ribbons are omitted: they read as painted stripes.
        # The detached gravity sheet below is the sole continuous fall surface.
        for item in group["spray"]:
            item={**item,"vertices":[(x,y,z) for x,y,z in item["vertices"]]}
            add(item,foam)
        # A detached, gravity-directed fall volume in front of the cliff.
        # This is intentionally distinct from the rock surface ribbons.
        flow_vertices=[];flow_faces=[]
        fall_sections=34;across=9
        for j in range(fall_sections):
            t=j/(fall_sections-1)
            z=1.42-2.08*t
            width=.24+.13*math.sin(math.pi*t)+.025*math.sin(t*23)
            front=-.12-.13*math.sin(math.pi*t)+.025*math.sin(t*17)
            for i in range(across):
                u=i/(across-1)
                x=(2*u-1)*width+.025*math.sin(t*14+u*9)
                y=front-.16-.055*math.sin(u*math.pi*4+t*18)
                flow_vertices.append((x,y,z+.025*math.sin(u*15+t*25)))
        for j in range(fall_sections-1):
            for i in range(across-1):
                a=j*across+i
                flow_faces.append((a,a+1,a+across+1,a+across))
        add({"name":"DetachedGravityFall","vertices":flow_vertices,"faces":flow_faces},ribbon)
        # Side returns give the falling sheet an actual volume rather than
        # a translucent plane projected onto the rock texture.
        for side in (-1,1):
            side_vertices=[];side_faces=[]
            for j in range(fall_sections):
                t=j/(fall_sections-1)
                z=1.42-2.08*t
                width=.24+.13*math.sin(math.pi*t)+.025*math.sin(t*23)
                x=side*width+.025*math.sin(t*14+(1 if side==1 else 0)*9)
                front=-.28-.13*math.sin(math.pi*t)
                side_vertices.extend(((x,front-.08,z),(x,front+.09,z)))
                if j:
                    a=2*(j-1);side_faces.append((a,a+1,a+3,a+2))
            add({"name":f"GravityFallSide_{side}",
                 "vertices":side_vertices,"faces":side_faces},ribbon)
        # Do not add long white foam ribbons: prior renders showed artificial
        # parallel lines. Retain only localized impact foam near the plunge.
        # Narrow turbulent spray filaments spread across the impact zone.
        for k in range(7):
            t=k/6
            x=(t-.5)*.85
            z=-.58+.07*math.sin(k*2.7)
            add({"name":f"ImpactSpray_{k}",
                 "vertices":[(x-.035,-.34,z),(x+.035,-.34,z+.018),
                             (x+.07,-.38,z+.13+.04*math.sin(k)),
                             (x-.065,-.38,z+.11)],
                 "faces":[(0,1,2,3)]},foam)
        # New independent experimental architecture: discrete 3D impact droplets,
        # not long wall-hugging ribbons or painted foam stripes.  This remains
        # UNAPPROVED until real near/mid/far Cycles images are reviewed.
        for k in range(38):
            theta=k*2.399963229728653
            radius=.11+.48*math.sqrt((k+.5)/38)
            cx=radius*math.cos(theta)
            cy=-.38+radius*.42*math.sin(theta)
            cz=-.60+.055*math.sin(k*1.73)+.08*(1-radius)
            size=.018+.027*(.5+.5*math.sin(k*3.17))
            verts=[(cx,cy,cz+size*1.8),
                   (cx-size,cy-size*.7,cz),
                   (cx+size,cy-size*.7,cz),
                   (cx,cy+size,cz-size*.45)]
            add({"name":f"PlungeDroplet_{k}","vertices":verts,
                 "faces":[(0,1,2),(0,2,3),(0,3,1),(1,3,2)]},foam)
        # Offset rock chunks flank the fall, adding real silhouette and depth.
        # Never intersect the central falling-water corridor.
        for side in (-1,1):
            for k in range(9):
                z=1.35-k*.24
                x=side*(.57+.13*math.sin(k*2.1)+.09*(k%3))
                y=.17+.10*math.cos(k*1.7)
                sx=.16+.04*(k%3);sy=.13+.025*(k%2);sz=.11+.025*(k%4)
                verts=[(x-sx,y-sy,z-sz),(x+sx,y-sy,z-sz),
                       (x+sx*.83,y+sy,z-sz*.75),(x-sx*.9,y+sy,z-sz*.8),
                       (x-sx*.55,y-sy*.65,z+sz),(x+sx*.7,y-sy*.8,z+sz*.8),
                       (x+sx*.6,y+sy*.8,z+sz*.75),(x-sx*.75,y+sy*.7,z+sz*.9)]
                faces=[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),
                       (2,6,7,3),(3,7,4,0)]
                add({"name":f"CliffBlock_{side}_{k}",
                     "vertices":verts,"faces":faces},bank)
        # Jagged cliff silhouette, variable rock depth and fractured ledges.
        # Unlike the former rectangular grid, side edges are not vertical.
        cliff_verts=[];cliff_faces=[]
        cols=25;rows=37
        for j in range(rows):
            v=j/(rows-1)
            z=1.69-2.38*v
            half_width=1.08+.24*math.sin(v*8.3)+.19*math.sin(v*21.7)
            center=.08*math.sin(v*6.7)
            for i in range(cols):
                u=i/(cols-1)
                x=center+(2*u-1)*half_width
                # Layered weathering, broad fractures, and broken shelves.
                depth=.40+.035*math.sin(u*12.7+v*15.2)
                depth+=.012*math.sin(u*36.4-v*22.1)
                depth+=.012*math.sin(v*34.5)*math.sin(u*11.9)
                depth+=.02*math.cos(v*10.8+u*7.3)
                cliff_verts.append((x,depth,z+.035*math.sin(u*17+v*23)))
        for j in range(rows-1):
            for i in range(cols-1):
                a=j*cols+i
                cliff_faces.append((a,a+1,a+cols+1,a+cols))
        add({"name":"PhotoPBR_RockCliff","vertices":cliff_verts,"faces":cliff_faces},bank)
        # Broken rock shoulders, varied silhouette and projecting masses.
        for side in (-1,1):
            verts=[];faces=[]
            for j in range(19):
                v=j/18
                z=1.7-2.42*v
                for i in range(9):
                    u=i/8
                    x=side*(.80+u*.75+.18*math.sin(v*15+u*7))
                    y=.35+.045*math.sin(v*9+u*5)+.055*u
                    verts.append((x,y,z+.035*math.sin(v*18+u*9)))
            for j in range(18):
                for i in range(8):
                    a=j*9+i
                    faces.append((a,a+1,a+10,a+9) if side==1 else (a+1,a,a+9,a+10))
            add({"name":"CliffShoulder_%s"%("R" if side==1 else "L"),
                 "vertices":verts,"faces":faces},bank)
        # Pool is a curved terrain-following ring, not a square card.
        rings=[];faces=[]
        for j in range(9):
            radius=j/8
            for i in range(49):
                t=math.tau*i/48
                rings.append((radius*1.12*math.cos(t), .18+radius*.62*math.sin(t),
                              -.66+.015*math.sin(t*9)*radius))
        for j in range(8):
            for i in range(48):
                a=j*49+i;faces.append((a,a+1,a+50,a+49))
        add({"name":"IrregularPlungePool","vertices":rings,"faces":faces},water)
    world=bpy.context.scene.world
    world.color=(.24,.24,.24)
    light_data=bpy.data.lights.new("AreaKey","AREA");light=bpy.data.objects.new("AreaKey",light_data)
    bpy.context.collection.objects.link(light);light.location=(1.5,-3,5)
    light_data.energy=850;light_data.shape="DISK";light_data.size=5
    camera_data=bpy.data.cameras.new("Camera");camera=bpy.data.objects.new("Camera",camera_data)
    bpy.context.collection.objects.link(camera)
    bpy.context.scene.camera=camera
    return camera

manifest={"status":"PBR_CANDIDATE_NOT_APPROVED","source":"water_structural_redesign.py","verifiedCC0":["Ground021","Rock051"],"assets":{}}
for key in ("shallows","waterfall"):
    cam=scene(key);manifest["assets"][key]={}
    for lod,distance,ratio in (("near",6,.95),("mid",8,.55),("far",11,.23)):
        # Geometry LOD is a real decimated copy of each mesh.
        copies=[]
        for ob in list(bpy.context.scene.objects):
            if ob.type!="MESH":continue
            cp=ob.copy();cp.data=ob.data.copy();bpy.context.collection.objects.link(cp)
            mod=cp.modifiers.new("LOD","DECIMATE");mod.ratio=ratio
            bpy.context.view_layer.objects.active=cp
            bpy.ops.object.modifier_apply(modifier=mod.name)
            copies.append(cp)
        original=[o for o in bpy.context.scene.objects if o.type=="MESH" and o not in copies]
        for o in original:o.hide_render=True
        # Waterfall must be judged from a frontal three-quarter angle so the
        # detached flow and plunge pool are visible, not hidden by cliff relief.
        cam.location=(distance*.20,-distance*.94,distance*.65 if key=="shallows" else distance*.22)
        target=Vector((0,.2,.2)) if key=="waterfall" else Vector((0,0,0))
        cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
        bpy.context.scene.render.engine="CYCLES"
        bpy.context.scene.cycles.samples=24
        bpy.context.scene.render.resolution_x=400;bpy.context.scene.render.resolution_y=400
        bpy.context.scene.render.resolution_percentage=100
        bpy.context.scene.render.filepath=str(out/(key+"_"+lod+".png"))
        bpy.ops.render.render(write_still=True)
        # Merge by material to reduce waterfall draw calls on mobile.
        # Keep each material as a separate mesh so PBR water/foam remain distinct.
        groups={}
        for ob in copies:
            mat=ob.data.materials[0] if ob.data.materials else None
            groups.setdefault(mat.name if mat else "NONE",[]).append(ob)
        merged=[]
        for group in groups.values():
            if len(group)==1:
                merged.append(group[0]);continue
            bpy.ops.object.select_all(action="DESELECT")
            for ob in group:ob.select_set(True)
            bpy.context.view_layer.objects.active=group[0]
            bpy.ops.object.join()
            merged.append(bpy.context.view_layer.objects.active)
        copies=merged
        bpy.ops.object.select_all(action="DESELECT")
        for o in copies:o.select_set(True)
        bpy.context.view_layer.objects.active=copies[0]
        target_glb=out/(key+"_"+lod+".glb")
        bpy.ops.export_scene.gltf(filepath=str(target_glb),export_format="GLB",use_selection=True)
        manifest["assets"][key][lod]={"render":str(out/(key+"_"+lod+".png")),
                                      "glb":str(target_glb),
                                      "meshes":len(copies),
                                      "triangles":sum(len(p.vertices)-2 for ob in copies for p in ob.data.polygons)}
        for o in copies:bpy.data.objects.remove(o,do_unlink=True)
        for o in original:o.hide_render=False
(out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
print("STRUCTURAL_WATER_SHAPE_ONLY_EVIDENCE_READY; NO_APPROVAL")
