"""Export a review-only head and separate hair components.
No release approval, no animation/physics certification, no viewer deployment.
Works from scene objects supplied by the shared generation pipeline.
"""
import bpy,json,struct,hashlib
from pathlib import Path

def export(scene,faces,parts,out):
    out=Path(out);path=out/"head_review_INCOMPLETE.glb";tmp=out/"head_review_temp.glb"
    keep=set(faces+parts)
    assert faces and parts and all(o.type=="MESH" for o in keep)
    # Retain actual rig dependencies and their ancestors, without exporting
    # lights, cameras, reference planes or hidden diagnostic meshes.
    for o in list(keep):
        for m in o.modifiers:
            if m.type=="ARMATURE" and m.object is not None:keep.add(m.object)
    for o in list(keep):
        p=o.parent
        while p is not None:
            if p.type in {"ARMATURE","EMPTY"}:keep.add(p)
            p=p.parent
    layer=bpy.context.view_layer
    old_active=layer.objects.active
    state={o:(o.select_get(),o.hide_get(),o.hide_viewport,o.hide_render,o.hide_select) for o in layer.objects}
    morphs={o.name:len(o.data.shape_keys.key_blocks)-1 for o in faces if o.data.shape_keys is not None and len(o.data.shape_keys.key_blocks)>1}
    try:
        for o in layer.objects:o.select_set(False)
        for o in keep:
            assert o.name in layer.objects, o.name
            o.hide_viewport=False;o.hide_select=False;o.hide_set(False);o.hide_render=False;o.select_set(True)
        layer.objects.active=faces[0]
        # Preserve face morph targets: applying every modifier would discard
        # shape keys on affected objects. Hair-only modifiers are evaluated
        # separately on temporary copies if required for the preview.
        # Export the source meshes and existing supported skins/morphs;
        # Solidify/Decimate effects are not guaranteed in the preview.
        kwargs=dict(filepath=str(tmp.resolve()),export_format="GLB",use_selection=True,
                    export_apply=False,export_morph=True,export_animations=True,
                    export_cameras=False,export_lights=False)
        result=bpy.ops.export_scene.gltf(**kwargs)
        assert "FINISHED" in result and tmp.is_file() and tmp.stat().st_size>100
        data=tmp.read_bytes();magic,version,size=struct.unpack_from("<4sII",data)
        assert magic==b"glTF" and version==2 and size==len(data)
        length,kind=struct.unpack_from("<I4s",data,12)
        assert kind==b"JSON"
        doc=json.loads(data[20:20+length].decode("utf8"))
        nodes=doc.get("nodes",[]);meshes=doc.get("meshes",[])
        names={n.get("name") for n in nodes if "mesh" in n}
        assert all(o.name in names for o in faces+parts),sorted(o.name for o in faces+parts if o.name not in names)
        assert meshes and doc.get("materials") and doc.get("images"),"missing textured meshes"
        actual_morphs=sum(len(q.get("targets",[])) for m in meshes for q in m.get("primitives",[]))
        assert not morphs or actual_morphs>0,"face morph targets lost"
        assert all("uri" not in i for i in doc.get("images",[])),"nonembedded image"
        tmp.replace(path)
        meta={"file":path.name,"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),
              "mesh_nodes":len(names),"face_objects":len(faces),"hair_objects":len(parts),
              "embedded_images":len(doc["images"]),"morph_targets_total":actual_morphs,
              "animation_clips":len(doc.get("animations",[])),"skins":len(doc.get("skins",[])),
              "modifier_application":False,"preview_only":True,"releaseApproved":False,
              "hair_motion_verified":False}
        (out/"glb_audit.json").write_text(json.dumps(meta,indent=2))
        print("P457_GLB_PREVIEW",json.dumps(meta),flush=True)
        return meta
    finally:
        for o,(selected,hidden,viewport,render,locked) in state.items():
            o.hide_viewport=viewport;o.hide_render=render;o.hide_set(hidden);o.hide_select=False;o.select_set(selected);o.hide_select=locked
        layer.objects.active=old_active
        if tmp.exists():tmp.unlink()
