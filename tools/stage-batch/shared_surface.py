"""Shared metric UV and PBR materials for authored non-castle objects."""
import math
from pathlib import Path
import bpy
import numpy as np

PALETTE={
 "stone":((.34,.33,.30),.84,0.),"wood":((.34,.18,.075),.72,0.),
 "roof":((.15,.21,.27),.77,0.),"metal":((.36,.34,.29),.43,.75),
 "fabric":((.31,.09,.07),.86,0.),"leaf":((.14,.29,.065),.87,0.),
 "soil":((.32,.22,.13),.94,0.),"floor":((.40,.37,.32),.83,0.),
 "gravel":((.35,.34,.32),.88,0.),"glass":((.35,.57,.62),.25,0.),
 "water":((.09,.28,.38),.25,0.),"wax":((.75,.67,.42),.72,0.),
 "flame":((.85,.35,.07),.50,0.),"plaster":((.65,.61,.52),.88,0.),
 "ceramic":((.62,.51,.39),.46,0.),"paper":((.70,.61,.43),.92,0.),"leather":((.24,.115,.055),.79,0.),"brick":((.44,.22,.13),.87,0.),
}
def family_for(name):
    n=name.lower()
    if "flame" in n:return "flame"
    if "water" in n:return "water"
    if "glass" in n:return "glass"
    if "roof" in n or "spire" in n:return "roof"
    if "wood" in n or "bark" in n or "trunk" in n:return "wood"
    if "metal" in n or "iron" in n:return "metal"
    if "wax" in n:return "wax"
    if "ceramic" in n or "porcelain" in n:return "ceramic"
    if "paper" in n or "page" in n:return "paper"
    if "leather" in n:return "leather"
    if "brick" in n:return "brick"
    if any(k in n for k in ("fabric","pillow","mattress","cloth","banner","flower")):return "fabric"
    if any(k in n for k in ("leaf","foliage","grass","bush")):return "leaf"
    if "soil" in n or "mud" in n:return "soil"
    if "gravel" in n or "road" in n:return "gravel"
    if "plaster" in n:return "plaster"
    if "floor" in n or "paving" in n:return "floor"
    return "stone"
def smooth_noise(rng,n,grid):
    values=rng.random((grid,grid),dtype=np.float32)
    x=np.arange(n,dtype=np.float32)*grid/n
    q=np.floor(x).astype(int);t=x-q;t=t*t*(3-2*t)
    v=values[q[:,None]%grid,q[None,:]%grid]*(1-t[:,None])*(1-t[None,:])
    v+=values[(q[:,None]+1)%grid,q[None,:]%grid]*t[:,None]*(1-t[None,:])
    v+=values[q[:,None]%grid,(q[None,:]+1)%grid]*(1-t[:,None])*t[None,:]
    v+=values[(q[:,None]+1)%grid,(q[None,:]+1)%grid]*t[:,None]*t[None,:]
    return v.astype(np.float32)
def image(name,rgb,noncolor=False):
    n=rgb.shape[0]
    im=bpy.data.images.new(name,width=n,height=n,alpha=False)
    if noncolor:im.colorspace_settings.name="Non-Color"
    rgba=np.ones((n,n,4),dtype=np.float32);rgba[:,:,:3]=np.clip(rgb,0,1)
    im.pixels.foreach_set(rgba.ravel());im.update();im.pack()
    return im
