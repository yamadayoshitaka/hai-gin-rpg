import bpy,sys,json,math,random
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from building_parts import animate
from nature_textures import attach
src,out=map(Path,sys.argv[sys.argv.index("--")+1:])
s=json.loads(src.read_text());w,d=s["footprint"];u=float(s["cell_size"])
if not all(isinstance(x,int) and 1<=x<=256 for x in (w,d)) or u<=0:raise ValueError("invalid footprint")
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
def mesh(name,verts,faces):
    m=bpy.data.meshes.new(name);m.from_pydata(verts,[],faces);m.update();o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o);return o
kind=s["kind"]
if kind=="road":
    verts=[(x*u,y*u,0) for y in range(d+1) for x in range(w+1)]
    faces=[(y*(w+1)+x,y*(w+1)+x+1,(y+1)*(w+1)+x+1,(y+1)*(w+1)+x) for y in range(d) for x in range(w)]
    o=mesh("continuous_road",verts,faces);o.shape_key_add(name="Basis");k=o.shape_key_add(name="crater")
    cx,cy=s["crater_center"];radius=float(s["crater_radius"]);depth=float(s["crater_depth"])
    if min(radius,depth)<=0:raise ValueError("invalid crater")
    for v in k.data:
        r=math.hypot(v.co.x-cx,v.co.y-cy)/radius
        if r<1:v.co.z-=depth*(1-r*r)**2
    k.value=0;k.keyframe_insert(data_path="value",frame=1);k.value=1;k.keyframe_insert(data_path="value",frame=45);k.value=0
    o.data.shape_keys.animation_data.action.name="road_crater"
elif kind=="bridge":
    broken=set(s["collapse_segments"])
    if not broken or not broken<=set(range(d)):raise ValueError("invalid collapse segments")
    for i in range(d):
        bpy.ops.mesh.primitive_cube_add(size=1,location=(w*u/2,(i+.5)*u,0))
        o=bpy.context.object;o.name=f"deck_{i:03}";o.dimensions=(w*u,u,float(s["deck_thickness"]));bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        if i in broken:
            p=o.location.copy();animate(o,"bridge_collapse",[(1,p,(0,0,0)),(45,p+Vector((0,0,-float(s["drop_depth"]))),(0.6,0,0))])
    def block(name,loc,dim):
        bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
        o=bpy.context.object;o.name=name;o.dimensions=dim;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);return o
    for i in range(d):
        y=(i+.5)*u
        for x in (.15,w*u-.15):
            block("stone_bridge_parapet",(x,y,.55),(.3,u,1.0))
            if i%2==0:block("stone_bridge_pillar",(x,y,.65),(.48,.48,1.3))
        if i%3==0:
            block("stone_bridge_pier",(w*u/2,y,-1.5),(w*u*.8,.65,2.8))
    for x in (.25,w*u-.25):
        for i in range(d):
            y=(i+.5)*u
            block("stone_bridge_arch_rim",(x,y,-.35-.65*abs(math.cos(math.pi*(i+.5)/3))),(.45,u,.45))
elif kind=="garden_tile":
    material=s["material"]
    if material not in ("grass","soil","stone","gravel","water"):raise ValueError("invalid garden material")
    bpy.ops.mesh.primitive_cube_add(size=1,location=(w*u/2,d*u/2,-.04))
    o=bpy.context.object;o.name=material+"_garden_tile";o.dimensions=(w*u,d*u,.08)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o["map_tile"]=True;o["tile_width"]=w*u;o["tile_depth"]=d*u;o["tile_material"]=material
    # Optional garden paving, kept within the original footprint.
    if material=="grass" and s.get("garden_detail",True):
        vs=[];fs=[]
        width=w*u;depth=d*u
        count=min(64,max(1,int(depth/.65)))
        for i in range(count):
            y=(i+.5)*depth/count
            rx=min(.32,width*.18);ry=min(.25,depth/count*.36)
            x=width*.5+.08*rx*math.sin(i*1.7)
            n=len(vs);vs.extend([(x-rx,y-ry,.012),(x+rx,y-ry,.012),(x+rx,y+ry,.012),(x-rx,y+ry,.012)]);fs.append((n,n+1,n+2,n+3))
        detail=mesh("terrain_detail_garden_path",vs,fs)
        mat=bpy.data.materials.new("garden_path_stone");attach(mat,"stone");detail.data.materials.append(mat)
        uv=detail.data.uv_layers.new(name="GardenUV").data
        for loop in detail.data.loops:
            v=detail.data.vertices[loop.vertex_index].co;uv[loop.index].uv=(v.x/2,v.y/2)
        detail["visual_only"]=True;detail["lod_detail"]=True
