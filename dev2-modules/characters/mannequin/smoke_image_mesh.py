"""Blender background smoke test for shared part IR and real hair geometry.
Run blender -b -P dev2-modules/characters/mannequin/smoke_image_mesh.py
"""
import os,sys,json
root=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,root)
from image_mesh_contract import sample,export_ir
from blender_hair_geometry import create_hair_from_ir
from blender_part_converter import apply_ir
ir=export_ir(sample())
objects=create_hair_from_ir(ir)
assert len(objects)==3,len(objects)
assert all(len(o.data.vertices)>=40 and o.get("dev2_geometry_generated") for o in objects)
assert len({tuple(o.data.materials[0].diffuse_color) for o in objects})>=1
mapping={o["dev2_part_id"]:o for o in objects}
report=apply_ir(ir,mapping)
assert len(report["applied"])==3,report
assert set(report["missing"])=={"eye.L","upper_arm.L"},report
assert report["unapproved"]
print("DEV2_IMAGE_MESH_SMOKE_PASS",json.dumps(report))
