import bpy, math
import numpy as np
def maps(key, size=1024):
    rng=np.random.default_rng(sum(map(ord,key))+173)
    y,x=np.mgrid[0:size,0:size].astype(np.float32)/size
    h=np.zeros_like(x)
    for freq,amp in [(4,.34),(11,.22),(29,.15),(71,.10),(173,.06)]:
        for j in range(3):
            a,b=rng.integers(1,freq+1,2);h+=amp/3*np.sin(2*np.pi*(a*x+b*y)+rng.uniform(0,6.28))
    h+=rng.normal(0,.035,h.shape)
    if key=="bark":h+=.18*np.sin(2*np.pi*(48*x+1.5*np.sin(2*np.pi*y)))
    if key=="water":h=.12*np.sin(2*np.pi*(8*x+3*y))+.08*np.sin(2*np.pi*(3*x-13*y))
    colors={"leaf":(.17,.31,.075),"soil":(.30,.19,.10),"gravel":(.37,.34,.29),"stone":(.38,.39,.40),"bark":(.25,.13,.065),"snow":(.83,.89,.94),"charred":(.06,.045,.035),"ice":(.46,.68,.81),"water":(.045,.25,.36),"sand":(.64,.52,.34)}
    base=np.array(colors.get(key,colors["soil"]),dtype=np.float32)
    rgb=np.clip(base[None,None,:]*(1+h[:,:,None]*1.25),0,1)
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*3;dy=(np.roll(h,-1,0)-np.roll(h,1,0))*3
    n=np.stack([-dx,-dy,np.ones_like(h)],axis=-1);n/=np.linalg.norm(n,axis=-1,keepdims=True)
    rough=np.clip((.22 if key in ("water","ice") else .85)+h*.22,.05,1)
    def image(suffix,data,noncolor=False):
        im=bpy.data.images.new(key+"_"+suffix,width=size,height=size,alpha=True)
        if noncolor:im.colorspace_settings.name="Non-Color"
        rgba=np.ones((size,size,4),dtype=np.float32);rgba[:,:,:3]=data
        im.pixels.foreach_set(rgba.ravel());im.pack();return im
    return image("albedo",rgb),image("normal",n*.5+.5,True),image("roughness",rough[:,:,None],True)
_cache={}
def attach(material,key):
    if key not in _cache:_cache[key]=maps(key)
    material.use_nodes=True;nt=material.node_tree;bs=nt.nodes.get("Principled BSDF")
    for socket,im in zip(("Base Color","Normal","Roughness"),_cache[key]):
        t=nt.nodes.new("ShaderNodeTexImage");t.image=im
        if socket=="Normal":
            n=nt.nodes.new("ShaderNodeNormalMap");n.inputs["Strength"].default_value=.65;nt.links.new(t.outputs["Color"],n.inputs["Color"]);nt.links.new(n.outputs["Normal"],bs.inputs[socket])
        else:nt.links.new(t.outputs["Color"],bs.inputs[socket])
