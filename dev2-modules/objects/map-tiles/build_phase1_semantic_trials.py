#!/usr/bin/env python3
"""Independent category-specific geometry trials, NOT photoreal-approved assets."""
import argparse,json,sys,math,random
from pathlib import Path
import bpy
p=argparse.ArgumentParser()
p.add_argument('--input',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
p.add_argument('--lane',choices=['vegetation','road','water','terrain','relief','transition','detail'],required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
m=json.loads((a.input/'manifest.json').read_text())
assert m['lane']==a.lane and m['approved'] is False
a.output.mkdir(parents=True,exist_ok=True)
results=[]
def material(name,color,rough=.8,alpha=1):
    mat=bpy.data.materials.new(name);mat.diffuse_color=(*color,alpha);mat.use_nodes=True
    node=mat.node_tree.nodes.get('Principled BSDF');node.inputs['Base Color'].default_value=(*color,alpha);node.inputs['Roughness'].default_value=rough
    return mat
def stem_between(start,end,radius,mat,vertices=6):
    s=__import__('mathutils').Vector(start);e=__import__('mathutils').Vector(end)
    d=e-s
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=radius,depth=d.length,location=(s+e)*.5)
    ob=bpy.context.object;ob.rotation_euler=d.to_track_quat('Z','Y').to_euler();ob.data.materials.append(mat)
def leaf(loc,scale,mat):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1,location=loc)
    ob=bpy.context.object;ob.scale=scale;ob.data.materials.append(mat)
