import bpy, numpy as np, math, json, os, sys, hashlib
from pathlib import Path
from mathutils import Vector
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
R=Path(os.environ["P276_WORK"]); O=R/"output"; O.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
z=np.load(R/"source/iris_input.npz"); g=np.load(R/"source/iris_P224_grid.npz")["grid"].copy()
H,W=g.shape[:2]; orig=g.copy(); y=g[:,:,1]; x=g[:,:,0]; zz=g[:,:,2]
# Smooth only local high-frequency relief; preserve original front anatomical features.
front=np.maximum(0,np.cos(np.arange(W)*2*np.pi/W))[None,:]
neck=np.clip((y-182)/21,0,1)*np.clip((262-y)/10,0,1)
rear=1-front**4
region=np.clip(.72*neck*rear+.40*np.exp(-((y-95)/28)**2)*rear+.42*np.exp(-((y-155)/23)**2)*rear,0,.8)
for k in (0,2):
 sm=gaussian_filter(g[:,:,k],(3.2,2.2),mode=("nearest","wrap"))
 g[:,:,k]+=region*(sm-g[:,:,k])
def rough(a):
 q=a[:,:,[0,2]]; d=np.roll(q,1,1)+np.roll(q,-1,1)-2*q; b=q[2:]+q[:-2]-2*q[1:-1]; return float(np.sqrt(np.mean(d*d))),float(np.sqrt(np.mean(b*b)))
def mat(name,color,rough=.52):
 m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get("Principled BSDF");p.inputs["Base Color"].default_value=(*color,1);p.inputs["Roughness"].default_value=rough;return m
def mesh(name,v,f,m):
 me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.update();o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o);o.data.materials.append(m)
 for p in me.polygons:p.use_smooth=True
 return o