elif kind=="tile" and s["pattern"] in ("sea","shore","deepsea"):
    pattern=s["pattern"];n=32;size=w*u;depth=d*u
    verts=[(x*size/n,y*depth/n,0) for y in range(n+1) for x in range(n+1)]
    faces=[(y*(n+1)+x,y*(n+1)+x+1,(y+1)*(n+1)+x+1,(y+1)*(n+1)+x) for y in range(n) for x in range(n)]
    o=mesh("water_"+pattern,verts,faces)
    m=bpy.data.materials.new("ocean_"+pattern);m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF");bs.inputs["Base Color"].default_value=({"sea":(.025,.24,.35,1),"shore":(.08,.45,.43,1),"deepsea":(.008,.055,.14,1)}[pattern]);bs.inputs["Roughness"].default_value=.18
    o.data.materials.append(m)
    uv=o.data.uv_layers.new(name='WaterUV').data
    for loop in o.data.loops:
        v=o.data.vertices[loop.vertex_index].co;uv[loop.index].uv=(v.x/size,v.y/depth)
    attach(m,pattern if pattern in ('shore','deepsea') else 'water')
    for p in o.data.polygons:p.use_smooth=True
    o.shape_key_add(name="Basis");k=o.shape_key_add(name="wave")
    for v in k.data:
        x,y=v.co.x/size,v.co.y/depth
        amplitude={"shore":.045,"sea":.12,"deepsea":.18}[pattern]
        edge=math.sin(math.pi*x)*math.sin(math.pi*y)
        v.co.z=amplitude*edge*(.72*math.sin(math.tau*(2*x+y))+.28*math.sin(math.tau*(x-3*y)))
    k.slider_min=-1
    for frame,val in ((1,0),(25,1),(49,0),(73,-1),(97,0)):
        k.value=val;k.keyframe_insert(data_path="value",frame=frame)
    o.data.shape_keys.animation_data.action.name="ocean_wave"
    if pattern=="shore":
        # Narrow foam ribbons on the animated shallow-water surface.
        vv=[];ff=[]
        for j in range(3):
            for i in range(32):
                x0=i/32;x1=(i+1)/32
                y0=.18+j*.12+.018*math.sin(math.tau*x0*2+j)
                y1=.18+j*.12+.018*math.sin(math.tau*x1*2+j)
                n0=len(vv);vv.extend([(x0*size,y0*depth,.052),(x1*size,y1*depth,.052),(x1*size,(y1+.008)*depth,.052),(x0*size,(y0+.008)*depth,.052)])
                ff.append((n0,n0+1,n0+2,n0+3))
        foam=mesh("terrain_detail_shore_foam",vv,ff)
        mat=bpy.data.materials.new("shore_foam");attach(mat,"foam");foam.data.materials.append(mat)
        uv=foam.data.uv_layers.new(name="FoamUV").data
        for loop in foam.data.loops:
            v=foam.data.vertices[loop.vertex_index].co;uv[loop.index].uv=(v.x/2,v.y/2)
        foam["visual_only"]=True;foam["lod_detail"]=True
    o["water_zone"]=pattern
    o["tile_width"]=size;o["tile_depth"]=depth
    o["visual_only"]=True
