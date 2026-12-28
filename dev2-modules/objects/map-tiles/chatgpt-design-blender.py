#!/usr/bin/env python3
"""Image-driven map tile GLB generator. Run: blender -b -t 2 --python this.py -- --spec spec.json --image source.png --output candidate.glb --report report.json
No network, no AI image generation, no registry writes. A reference image is required.
"""
import argparse, json, math, os, sys
from pathlib import Path
import importlib.util
_contract=importlib.util.spec_from_file_location('tile_seam_contract',Path(__file__).with_name('tile-seam-contract.py'))
seam=importlib.util.module_from_spec(_contract)
_contract.loader.exec_module(seam)

def fail(msg):
    raise SystemExit(msg)

def arguments():
    ap=argparse.ArgumentParser()
    for name in ('spec','image','output','report'):
        ap.add_argument('--'+name,required=True)
    return ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])

def main():
    args=arguments()
    spec=json.loads(Path(args.spec).read_text(encoding='utf-8'))
    asset_id=spec.get('assetId')
    if not isinstance(asset_id,str) or not asset_id.startswith('P1_') or not all(c.isalnum() or c=='_' for c in asset_id):
        fail('invalid P1 map tile ID')
    layout=Path(__file__).resolve().parent.parent/'map-studio'/'erindor-field.json'
    cell_size=json.loads(layout.read_text(encoding='utf-8'))['cellSizeM']
    resolution,corners=seam.validate_spec(spec,cell_size)
    size=spec['sizeMeters']
    if not isinstance(size,list) or len(size)!=2 or any(not isinstance(v,(int,float)) or not math.isfinite(v) or v<=0 or v>32 for v in size):
        fail('invalid tile size')
    resolution=spec.get('meshResolution',24)
    if type(resolution)!=int or not 2<=resolution<=96:
        fail('meshResolution out of bounds')
    relief=spec.get('reliefMeters',0.08)
    if not isinstance(relief,(float,int)) or not 0<=relief<=2:
        fail('invalid relief')
    image=Path(args.image)
    if not image.is_file() or image.stat().st_size<100:
        fail('source image missing or empty; refusing synthetic approval')
    import bpy
    from mathutils import Vector
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    img=bpy.data.images.load(str(image.resolve()),check_existing=False)
    if img.size[0]<64 or img.size[1]<64:
        fail('image below 64px')
    img.pack()
    verts=[];faces=[];uv=[]
    nx=nz=resolution
    for z in range(nz+1):
        for x in range(nx+1):
            u=x/nx;v=z/nz
            # Exact shared boundary height ensures seamless neighboring tiles.
            edge=x in (0,nx) or z in (0,nz)
            h=seam.height(u,v,corners,relief)
            verts.append(((u-.5)*size[0],(v-.5)*size[1],h))
    for z in range(nz):
        for x in range(nx):
            i=z*(nx+1)+x
            faces.append((i,i+1,i+nx+2,i+nx+1))
    mesh=bpy.data.meshes.new(asset_id+'_mesh')
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    for polygon in mesh.polygons:
        polygon.use_smooth=True
    obj=bpy.data.objects.new(asset_id,mesh)
    bpy.context.collection.objects.link(obj)
    uv_layer=mesh.uv_layers.new(name='UVMap')
    for polygon in mesh.polygons:
        for li in polygon.loop_indices:
            vi=mesh.loops[li].vertex_index
            uv_layer.data[li].uv=((vi%(nx+1))/nx,(vi//(nx+1))/nz)
    mat=bpy.data.materials.new(asset_id+'_PBR')
    mat.use_nodes=True
    bsdf=mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value=float(spec.get('roughness',0.85))
    tex=mat.node_tree.nodes.new('ShaderNodeTexImage')
    tex.image=img
    mat.node_tree.links.new(tex.outputs['Color'],bsdf.inputs['Base Color'])
    mesh.materials.append(mat)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    out=Path(args.output);out.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(out.resolve()),export_format='GLB',use_selection=True,export_apply=True)
    if not out.is_file() or out.stat().st_size<1024:
        fail('GLB export failed')
    # Roundtrip proof: imported mesh and material must survive.
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(out.resolve()))
    imported=[o for o in bpy.context.scene.objects if o.type=='MESH']
    if not imported or not any(o.data.materials for o in imported):
        fail('GLB roundtrip validation failed')
    report={'assetId':asset_id,'glb':str(out),'bytes':out.stat().st_size,'sourceImage':str(image),
            'imagePixels':list(img.size),'sizeMeters':size,'meshResolution':resolution,
            'roundtrip':True,'cornerOffsetsM':corners,'cellSizeM':cell_size,'edgeBevelPolicy':'no external bevel; interior relief only','photorealApproved':False,'temporaryApproval':True,
            'qualityStatus':'render_review_required'}
    report_path=Path(args.report);report_path.parent.mkdir(parents=True,exist_ok=True)
    report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False))

if __name__=='__main__':
    main()