for item in m['outputs']:
    cid=item['candidateId'];lod=item['lod']
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(a.input/item['file']))
    base=[o for o in bpy.context.scene.objects if o.type=='MESH']
    assert base,cid
    rng=random.Random(cid+'-'+lod)
    density={'near':1,'mid':.48,'far':.18}[lod]
    extra=0
    if a.lane=='vegetation':
        bark=material('TRIAL_BARK',(0.18,.10,.055))
        green=material('TRIAL_FOLIAGE',(.12,.31,.07))
        dry=material('TRIAL_DRY_WOOD',(.25,.19,.12))
        species=cid.replace('P1_','').replace('_V1','')
        count=max(3,int(25*density))
        if species in ('STUMP','FALLEN_TREE','DEAD_TREE'):
            count=max(2,int(5*density))
            for i in range(count):
                x=rng.uniform(-1.5,1.5);y=rng.uniform(-1.5,1.5)
                if species=='STUMP':
                    stem_between((x,y,0),(x,y,rng.uniform(.18,.36)),.16,dry,vertices=9)
                elif species=='FALLEN_TREE':
                    stem_between((x-.65,y,.14),(x+.65,y,.14),.12,dry,vertices=9)
                    for j in range(3):
                        stem_between((x-.35+j*.35,y,.14),(x-.55+j*.35,y+.35,.08),.035,dry)
                else:
                    h=rng.uniform(.75,1.5)
                    stem_between((x,y,0),(x,y,h),.07,dry,vertices=8)
                    for j in range(3):
                        stem_between((x,y,h*(.5+j*.15)),(x+rng.uniform(-.5,.5),y+rng.uniform(-.5,.5),h*(.65+j*.14)),.025,dry)
                extra+=1
        elif species=='FALLEN_LEAVES':
            for i in range(max(12,int(85*density))):
                x=rng.uniform(-1.7,1.7);y=rng.uniform(-1.7,1.7)
                leaf((x,y,.018),(.075,.045,.008),dry);extra+=1
        elif species=='MOSS':
            for i in range(max(15,int(100*density))):
                x=rng.uniform(-1.7,1.7);y=rng.uniform(-1.7,1.7)
                leaf((x,y,.025),(.08,.08,.025),green);extra+=1
        elif species in ('FERN','REED'):
            for i in range(count):
                x=rng.uniform(-1.7,1.7);y=rng.uniform(-1.7,1.7)
                h=rng.uniform(.25,.65) if species=='REED' else rng.uniform(.12,.35)
                for j in range(3 if lod=='near' else 2):
                    dx=rng.uniform(-.15,.15);dy=rng.uniform(-.15,.15)
                    stem_between((x,y,0),(x+dx,y+dy,h),.008,green)
                    if species=='FERN':
                        for k in range(3):
                            leaf((x+dx*(k+1)/3,y+dy*(k+1)/3,h*(k+1)/3),(.09,.035,.014),green)
                extra+=1
        else:
            raise ValueError('Unknown vegetation species: '+species)
    elif a.lane=='road':
        gravel=material('TRIAL_SHOULDER',(.31,.29,.26))
        steel=material('TRIAL_GUARDRAIL',(.35,.38,.39),.35)
        for side in (-1,1):
            for i in range(max(3,int(9*density))):
                y=-1.7+i*(3.4/max(2,int(9*density)-1))
                stem_between((side*1.65,y,0),(side*1.65,y,.48),.035,steel)
                extra+=1
            stem_between((side*1.65,-1.75,.42),(side*1.65,1.75,.42),.045,steel)
            extra+=1
    elif a.lane=='terrain':
        earth=material('TRIAL_SOIL',(.23,.19,.12))
        count=max(3,int(22*density))
        for i in range(count):
            x=rng.uniform(-1.7,1.7);y=rng.uniform(-1.7,1.7)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=rng.uniform(.035,.12),location=(x,y,.03))
            ob=bpy.context.object;ob.scale.z=.45;ob.data.materials.append(earth);extra+=1
    elif a.lane=='relief':
        rock=material('TRIAL_EXPOSED_ROCK',(.31,.30,.27))
        for i in range(max(3,int(12*density))):
            x=rng.uniform(-1.5,1.5);y=rng.uniform(-1.5,1.5)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=rng.uniform(.15,.45),location=(x,y,.20))
            ob=bpy.context.object;ob.scale=(1.2,.8,1.8);ob.data.materials.append(rock);extra+=1
    elif a.lane=='transition':
        earth=material('TRIAL_BOUNDARY_STONES',(.27,.25,.22))
        for i in range(max(3,int(18*density))):
            x=rng.uniform(-1.6,1.6);y=rng.uniform(-.25,.25)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=rng.uniform(.06,.20),location=(x,y,.06))
            ob=bpy.context.object;ob.scale.z=.55;ob.data.materials.append(earth);extra+=1
    elif a.lane=='detail':
        stone=material('TRIAL_DISCRETE_PROPS',(.34,.33,.30))
        for i in range(max(2,int(8*density))):
            x=rng.uniform(-1.4,1.4);y=rng.uniform(-1.4,1.4)
            bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,.15))
            ob=bpy.context.object;ob.scale=(rng.uniform(.12,.28),rng.uniform(.12,.28),rng.uniform(.15,.4))
            ob.data.materials.append(stone);extra+=1
    else:
        foam=material('TRIAL_WATER_FOAM',(.62,.75,.74),.25)
        for i in range(max(2,int(12*density))):
            x=rng.uniform(-1.7,1.7);y=rng.uniform(-1.7,1.7)
            stem_between((x,y,.025),(x+.24,y+.08,.025),.012,foam)
            extra+=1
    path=a.output/(cid+'_'+lod+'.glb')
    bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB')
    assert path.stat().st_size>1024
    results.append({'candidateId':cid,'lod':lod,'file':path.name,'addedObjects':extra,'geometrySpecialization':a.lane,'pbrSourceRetainedFromInput':True,'photorealApproved':False,'approved':False,'placementAllowed':False})
(a.output/'manifest.json').write_text(json.dumps({'lane':a.lane,'outputs':results,'prototypeGeometry':True,'specializedGeometryTrial':True,'photorealApproved':False,'approved':False,'placementAllowed':False},indent=2)+'\n')
print('SEMANTIC_TRIAL',a.lane,len(results))