elif kind=="tile":
    pattern=s["pattern"]
    gv=[];gf=[];tips=[];rng=random.Random(int(s.get("seed",71)))
    sub=int(s.get("subdivisions",8))
    if sub not in (2,4,8,16):raise ValueError("invalid terrain subdivisions")
    def height(xx,yy):
        if pattern=="slope":return (xx*u*math.sin(math.radians(float(s.get("azimuth",0))))+yy*u*math.cos(math.radians(float(s.get("azimuth",0)))))*math.tan(math.radians(float(s.get("slope_degrees",14))))
        envelope=max(0,math.sin(math.pi*xx/w)*math.sin(math.pi*yy/d))**2
        if pattern in ("hill","mountain","valley"):
            relief=float(s.get("height",1.5))*(1+.14*math.sin(6*xx)*math.cos(4*yy))
            return envelope*relief*(-1 if pattern=="valley" else 1)
        if pattern in ("river","riverbank"):
            r=min(1,abs(xx-w/2)/.95);return -.65+.9*r*r*(3-2*r)
        if pattern=="cliff":return 1.8*max(0,min(1,(xx-w/2)*4+.5))
        if pattern=="farm":return envelope*.09*(.5+.5*math.cos(xx*math.pi*4))
        if pattern=="mud":return -.045*envelope*(math.exp(-((xx-w*.35)/.13)**2)+math.exp(-((xx-w*.65)/.13)**2))
        if pattern=="rice_paddy":
            edge=min(xx,yy,w-xx,d-yy)
            return -.10*envelope if edge>=1 else .08*math.sin(math.pi*max(0,edge))
        return .035*envelope*math.sin(6*xx)*math.cos(5*yy)
    def surface_key(x,y):
        road=(pattern=="straight" and x==w//2) or (pattern=="corner" and ((x==w//2 and y<=d//2) or (y==d//2 and x>=w//2))) or (pattern=="cross" and (x==w//2 or y==d//2)) or (pattern=="junction" and (x==w//2 or (y==d//2 and x>=w//2)))
        if road:return "gravel"
        if pattern in ("soil","mud","farm","rice_paddy","garden","courtyard"):
            if pattern=="farm":return "leaf" if x%3==1 else "soil"
            if pattern=="rice_paddy":return "soil" if x==0 or y==0 or x==w-1 or y==d-1 else "sand"
            if pattern=="garden":return "gravel" if x==w//2 else "leaf"
            if pattern=="courtyard":return "gravel" if x==w//2 or y==d//2 else "leaf"
            return "mud" if pattern=="mud" else "soil"
        if pattern=="beach":return "sand"
        if pattern=="cliff":return "cliff"
        if pattern in ("river","riverbank") and x==w//2:return "sand"
        return "leaf"
    def fine_surface(xx,yy):
        x=min(w-1,max(0,int(xx)));y=min(d-1,max(0,int(yy)))
        key=surface_key(x,y)
        if key=="gravel":
            fx=xx-x;fy=yy-y
            # Shoulder strips only where a road borders non-road cells.
            for dx,dy,dist in ((-1,0,fx),(1,0,1-fx),(0,-1,fy),(0,1,1-fy)):
                if 0<=x+dx<w and 0<=y+dy<d and surface_key(x+dx,y+dy)!="gravel":
                    if dist<.16+.035*math.sin(xx*11+yy*7):return "soil"
        if pattern in ("soil","mud","garden","courtyard","farm"):
            edge=min(xx,yy,w-xx,d-yy)
            margin=.20+.06*math.sin(2*math.pi*xx)*math.sin(2*math.pi*yy)
            if edge<margin:return "leaf"
        if pattern in ("garden","courtyard","farm"):
            # Keep the outermost strip consistent with the adjoining grass tile.
            edge=min(xx,yy,w-xx,d-yy)
            if edge<.12:return "leaf"
            if pattern=="garden" and key=="leaf" and abs(xx-w/2)>.75 and math.sin(xx*3)*math.cos(yy*3)>.55:return "soil"
        if pattern=="mud" and min(xx,yy,w-xx,d-yy)<.18:return "leaf"
        if key=="leaf" and pattern in ("river","riverbank") and height(xx,yy)<.08:return "sand"
        return key
    # One indexed continuous mesh, no duplicate vertices at cell boundaries.
    nx=w*sub;ny=d*sub
    verts=[(i*u/sub,j*u/sub,height(i/sub,j/sub)) for j in range(ny+1) for i in range(nx+1)]
    faces=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]
    surface=mesh("terrain_merged_surface",verts,faces)
    keys=sorted({fine_surface((i+.5)/sub,(j+.5)/sub) for j in range(ny) for i in range(nx)})
    for key in keys:
        mat=bpy.data.materials.new("terrain_"+key)
        tex={"spring":"leaf_spring","autumn":"leaf_autumn","winter":"leaf_winter"}.get(s.get("season"),"leaf") if key=="leaf" else key
        attach(mat,tex);surface.data.materials.append(mat)
    uv=surface.data.uv_layers.new(name="TerrainUV").data
    for p in surface.data.polygons:
        i=p.index%nx;j=p.index//nx
        p.material_index=keys.index(fine_surface((i+.5)/sub,(j+.5)/sub));p.use_smooth=pattern!="cliff"
        for li in p.loop_indices:
            v=surface.data.vertices[surface.data.loops[li].vertex_index].co;uv[li].uv=(v.x/2,v.y/2)
    surface["material_regions"]=len(keys);surface["source_cells"]=w*d;surface["tile_width"]=w*u;surface["tile_depth"]=d*u
    if pattern in ("river","riverbank"):
        a=(w/2-.67)*u;b=(w/2+.67)*u
        cols=8;rows=min(128,max(8,d*8))
        vv=[(a+(b-a)*i/cols,d*u*j/rows,-.18) for j in range(rows+1) for i in range(cols+1)]
        ff=[(j*(cols+1)+i,j*(cols+1)+i+1,(j+1)*(cols+1)+i+1,(j+1)*(cols+1)+i) for j in range(rows) for i in range(cols)]
        water=mesh("water_river",vv,ff)
        water.shape_key_add(name="Basis")
        for phase in (0,1):
            k=water.shape_key_add(name="river_wave_"+str(phase))
            for idx,v in enumerate(vv):
                i=idx%(cols+1);j=idx//(cols+1)
                k.data[idx].co.z+=.018*math.sin(math.pi*i/cols)*math.sin(math.pi*j/rows)*math.sin(math.tau*j/rows*3+phase*math.pi/2)
            for frame in (1,16,31,46,61):
                k.value=.5+.5*math.cos(math.tau*(frame-1)/60-phase*math.pi/2)
                k.keyframe_insert(data_path="value",frame=frame)
        water["visual_only"]=True
        mat=bpy.data.materials.new("river_surface");attach(mat,"river");water.data.materials.append(mat)
        uv=water.data.uv_layers.new(name="WaterUV").data
        for p in water.data.polygons:
            p.use_smooth=True
            for li in p.loop_indices:
                v=water.data.vertices[water.data.loops[li].vertex_index].co;uv[li].uv=(v.x/2,v.y/2)
    if pattern=="rice_paddy" and w>2 and d>2:
        a=u;b=(w-1)*u;c=u;e=(d-1)*u
        water=mesh("water_paddy",[(a,c,-.015),(b,c,-.015),(b,e,-.015),(a,e,-.015)],[(0,1,2,3)])
        mat=bpy.data.materials.new("paddy_water");attach(mat,"river");water.data.materials.append(mat)
        uv=water.data.uv_layers.new(name="WaterUV").data
        for loop in water.data.loops:
            v=water.data.vertices[loop.vertex_index].co;uv[loop.index].uv=(v.x/2,v.y/2)
        water["visual_only"]=True
    grass_budget=18000
    for y in range(d):
        for x in range(w):
            if surface_key(x,y)!="leaf" or grass_budget<=0:continue
            # Spatially coherent meadow patches, bounded by the original density budget.
            density=max(0,min(256,int(s.get("grass_density",96)),int(18000/max(1,w*d))))
            patch=.55+.45*(.5+.5*math.sin(x*1.71+y*.83)*math.cos(y*1.37-x*.42))
            for j in range(min(grass_budget,round(density*patch))):
                xx=(x+rng.uniform(.06,.94))*u;yy=(y+rng.uniform(.06,.94))*u
                if fine_surface(xx/u,yy/u)!="leaf":continue
                zz=height(xx/u,yy/u);hh=rng.uniform(.08,.42)*(.65+.35*patch)
                if pattern in ("river","riverbank") and zz<.02:continue
                grass_budget-=1
                for blade in range(3):
                    a=blade*2.094+j*.31;width=rng.uniform(.012,.024);dx=width*math.cos(a);dy=width*math.sin(a);i=len(gv)
                    gv.extend([(xx-dx,yy-dy,zz),(xx+dx,yy+dy,zz),(xx+dy*3,yy-dx*3,zz+hh)])
                    gf.append((i,i+1,i+2));tips.append((i+2,hh))
    # Bounded, deterministic surface accents in one mesh per material.
    accents={}
    def accent(key,xx,yy,radius,h):
        vs,fs=accents.setdefault(key,([],[]))
        z=height(xx/u,yy/u);i=len(vs)
        vs.extend([(xx+radius*math.cos(a*math.pi/3),yy+radius*math.sin(a*math.pi/3),z) for a in range(6)])
        vs.append((xx,yy,z+h))
        fs.extend((i+a,i+(a+1)%6,i+6) for a in range(6))
    ar=random.Random(int(s.get("seed",71))+917)
    budget=min(1200,w*d*12)
    for j in range(budget):
        xx=ar.uniform(.08,w-.08)*u;yy=ar.uniform(.08,d-.08)*u
        key=fine_surface(xx/u,yy/u)
        if key=="leaf" and pattern not in ("cliff","mountain"):
            if ar.random()<(.65 if pattern=="garden" else .22):
                accent("flower",xx,yy,min(.045,u*.04),.10)
        elif key in ("gravel","sand","cliff","soil"):
            accent("stone",xx,yy,min(ar.uniform(.025,.09),u*.08),ar.uniform(.012,.045))
    # Low relief paving: preserve ground collision and tile boundary coordinates.
    if pattern in ("straight","corner","cross","junction","garden","courtyard"):
        step=max(.28,u/5)
        cols=math.ceil(w*u/step);rows=math.ceil(d*u/step)
        stride=max(1,math.ceil(math.sqrt(cols*rows/2400)))
        vs=[];fs=[]
        for iy in range(0,rows,stride):
            for ix in range(0,cols,stride):
                xx=(ix+.5)*step;yy=(iy+.5)*step
                if xx>=w*u or yy>=d*u or fine_surface(xx/u,yy/u)!="gravel":continue
                rx=step*.43;ry=step*.38
                corners=[(xx-rx,yy-ry),(xx+rx,yy-ry),(xx+rx,yy+ry),(xx-rx,yy+ry)]
                if any(not (0<x<w*u and 0<y<d*u) or fine_surface(x/u,y/u)!="gravel" for x,y in corners):continue
                i=len(vs);vs.extend((x,y,height(x/u,y/u)+.012) for x,y in corners);fs.append((i,i+1,i+2,i+3))
        if fs:
            obj=mesh("terrain_detail_paving",vs,fs)
            mat=bpy.data.materials.new("terrain_paving");attach(mat,"gravel");obj.data.materials.append(mat)
            uv=obj.data.uv_layers.new(name="PavingUV").data
            for loop in obj.data.loops:
                v=obj.data.vertices[loop.vertex_index].co;uv[loop.index].uv=(v.x/2,v.y/2)
            obj["visual_only"]=True;obj["lod_detail"]=True
    # Exposed rock strata and roadside edging, batched as visual-only geometry.
    if pattern in ("mountain","hill","cliff","straight","corner","cross","junction"):
        vs=[];fs=[]
        nx_detail=min(128,max(4,w*8));ny_detail=min(128,max(4,d*8))
        for j in range(ny_detail):
            for i in range(nx_detail):
                x=(i+.5)*w/nx_detail;y=(j+.5)*d/ny_detail
                dx=w/nx_detail*.38;dy=d/ny_detail*.32
                if pattern in ("mountain","hill","cliff"):
                    slope=abs(height(x+dx,y)-height(x-dx,y))+abs(height(x,y+dy)-height(x,y-dy))
                    if slope<.09 or (i+2*j)%5:continue
                    lift=.025
                else:
                    if fine_surface(x,y)!="soil" or surface_key(int(x),int(y))!="gravel":continue
                    lift=.035
                if len(fs)>=1800:break
                corners=[(x-dx,y-dy),(x+dx,y-dy),(x+dx,y+dy),(x-dx,y+dy)]
                if any(not (0<xx<w and 0<yy<d) for xx,yy in corners):continue
                n=len(vs);vs.extend((xx*u,yy*u,height(xx,yy)+lift) for xx,yy in corners);fs.append((n,n+1,n+2,n+3))
        if fs:
            obj=mesh("terrain_detail_strata_or_edging",vs,fs)
            mat=bpy.data.materials.new("terrain_exposed_stone");attach(mat,"cliff" if pattern in ("mountain","hill","cliff") else "gravel");obj.data.materials.append(mat)
            uv=obj.data.uv_layers.new(name="DetailUV").data
            for loop in obj.data.loops:
                v=obj.data.vertices[loop.vertex_index].co;uv[loop.index].uv=(v.x/2,(v.y+v.z)/2)
            obj["visual_only"]=True;obj["lod_detail"]=True
    if pattern in ("garden","courtyard") and w>=3 and d>=3:
        # Low ornamental hedges, leaving the central path and tile edges open.
        vs=[];fs=[]
        for x in (.45,w-.45):
            for j in range(min(80,int(d*4))):
                y=.6+j*.25
                if y>d-.6 or abs(y-d/2)<.65:continue
                z=height(x,y);n=len(vs);rx=.15*u;ry=.14*u
                X=x*u;Y=y*u
                vs.extend([(X-rx,Y-ry,z),(X+rx,Y-ry,z),(X+rx,Y+ry,z),(X-rx,Y+ry,z),(X-rx,Y-ry,z+.42),(X+rx,Y-ry,z+.42),(X+rx,Y+ry,z+.42),(X-rx,Y+ry,z+.42)])
                fs.extend(tuple(n+k for k in f) for f in ((0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)))
        if fs:
            hedge=mesh("terrain_detail_garden_hedge",vs,fs)
            mat=bpy.data.materials.new("garden_hedge_leaf");attach(mat,"leaf");hedge.data.materials.append(mat)
            uv=hedge.data.uv_layers.new(name="HedgeUV").data
            for p in hedge.data.polygons:
                for li in p.loop_indices:
                    v=hedge.data.vertices[hedge.data.loops[li].vertex_index].co
                    uv[li].uv=(v.y if abs(p.normal.x)>.5 else v.x,v.z if abs(p.normal.z)<.5 else v.y)
            hedge["visual_only"]=True;hedge["lod_detail"]=True
    if pattern in ("garden","courtyard") and w>=4 and d>=4:
        # Merge flower petals by colour; keep beds away from paths and hedges.
        # Low stone edging follows the terrain; keep the bed interior at ground level.
        bv=[];bf=[]
        for bx in (1.15,w-1.15):
            for by in (1.15,d-1.15):
                if fine_surface(bx,by)=="gravel":continue
                for k in range(16):
                    a=k*math.tau/16;b=(k+1)*math.tau/16
                    n=len(bv)
                    for radius,angle in ((.34,a),(.43,a),(.43,b),(.34,b)):
                        x=bx+radius*math.cos(angle);y=by+radius*math.sin(angle)
                        bv.append((x*u,y*u,height(x,y)))
                    bv.extend((x,y,z+.10) for x,y,z in bv[n:n+4])
                    bf.extend(tuple(n+i for i in f) for f in ((4,5,6,7),(1,2,6,5),(3,0,4,7)))
        if bf:
            bed=mesh("terrain_detail_flower_edging",bv,bf)
            mat=bpy.data.materials.new("flower_edging_stone");attach(mat,"stone");bed.data.materials.append(mat)
            uv=bed.data.uv_layers.new(name="EdgingUV").data
            for p in bed.data.polygons:
                for li in p.loop_indices:
                    v=bed.data.vertices[bed.data.loops[li].vertex_index].co
                    uv[li].uv=(v.x+v.y*.5,v.y+v.z)
            bed["visual_only"]=True;bed["lod_detail"]=True
        sv=[];sf=[]
        for bx in (1.15,w-1.15):
            for by in (1.15,d-1.15):
                if fine_surface(bx,by)=="gravel":continue
                n=len(sv);sv.append((bx*u,by*u,height(bx,by)+.035))
                for k in range(16):
                    angle=k*math.tau/16
                    x=bx+.34*math.cos(angle);y=by+.34*math.sin(angle)
                    sv.append((x*u,y*u,height(x,y)+.018))
                sf.extend((n,n+1+k,n+1+(k+1)%16) for k in range(16))
        if sf:
            soil=mesh("terrain_detail_flower_soil",sv,sf)
            mat=bpy.data.materials.new("flower_bed_soil");attach(mat,"soil");soil.data.materials.append(mat)
            uv=soil.data.uv_layers.new(name="SoilUV").data
            for loop in soil.data.loops:
                v=soil.data.vertices[loop.vertex_index].co;uv[loop.index].uv=(v.x,v.y)
            soil["visual_only"]=True;soil["lod_detail"]=True
        flowers={}
        stems=[];stem_faces=[]
        for bx in (1.15,w-1.15):
            for by in (1.15,d-1.15):
                if fine_surface(bx,by)=="gravel":continue
                for j in range(12):
                    x=bx+rng.uniform(-.25,.25);y=by+rng.uniform(-.25,.25)
                    if fine_surface(x,y)=="gravel":continue
                    X=x*u;Y=y*u;z=height(x,y)+rng.uniform(.13,.24)
                    ground=height(x,y);n=len(stems)
                    stems.extend([(X-.009,Y,ground),(X+.009,Y,ground),(X+.009,Y,z),(X-.009,Y,z),(X,Y-.009,ground),(X,Y+.009,ground),(X,Y+.009,z),(X,Y-.009,z)])
                    stem_faces.extend([(n,n+1,n+2,n+3),(n+4,n+5,n+6,n+7)])
                    for side in (-1,1):
                        n=len(stems);h=ground+(z-ground)*.45
                        stems.extend([(X,Y,h),(X+side*.045,Y-.025,h+.035),(X+side*.09,Y,h+.06),(X+side*.045,Y+.025,h+.035)])
                        stem_faces.append((n,n+1,n+2,n+3))
                    key=j%3;vs,fs=flowers.setdefault(key,([],[]))
                    for petal in range(5):
                        a=petal*math.tau/5;n=len(vs)
                        dx=math.cos(a);dy=math.sin(a)
                        vs.extend([(X,Y,z),(X+.045*dx-.025*dy,Y+.045*dy+.025*dx,z+.018),(X+.075*dx,Y+.075*dy,z+.025),(X+.045*dx+.025*dy,Y+.045*dy-.025*dx,z+.018)])
                        fs.append((n,n+1,n+2,n+3))
        if stem_faces:
            o=mesh("terrain_detail_flower_stems",stems,stem_faces)
            mat=bpy.data.materials.new("flower_stem_green");mat.diffuse_color=(.12,.32,.06,1)
            o.data.materials.append(mat);o["visual_only"]=True;o["lod_detail"]=True
        for key,(vs,fs) in flowers.items():
            o=mesh("terrain_detail_flower_bed_"+str(key),vs,fs)
            mat=bpy.data.materials.new("flower_bed_colour_"+str(key))
            mat.diffuse_color=((.75,.08,.18,1),(.95,.65,.08,1),(.65,.48,.85,1))[key]
            o.data.materials.append(mat);o["visual_only"]=True;o["lod_detail"]=True
    if pattern=="farm":
        cv=[];cf=[]
        for x in range(1,w,3):
            for j in range(min(256,int(d*4))):
                xx=x+.5;yy=(j+.5)*.25
                if yy>=d-.25 or fine_surface(xx,yy)!="leaf":continue
                if len(cf)>=2400:break
                X=xx*u;Y=yy*u;z=height(xx,yy);h=rng.uniform(.18,.32)
                for k in range(5):
                    a=k*math.tau/5;dx=math.cos(a);dy=math.sin(a);n=len(cv)
                    cv.extend([(X,Y,z),(X+.08*dx-.035*dy,Y+.08*dy+.035*dx,z+h*.65),(X+.17*dx,Y+.17*dy,z+h),(X+.08*dx+.035*dy,Y+.08*dy-.035*dx,z+h*.65)])
                    cf.append((n,n+1,n+2,n+3))
        if cf:
            crops=mesh("terrain_detail_farm_crops",cv,cf)
            mat=bpy.data.materials.new("farm_crop_green");attach(mat,"leaf_spring");crops.data.materials.append(mat)
            uv=crops.data.uv_layers.new(name="CropUV").data
            for p in crops.data.polygons:
                for li,coord in zip(p.loop_indices,((.5,0),(0,.5),(.5,1),(1,.5))):uv[li].uv=coord
            crops["visual_only"]=True;crops["lod_detail"]=True
    if pattern=="rice_paddy" and w>2 and d>2:
        rv=[];rf=[]
        for i in range(min(128,(w-2)*4)):
            for j in range(min(128,(d-2)*4)):
                if len(rf)>=2400:break
                x=1+(i+.5)/4;y=1+(j+.5)/4
                X=x*u;Y=y*u;z=height(x,y);h=rng.uniform(.26,.40)
                for k in range(4):
                    a=k*math.tau/4;dx=math.cos(a);dy=math.sin(a);n=len(rv)
                    rv.extend([(X-.012*dy,Y+.012*dx,z),(X+.012*dy,Y-.012*dx,z),(X+.09*dx,Y+.09*dy,z+h)])
                    rf.append((n,n+1,n+2))
        if rf:
            rice=mesh("terrain_detail_rice_rows",rv,rf)
            mat=bpy.data.materials.new("rice_green");mat.diffuse_color=(.25,.48,.08,1)
            rice.data.materials.append(mat);rice["visual_only"]=True;rice["lod_detail"]=True
    if pattern=="mud":
        pv=[];pf=[]
        for x in (w*.35,w*.65):
            for j in range(min(48,int(d*2))):
                y=(j+.5)*.5
                if y>=d-.3 or fine_surface(x,y)=="leaf":continue
                if rng.random()>.45:continue
                z=height(x,y)+.012
                n=len(pv);pv.append((x*u,y*u,z))
                for k in range(12):
                    angle=k*math.tau/12
                    xx=x+.075*math.cos(angle);yy=y+.19*math.sin(angle)
                    pv.append((xx*u,yy*u,z))
                pf.extend((n,n+1+k,n+1+(k+1)%12) for k in range(12))
        if pf:
            puddles=mesh("terrain_detail_mud_puddles",pv,pf)
            mat=bpy.data.materials.new("mud_puddle");mat.use_nodes=True
            bs=mat.node_tree.nodes.get("Principled BSDF")
            bs.inputs["Base Color"].default_value=(.12,.085,.045,1)
            bs.inputs["Roughness"].default_value=.19
            puddles.data.materials.append(mat)
            puddles["visual_only"]=True;puddles["lod_detail"]=True
    if pattern in ("river","riverbank"):
        fv=[];ff=[];rv=[];rf=[]
        for side in (-1,1):
            for j in range(min(96,max(1,int(d*8)))):
                y=(j+.5)*d/min(96,max(1,int(d*8)))
                x=w/2+side*.53
                if not .05<x<w-.05:continue
                if height(x,y)<-.175 and rng.random()<.55:
                    X=x*u;Y=y*u;n=len(fv);length=min(.10*u,d*u/200)
                    fv.extend([(X-.025*u,Y-length,-.173),(X+.025*u,Y-length,-.173),(X+.04*u,Y+length,-.173),(X-.04*u,Y+length,-.173)])
                    ff.append((n,n+1,n+2,n+3))
                x=w/2+side*.85
                if not .08<x<w-.08 or rng.random()>.3:continue
                X=x*u;Y=y*u;z=height(x,y)
                for k in range(3):
                    n=len(rv);a=k*math.tau/3;dx=math.cos(a);dy=math.sin(a)
                    rv.extend([(X-.018*dy,Y+.018*dx,z),(X+.018*dy,Y-.018*dx,z),(X+.07*dx,Y+.07*dy,z+rng.uniform(.28,.48))])
                    rf.append((n,n+1,n+2))
        for name,vs,fs,color in (("river_foam",fv,ff,(.82,.91,.93,1)),("river_reeds",rv,rf,(.22,.35,.09,1))):
            if not fs:continue
            o=mesh("terrain_detail_"+name,vs,fs)
            mat=bpy.data.materials.new(name);mat.use_nodes=True
            mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=color
            o.data.materials.append(mat);o["visual_only"]=True;o["lod_detail"]=True
    if pattern=="beach":
        sv=[];sf=[]
        for j in range(min(160,w*d*4)):
            x=rng.uniform(.1,w-.1);y=rng.uniform(.1,d-.1)
            X=x*u;Y=y*u;z=height(x,y)+.005
            radius=rng.uniform(.025,.065);n=len(sv)
            sv.append((X,Y,z+radius*.4))
            for k in range(8):
                a=k*math.tau/8
                sv.append((X+radius*math.cos(a),Y+radius*.7*math.sin(a),z))
            sf.extend((n,n+1+k,n+1+(k+1)%8) for k in range(8))
        if sf:
            shells=mesh("terrain_detail_beach_shells",sv,sf)
            mat=bpy.data.materials.new("beach_shell");mat.use_nodes=True
            mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=(.78,.68,.53,1)
            shells.data.materials.append(mat);shells["visual_only"]=True;shells["lod_detail"]=True
    if pattern=="beach":
        for material,count in (("bark",min(24,w*d)),("stone",min(48,w*d*2))):
            vv=[];ff=[]
            for j in range(count):
                x=rng.uniform(.25,w-.25);y=rng.uniform(.25,d-.25)
                X=x*u;Y=y*u;angle=rng.uniform(0,math.tau)
                length=min(.32*u,rng.uniform(.18,.45)) if material=="bark" else min(.16*u,rng.uniform(.07,.18))
                radius=length*(.18 if material=="bark" else .65)
                n=len(vv)
                for end in (-1,1):
                    for k in range(8):
                        a=k*math.tau/8
                        px=X+end*length*math.cos(angle)-radius*math.cos(a)*math.sin(angle)
                        py=Y+end*length*math.sin(angle)+radius*math.cos(a)*math.cos(angle)
                        vv.append((px,py,height(px/u,py/u)+radius*(1+math.sin(a))))
                ff.extend((n+k,n+(k+1)%8,n+8+(k+1)%8,n+8+k) for k in range(8))
                ff.extend((tuple(n+k for k in reversed(range(8))),tuple(n+8+k for k in range(8))))
            if ff:
                obj=mesh("terrain_detail_beach_"+material,vv,ff)
                mat=bpy.data.materials.new("beach_"+material);attach(mat,material);obj.data.materials.append(mat)
                uv=obj.data.uv_layers.new(name="BeachDetailUV").data
                for loop in obj.data.loops:
                    v=obj.data.vertices[loop.vertex_index].co;uv[loop.index].uv=(v.x+v.z,v.y+v.z)
                obj["visual_only"]=True;obj["lod_detail"]=True
    for key,(vs,fs) in accents.items():
        obj=mesh("terrain_detail_"+key,vs,fs)
        mat=bpy.data.materials.new("terrain_detail_"+key);mat.use_nodes=True
        bs=mat.node_tree.nodes.get("Principled BSDF")
        bs.inputs["Base Color"].default_value=(.65,.42,.12,1) if key=="flower" else (.29,.26,.22,1)
        bs.inputs["Roughness"].default_value=.88
        obj.data.materials.append(mat)
        obj["visual_only"]=True;obj["lod_detail"]=True
    if gv:
        o=mesh("leaf_grass_meadow",gv,gf);o.shape_key_add(name="Basis");k=o.shape_key_add(name="wind")
        for idx,hh in tips:k.data[idx].co.x+=hh*.3
        for frame,val in ((1,0),(30,1),(60,0)):k.value=val;k.keyframe_insert(data_path="value",frame=frame)
        o.data.shape_keys.animation_data.action.name="grass_wind"
