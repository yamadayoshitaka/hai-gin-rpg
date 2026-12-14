import bpy, sys, json, math
import numpy as np
from pathlib import Path
args=sys.argv[sys.argv.index("--")+1:]
src,out=map(Path,args)
bpy.ops.wm.open_mainfile(filepath=str(src.resolve()))
out.mkdir(parents=True,exist_ok=True)
palette={"water":((.035,.22,.32,1),.22),"stained_glass":((.4,.5,.7,1),.25),"banner":((.1,.2,.5,1),.9),"plaster":((.8,.75,.65,1),.9),"roof":((.28,.15,.10,1),.85),"floor":((.35,.28,.19,1),.8),"soil":((.23,.15,.09,1),.9),"gravel":((.32,.32,.30,1),.9),"fabric":((.25,.12,.10,1),.9),"stone":((.32,.29,.25,1),.85),"wood":((.24,.13,.065,1),.78),"metal":((.35,.37,.39,1),.35),"leaf":((.08,.19,.055,1),.82)}
palette.update({"ceramic":((.78,.76,.68,1),.28),"copper":((.55,.23,.09,1),.38),"leather":((.24,.09,.045,1),.75),"linen":((.65,.58,.45,1),.88),"iron":((.23,.25,.27,1),.48)})
palette.update({"carpet_red":((.42,.045,.055,1),.88),"carpet_blue":((.045,.13,.34,1),.88),"carpet_green":((.06,.25,.13,1),.88),"carpet_purple":((.23,.06,.29,1),.88),"carpet_gold":((.48,.28,.065,1),.88),"room_tile":((.62,.58,.49,1),.7),"door_oak":((.32,.17,.07,1),.72),"ceiling_plaster":((.68,.65,.58,1),.9)})
palette.update({"grass":((.12,.30,.045,1),.92),"flower_red":((.72,.04,.10,1),.65),"flower_gold":((.92,.55,.04,1),.65),"marble":((.73,.70,.65,1),.42),"wax":((.83,.74,.49,1),.65),"glass":((.38,.58,.68,1),.24)})
palette.update({"paper":((.76,.66,.46,1),.88),"painting":((.35,.24,.16,1),.75),"charcoal":((.045,.035,.025,1),.9),"flame":((1,.38,.04,1),.4)})
palette.update({"ashlar":((.48,.45,.40,1),.82),"royal_marble":((.62,.59,.53,1),.46)})
palette["map"]=((.72,.59,.36,1),.86)
palette["royal_crest"]=((.07,.12,.32,1),.83)
palette.update({"gilt":((.72,.43,.12,1),.29),"cut_limestone":((.49,.46,.40,1),.76),"slate":((.16,.19,.22,1),.72),"polished_oak":((.28,.14,.065,1),.42),"velvet":((.28,.025,.045,1),.92)})

def delivery_size(key):
    if key in ("stone","floor","roof","plaster","ceiling_plaster","room_tile","painting","map","royal_crest") or key.startswith("carpet_"):return 2048
    if key in ("wax","flame","flower_red","flower_gold","paper","charcoal"):return 512
    return 1024
