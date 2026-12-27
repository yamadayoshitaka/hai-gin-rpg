"""DEV2 cave prototype: solid cliff minus a walk-through tunnel.
Run: blender -b -t 2 --python tools/generate_solid_cave.py -- /tmp/erindor-cave.glb
Requires existing Blender only; no network, no downloads.
"""
import bpy
import math
import os
import sys
from mathutils import Vector

def material(name, color, roughness=0.95):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*color,1)
    mat.use_nodes=True
    node=mat.node_tree.nodes.get('Principled BSDF')
    node.inputs['Base Color'].default_value=(*color,1)
    node.inputs['Roughness'].default_value=roughness
    return mat

def apply(obj):
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    obj.select_set(False)

def make_cliff():
    # Solid 18m-wide, 11m-tall, 24m-deep rock volume.
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,5.5))
    rock=bpy.context.object;rock.name='CAVE_SOLID_CLIFF'
    rock.dimensions=(18,24,11)
    apply(rock)
    # The mesh is rotated after Boolean, so the tunnel and rock remain aligned.
    return rock

def tunnel_cutter():
    # Tunnel travels from front y=-12 through to the rear; arched roof.
    # Polygonal cross section: width 6m, floor at z=0, roof apex z=4.
    cross=[(-3,0),(-3,2.4),(-2.6,3.1),(-1.8,3.7),(0,4.0),(1.8,3.7),(2.6,3.1),(3,2.4),(3,0)]
    vertices=[(x,y,z) for y in (-13,9) for x,z in cross]
    n=len(cross)
    faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    for i in range(n):
        j=(i+1)%n
        faces.append((i,j,n+j,n+i))
    mesh=bpy.data.meshes.new('CaveArchBooleanMesh')
    mesh.from_pydata(vertices,[],faces);mesh.update()
    obj=bpy.data.objects.new('CAVE_TUNNEL_BOOLEAN_CUTTER',mesh)
    bpy.context.collection.objects.link(obj)
    return obj

def main():
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    rock=make_cliff()
    cutter=tunnel_cutter()
    mod=rock.modifiers.new('Subtract traversable cave','BOOLEAN')
    mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cutter
    bpy.context.view_layer.objects.active=rock
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter,do_unlink=True)
    rock.data.materials.append(material('Rock_PBR_Base',(0.32,0.31,0.28)))
    # Collision is the actual boolean rock mesh; the tunnel is open and unobstructed.
    # The whole carved solid is rotated together: cave passage stays open on slopes.
    rock.rotation_euler[0]=math.radians(float(os.environ.get('CAVE_PITCH_DEG','18')))
    rock.rotation_euler[1]=math.radians(float(os.environ.get('CAVE_ROLL_DEG','0')))
    rock.rotation_euler[2]=math.radians(float(os.environ.get('CAVE_YAW_DEG','0')))
    rock['collision']='solid_rock_with_open_tunnel'
    rock['caveEntranceWidthM']=6.0
    rock['caveEntranceHeightM']=4.0
    rock['caveTunnelLengthM']=22.0
    rock['temporaryApproval']=True
    rock['photorealisticApproved']=False
    # A separate walkable floor, slightly above the tunnel's carved bottom.
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,-2,0.04))
    floor=bpy.context.object;floor.name='CAVE_WALKABLE_FLOOR'
    floor.dimensions=(5.85,21.8,0.08);apply(floor)
    floor.data.materials.append(material('Cave_Floor_Rock',(0.22,0.21,0.19)))
    floor.rotation_euler=rock.rotation_euler.copy()
    floor['walkable']=True
    floor['collision']='walkable'
    # Blender mesh validation, not a rendered photorealism approval.
    assert len(rock.data.polygons)>6,'boolean cut failed'
    assert all(math.isfinite(v.co.x+v.co.y+v.co.z) for v in rock.data.vertices)
    out=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else '/tmp/erindor-cave.glb'
    os.makedirs(os.path.dirname(os.path.abspath(out)),exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for obj in (rock,floor):obj.select_set(True)
    bpy.context.view_layer.objects.active=rock
    bpy.ops.export_scene.gltf(filepath=out,export_format='GLB',use_selection=True,export_extras=True)
    assert os.path.getsize(out)>1024
    print('CAVE_SOLID_EXPORT_OK',out,os.path.getsize(out))
if __name__=='__main__':main()