else:raise ValueError("unknown terrain kind")
# Terrain material variation and exportable UVs.
if kind=="tile":
    palette={"leaf":(.16,.29,.065),"soil":(.27,.16,.08),"gravel":(.35,.31,.25)}
    for o in bpy.context.scene.objects:
        if o.type!="MESH" or o.name.startswith("water"):continue
        key=o.name.split("_")[0]
        if key not in palette:continue
        base=palette[key]
        for i,k in enumerate((.82,.94,1.04,1.14)):
            m=bpy.data.materials.new(key+"_surface_"+str(i));m.use_nodes=True
            bs=m.node_tree.nodes.get("Principled BSDF");bs.inputs["Base Color"].default_value=(*[min(1,v*k) for v in base],1);bs.inputs["Roughness"].default_value=.92
            texture_key='cliff' if s.get('pattern')=='cliff' else {'spring':'leaf_spring','autumn':'leaf_autumn','winter':'leaf_winter'}.get(s.get('season'),'leaf') if key=='leaf' else key
            attach(m,texture_key);o.data.materials.append(m)
        for p in o.data.polygons:
            center=p.center
            variation=.5+.25*math.sin(center.x*2.1+center.y*.8)+.24*math.cos(center.y*1.7-center.x*.6)
            p.material_index=max(0,min(3,int(variation*4)))
        if not o.data.uv_layers:o.data.uv_layers.new(name="TerrainUV")
        uv=o.data.uv_layers.active.data
        for p in o.data.polygons:
            for li in p.loop_indices:
                v=o.data.vertices[o.data.loops[li].vertex_index].co;uv[li].uv=(v.x/2,v.y/2)
