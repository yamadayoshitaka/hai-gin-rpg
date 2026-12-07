"""P404: inverse projection of measured missing/excess silhouette pixels
into a common 3D occupancy field, remesh and source-derived surface relief.
All inferred depth remains a hypothesis tested by Blender renders."""
import numpy as np
from scipy import ndimage as ndi
from skimage.measure import marching_cubes
import math,bpy,bmesh
from mathutils import Vector
def signed(mask):
    return ndi.distance_transform_edt(mask)-ndi.distance_transform_edt(~mask)
def project(P,a):
    a=math.radians(a);ax=np.array([math.cos(a),math.sin(a),0.]);dr=np.array([math.sin(a),-math.cos(a),0.])
    x=256+P@ax*512/1.24;y=256+(.5-P[:,2])*512/1.24
    ix=np.clip(np.rint(x).astype(np.int32),0,511);iy=np.clip(np.rint(y).astype(np.int32),0,511)
    return iy,ix,(P@dr).astype(np.float32),ax,dr
def depthmap(P,a,fill=5):
    y,x,d,_,_=project(P,a);dep=np.full(512*512,-10.,np.float32)
    np.maximum.at(dep,y*512+x,d)
    return ndi.maximum_filter(dep.reshape(512,512),size=fill)
class Sculpt:
    def __init__(self,labels,origin,step,skin,views,refs,ear,source):
        self.labels=labels;self.origin=np.asarray(origin,float);self.step=float(step);self.views=views;self.refs=refs;self.ear=ear;self.source=source
        self.shape=labels.shape;self.base=labels>0
        # Shared spatial grid, with actual skin envelope carved out.
        W=np.array([tuple(skin.matrix_world@v.co) for v in skin.data.vertices])
        self.skin_tree=bpy_tree=__import__("mathutils.bvhtree",fromlist=["BVHTree"]).BVHTree.FromPolygons([Vector(p) for p in W],[tuple(p.vertices) for p in skin.data.polygons],all_triangles=False)
        X=self.origin[0]+np.arange(self.shape[0])*step;Y=self.origin[1]+np.arange(self.shape[1])*step;Z=self.origin[2]+np.arange(self.shape[2])*step
        # Allow additions within a broad local region; preserve head/neck.
        zone=ndi.distance_transform_edt(~self.base)<=.13/step
        solid=np.zeros(self.shape,bool)
        for j,y in enumerate(Y):
            for k,z in enumerate(Z):
                if not zone[:,j,k].any():continue
                h,_,_,_=bpy_tree.ray_cast(Vector((-2,float(y),float(z))),Vector((1,0,0)),4)
                q,_,_,_=bpy_tree.ray_cast(Vector((2,float(y),float(z))),Vector((-1,0,0)),4)
                if h is not None and q is not None and h.x<=q.x:solid[:,j,k]=(X>=h.x-.001)&(X<=q.x+.001)
        self.solid=solid
        self.skin_dist=ndi.distance_transform_edt(~solid).astype(np.float32)
        self.ids=np.argwhere(zone&~solid);self.points=self.origin+self.ids*self.step
        self.idx=tuple(self.ids.T)
        # Dense projections of actual bald skin voxel volume. No assumed
        # depth in the reference image; occluded hair may exist behind skin.
        skinpts=self.origin+np.argwhere(solid)*step
        self.projections={}
        self.skin_depth={}
        for n,v in views.items():
            self.projections[n]=project(self.points,v["a"])[:3]
            self.skin_depth[n]=depthmap(skinpts,v["a"],5)
        self.nearest_labels=labels[tuple(ndi.distance_transform_edt(labels==0,return_distances=False,return_indices=True))]
    def propose(self,vol,got,add_radius,cut_radius,focus):
        occ=vol[self.idx];P=self.points;dout=ndi.distance_transform_edt(~vol).astype(np.float32)[self.idx]*self.step
        add=np.zeros(len(P),np.float32);cut=np.zeros_like(add);pos=np.zeros_like(add);neg=np.zeros_like(add)
        # Evaluate candidate voxels only in the observed visible ray layer.
        # Deeper occluded voxels are not incorrectly treated as excess.
        for n,v in self.views.items():
            y,x,depth=self.projections[n];r=self.refs[n];g=got[n]
            hd=depthmap(P[occ],v["a"],5)
            skin=self.skin_depth[n][y,x];h=hd[y,x]
            vis=(depth>=skin-.003)
            exposed=vis&(depth>=h-.014)
            missing=r&~g;excess=g&~r
            # 2D error support remains anchored to original source.
            miss=ndi.gaussian_filter(missing.astype(np.float32),1.3)[y,x]
            extra=ndi.gaussian_filter(excess.astype(np.float32),1.1)[y,x]
            target=ndi.gaussian_filter(r.astype(np.float32),.85)[y,x]
            weight=1.7 if n==focus else 1.
            add+=weight*miss*vis*(depth>=h-.022)
            cut+=weight*extra*exposed
            pos+=weight*target*exposed
            neg+=weight*(1-target)*exposed
            if n in self.ear:
                neg+=2.8*self.ear[n][y,x]*vis
        # Prefer additions supported by missing pixels and nearest plausible
        # volume, while disallowing additions visible in conflicting views.
        add_ok=(add>.17)&(add+.25*pos>.90*neg+.12)&(dout<=add_radius)&~occ
        cut_ok=(cut>.15)&(cut>.55*pos+.05)&occ
        # Extend removal through several voxel layers only where the
        # excess is strongly supported; retain inner scalp roots.
        addvol=np.zeros(self.shape,bool);addvol[self.idx]=add_ok
        remove=np.zeros(self.shape,bool);remove[self.idx]=cut_ok
        if cut_radius>self.step:
            layers=max(1,round(cut_radius/self.step))
            remove=ndi.binary_dilation(remove,iterations=layers-1)&vol
            # Dilated erosion is still constrained by evidence.
            allowed=np.zeros(self.shape,bool);allowed[self.idx]=(cut+.20*neg>.30*pos+.03)&occ
            remove&=allowed
        result=(vol|addvol)&~remove&~self.solid
        # Continuous corner rounding, not a jagged voxel-to-mesh shell.
        result=ndi.binary_closing(result,iterations=1)&~self.solid
        labs,num=ndi.label(result);cnt=np.bincount(labs.ravel());cnt[0]=0
        result=np.isin(labs,np.flatnonzero(cnt>=18))
        return result,{"added_voxels":int((result&~vol).sum()),"removed_voxels":int((vol&~result).sum()),"focus":focus}
    def surface(self,vol,name,detail=False):
        field=signed(vol).astype(np.float32)
        # Smooth thick regions more than hanging tips. Use the same
        # continuous field for all patches.
        thin_ids=[1,2,3,4,5,10,11,13]
        thin=ndi.gaussian_filter(np.isin(self.nearest_labels,thin_ids).astype(np.float32),1.5)
        coarse=ndi.gaussian_filter(field,1.7);fine=ndi.gaussian_filter(field,.9)
        field=coarse*(1-thin)+fine*thin+.18
        field=np.minimum(field,ndi.gaussian_filter(signed(~self.solid).astype(np.float32),.85)+.10)
        V,F,_,_=marching_cubes(np.pad(field,1,constant_values=-8.),0.,spacing=(self.step,)*3,allow_degenerate=False)
        V+=self.origin-self.step
        E=np.unique(np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),axis=1),axis=0)
        a,b=np.concatenate([E,E[:,::-1]]).T;deg=np.maximum(1,np.bincount(a,minlength=len(V)))[:,None]
        for _ in range(7):
            for k in (.45,-.47):
                avg=np.zeros_like(V);np.add.at(avg,a,V[b]);V+=k*(avg/deg-V)
        me=bpy.data.meshes.new(name);me.from_pydata(V.tolist(),[],F.tolist());me.update()
        bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
        for p in me.polygons:p.use_smooth=True
        return me
    def detail(self,me,scale):
        # Project source high-frequency luminance along observed hair
        # regions. Smooth perpendicular to local structure-tensor direction
        # so the displacement follows visible strand flow, not pixel noise.
        P=np.array([tuple(v.co) for v in me.vertices],float);N=np.array([tuple(v.normal) for v in me.vertices],float)
        signal=np.zeros(len(P));weight=np.zeros(len(P))
        for n,v in self.views.items():
            iy,ix,d,ax,dr=project(P,v["a"]);m=self.refs[n]
            rgb=np.asarray(self.source[n],float)/255.;lum=rgb@np.array([.2126,.7152,.0722])
            den=ndi.gaussian_filter(m.astype(float),3.)
            local=ndi.gaussian_filter(lum*m,3.)/np.maximum(den,.001)
            high=(lum-local)*m
            gy,gx=np.gradient(ndi.gaussian_filter(lum,.9));Jxx=ndi.gaussian_filter(gx*gx,3);Jyy=ndi.gaussian_filter(gy*gy,3);Jxy=ndi.gaussian_filter(gx*gy,3)
            theta=.5*np.arctan2(2*Jxy,Jxx-Jyy)+np.pi/2
            # Tangentially average original strand detail.
            yy,xx=np.indices(m.shape);flt=np.zeros_like(high)
            for t in (-3,-2,-1,0,1,2,3):
                flt+=ndi.map_coordinates(high,[yy+t*np.sin(theta),xx+t*np.cos(theta)],order=1,mode="nearest")/7
            dep=depthmap(P,v["a"],5);visible=np.exp(-np.maximum(0,dep[iy,ix]-d)/.025)
            w=np.maximum(0,N@dr)**3*visible*m[iy,ix]*(den[iy,ix]>.75)
            signal+=w*flt[iy,ix];weight+=w
        relief=np.clip(signal/np.maximum(weight,.1),-.20,.20)*.018*scale
        q=(P-self.origin)/self.step
        clr=ndi.map_coordinates(self.skin_dist,q.T,order=1,mode="nearest")
        lab=ndi.map_coordinates(self.nearest_labels,q.T,order=0,mode="nearest")
        relief*=np.clip((clr-1.2)/3.,0,1)*(lab!=13)
        Q=P+N*relief[:,None]
        me2=me.copy();me2.name=me.name+"_flow";me2.vertices.foreach_set("co",np.asarray(Q,np.float32).ravel());me2.update()
        return me2,{"max_relief_head_units":float(abs(relief).max()),"source_supported_vertex_fraction":float((weight>.1).mean()),"source":"registered original luminance, local strand direction from structure tensor"}
    def penetration(self,me):
        P=np.array([tuple(v.co) for v in me.vertices]);bad=0
        for p in P[::max(1,len(P)//18000)]:
            q=Vector(p);h,no,_,dist=self.skin_tree.find_nearest(q)
            bad+=int(h is not None and dist<.065 and (q-h).dot(no)<-.001)
        return float(bad/max(1,len(P[::max(1,len(P)//18000)])))
    def label_faces(self,me,names):
        P=np.array([tuple(v.co) for v in me.vertices]);F=np.array([tuple(p.vertices) for p in me.polygons],int)
        center=P[F].mean(axis=1);q=(center-self.origin)/self.step
        scores=[]
        for i in range(1,len(names)+1):
            field=ndi.gaussian_filter((self.nearest_labels==i).astype(np.float32),1.3)
            scores.append(ndi.map_coordinates(field,q.T,order=1,mode="nearest"))
        return P,F,np.argmax(scores,axis=0)+1
