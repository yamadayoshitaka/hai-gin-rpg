import bpy, math, os
import numpy as np
def maps(key, size=None):
    size=int(size or os.environ.get('NATURE_TEXTURE_SIZE', '1024'))
    if size not in (256,512,1024,2048,4096):raise ValueError('invalid texture size')
    rng=np.random.default_rng(sum(map(ord,key))+173)
    y,x=np.mgrid[0:size,0:size].astype(np.float32)/size
    h=np.zeros_like(x)
    for freq,amp in [(4,.34),(11,.22),(29,.15),(71,.10),(173,.06)]:
        for j in range(3):
            a,b=rng.integers(1,freq+1,2);h+=amp/3*np.sin(2*np.pi*(a*x+b*y)+rng.uniform(0,6.28))
    # Periodic value noise: independent octave grids, smooth interpolation across wrap.
    for cells,weight in ((8,.16),(32,.11),(128,.07),(256,.035)):
        grid=rng.uniform(-1,1,(cells,cells)).astype(np.float32)
        t=np.arange(size,dtype=np.float32)*cells/size
        i=t.astype(np.int32);v=t-i;v=v*v*(3-2*v)
        a=grid[i[:,None],i[None,:]];b=grid[i[:,None],(i[None,:]+1)%cells]
        q=grid[(i[:,None]+1)%cells,i[None,:]];d=grid[(i[:,None]+1)%cells,(i[None,:]+1)%cells]
        h+=weight*((a*(1-v)+b*v)*(1-v[:,None])+(q*(1-v)+d*v)*v[:,None])
    if key=="bark":h+=.18*np.sin(2*np.pi*(48*x+1.5*np.sin(2*np.pi*y)))
    if key=="water":h=.12*np.sin(2*np.pi*(8*x+3*y))+.08*np.sin(2*np.pi*(3*x-13*y))
    colors={"leaf":(.17,.31,.075),"soil":(.30,.19,.10),"gravel":(.37,.34,.29),"stone":(.38,.39,.40),"bark":(.25,.13,.065),"snow":(.83,.89,.94),"charred":(.06,.045,.035),"ice":(.46,.68,.81),"water":(.045,.25,.36),"sand":(.64,.52,.34)}
    colors.update({"leaf_spring":(.31,.48,.10),"leaf_autumn":(.58,.23,.045),"leaf_winter":(.24,.29,.19),"pine":(.075,.19,.095),"birch":(.66,.64,.55),"moss":(.18,.27,.075),"mud":(.17,.105,.06),"cliff":(.31,.30,.28),"ash":(.14,.13,.12),"crack":(.11,.09,.07),"foam":(.84,.92,.95),"river":(.08,.28,.24),"deepsea":(.015,.07,.15),"shore":(.09,.43,.38),"drygrass":(.52,.42,.17),"flower":(.55,.24,.36)})
    if key in ("stone","cliff","crack"):
        h+=.15*np.tanh(8*np.sin(2*np.pi*(7*x+3*y+.2*np.sin(2*np.pi*5*y))))
    if key in ("leaf","leaf_spring","leaf_autumn","leaf_winter","pine","drygrass"):
        h+=.10*np.sin(2*np.pi*(31*x+7*y))*np.sin(2*np.pi*(3*x+41*y))
    if key=="birch":h+=.18*np.sin(2*np.pi*(2*x+35*y))
    if key in ("foam","river","deepsea","shore"):h+=.13*np.sin(2*np.pi*(11*x+5*y))
    # Fine stochastic surface detail; retain seamless edges and avoid increasing GPU texture size.
    detail=rng.uniform(-1,1,(size,size)).astype(np.float32)
    detail=(detail+np.roll(detail,1,axis=0)+np.roll(detail,1,axis=1))*.333333
    if key not in ("water","river","deepsea","shore","foam","ice"):
        h+=detail*(.032 if key in ("leaf","pine","drygrass") else .052)
    if key=="bark":
        furrow=np.sin(2*np.pi*(22*x+.7*np.sin(2*np.pi*y)+.15*np.sin(2*np.pi*3*y)))
        h-=.075*np.maximum(0,furrow)**6
    if key=="birch":
        h-=.06*np.maximum(0,np.sin(2*np.pi*(44*y+2*x)))**8
    # Periodic material-specific microstructure, without additional maps.
    if key in ("soil","mud","sand","gravel"):
        grain=np.sin(2*np.pi*(53*x+17*y))*np.sin(2*np.pi*(19*x-47*y))
        h+=grain*(.065 if key=="gravel" else .025)
    if key in ("water","river","deepsea","shore"):
        h=.055*np.sin(2*np.pi*(8*x+3*y))+.025*np.sin(2*np.pi*(3*x-13*y))+.012*np.sin(2*np.pi*(23*x+17*y))
    if key=="snow":h*=.35
    if key=="ash":h*=.6
    if key=="charred":h-=.08*np.maximum(0,np.sin(2*np.pi*(19*x+3*y)))**8
    if key=="ice":h*=.45
    if key=="moss":h+=.035*np.sin(2*np.pi*(37*x+11*y))*np.sin(2*np.pi*(13*x-29*y))
    base=np.array(colors.get(key,colors["soil"]),dtype=np.float32)
    rgb=np.clip(base[None,None,:]*(1+h[:,:,None]*1.25),0,1)
    if key in ("stone","cliff","gravel","soil","bark","birch","sand","charred","ash"):
        weathering=np.clip(.5+.5*h,0,1)
        rgb=np.clip(rgb*(1+weathering[:,:,None]*np.array([.045,.005,-.045],dtype=np.float32)),0,1)
    # Seamless macro colour variation, independent of fine normal detail.
    if key in ("leaf","leaf_spring","leaf_autumn","leaf_winter","soil","mud","gravel","cliff","sand"):
        macro=.55*np.sin(2*np.pi*(2*x+y))+.45*np.cos(2*np.pi*(x-3*y))
        tint=np.array([.10,.07,-.045],dtype=np.float32)
        rgb=np.clip(rgb*(1+macro[:,:,None]*tint),0,1)
    strength=1.2 if key in ("water","river","deepsea","shore","ice") else 3
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*strength*size/1024;dy=(np.roll(h,-1,0)-np.roll(h,1,0))*strength*size/1024
    n=np.stack([-dx,-dy,np.ones_like(h)],axis=-1);n/=np.linalg.norm(n,axis=-1,keepdims=True)
    rough=np.clip((.16 if key in ("water","shore","deepsea","river","ice") else .48 if key=="mud" else .93 if key in ("snow","drygrass","ash") else .85)+h*.22,.05,1)
    def image(suffix,data,noncolor=False):
        im=bpy.data.images.new(key+"_"+suffix,width=size,height=size,alpha=True)
        if noncolor:im.colorspace_settings.name="Non-Color"
        rgba=np.ones((size,size,4),dtype=np.float32);rgba[:,:,:3]=data
        im.pixels.foreach_set(rgba.ravel());im.update();im.pack();return im
    return image("albedo",rgb),image("normal",n*.5+.5,True),image("roughness",rough[:,:,None],True)
_cache={}
def attach(material,key):
    if key not in _cache:_cache[key]=maps(key)
    material.use_nodes=True;nt=material.node_tree;bs=nt.nodes.get("Principled BSDF")
    for socket,im in zip(("Base Color","Normal","Roughness"),_cache[key]):
        t=nt.nodes.new("ShaderNodeTexImage");t.image=im
        if socket=="Normal":
            n=nt.nodes.new("ShaderNodeNormalMap");n.inputs["Strength"].default_value=.65;nt.links.new(t.outputs["Color"],n.inputs["Color"]);nt.links.new(n.outputs["Normal"],bs.inputs[socket])
        elif socket=="Roughness":
            sep=nt.nodes.new("ShaderNodeSeparateColor");nt.links.new(t.outputs["Color"],sep.inputs["Color"]);nt.links.new(sep.outputs["Green"],bs.inputs[socket])
        else:nt.links.new(t.outputs["Color"],bs.inputs[socket])