# Merge static ground surfaces, preserving UVs and material assignments.
if kind=="tile":
    ground=[o for o in bpy.context.scene.objects if o.type=="MESH" and o.name.split("_")[0] in ("leaf","soil","gravel") and "_tile" in o.name and not o.data.shape_keys]
    if ground:
        bpy.ops.object.select_all(action="DESELECT")
        for o in ground:o.select_set(True)
        bpy.context.view_layer.objects.active=ground[0]
        bpy.ops.object.join()
        merged=bpy.context.object;merged.name="terrain_merged_surface"
        merged["tile_width"]=w*u;merged["tile_depth"]=d*u;merged["source_cells"]=w*d
        merged["destruction_mode"]="runtime_local_mesh_update"
        # Deduplicate identical texture sets to reduce material primitives.
        slots=list(merged.data.materials);unique=[];mapping={}
        for i,m in enumerate(slots):
            key=m.name.split("_surface_")[0] if m else ""
            match=next((j for j,(k,_) in enumerate(unique) if k==key),None)
            if match is None:match=len(unique);unique.append((key,m))
            mapping[i]=match
        indices=[mapping.get(p.material_index,0) for p in merged.data.polygons]
        merged.data.materials.clear()
        for _,m in unique:
            if m:merged.data.materials.append(m)
        for p,i in zip(merged.data.polygons,indices):p.material_index=i
out.mkdir(parents=True,exist_ok=True)
bpy.context.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str((out/"terrain-review.blend").resolve()))
bpy.ops.export_scene.gltf(filepath=str((out/"terrain-review.glb").resolve()),export_format="GLB",export_animations=True)
(out/"audit.json").write_text(json.dumps({"status":"review_only","kind":kind,"footprint":[w,d],"limitations":["procedural textures not visually validated","no runtime collision integration","animation export unverified"]}))