def texture(key,color):
    dedicated=Path("assets/stage-source/materials")/(key+".png")
    audit=Path("stage-output/texture-intake/audit.json")
    if dedicated.is_file() and audit.is_file():
        rows=json.loads(audit.read_text())
        if any(r["material"]==key and r["status"]=="candidate" for r in rows):
            im=bpy.data.images.load(str(dedicated.resolve()),check_existing=True)
            if min(im.size)>=4096:
                # Keep 4K source intact; use repeated 1024px material tiles for mobile delivery.
                im.scale(delivery_size(key),delivery_size(key))
                im.pack()
                return im
    # Unsegmented sheet crops and their upscales must never be assigned as materials.
    size=delivery_size(key)
    rng=np.random.default_rng(42)
    y,x=np.mgrid[0:size,0:size].astype(np.float32)/size
    grain=rng.normal(0,.045,(size,size))
    if key.startswith("carpet_"):
        grain+=.08*np.sin(x*math.tau*128)*np.sin(y*math.tau*128)
        motif=(np.abs(np.sin(x*math.tau*2))+np.abs(np.sin(y*math.tau*2)))<.42
        grain+=.38*motif
    elif key=="room_tile":grain-=.32*((np.mod(x*4,1)<.035)|(np.mod(y*4,1)<.035))
    elif key in ("wood","floor","door_oak"):
        grain+=.065*np.sin(2*np.pi*(x*35+.3*np.sin(y*20)))+.045*np.sin(x*170+2*np.sin(y*13))
        grain-=.045*np.exp(-np.abs(np.sin(x*47+np.sin(y*9)))*12)
        knot=np.sqrt((np.sin(math.tau*x*3)*1.8)**2+(np.sin(math.tau*y*2)*.55)**2)
        grain+=.045*np.cos(knot*38)*np.exp(-knot*3)
    elif key=="roof":
        grain+=.18*np.cos(2*np.pi*x*4)-.25*(np.mod(y*5,1)<.08)
    elif key in ("stone","ashlar"):
        grain+=.025*np.sin(x*120+2*np.sin(y*31))*np.sin(y*95)+.035*np.sin(x*17+y*21)
        row=np.floor(y*8)
        u=np.mod(x*6+row*.5,1);v=np.mod(y*8,1)
        edge=np.minimum(np.minimum(u,1-u),np.minimum(v,1-v))
        grain-=.24*np.clip(1-edge/.035,0,1)
        grain+=.045*np.sin(np.floor(x*6+row*.5)*17.31+row*9.73)
        grain+=.025*np.sin(x*317+y*193+np.sin(y*71))
        grain+=.045*np.sin(math.tau*(x*3+y*2))*np.cos(math.tau*(x*2-y*5))
        grain-=.065*np.exp(-np.abs(np.sin(math.tau*(x*13+y*7)+.4*np.sin(math.tau*y*11)))*32)*(edge>.06)
    elif key in ("cut_limestone","slate"):
        grain*=.45
        grain+=.045*np.sin(math.tau*(x*7+y*3))+.025*np.cos(math.tau*(x*71-y*53))
        grain-=.07*np.exp(-np.abs(np.sin(math.tau*(x*11+y*4)))*28)
    elif key=="polished_oak":
        grain*=.5
        grain+=.09*np.sin(math.tau*(x*19+.15*np.sin(y*math.tau*3)))
    elif key=="velvet":
        grain*=.35
        grain+=.045*np.sin(math.tau*x*96)*np.cos(math.tau*y*96)
    elif key=="gilt":
        grain*=.18
        grain+=.018*np.sin(math.tau*(x*73+y*5))
    elif key in ("marble","royal_marble"):
        grain*=.32
        vein=np.abs(np.sin(x*9+y*7+1.4*np.sin(y*11)+.45*np.sin(x*31+y*17)))
        grain-=.09*np.exp(-vein*18)
    elif key=="grass":
        grain+=.075*np.sin(x*230+y*90)*np.sin(y*310)
        grain+=.09*np.sin(math.tau*(x*3+y*2))*np.cos(math.tau*y*5)
        grain+=.035*np.sin(math.tau*(x*173+y*67)+np.sin(math.tau*y*13))

    elif key=="leaf":
        grain*=.55
        grain+=.055*np.sin(x*83+2*np.sin(y*37))+.045*np.sin(y*121+x*31)
        grain+=.07*np.exp(-np.abs(np.sin(x*math.tau*7))*24)
    elif key in ("linen","fabric"):
        grain+=.055*np.sin(x*math.tau*128)*np.sin(y*math.tau*128)
        grain+=.025*(np.cos(x*math.tau*128)+np.cos(y*math.tau*128))
        grain+=.035*np.sin(math.tau*(x*4+y*2))*np.cos(math.tau*y*3)
    elif key in ("copper","iron","metal"):
        grain*=.55
        grain+=.035*np.sin(y*math.tau*96)
        grain+=.055*np.sin(math.tau*(x*3+y*2))*np.cos(math.tau*y*4)
        grain-=.075*(np.abs(np.sin(x*290+y*17))<.025)
    elif key=="leather":grain+=.10*np.sin(x*210+np.sin(y*180))*np.sin(y*230)
    elif key=="paper":grain+=.08*np.sin(x*450+y*23)+.04*np.sin(y*310)
    elif key=="painting":grain+=.18*np.sin(x*12+y*8)*np.cos(y*15)
    elif key=="ceramic": grain*=.18
    elif key in ("flower_red","flower_gold"):
        grain*=.22
        grain+=.035*np.sin(math.tau*(x*7+.15*np.sin(y*math.tau)))
        grain+=.06*np.cos(y*math.tau)
        grain+=.025*np.sin(math.tau*x*31)*np.cos(math.tau*y*2)
    else: grain+=.025*np.sin(y*400)
    # Periodic multiscale surface detail, avoiding visible tile-edge discontinuities.
    weather=np.sin(math.tau*(3*x+2*y))*np.cos(math.tau*(5*y-x))
    micro=np.sin(math.tau*(113*x+71*y))*np.cos(math.tau*(97*y-43*x))
    if key=="stone":
        grain+=.035*weather+.018*micro
        pits=np.maximum(0,np.sin(math.tau*(47*x+19*y))*np.cos(math.tau*(53*y-11*x))-.86)
        grain-=.22*pits
    elif key in ("wood","floor","door_oak"):
        grain+=.025*weather+.022*np.sin(math.tau*(83*x+.4*np.sin(math.tau*3*y)))
    elif key in ("iron","metal","copper"):
        grain+=.018*micro+.025*weather
    elif key in ("linen","fabric","banner","royal_crest") or key.startswith("carpet_"):
        grain+=.025*np.sin(math.tau*96*x)*np.cos(math.tau*96*y)
    # Shared multiscale weathering, with material-specific intensity.
    macro=np.sin(math.tau*(2*x+y))*np.cos(math.tau*(3*y-x))
    meso=np.sin(math.tau*(17*x+13*y))*np.cos(math.tau*(11*y-7*x))
    if key in ("stone","cut_limestone","slate","plaster","ceiling_plaster"):
        grain+=.055*macro+.022*meso
    elif key in ("grass","leaf","soil"):
        grain+=.10*macro+.035*meso
    elif key in ("wood","polished_oak","door_oak","floor"):
        grain+=.035*macro+.018*meso
    elif key in ("metal","iron","copper","gilt"):
        grain+=.018*macro
    if key=="ashlar":
        row=np.floor(y*8); u=np.mod(x*6+row*.5,1); v=np.mod(y*8,1)
        edge=np.minimum(np.minimum(u,1-u),np.minimum(v,1-v))
        grain+=.045*np.exp(-((edge-.045)/.018)**2)-.08*np.exp(-(edge/.018)**2)
    rgba=np.ones((size,size,4),dtype=np.float32)
    rgba[:,:,:3]=np.clip(np.array(color[:3])[None,None,:]*(1+grain[:,:,None]*2),0,1)
    if key in ("iron","metal","copper"):
        rust=np.clip((np.sin(x*31+np.sin(y*19))*np.cos(y*27)-.48)*.8,0,.65)
        rgba[:,:,:3]=rgba[:,:,:3]*(1-rust[:,:,None])+np.array([.42,.16,.055])*rust[:,:,None]
    if key=="royal_crest":
        u=x-.5;v=y-.5
        gold=(np.abs(u)>.44)|(np.abs(v)>.46)|((np.abs(u)+np.abs(v)*.7<.23)&(np.abs(u)+np.abs(v)*.7>.19))|((np.abs(u)<.025)&(np.abs(v)<.20))|((np.abs(v-.06)<.025)&(np.abs(u)<.13))
        rgba[gold,:3]=np.array([.83,.58,.15])
    if key=="map":
        coast=np.sin(x*13+np.sin(y*9))+np.cos(y*11+x*4)
        rgba[coast<-.25,:3]=(.28,.43,.49)
        rgba[np.abs(coast+.25)<.055,:3]=(.24,.18,.10)
        grid=(np.mod(x*8,1)<.009)|(np.mod(y*8,1)<.009)
        rgba[grid,:3]*=.72
        route=np.abs(y-(.5+.18*np.sin(x*8)))<.008
        rgba[route&(coast>=-.25),:3]=(.45,.15,.08)
    if key=="painting":
        # Original procedural landscape: sky, distant mountains, forest and river.
        horizon=.47+.045*np.sin(x*19)+.025*np.sin(x*43)
        sky=y>horizon
        rgb=rgba[:,:,:3]
        rgb[sky]=np.stack((.34+.35*y,.43+.28*y,.55+.24*y),axis=2)[sky]
        ridge=.38+.09*np.sin(x*11)+.04*np.sin(x*29)
        mountains=(y< horizon)&(y>ridge)
        rgb[mountains]=np.array([.24,.29,.32])
        meadow=y<=ridge
        rgb[meadow]=np.stack((.12+.15*y,.22+.25*y,.09+.12*y),axis=2)[meadow]
        river=meadow&(np.abs(x-(.55+.12*np.sin(y*12)))<(.025+.10*(.45-y)))
        rgb[river]=np.array([.31,.46,.53])
        sun=(x-.72)**2+(y-.76)**2<.035**2
        rgb[sun]=np.array([.96,.78,.39])
        rgb[:]=np.clip(rgb*(1+grain[:,:,None]*.45),0,1)
    im=bpy.data.images.new("review_texture_"+key,width=size,height=size,alpha=True)
    im.pixels.foreach_set(rgba.ravel());im.update()
    if size==4096:
        folder=out/"source-textures-4k";folder.mkdir(exist_ok=True)
        im.filepath_raw=str((folder/(key+".png")).resolve());im.file_format="PNG";im.save()
        im.scale(delivery_size(key),delivery_size(key))
    im.pack()
    return im
