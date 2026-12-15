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
    if family in ("stone","roof","floor"):
        rows=8 if family=="roof" else 5
        yy=y*rows;xx=x*(5 if family=="roof" else 3)+.5*np.floor(yy)
        edge=np.minimum(np.minimum(yy%1,1-yy%1),np.minimum(xx%1,1-xx%1))
        mortar=np.clip(edge/.035,0,1);h=h*.75+mortar*.25
    elif family=="wood":
        h+=.10*np.sin(2*np.pi*(x*19+low*.6))+.06*np.sin(2*np.pi*(x*41+mid*.25))
    source=Path(__file__).resolve().parents[2]/"assets/stage-source/materials"/(family+".png")
    if source.is_file():
        src=bpy.data.images.load(str(source),check_existing=False);src.scale(n,n)
        raw=np.empty(n*n*4,dtype=np.float32);src.pixels.foreach_get(raw)
        rgb=raw.reshape(n,n,4)[:,:,:3].copy();bpy.data.images.remove(src)
        rgb=np.clip(rgb*(.82+.35*h[:,:,None]),.02,.90)
        lum=rgb.mean(axis=2);h=.65*h+.35*lum
    else:rgb=np.clip(np.asarray(col,dtype=np.float32)[None,None,:]*(.68+.65*h[:,:,None]),.02,.92)
    if family in ("water","glass","flame"):h=.5+.08*(mid-.5)
    dx=(np.roll(h,-1,axis=1)-np.roll(h,1,axis=1))*3.5
    dy=(np.roll(h,-1,axis=0)-np.roll(h,1,axis=0))*3.5
    normal=np.stack((-dx,-dy,np.ones_like(h)),axis=2);normal=normal/np.linalg.norm(normal,axis=2,keepdims=True)*.5+.5
    roughmap=np.repeat(np.clip(rough+.16*(h-.5),.16,.98)[:,:,None],3,axis=2)
    name="shared_surface_"+family
    mat=bpy.data.materials.new(name);mat.use_nodes=True;nodes=mat.node_tree.nodes;links=mat.node_tree.links;bs=nodes.get("Principled BSDF")
    bs.inputs["Roughness"].default_value=rough;bs.inputs["Metallic"].default_value=metal
    bs.inputs["Base Color"].default_value=(*col,1);mat.diffuse_color=(*col,1)
    for channel,arr in (("Base Color",rgb),("Roughness",roughmap),("Normal",normal)):
        node=nodes.new("ShaderNodeTexImage");node.image=image(name+"_"+channel.replace(" ","_"),arr,channel!="Base Color");node.extension="REPEAT"
        if channel=="Normal":
            norm=nodes.new("ShaderNodeNormalMap");norm.inputs["Strength"].default_value=.32;links.new(node.outputs["Color"],norm.inputs["Color"]);links.new(norm.outputs["Normal"],bs.inputs[channel])
        else:links.new(node.outputs["Color"],bs.inputs[channel])
    if family=="flame":bs.inputs["Emission Color"].default_value=(1,.43,.07,1);bs.inputs["Emission Strength"].default_value=2.5
    return mat,{"material":name,"channels":["Base Color","Roughness","Normal"],"resolution":n,"metallic":metal,"method":"source texture or deterministic CPU PBR"}
def apply_shared_surfaces(scene):
    mats={};audit=[]
    for ob in scene.objects:
        if ob.type!="MESH":continue
        fam=family_for(ob.name)
        if fam not in mats:
            mats[fam],entry=material(fam);audit.append(entry)
        if ob.data.users>1:ob.data=ob.data.copy()
        ob.data.materials.clear();ob.data.materials.append(mats[fam])
        # Metric UVs keep texture scale consistent between different footprints.
        uv=ob.data.uv_layers.active or ob.data.uv_layers.new(name="MetricUV")
        for poly in ob.data.polygons:
            poly.material_index=0
            axes=sorted(range(3),key=lambda a:abs(poly.normal[a]))[:2]
            for li in poly.loop_indices:
                v=ob.data.vertices[ob.data.loops[li].vertex_index].co
                uv.data[li].uv=(v[axes[0]]*abs(ob.scale[axes[0]])/2,v[axes[1]]*abs(ob.scale[axes[1]])/2)
    return audit
