import bpy,sys,json
from pathlib import Path
from mathutils import Vector
from types import SimpleNamespace
base=Path(sys.argv[sys.argv.index('--')+1]);out=Path(sys.argv[sys.argv.index('--')+2])
def canopy_occupancy(obj,span,divisions=8):
    occupied=set()
    for v in obj.data.vertices:
        co=v.co
        occupied.add(tuple(min(divisions-1,max(0,int(
            ((co[i]/max(span[i],1e-6)+0.5) if i<2 else
             co.z/max(span.z,1e-6))*divisions)))
            for i in range(3)))
    return occupied
cells={};bounds=None;counts={}
for level in ('near','mid','far'):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.gltf(filepath=str((base/(level+'.glb')).resolve()))
 meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
 coords=[o.matrix_world @ v.co for o in meshes for v in o.data.vertices if any(m and 'LeafSet030' in m.name for m in o.data.materials)]
 allcoords=[o.matrix_world @ v.co for o in meshes for v in o.data.vertices]
 if level=='near':
  lo=Vector([min(v[k] for v in allcoords) for k in range(3)]);hi=Vector([max(v[k] for v in allcoords) for k in range(3)]);span=hi-lo;center=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z));bounds={'min':list(lo),'max':list(hi),'span':list(span)}
 obj=SimpleNamespace(data=SimpleNamespace(vertices=[SimpleNamespace(co=v-center) for v in coords]))
 cells[level]=canopy_occupancy(obj,span);counts[level]=len(cells[level])
ratios={level:len(cells['near']&cells[level])/max(1,len(cells['near'])) for level in ('mid','far')}
d={'method':'existing DEV2 canopy_occupancy 8^3 formula on reimported world-space foliage, near as source','counts':counts,'ratios':ratios,'threshold':.55,'passed':all(v>=.55 for v in ratios.values()),'bounds':bounds};out.write_text(json.dumps(d,indent=2));print('OCCUPANCY',json.dumps(d))
