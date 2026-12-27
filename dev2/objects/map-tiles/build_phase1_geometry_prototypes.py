#!/usr/bin/env python3
"""Unapproved Blender geometry prototypes. Never modifies registry or authoritative 2D."""
import argparse,json,math,random
from pathlib import Path
import bpy
from mathutils import Vector
ap=argparse.ArgumentParser()
ap.add_argument('--backlog',type=Path,required=True)
ap.add_argument('--lane',required=True)
ap.add_argument('--output',type=Path,required=True)
args=ap.parse_args(__import__('sys').argv[__import__('sys').argv.index('--')+1:])
data=json.loads(args.backlog.read_text())
tasks=[x for x in data['tasks'] if x['lane']==args.lane]
assert tasks and args.lane in {'terrain','relief','vegetation','water','road','transition','detail'}
args.output.mkdir(parents=True,exist_ok=True)
report=[]
for task in tasks:
    ident=task['proposedCandidateId']
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rng=random.Random(ident)
    for lod,segments in [('near',32),('mid',16),('far',8)]:
        bpy.ops.object.select_all(action='SELECT')
        bpy.ops.object.delete(use_global=False)
        vertices=[];faces=[]
        n=segments
        for j in range(n+1):
            for i in range(n+1):
                x=(i/n-.5)*4;y=(j/n-.5)*4
                edge=math.sin(math.pi*i/n)*math.sin(math.pi*j/n)
                wobble=(math.sin(x*2.3+y*1.1)+.5*math.sin(x*5.7-y*3.2))*0.055
                if args.lane=='relief':
                    z=edge*(0.85*math.exp(-((x-.55)**2+(y+.35)**2)/1.2)+0.65*math.exp(-((x+.8)**2+(y-.4)**2)/.7)+wobble)
                elif args.lane=='road':
                    z=edge*(0.06*math.cos(x*2)+0.035*math.sin(y*3))
                elif args.lane=='water':
                    z=edge*0.018*math.sin(x*3+y*4)
                elif args.lane=='transition':
                    z=edge*(0.13*(1+math.tanh(x*2))/2+wobble)
                else:
                    z=edge*wobble
                vertices.append((x,y,z))
        for j in range(n):
            for i in range(n):
                k=j*(n+1)+i;faces.append((k,k+1,k+n+2,k+n+1))
        mesh=bpy.data.meshes.new(ident+'_'+lod)
        mesh.from_pydata(vertices,[],faces);mesh.update()
        obj=bpy.data.objects.new(ident+'_'+lod,mesh)
        bpy.context.collection.objects.link(obj)
        bpy.context.view_layer.objects.active=obj
        obj.select_set(True)
        path=args.output/(ident+'_'+lod+'.glb')
        bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True)
    report.append({'taskId':task['taskId'],'candidateId':ident,'lane':args.lane,'geometryOnly':True,'photorealReady':False,'pbrSourceVerified':False,'lods':['near','mid','far'],'approved':False,'placementAllowed':False,'status':'geometry_prototype_not_quality_candidate'})
(args.output/'manifest.json').write_text(json.dumps({'lane':args.lane,'items':report},indent=2)+'\n')
print('GEOMETRY_PROTOTYPES',args.lane,len(report))