def coords(a):return np.stack([a[...,0],-a[...,2],230.4-a[...,1]],-1)/680.
def head(a,name,m):
 v=coords(a).reshape(-1,3).tolist();v.extend([coords(a[0].mean(0)).tolist(),coords(a[-1].mean(0)).tolist()]);f=[]
 for i in range(H-1):
  for j in range(W):
   k=(j+1)%W;f.append((i*W+j,(i+1)*W+j,(i+1)*W+k,i*W+k))
 for j in range(W):
  k=(j+1)%W;f.extend([(H*W,j,k),(H*W+1,(H-1)*W+k,(H-1)*W+j)])
 o=mesh(name,v,f,m);bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.object.mode_set(mode="EDIT");bpy.ops.mesh.select_all(action="SELECT");bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.object.mode_set(mode="OBJECT");o.select_set(False)
 uv=o.data.uv_layers.new(name="UV_Iris")
 for p in o.data.polygons:
  ids=[o.data.loops[k].vertex_index for k in p.loop_indices]; seam=any(i<W*H and i%W==W-1 for i in ids) and any(i<W*H and i%W==0 for i in ids)
  for k,i in zip(p.loop_indices,ids):
   uv.data[k].uv=(.5,1 if i==H*W else 0) if i>=H*W else ((W if seam and i%W==0 else i%W)/W,1-(i//W)/(H-1))
 return o
skin=mat("Iris_skin_multiview_UV",(.65,.43,.34),.6)
# UV atlas via six calibrated views, normal-facing and foreground-constrained.
T=1024; rr,cc=np.meshgrid(np.linspace(0,H-1,T),np.arange(T)*W/(T-1),indexing="ij")
ext=np.concatenate([g,g[:,:1]],axis=1); p=np.stack([map_coordinates(ext[:,:,k],[rr,cc],order=1,mode="nearest") for k in range(3)],-1)
dx=np.roll(g,-1,axis=1)-np.roll(g,1,axis=1);dy=np.gradient(g,axis=0);n=np.cross(dx,dy);n/=np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-9)
if n[H//3,0,2]<0:n=-n
ne=np.concatenate([n,n[:,:1]],axis=1);nn=np.stack([map_coordinates(ne[:,:,k],[rr,cc],order=1,mode="nearest") for k in range(3)],-1)
col=np.zeros((T,T,3));wt=np.zeros((T,T))
for i,t in enumerate(z["theta"]):
 right=np.array([np.cos(t),0,np.sin(t)]);cam=np.array([-np.sin(t),0,np.cos(t)])
 u=160+p@right;v=p[:,:,1]
 mask=map_coordinates(z["mask"][i].astype(float),[v,u],order=0,mode="constant")>0
 w=np.clip(nn@cam,0,1)**7*mask
 if i==0:w*=2
 rgb=np.stack([map_coordinates(z["img"][i,:,:,k].astype(float),[v,u],order=1,mode="nearest") for k in range(3)],-1)
 col+=rgb*w[:,:,None];wt+=w
tex=np.where(wt[:,:,None]>1e-5,col/np.maximum(wt[:,:,None],1e-5),np.array([211,170,145]))
tex=np.clip(tex,0,255).astype("uint8");Image.fromarray(tex).save(O/"iris_skin_atlas.png")
im=bpy.data.images.load(str(O/"iris_skin_atlas.png"));im.pack();nd=skin.node_tree.nodes.new("ShaderNodeTexImage");nd.image=im;skin.node_tree.links.new(nd.outputs["Color"],skin.node_tree.nodes.get("Principled BSDF").inputs["Base Color"])
o=head(g,"Iris_head",skin)
# Source-specific approximate layered ash-blond bob. Sample palette from isolated groom source; no old hair mesh.
rgb=np.array(Image.open(R/"actions/03_groom/front.webp").convert("RGB"));pix=rgb[(rgb[:,:,0].astype(float)-rgb[:,:,2]>18)&(rgb[:,:,0]>95)&(rgb[:,:,0]<235)];palette=np.percentile(pix,[25,50,75],axis=0)/255
def linear(v):return tuple(float((c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4)) for c in v)
hairm=[mat("Groom_ash_blond_%d"%i,linear(c),.48) for i,c in enumerate(palette)]
rng=np.random.default_rng(276);hv=[];hf=[];hi=[]
def strand(start,end,sw,width,depth,shade):
 # scalp-following paths with variable termination, asymmetric swept fringe.
 pts=[]; prev=None
 for t in np.linspace(0,1,25):
  row=start+(end-start)*t; angle=sw[0]+sw[1]*t+sw[2]*np.sin(np.pi*t)
  j=angle*W/(2*np.pi)%W;r=int(np.clip(row,0,H-2));a=row-r;k=int(j);b=j-k
  q=(1-a)*((1-b)*g[r,k]+b*g[r,(k+1)%W])+a*((1-b)*g[r+1,k]+b*g[r+1,(k+1)%W])
  q[0]+=np.sin(angle)*(depth+2*np.sin(np.pi*t));q[2]+=np.cos(angle)*(depth+2*np.sin(np.pi*t));q[1]-=3*(1-t)
  pts.append(coords(q))
 base=len(hv)
 for k,p in enumerate(pts):
  t=k/24; tangent=Vector(pts[min(k+1,24)]-pts[max(k-1,0)]).normalized();out=Vector((p[0],p[1],0)).normalized();side=tangent.cross(out).normalized();out=side.cross(tangent).normalized()
  w=width*(.35+.65*np.sin(np.pi*t)**.6)*(1-t)**.35+.00008
  for j in range(6):
   ang=j*math.pi/3;hv.append(tuple(Vector(p)+side*w*math.cos(ang)+out*w*.32*math.sin(ang)))
 for k in range(24):
  for j in range(6):hf.append((base+k*6+j,base+k*6+(j+1)%6,base+(k+1)*6+(j+1)%6,base+(k+1)*6+j));hi.append(shade)
for k in range(440):
 a=2*np.pi*k/440+rng.normal(0,.018); f=max(0,math.cos(a)); end=152-65*f**5+rng.uniform(-11,10)
 # leave center face open; longer side and rear hair.
 start=rng.uniform(3,20);sweep=(.45 if math.sin(a)>=0 else -.30)*f+.12*np.sin(a)
 strand(start,end,(a,sweep,.17*np.sin(a)),rng.uniform(.0013,.0031),rng.uniform(3.5,8.5),int(rng.integers(0,3)))
hair=mesh("Iris_independent_layered_bob",hv,hf,hairm[0])
for m in hairm[1:]:hair.data.materials.append(m)
for p,i in zip(hair.data.polygons,hi):p.material_index=i
hair.shape_key_add(name="Basis"); sway=hair.shape_key_add(name="groom_sway")
for b,v in zip(hair.data.shape_keys.key_blocks[0].data,sway.data):v.co.x+=.004*max(0,min(1,(.19-b.co.z)/.12))**2
# Preliminary real shape keys, with approximate landmarks in the calibrated frontal frame.
o.shape_key_add(name="Basis");base=np.array([tuple(v.co) for v in o.data.vertices]);X=base[:,0]*680+160;Y=230.4-base[:,2]*680;Z=-base[:,1]*680
f=np.clip((Z-8)/45,0,1)**3
def ga(cx,cy,wx,wy):return np.exp(-((X-cx)/wx)**2-((Y-cy)/wy)**2)*f
mouth=ga(159,177,21,8);lower=ga(159,184,19,12);corn=ga(143,177,5,6)+ga(175,177,5,6);eyeL=ga(134,130,13,5);eyeR=ga(182,130,13,5);brow=ga(134,119,15,6)+ga(182,119,15,6)
def key(name,dx=0,dy=0,dz=0):
 v=base.copy();v[:,0]+=np.broadcast_to(dx,(len(v),))/680;v[:,2]-=np.broadcast_to(dy,(len(v),))/680;v[:,1]-=np.broadcast_to(dz,(len(v),))/680
 k=o.shape_key_add(name=name);k.data.foreach_set("co",v.astype(np.float32).ravel());return k
for label in ["joy","anger","sad","fun"]:
 for j,amp in enumerate([.35,.65,1.0],1):
  if label in ("joy","fun"):key(f"{label}_{j}",amp*np.sign(X-159)*corn*2,-amp*corn*(3 if label=="joy" else 2)+amp*lower*(1 if label=="fun" else 0),amp*mouth*.6)
  elif label=="anger":key(f"{label}_{j}",-amp*np.sign(X-159)*brow,amp*brow*2+amp*corn,0)
  else:key(f"{label}_{j}",0,amp*corn*3-amp*brow*2,0)
for name,wide,drop,pro in [("A",1,7,1),("I",4,2,0),("U",-3,2,3),("E",3,4,0),("O",-2,6,4)]:
 key(name,np.sign(X-159)*mouth*wide,lower*drop,mouth*pro)
key("blink",0,3*(eyeL+eyeR),0);key("wink_L",0,3*eyeL,0);key("wink_R",0,3*eyeR,0)
# All keys are actual mesh morphs, not a claim of complete ocular/oral topology.
for k in list(o.data.shape_keys.key_blocks)[1:]:
 for frame,val in [(1,0),(15,1),(30,0)]:
  k.value=val;k.keyframe_insert("value",frame=frame)
 act=o.data.shape_keys.animation_data.action;act.name=k.name
 tr=o.data.shape_keys.animation_data.nla_tracks.new();tr.name=k.name;tr.strips.new(k.name,1,act);tr.mute=True;o.data.shape_keys.animation_data.action=None;k.value=0
# render actual geometry from the four primary views and action review.
scene=bpy.context.scene;scene.render.engine="CYCLES";scene.cycles.samples=12
scene.render.resolution_x=480;scene.render.resolution_y=480;scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new("Studio");scene.world.use_nodes=True;scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.24,.24,.24,1);scene.world.node_tree.nodes["Background"].inputs[1].default_value=.6
def point(obj,p):obj.rotation_euler=(Vector(p)-obj.location).to_track_quat("-Z","Y").to_euler()
for loc,power,size in [((-.45,-.65,.8),32,.65),((.5,-.3,.45),20,.5),((0,.45,.65),30,.4)]:
 bpy.ops.object.light_add(type="AREA",location=loc);l=bpy.context.object;l.data.energy=power;l.data.shape="DISK";l.data.size=size;point(l,(0,0,.1))
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type="ORTHO";cam.data.ortho_scale=.40;scene.camera=cam
def render(name,angle=0,bald=False,action=None):
 hair.hide_render=bald
 for k in list(o.data.shape_keys.key_blocks)[1:]:k.value=float(k.name==action)
 a=math.radians(angle);cam.location=(math.sin(a)*1.3,-math.cos(a)*1.3,.13);point(cam,(0,0,.108));scene.render.filepath=str(O/(name+".jpg"));scene.render.image_settings.file_format="JPEG";bpy.ops.render.render(write_still=True)
for a in [0,45,90,180,270,315]:render("bald_%d"%a,a,True)
for a in [0,45,90,180,270,315]:render("hair_%d"%a,a)
for k in ["joy_3","anger_3","sad_3","fun_3","A","I","U","E","O","blink","wink_L","wink_R"]:render("action_"+k,0,False,k)
hair.hide_render=False
for k in list(o.data.shape_keys.key_blocks)[1:]:k.value=0
# Export only character meshes. NLA clips are provisional, not anatomically validated.
bpy.ops.object.select_all(action="DESELECT");o.select_set(True);hair.select_set(True);bpy.context.view_layer.objects.active=o
bpy.ops.wm.save_as_mainfile(filepath=str(O/"iris_P276.blend"))
bpy.ops.export_scene.gltf(filepath=str(O/"iris_P276_REVIEW.glb"),export_format="GLB",use_selection=True,export_animations=True)
from PIL import ImageDraw
files=sorted(O.glob("bald_*.jpg"))+sorted(O.glob("hair_*.jpg"))+sorted(O.glob("action_*.jpg"));sheet=Image.new("RGB",(6*320,4*350),(32,35,39));d=ImageDraw.Draw(sheet)
for i,path in enumerate(files):
 xx=i%6*320;yy=i//6*350;sheet.paste(Image.open(path).resize((320,320)),(xx,yy+30));d.text((xx+5,yy+5),path.stem,fill="white")
sheet.save(O/"iris_P276_render_review.jpg",quality=92)
audit={"source":"P275 transfer contains earlier P224 calibrated grid; P272 hair/action source","blender":bpy.app.version_string,"vertices":len(o.data.vertices),"faces":len(o.data.polygons),"hair_vertices":len(hair.data.vertices),"shape_keys":[k.name for k in o.data.shape_keys.key_blocks],"rough_before":rough(orig),"rough_after":rough(g),"max_local_change_px":float(np.max(np.abs(g-orig))),"texture_resolution":[T,T],"source_resolution":[320,320],"texture_coverage":float(np.mean(wt>1e-5)),"render_count":len(files),"limitations":["not exact P275 geometry","hair approximate scalp-guided geometry; no collision validated","face morphs approximate; no independent eyes, eyelids, mouth opening or teeth yet","source not full 84-cell accepted gate","no release approval"],"releaseApproved":False}
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(O/"iris_P276_REVIEW.glb"));audit["reimport_meshes"]=[x.name for x in bpy.context.scene.objects if x.type=="MESH"];audit["reimport_actions"]=[a.name for a in bpy.data.actions];(O/"audit.json").write_text(json.dumps(audit,indent=2));print(json.dumps(audit),flush=True)
