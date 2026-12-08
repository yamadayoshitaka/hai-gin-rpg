"""Six-view source projection onto a separate scalp reference, then
source-colored curve-card meshes. No source replacement or release."""
import math
import bpy
import numpy as np
from scipy import ndimage as ndi
from PIL import Image
from mathutils import Vector

def unit_rows(a):
    return a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-9)

class Projector:
    def __init__(self,views,polar):
        self.sources=[]
        for n,v in views.items():
            a=math.radians(v["a"])
            d=np.array([math.sin(a),-math.cos(a),0.])
            self.add(n,v,d,v["mask"]&~v["ribbon"],False)
        for n,v in polar.items():
            self.add(n,v,np.array([0.,0.,float(v["sign"])]),v["mask"]&~v["ribbon"],True)
        assert len(self.sources)==6
    def add(self,n,v,d,m,polar):
        rgb=v["rgb"].astype(float)
        r,g,b=rgb.transpose(2,0,1)
        clean=m&((g-np.maximum(r,b))<17)
        assert clean.sum()>50,n
        _,idx=ndi.distance_transform_edt(~clean,return_indices=True)
        rgb[~clean]=rgb[idx[0][~clean],idx[1][~clean]]
        self.sources.append((n,v,d,m.astype(float),rgb/255.,polar))
    def sample(self,p,no):
        p=np.atleast_2d(p);no=unit_rows(np.atleast_2d(no))
        best=np.full(len(p),-1.);confidence=np.zeros(len(p));color=np.zeros((len(p),3))
        # Choose a single view by surface direction. Do not select a
        # different view merely because it has a foreground pixel.
        # Front-opening negative evidence cannot be filled from behind.
        for name,v,d,m,rgb,polar in self.sources:
            if polar:
                x=v["cx"]+v["sx"]*p[:,0];y=v["cy"]-v["sign"]*v["sy"]*p[:,1]
            else:
                x=v["cx"]+v["h"]*(p@v["axis"]);y=v["top"]+v["h"]*(1-p[:,2])
            facing=no@d
            take=(facing>best)&(facing>0)
            if not take.any():continue
            valid=ndi.map_coordinates(m,[y[take],x[take]],order=1,mode="constant",cval=0)
            best[take]=facing[take];confidence[take]=valid
            for ch in range(3):color[take,ch]=ndi.map_coordinates(rgb[:,:,ch],[y[take],x[take]],order=1,mode="nearest")
        return confidence,color
    def reference(self,scene,skin,O,A):
        dg=bpy.context.evaluated_depsgraph_get();ev=skin.evaluated_get(dg)
        me=bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=True,depsgraph=dg)
        me.transform(ev.matrix_world);me.update()
        ob=bpy.data.objects.new("P441 projected scalp reference",me);scene.collection.objects.link(ob)
        p=np.array([tuple(v.co) for v in me.vertices]);no=np.array([tuple(v.normal) for v in me.vertices])
        conf,col=self.sample(p,no)
        # Only projected hair evidence is colored, elsewhere neutral clay.
        alpha=np.clip(conf*1.5,0,1)[:,None]
        col=col*alpha+np.array([.63,.46,.38])*(1-alpha)
        self.paint(me,col,O,"scalp_reference")
        A["p441_projection"]={"source_views":[s[0] for s in self.sources],"projected_on_evaluated_head":True,"source_color_only":True,"vertices":len(p),"projection_is_not_hair_geometry":True,"occluded_depth_inferred":True}
        return ob
    def paint(self,me,col,O,name):
        # Nonoverlapping face tiles for source-color bake; no per-camera
        # hard material cuts. Color continuity follows shared vertices.
        # This is a preview atlas, not a high-res production strand atlas.
        col=np.clip(col,0,1);attr=me.color_attributes.new(name="P441 projected source",type="FLOAT_COLOR",domain="POINT")
        linear=np.where(col<=.04045,col/12.92,((col+.055)/1.055)**2.4)
        rgba=np.column_stack((linear,np.ones(len(col)))).astype(np.float32)
        attr.data.foreach_set("color",rgba.ravel())
        me.color_attributes.active_color=attr
        n=len(me.polygons);tile=8;side=int(math.ceil(math.sqrt(n)))
        size=side*tile
        assert size<=8192,(name,size)
        tex=np.zeros((size,size,3),np.uint8)
        uv=me.uv_layers.new(name="P441 projected preview atlas")
        u,v=np.meshgrid(np.linspace(-1/5,6/5,tile),np.linspace(-1/5,6/5,tile))
        u=np.clip(u,0,1);v=np.clip(v,0,1)
        for poly in me.polygons:
            i=poly.index;y=(i//side)*tile;x=(i%side)*tile
            ids=list(poly.vertices);c=col[ids]
            if len(ids)==4:
                xy=[(1,1),(6,1),(6,6),(1,6)]
                pix=(1-v[:,:,None])*((1-u[:,:,None])*c[0]+u[:,:,None]*c[1])+v[:,:,None]*((1-u[:,:,None])*c[3]+u[:,:,None]*c[2])
            elif len(ids)==3:
                xy=[(1,1),(6,1),(1,6)]
                a=np.maximum(0,1-u-v);b=u;d=v;w=a+b+d
                pix=(a[:,:,None]*c[0]+b[:,:,None]*c[1]+d[:,:,None]*c[2])/w[:,:,None]
            else:
                xy=[(3.5+2.5*math.cos(j*2*math.pi/len(ids)),3.5+2.5*math.sin(j*2*math.pi/len(ids))) for j in range(len(ids))]
                pix=np.broadcast_to(c.mean(axis=0),(tile,tile,3))
            tex[y:y+tile,x:x+tile]=np.uint8(np.clip(pix*255,0,255))
            for li,(a,b) in zip(poly.loop_indices,xy):uv.data[li].uv=((x+a+.5)/size,1-(y+b+.5)/size)
            poly.material_index=0
        me.uv_layers.active=uv;uv.active_render=True
        path=O/("p441_"+name+"_atlas.png");Image.fromarray(tex).save(path)
        im=bpy.data.images.load(str(path.resolve()));im.pack()
        mat=bpy.data.materials.new("P441 projected "+name);mat.use_nodes=True;mat.diffuse_color=(.62,.58,.54,1)
        bs=mat.node_tree.nodes.get("Principled BSDF");bs.inputs["Roughness"].default_value=.45
        node=mat.node_tree.nodes.new("ShaderNodeTexImage");node.image=im
        mat.node_tree.nodes.active=node;mat.node_tree.links.new(node.outputs["Color"],bs.inputs["Base Color"])
        me.materials.clear();me.materials.append(mat)
    def finish(self,parts,O,A):
        for ob in parts:
            name=ob.name.removeprefix("Character_hair_")
            if name=="ribbon":continue
            me=ob.data;me.update()
            p=np.array([tuple(ob.matrix_world@v.co) for v in me.vertices])
            no=np.array([tuple(ob.matrix_world.to_3x3()@v.normal) for v in me.vertices])
            conf,col=self.sample(p,no)
            fallback=np.array([.65,.61,.57]);good=conf>.12
            # Keep colors source-derived where observed; infer hidden
            # color from closest sampled geometry rather than green screen.
            if good.any():
                from scipy.spatial import cKDTree
                _,ii=cKDTree(p[good]).query(p[~good])
                col[~good]=col[good][ii]
            else:col[:]=fallback
            self.paint(me,col,O,name)
            A["parts"][name]["six_view_source_color_bake"]=True
            A["parts"][name]["unobserved_color_inferred"]=int((~good).sum())