policy=json.loads(Path("assets/stage-source/object-lifecycle-policy.json").read_text())
for o in bpy.context.scene.objects:
    if o.type!="MESH": continue
    if True:
        key=next((k for k in sorted(palette,key=len,reverse=True) if k in o.name.lower()),"stone")
        o["material_fallback"]=not any(k in o.name.lower() for k in palette)
        if "stained_glass" in o.name.lower(): key="stained_glass"
        elif "banner" in o.name.lower(): key="banner"
        elif "plaster" in o.name.lower(): key="plaster"
        elif o.name.lower().startswith("metal_"): key="metal"
        elif o.name.lower().startswith("stone_"): key="stone"
        elif o.name.lower().startswith("wood_"): key="wood"
        elif "roof" in o.name.lower(): key="roof"
        elif "room_floor" in o.name.lower(): key="floor"
        name=o.name.lower()
        if name.startswith("foliage_"):key="leaf"
        elif name.startswith("grass_"):key="grass"
        elif name.startswith("flower_red_"):key="flower_red"
        elif name.startswith("flower_gold_"):key="flower_gold"
        elif "statue" in name or "lion_" in name:key="marble"
        if any(t in name for t in ("basin","latrine_base","dining_plate")):key="ceramic"
        elif any(t in name for t in ("bath_","cooking_pot","alchemy_vessel")):key="copper"
        elif any(t in name for t in ("cell_bar","weapon","gate_bar","chest_lock")):key="iron"
        elif "mattress" in name:key="linen"
        elif "fabric_book" in name:key="leather"
        elif name.startswith("paper_wall_map"):key="map"
        elif name.startswith("paper_"):key="paper"
        elif name.startswith("painting_"):key="painting"
        elif name.startswith("ceramic_"):key="ceramic"
        elif name.startswith("flame_"):key="flame"
        if "banner_royal_crest" in name:key="royal_crest"
        if "fabric_carpet_" in name:key=next((k for k in palette if k.startswith("carpet_") and k in name),key)
        elif "stone_room_floor" in name:key="room_tile"
        elif "wood_room_door" in name:key="door_oak"
        elif "ceiling" in name:key="ceiling_plaster"
        if any(t in name for t in ("gilt","crest_petal","crest_boss","throne_arm_finial","throne_upholstery_stud")):key="gilt"
        elif name.startswith("stone_") and any(t in name for t in ("carved","capital","cornice","panel_border","fluting")):key="cut_limestone"
        elif name.startswith("roof_"):key="slate"
        elif name.startswith("wood_") and any(t in name for t in ("throne","desk","royal","bookcase")):key="polished_oak"
        elif name.startswith("fabric_throne"):key="velvet"
        if name.startswith(("stone_outer_wall","stone_north_wall","stone_south_wall","stone_room_wall")):key="ashlar"
        elif name.startswith("stone_throne_dais"):key="royal_marble"
        color,rough=palette[key]
        mat=bpy.data.materials.get("review_"+key)
        if mat is None:
            mat=bpy.data.materials.new("review_"+key);mat.use_nodes=True
            n=mat.node_tree.nodes;links=mat.node_tree.links
            bs=n.get("Principled BSDF");bs.inputs["Base Color"].default_value=color;bs.inputs["Roughness"].default_value=rough
            if key=="flame":
                bs.inputs["Emission Color"].default_value=(1,.25,.015,1);bs.inputs["Emission Strength"].default_value=2
            bs.inputs["Metallic"].default_value=.75 if key in ("metal","copper","iron","gilt") else 0
            noise=n.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=35
            bump=n.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.18;bump.inputs["Distance"].default_value=.025
            links.new(noise.outputs["Fac"],bump.inputs["Height"])
            tex=n.new("ShaderNodeTexImage");tex.image=texture(key,color);tex.extension="REPEAT";tex.interpolation="Linear"
            uv=n.new("ShaderNodeTexCoord");links.new(uv.outputs["UV"],tex.inputs["Vector"])
            links.new(tex.outputs["Color"],bs.inputs["Base Color"])
            # Bake a portable tangent-space normal map from the actual material image.
            w,h=tex.image.size
            pixels=np.empty(w*h*4,dtype=np.float32);tex.image.pixels.foreach_get(pixels)
            lum=pixels.reshape(h,w,4)[:,:,:3] @ np.array([.2126,.7152,.0722],dtype=np.float32)
            lum=(4*lum+np.roll(lum,1,0)+np.roll(lum,-1,0)+np.roll(lum,1,1)+np.roll(lum,-1,1))/8
            relief={"stone":3.2,"ashlar":3.2,"royal_marble":.7,"room_tile":2.8,"wood":2.1,"floor":2.0,"linen":1.3,"fabric":1.3,"marble":.7,"ceramic":.5}.get(key,1.4)
            gx=(np.roll(lum,-1,axis=1)-np.roll(lum,1,axis=1))*relief
            gy=(np.roll(lum,-1,axis=0)-np.roll(lum,1,axis=0))*relief
            length=np.sqrt(1+gx*gx+gy*gy)
            rgba=np.ones((h,w,4),dtype=np.float32)
            rgba[:,:,0]=.5-.5*gx/length;rgba[:,:,1]=.5-.5*gy/length;rgba[:,:,2]=.5+.5/length
            normal_image=bpy.data.images.new("normal_"+key,width=w,height=h,alpha=False)
            normal_image.colorspace_settings.name="Non-Color";normal_image.pixels.foreach_set(rgba.ravel());normal_image.update();normal_image.pack()
            nt=n.new("ShaderNodeTexImage");nt.image=normal_image;nt.extension="REPEAT"
            nm=n.new("ShaderNodeNormalMap");nm.inputs["Strength"].default_value={"stone":.85,"ashlar":.85,"royal_marble":.22,"room_tile":.75,"wood":.55,"marble":.22,"leaf":.35,"ceramic":.15}.get(key,.45)
            links.new(uv.outputs["UV"],nt.inputs["Vector"]);links.new(nt.outputs["Color"],nm.inputs["Color"]);links.new(nm.outputs["Normal"],bs.inputs["Normal"])
            rough_pixels=np.ones((h,w,4),dtype=np.float32)
            rough_pixels[:,:,:3]=np.clip(rough+(lum-.5)*(.55 if key in ("stone","wood","iron") else .22),.12,1)[:,:,None]
            ri=bpy.data.images.new("roughness_"+key,width=w,height=h,alpha=False)
            ri.colorspace_settings.name="Non-Color";ri.pixels.foreach_set(rough_pixels.ravel());ri.update();ri.pack()
            rt=n.new("ShaderNodeTexImage");rt.image=ri;rt.extension="REPEAT"
            links.new(uv.outputs["UV"],rt.inputs["Vector"]);links.new(rt.outputs["Color"],bs.inputs["Roughness"])
        if "lantern_warm_diffuser" in name:
            key="stone"
            bs=mat.node_tree.nodes.get("Principled BSDF")
            mat=mat.copy();mat.name="lantern_diffuser"
            bs=mat.node_tree.nodes.get("Principled BSDF")
            bs.inputs["Emission Color" if "Emission Color" in bs.inputs else "Emission"].default_value=(1,.48,.12,1)
            bs.inputs["Emission Strength"].default_value=.25
        o.data.materials.clear()
        o.data.materials.append(mat)
    # World-scale planar UVs: repeat material tiles rather than stretch one image over a wall.
    if not o.data.uv_layers: o.data.uv_layers.new(name="MaterialUV")
    uv=o.data.uv_layers.active.data
    tile={"ashlar":4.8,"royal_marble":1.4,"stone":1.8,"cut_limestone":.8,"wood":1.1,"polished_oak":.65,"roof":1.0,"slate":.75,"floor":1.0,"metal":.5,"gilt":.3,"velvet":.45,"leaf":.5}.get(key,1.0)
    bounds=[o.matrix_world @ v.co for v in o.data.vertices]
    lo=[min((v[i] for v in bounds),default=0) for i in range(3)]
    hi=[max((v[i] for v in bounds),default=0) for i in range(3)]
    for face in o.data.polygons:
        normal=o.matrix_world.to_3x3().inverted_safe().transposed() @ face.normal
        axis=max(range(3),key=lambda i:abs(normal[i]))
        axes=[i for i in range(3) if i!=axis]
        for li in face.loop_indices:
            v=o.matrix_world @ o.data.vertices[o.data.loops[li].vertex_index].co
            if key in ("royal_crest","painting","map") or key.startswith("carpet_"):
                uv[li].uv=tuple((v[i]-lo[i])/max(hi[i]-lo[i],1e-6) for i in axes)
            else:uv[li].uv=(v[axes[0]]/tile,v[axes[1]]/tile)
    # Preserve material identity across decorative and structural meshes.
    o["pbr_material_family"]=key
    o["pbr_texture_tile_m"]=tile
    name=o.name.lower()
    surface="glass" if "glass" in name else "fabric" if any(t in name for t in ("fabric","carpet","runner","banner")) else {"ashlar":"stone","royal_marble":"stone"}.get(key,key)
    o["surface_material"]=surface
    o["projectile_collision"]=surface!="fabric"
    o["damageable"]=True
    o["damage_hp"]={"glass":15,"fabric":20,"wood":80,"stone":350,"metal":250}.get(surface,100)
    o["damage_response"]={"glass":"shatter","fabric":"tear","wood":"splinter","stone":"chip","metal":"dent"}.get(surface,"break")
    rule=policy["materials"].get({"leaf":"vegetation","floor":"wood","roof":"stone","stained_glass":"glass","banner":"fabric"}.get(surface,surface),{})
    o["damage_hp"]=rule.get("hp",o["damage_hp"])
    o["combustible"]=rule.get("combustible",False)
    o["damage_multipliers_json"]=json.dumps(rule.get("damageMultipliers",{}))
    o["lifecycle_states_json"]=json.dumps(policy["states"]+(["burning","charred"] if o["combustible"] else []))
    o["collision_shape"]="mesh"
    o["weatherable"]=surface in ("stone","wood","metal","roof","floor")
    if o.get("break_removes_collision"):o["damage_hp"]=80
    o.data.calc_loop_triangles()
