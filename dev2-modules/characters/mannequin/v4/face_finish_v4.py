"""Export-compatible, independent facial material controls; no image transfer."""
import math
SCHEMA={
    "skin_normal_strength":(.10,1.,.48),"skin_subsurface":(0.,.12,.035),
    "brow_roughness":(.32,.8,.56),"lash_roughness":(.30,.75,.46),
    "eye_coat":(0.,.45,.13),"eye_coat_roughness":(.065,.35,.15),
    "eye_specular":(.15,.6,.30),"eye_normal_strength":(0.,.5,.18)}
def apply(cfg,skin,eye,brow,lash):
    if set(cfg)-set(SCHEMA)-{"brow_color","lash_color"}:raise ValueError("unknown face finish")
    params={}
    for k,(lo,hi,default) in SCHEMA.items():
        v=float(cfg.get(k,default))
        if not math.isfinite(v) or not lo<=v<=hi:raise ValueError(k)
        params[k]=v
    def color(key,default):
        c=list(map(float,cfg.get(key,default)))
        if len(c)!=3 or any(not math.isfinite(v) or not 0<=v<=1 for v in c):raise ValueError(key)
        return c
    def shader(m):return m.node_tree.nodes.get("Principled BSDF")
    def set_input(m,name,value):
        p=shader(m).inputs.get(name)
        if p is not None:p.default_value=value
    def strength(m,v):
        for node in m.node_tree.nodes:
            if node.type=="NORMAL_MAP":node.inputs["Strength"].default_value=v
    set_input(skin,"Subsurface Weight",params["skin_subsurface"])
    strength(skin,params["skin_normal_strength"])
    set_input(eye,"Coat Weight",params["eye_coat"])
    set_input(eye,"Coat Roughness",params["eye_coat_roughness"])
    set_input(eye,"Specular IOR Level",params["eye_specular"])
    strength(eye,params["eye_normal_strength"])
    for m,key,default in [(brow,"brow_color",(.045,.038,.031)),(lash,"lash_color",(.020,.015,.012))]:
        c=color(key,default);set_input(m,"Base Color",(*c,1));m.diffuse_color=(*c,1)
    set_input(brow,"Roughness",params["brow_roughness"])
    set_input(lash,"Roughness",params["lash_roughness"])
    return params
