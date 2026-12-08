"""P443: one original orthographic image at a time, no blending.
Actual evaluated Blender scalp; first visible surface only. Hair outside
the scalp remains a separate 2-D measurement, not deleted or flattened."""
import math
import bpy
import numpy as np
from scipy import ndimage as ndi
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image

def run(scene,skin,views,polar,projector,O,A,montage,save):
    scene.frame_set(1)
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get();ev=skin.evaluated_get(dg)
    me=bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=False,depsgraph=dg)
    me.transform(ev.matrix_world);me.update()
    ob=bpy.data.objects.new("P443 single source scalp",me);scene.collection.objects.link(ob)
    p=np.array([tuple(v.co) for v in me.vertices]);no=np.array([tuple(v.normal) for v in me.vertices])
    tree=BVHTree.FromPolygons([v.co.copy() for v in me.vertices],[tuple(f.vertices) for f in me.polygons])
    H=float(np.ptp(p[:,2]));assert H>.5
    skincolor=np.array([.66,.55,.48]);neutral=np.tile(skincolor,(len(p),1))
    # Display-only color attribute. No modification to the original
    # scalp UVs, shape keys or face texture.
    attr=me.color_attributes.new(name="P443 isolated projection",type="FLOAT_COLOR",domain="POINT")
    me.color_attributes.active_color=attr
    def paint(c):
        c=np.clip(c,0,1)
        c=np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
        attr.data.foreach_set("color",np.column_stack((c,np.ones(len(c)))).astype(np.float32).ravel())
        me.update();bpy.context.view_layer.update()
    scene.render.engine="BLENDER_WORKBENCH";scene.render.resolution_x=scene.render.resolution_y=768;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="JPEG";scene.render.image_settings.quality=96
    sh=scene.display.shading;sh.color_type="VERTEX";sh.background_type="WORLD";sh.light="STUDIO";sh.show_shadows=False;sh.show_cavity=False;sh.show_specular_highlight=False
    scene.world.color=(.13,.13,.13);scene.view_settings.view_transform="Standard"
    cam=scene.camera;assert cam
    cam.data.type="ORTHO";cam.data.ortho_scale=1.35
    c=Vector((0,0,.55))
    old=[(o,o.hide_render) for o in scene.objects if o.type=="MESH"]
    for o,_ in old:o.hide_render=o!=ob
    def render(name,d):
        d=Vector(tuple(d));cam.location=c+d*3
        if abs(d.z)>.99:cam.rotation_euler=(0,0,0) if d.z>0 else (math.pi,0,0)
        else:cam.rotation_euler=(-d).to_track_quat("-Z","Y").to_euler()
        path=O/("p443_"+name+".jpg");scene.render.filepath=str(path.resolve());bpy.ops.render.render(write_still=True)
        return Image.open(path).convert("RGB").copy()
    pics=[];records={};maps={}
    order=("front","left90","right90","back","top","underside")
    sources={item[0]:item for item in projector.sources};assert set(order)==set(sources)
    try:
        for n in order:
            _,v,d,m,rgb,pol=sources[n]
            if pol:
                x=v["cx"]+v["sx"]*p[:,0];y=v["cy"]-v["sign"]*v["sy"]*p[:,1]
            else:
                x=v["cx"]+v["h"]*(p@v["axis"]);y=v["top"]+v["h"]*(1-p[:,2])
            evidence=ndi.map_coordinates(m,[y,x],order=1,mode="constant",cval=0)
            facing=no@d
            # Ray cast from the source direction for every candidate
            # vertex. A rear surface hidden by the head can never receive
            # front pixels, even when its interpolated normal is wrong.
            visible=np.zeros(len(p),bool);direction=Vector(tuple(d))
            for i in np.flatnonzero((evidence>.3)&(facing>.025)):
                q=Vector(tuple(p[i]))
                hit,_,_,_=tree.ray_cast(q+direction*(3*H),-direction,4*H)
                if hit is not None and (hit-q).length<.004*H:visible[i]=True
            # Independent anatomical domains. Keep free hair outside the
            # surface as original masks; do not invent scalp underneath.
            # Side view must not color the opposite half of the scalp.
            xc=float(np.median(p[:,0]));yc=float((np.quantile(p[:,1],.08)+np.quantile(p[:,1],.92))/2)
            zz=(p[:,2]-p[:,2].min())/H
            if n=="front":
                region=(p[:,1]<=yc+.025*H)&((zz>.63)|((abs(p[:,0]-xc)>.12*H)&(zz>.43)))
            elif n=="back":region=(p[:,1]>=yc-.02*H)
            elif n in ("left90","right90"):
                region=((p[:,0]-xc)*d[0]>=-.015*H)&((zz>.64)|((p[:,1]>yc-.12*H)&(zz>.38))|((p[:,1]>yc+.015*H)&(zz>.18)))
            elif n=="top":region=zz>.66
            else:region=(p[:,1]>yc+.015*H)&(zz>.16)
            accepted=visible&region
            color=neutral.copy()
            sampled=np.column_stack([ndi.map_coordinates(rgb[:,:,i],[y,x],order=1,mode="nearest") for i in range(3)])
            color[accepted]=sampled[accepted]
            paint(color)
            direct=render(n+"_projection",d)
            opposite=render(n+"_opposite_check",-d)
            # Source evidence is retained separately, including detached
            # fringe/nape tips which do not intersect the scalp.
            source=np.full_like(rgb,.30);source[m>.5]=rgb[m>.5]
            source=Image.fromarray(np.uint8(np.clip(source*255,0,255)))
            pics.extend([(source,n+" isolated source"),(direct,n+" only"),(opposite,n+" opposite / bleed check")])
            records[n]={"projected_vertices":int(accepted.sum()),"first_hit_vertices":int(visible.sum()),"anatomical_domain_excluded":int((visible&~region).sum()),"source_mask_pixels":int((m>.5).sum()),"other_views_mixed":False}
            maps[n]={"projected":accepted,"color":sampled,"facing":facing}
            print("P443_PROJECTION",n,records[n],flush=True)
        montage(pics,"p443_individual_projection_review.jpg",cols=3,cell=512)
        # A separate optional assembly uses a single owner per vertex,
        # rather than blending hair images. This is NOT the hair mesh.
        best=np.full(len(p),-1.);combined=neutral.copy()
        for n in order:
            q=maps[n];take=q["projected"]&(q["facing"]>best)
            combined[take]=q["color"][take];best[take]=q["facing"][take]
        paint(combined)
        final=[(render("combined_"+n,sources[n][2]),n+" exclusive owner") for n in order]
        montage(final,"p443_combined_projection_review.jpg",cols=3,cell=512)
        A["p443_projection"]={"order":list(order),"source_count":6,"oblique_source_used":False,"first_hit_test":True,"anatomical_domains_are_provisional":True,"no_cross_view_blending":True,"records":records,"free_hair_geometry_not_constructed":True,"releaseApproved":False}
        save()
        bpy.ops.wm.save_as_mainfile(filepath=str((O/"p443_projection_INCOMPLETE.blend").resolve()),copy=True,compress=True)
    finally:
        for o,h in old:o.hide_render=h
        ob.hide_render=True;ob.hide_set(True)