# Generate portable UVs for meshes lacking them.
for o in bpy.context.scene.objects:
    if o.type!="MESH" or o.data.uv_layers: continue
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True);bpy.context.view_layer.objects.active=o
    bpy.ops.object.mode_set(mode="EDIT");bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project();bpy.ops.object.mode_set(mode="OBJECT")
# Share only geometrically and visually identical prop meshes, including UVs.
import hashlib
shared={}
for o in bpy.context.scene.objects:
    if o.type!="MESH" or not any(k in o.name.lower() for k in ("fork","knife","goblet","plate","book","candle","clock","rivet","scroll","vase","jar")):continue
    m=o.data
    signature=repr((tuple(tuple(round(c,6) for c in v.co) for v in m.vertices),tuple((tuple(p.vertices),p.material_index,p.use_smooth) for p in m.polygons),tuple(tuple(round(c,6) for c in u.uv) for u in m.uv_layers.active.data),tuple(a.name for a in m.materials)))
    key=hashlib.sha256(signature.encode()).hexdigest()
    if key in shared:o.data=shared[key]
    else:shared[key]=m
(out/"prop-sharing.json").write_text(json.dumps({"unique_meshes":len(shared),"prop_instances":sum(o.type=="MESH" and o.data in shared.values() for o in bpy.context.scene.objects)}))
bpy.ops.wm.save_as_mainfile(filepath=str((out/"material-review.blend").resolve()))
bpy.ops.export_scene.gltf(filepath=str((out/"material-review.glb").resolve()),export_format="GLB",export_extras=True,export_lights=True,export_image_format="AUTO")
# Export full state GLBs for the castle; other assets use shared runtime texture variants to limit deployment size.
if src.name.startswith("castle_design"):
    originals=[]
    for mat in bpy.data.materials:
        if not mat.name.startswith("review_") or not mat.use_nodes:continue
        bs=mat.node_tree.nodes.get("Principled BSDF")
        link=bs.inputs["Base Color"].links
        if link and link[0].from_node.type=="TEX_IMAGE":
            node=link[0].from_node;originals.append((mat,bs,node,node.image))
    for state in ("aged","charred","ruined","burning"):
        generated=[]
        for mat,bs,node,base in originals:
            source=Path("assets/stage-source/materials")/(mat.name.removeprefix("review_")+".png")
            high=bpy.data.images.load(str(source.resolve()),check_existing=False) if source.is_file() else None
            if high is not None and min(high.size)<4096:
                bpy.data.images.remove(high);high=None
            image=high if high is not None else base
            w,h=image.size
            raw=np.empty(w*h*4,dtype=np.float32);image.pixels.foreach_get(raw)
            rgba=raw.reshape(h,w,4).copy()
            y,x=np.mgrid[0:h,0:w].astype(np.float32)
            x/=w;y/=h
            mask=(.5+.5*np.sin(x*math.tau*7+np.sin(y*math.tau*3)))*(.5+.5*np.cos(y*math.tau*5))
            key=mat.name
            burnt=state in ("charred","burning")
            tint=np.array((.30,.23,.18) if burnt else ((.45,.31,.18) if "metal" in key else (.36,.48,.23)),dtype=np.float32)
            strength=(.35+.5*mask) if burnt else (.12+.45*mask)
            rgba[:,:,:3]=rgba[:,:,:3]*(1-strength[:,:,None])+tint[None,None,:]*strength[:,:,None]
            if state in ("aged","ruined") and any(k in key for k in ("stone","roof","plaster")):
                cracks=np.abs(np.sin(x*math.tau*9+np.sin(y*math.tau*7)*.8))<(.065 if state=="ruined" else .025)
                rgba[cracks,:3]*=.25
            im=bpy.data.images.new(state+"_"+key,width=w,height=h,alpha=False)
            im.pixels.foreach_set(rgba.ravel());im.update()
            if high is not None:
                folder=out/"state-textures-4k";folder.mkdir(exist_ok=True)
                im.filepath_raw=str((folder/(state+"_"+key+".png")).resolve());im.file_format="PNG";im.save()
                bpy.data.images.remove(high)
            im.scale(delivery_size(key),delivery_size(key));im.pack();node.image=im;generated.append(im)
            if state=="burning" and any(k in key for k in ("wood","fabric","leaf","banner")):
                bs.inputs["Emission Color" if "Emission Color" in bs.inputs else "Emission"].default_value=(.6,.08,.005,1)
                if "Emission Strength" in bs.inputs:bs.inputs["Emission Strength"].default_value=.25
        bpy.ops.export_scene.gltf(filepath=str((out/("state-"+state+".glb")).resolve()),export_format="GLB",export_extras=True,export_lights=True,export_image_format="JPEG",export_jpeg_quality=85)
        for mat,bs,node,base in originals:
            node.image=base
            bs.inputs["Emission Color" if "Emission Color" in bs.inputs else "Emission"].default_value=(0,0,0,1)
        for im in generated:bpy.data.images.remove(im)
