"""Render runtime compiler matrices, with geometry matching the Three.js compiler."""
import bpy, json, math
from pathlib import Path
from mathutils import Vector
out=Path('qa-reports/dev-architecture')
data=json.loads((out/'compiled-models.json').read_text())
def unit(shape):
    if shape=='box':
        return [(x,y,z) for y in [0,1] for x,z in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    if shape=='gable':
        return [(-.5,0,-.5),(.5,0,-.5),(0,1,-.5),(-.5,0,.5),(.5,0,.5),(0,1,.5)],[(0,2,1),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)]
    n=24; verts=[(.5*math.cos(i*2*math.pi/n),0,.5*math.sin(i*2*math.pi/n)) for i in range(n)]
    if shape=='cone':
        return verts+[(0,1,0)],[tuple(range(n))]+[(i,(i+1)%n,n) for i in range(n)]
    return verts+[(x,1,z) for x,_,z in verts],[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
def color(hex):
    h=hex.lstrip('#'); return tuple((int(h[i:i+2],16)/255)**2.2 for i in (0,2,4))
materials={}
for name,m in data['materials'].items():
    mat=bpy.data.materials.new(name); mat.diffuse_color=(*color(m.get('color','#909090')),1); materials[name]=mat
def mesh_model(model,offset=(0,0,0),predicate=lambda l:True):
    batches={}
    for l in model['leaves']:
        if not predicate(l):continue
        v,f=batches.setdefault(l['material'],([],[])); start=len(v); uv,uf=unit(l['shape']); m=l['matrix']
        for x,y,z in uv:
            a=m[0]*x+m[4]*y+m[8]*z+m[12]+offset[0];b=m[1]*x+m[5]*y+m[9]*z+m[13]+offset[1];c=m[2]*x+m[6]*y+m[10]*z+m[14]+offset[2];v.append((a,-c,b))
        f.extend(tuple(start+i for i in face) for face in uf)
    for name,(v,f) in batches.items():
        mesh=bpy.data.meshes.new(name);mesh.from_pydata(v,[],f);mesh.update();obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj);obj.data.materials.append(materials[name])
def clear():
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def render(name,target,vector,scale,res=(1280,900)):
    bpy.ops.object.camera_add(location=Vector(target)+Vector(vector)*scale); cam=bpy.context.object;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=scale
    scene=bpy.context.scene;scene.camera=cam;scene.render.engine='BLENDER_WORKBENCH';scene.render.resolution_x,scene.render.resolution_y=res;scene.render.resolution_percentage=100
    sh=scene.display.shading;sh.light='STUDIO';sh.studiolight_rotate_z=.45;sh.color_type='MATERIAL';sh.show_shadows=True;sh.show_cavity=True;sh.cavity_type='BOTH';sh.background_type='WORLD';scene.world.color=(.13,.16,.2)
    scene.render.image_settings.file_format='JPEG';scene.render.image_settings.quality=83;scene.render.filepath=str(out/(name+'.jpg'));bpy.ops.render.render(write_still=True);bpy.data.objects.remove(cam,do_unlink=True)
castle=data['models'][0]
clear();mesh_model(castle)
for name,vec in [('castle-front',(0,-2,.28)),('castle-oblique',(1.2,-1.6,.85)),('castle-back',(0,2,.35)),('castle-left',(-2,0,.35)),('castle-right',(2,0,.35))]:
    render(name,(0,0,12),vec,177)
clear()
# 6F cutaway displays the actual compiled room parts (not a generated illustration).
mesh_model(castle,predicate=lambda l:25<=l['matrix'][13]<30.2 and abs(l['matrix'][12])<28 and -39<l['matrix'][14]<8)
render('castle-6f-interior',(0,15,26.5),(1,-1,1.2),70)
clear()
# A single gallery contains the real compiled meshes of all other registered ASSYs.
for i,m in enumerate(data['models'][1:]):mesh_model(m,offset=((i%4)*45,0,(i//4)*47))
render('assembly-gallery',(65,-50,3),(1,-1.4,1.6),195,(1500,1000))
