#!/usr/bin/env python3
"""Embed downloaded CC0 PBR trial maps into unapproved near/mid/far GLBs.
Not a photoreal quality pass: geometry remains prototype and material matching
is generic until category-specific visual review. Never edit the registry.
"""
import argparse,json,sys,hashlib
from pathlib import Path
import bpy
p=argparse.ArgumentParser()
p.add_argument('--geometry',type=Path,required=True)
p.add_argument('--sources',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
geometry=json.loads((a.geometry/'manifest.json').read_text())
sources=json.loads((a.sources/'manifest.json').read_text())
assert geometry['lane']==sources['lane']
asset=next((x for x in sources['results'] if 'Diffuse' in x['maps']),None)
assert asset, 'PBR source with Diffuse image required'
def load_map(kind,colorspace):
    entry=asset['maps'].get(kind)
    if not entry:return None
    path=a.sources/entry['path']
    data=path.read_bytes()
    assert hashlib.sha256(data).hexdigest()==entry['sha256']
    image=bpy.data.images.load(str(path),check_existing=True)
    image.colorspace_settings.name=colorspace
    image.pack()
    return image
a.output.mkdir(parents=True,exist_ok=True)
outputs=[]
for item in geometry['items']:
    cid=item['candidateId']
    for lod in ('near','mid','far'):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        input_file=a.geometry/(cid+'_'+lod+'.glb')
        assert input_file.is_file(),str(input_file)
        bpy.ops.import_scene.gltf(filepath=str(input_file))
        meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
        assert meshes,cid
        mat=bpy.data.materials.new('UNAPPROVED_PBR_TRIAL_'+asset['assetId'])
        mat.use_nodes=True
        nodes=mat.node_tree.nodes
        shader=nodes.get('Principled BSDF')
        for kind,socket,colorspace in (('Diffuse','Base Color','sRGB'),('Rough','Roughness','Non-Color')):
            img=load_map(kind,colorspace)
            if img:
                tex=nodes.new('ShaderNodeTexImage');tex.image=img
                mat.node_tree.links.new(tex.outputs['Color'],shader.inputs[socket])
        normal=load_map('Normal','Non-Color')
        if normal:
            tex=nodes.new('ShaderNodeTexImage');tex.image=normal
            n=nodes.new('ShaderNodeNormalMap')
            mat.node_tree.links.new(tex.outputs['Color'],n.inputs['Color'])
            mat.node_tree.links.new(n.outputs['Normal'],shader.inputs['Normal'])
        for obj in meshes:
            obj.data.materials.clear()
            obj.data.materials.append(mat)
            if not obj.data.uv_layers:
                # Generic prototype has no UV; do not silently produce unusable PBR.
                uv=obj.data.uv_layers.new(name='TrialUV')
                for poly in obj.data.polygons:
                    for li in poly.loop_indices:
                        v=obj.data.vertices[obj.data.loops[li].vertex_index].co
                        uv.data[li].uv=((v.x+2)/4,(v.y+2)/4)
        target=a.output/(cid+'_'+lod+'.glb')
        bpy.ops.export_scene.gltf(filepath=str(target),export_format='GLB',export_materials='EXPORT')
        assert target.stat().st_size>1024
        assert target.open('rb').read(4)==b'glTF'
        outputs.append({'candidateId':cid,'lod':lod,'file':target.name,'bytes':target.stat().st_size})
(a.output/'manifest.json').write_text(json.dumps({'lane':geometry['lane'],'sourceAssetId':asset['assetId'],'sourcePage':asset['sourcePage'],'sourceLicensePolicy':asset['licensePolicy'],'sourceMapKinds':list(asset['maps']),'outputs':outputs,'geometryOnly':False,'prototypeGeometry':True,'pbrTrial':True,'photorealApproved':False,'approved':False,'placementAllowed':False},indent=2)+'\n')
print('PBR_TRIAL_GLB',geometry['lane'],len(outputs))