import struct
with (out/"material-review.glb").open("rb") as stream:
    header=stream.read(20)
    length,kind=struct.unpack_from("<II",header,12)
    doc=json.loads(stream.read(length))
if not any(m.get("normalTexture") for m in doc.get("materials",[])):
    raise RuntimeError("GLB missing baked normal maps")
if not doc.get("images") or not doc.get("textures"):
    raise RuntimeError("GLB missing embedded textures")
for material in doc.get("materials",[]):
    if "baseColorTexture" not in material.get("pbrMetallicRoughness",{}):
        raise RuntimeError("GLB material missing base color texture: "+material.get("name",""))
(out/"material-audit.json").write_text(json.dumps({"status":"review_only","source":str(src),"triangles":sum(len(o.data.loop_triangles) for o in bpy.context.scene.objects if o.type=="MESH"),"limitations":["native material patch gate 512px per axis; undersized source rejected; procedural preview only when source unavailable","procedural bump may not export to GLB","visual match unverified","AI enhanced candidates are not approved seamless materials"]},indent=2))

# Portable mesh and texture coverage regression report.
issues=[];fallbacks=[];counts={"mesh_objects":0,"textured_objects":0,"unresolved_placement":0}
for o in bpy.context.scene.objects:
    if o.type!="MESH":continue
    counts["mesh_objects"]+=1
    if o.get("material_fallback"):fallbacks.append(o.name)
    if o.get("placement_unresolved"):counts["unresolved_placement"]+=1
    valid=bool(o.data.uv_layers) and bool(o.data.materials) and all(m and m.use_nodes and any(n.type=="TEX_IMAGE" and n.image and min(n.image.size)>0 for n in m.node_tree.nodes) for m in o.data.materials)
    if valid:
        valid=all(math.isfinite(c) for u in o.data.uv_layers.active.data for c in u.uv)
    if valid:counts["textured_objects"]+=1
    else:issues.append(o.name)
(out/"coverage-regression.json").write_text(json.dumps({"counts":counts,"missing_texture_or_uv":issues,"material_fallbacks":fallbacks,"delivery_resolution":{k:delivery_size(k) for k in palette},"visual_review_required":True},indent=2))
if issues:raise RuntimeError("Texture coverage failure: "+str(issues[:20]))