def material(family,n=1024):
    col,rough,metal=PALETTE[family]
    rng=np.random.default_rng(1301+sum(ord(c) for c in family))
    low=smooth_noise(rng,n,8);mid=smooth_noise(rng,n,32);fine=smooth_noise(rng,n,128)
    h=.50+.18*(low-.5)+.14*(mid-.5)+.09*(fine-.5)
    y,x=np.mgrid[0:n,0:n].astype(np.float32)/n
    micro=smooth_noise(rng,n,256)
    if family not in ("glass","water","flame"):h+=.045*(micro-.5)
    if family=="wood":
        knots=np.sin(2*np.pi*(x*19+.24*np.sin(2*np.pi*y*3)+.18*low))
        h+=.035*knots
    if family in ("stone","brick","plaster"):
        h+=.032*np.maximum(0,(fine-.65)*3)
    mortar=None
    if family in ("stone","roof","floor","brick"):
        rows=8 if family in ("roof","brick") else 5
        yy=y*rows+.055*(mid-.5);xx=x*(5 if family in ("roof","brick") else 3)+.5*(np.floor(yy)%2)+.06*(low-.5)
        edge=np.minimum(np.minimum(yy%1,1-yy%1),np.minimum(xx%1,1-xx%1))
        mortar=np.clip(edge/.045,0,1);mortar=mortar*mortar*(3-2*mortar)
        blocks=rng.uniform(-.09,.09,(rows,5 if family in ("roof","brick") else 3))
        block=blocks[np.floor(yy).astype(int)%rows,np.floor(xx).astype(int)%blocks.shape[1]]
        h=h*.50+mortar*.33+block*mortar
    elif family=="wood":
        warp=.14*np.sin(2*np.pi*y)+low*.48
        h+=.07*np.sin(2*np.pi*(x*13+warp))+.04*np.sin(2*np.pi*(x*33+mid*.2))
    elif family in ("fabric","leather"):
        weave=np.sin(2*np.pi*x*96)*np.sin(2*np.pi*y*96)
        h+=.025*weave if family=="fabric" else .06*(fine-.5)
    elif family=="metal":
        h+=.025*np.sin(2*np.pi*(x*83+low*.2))+.04*(fine-.5)
    source=Path(__file__).resolve().parents[2]/"assets/stage-source/materials"/(family+".png")
    if source.is_file():
        src=bpy.data.images.load(str(source),check_existing=False);src.scale(n,n)
        raw=np.empty(n*n*4,dtype=np.float32);src.pixels.foreach_get(raw)
        rgb=raw.reshape(n,n,4)[:,:,:3].copy();bpy.data.images.remove(src)
        rgb=np.clip(rgb*(.82+.35*h[:,:,None]),.02,.90)
        lum=rgb.mean(axis=2);h=.65*h+.35*lum
    else:rgb=np.clip(np.asarray(col,dtype=np.float32)[None,None,:]*(.72+.60*h[:,:,None]),.02,.92)
    if mortar is not None and not source.is_file():
        joint=np.array((.23,.22,.20) if family!="roof" else (.065,.08,.10),dtype=np.float32)
        rgb=rgb*mortar[:,:,None]+joint[None,None,:]*(1-mortar[:,:,None])
    if family in ("water","glass","flame"):h=.5+.08*(mid-.5)
    strength={"stone":4.5,"brick":4.5,"wood":3.0,"metal":1.2,"fabric":1.8,"glass":.4,"water":.8}.get(family,2.5)*n/1024
    dx=(np.roll(h,-1,axis=1)-np.roll(h,1,axis=1))*strength
    dy=(np.roll(h,-1,axis=0)-np.roll(h,1,axis=0))*strength
    normal=np.stack((-dx,-dy,np.ones_like(h)),axis=2);normal=normal/np.linalg.norm(normal,axis=2,keepdims=True)*.5+.5
    roughmap=np.repeat(np.clip(rough+.22*(h-.5)+.035*(micro-.5),.16,.98)[:,:,None],3,axis=2)
    name="shared_surface_"+family
    mat=bpy.data.materials.new(name);mat.use_nodes=True;nodes=mat.node_tree.nodes;links=mat.node_tree.links;bs=nodes.get("Principled BSDF")
    bs.inputs["Roughness"].default_value=rough;bs.inputs["Metallic"].default_value=metal
    bs.inputs["Base Color"].default_value=(*col,1);mat.diffuse_color=(*col,1)
    for channel,arr in (("Base Color",rgb),("Roughness",roughmap),("Normal",normal)):
        node=nodes.new("ShaderNodeTexImage");node.image=image(name+"_"+channel.replace(" ","_"),arr,channel!="Base Color");node.extension="REPEAT"
        if channel=="Normal":
            norm=nodes.new("ShaderNodeNormalMap");norm.inputs["Strength"].default_value=.32;links.new(node.outputs["Color"],norm.inputs["Color"]);links.new(norm.outputs["Normal"],bs.inputs[channel])
        elif channel=="Roughness":
            sep=nodes.new("ShaderNodeSeparateColor");links.new(node.outputs["Color"],sep.inputs["Color"]);links.new(sep.outputs["Green"],bs.inputs[channel])
        else:links.new(node.outputs["Color"],bs.inputs[channel])
    if family=="flame":bs.inputs["Emission Color"].default_value=(1,.43,.07,1);bs.inputs["Emission Strength"].default_value=2.5
    return mat,{"material":name,"channels":["Base Color","Roughness","Normal"],"resolution":n,"metallic":metal,"method":"source texture with relief" if source.is_file() else "deterministic CPU PBR"}
def authored_pbr(mat):
    if not mat or not mat.use_nodes:return None
    nodes=mat.node_tree.nodes
    bs=next((n for n in nodes if n.type=="BSDF_PRINCIPLED"),None)
    if not bs:return None
    channels=["Base Color","Roughness","Normal"]
    if not all(bs.inputs[c].is_linked for c in channels):return None
    images=[n.image for n in nodes if n.type=="TEX_IMAGE" and n.image and n.image.size[0]>0]
    if len(images)<3:return None
    return {"material":mat.name,"channels":channels,"resolution":max(im.size[0] for im in images),"metallic":float(bs.inputs["Metallic"].default_value),"method":"preserved authored PBR"}
def apply_shared_surfaces(scene):
    mats={};audit={}
    for ob in scene.objects:
        if ob.type!="MESH":continue
        used={p.material_index for p in ob.data.polygons}
        existing=[authored_pbr(m) for i,m in enumerate(ob.data.materials) if i in used]
        if existing and all(existing) and ob.data.uv_layers:
            for entry in existing:audit[entry["material"]]=entry
            continue
        fam=ob.get("surface_family") or family_for(ob.name)
        if fam not in PALETTE:fam=family_for(ob.name)
        if fam not in mats:
            mats[fam],entry=material(fam,2048 if fam in ("stone","wood","roof","brick") else 1024);audit[entry["material"]]=entry
        if ob.data.users>1:ob.data=ob.data.copy()
        ob.data.materials.clear();ob.data.materials.append(mats[fam])
        uv=ob.data.uv_layers.active or ob.data.uv_layers.new(name="MetricUV")
        for poly in ob.data.polygons:
            poly.material_index=0
            axes=sorted(range(3),key=lambda a:abs(poly.normal[a]))[:2]
            # Wood grain follows the longest physical axis rather than the arbitrary local UV island.
            if fam=="wood":
                axes.sort(key=lambda a:ob.dimensions[a])
            for li in poly.loop_indices:
                v=ob.data.vertices[ob.data.loops[li].vertex_index].co
                uv.data[li].uv=(v[axes[0]]*abs(ob.scale[axes[0]])/2,v[axes[1]]*abs(ob.scale[axes[1]])/2)
    return list(audit.values())
