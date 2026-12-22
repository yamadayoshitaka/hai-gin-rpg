import test from 'node:test';
import assert from 'node:assert/strict';
import {normalizeObjectStructure} from './object-structure-adapter.mjs';
test('legacy flat PARTs become candidate-only ASSY view',()=>{
 const result=normalizeObjectStructure({assetId:'BENCH_001',assemblyId:'BENCH_ASSY',status:'candidate',parts:[{id:'seat',materialId:'WOOD',sizeM:[1,1,.1],centerM:[0,0,.5]}]},'BENCH_001');
 assert.equal(result.converted,true);
 assert.equal(result.structure.status,'candidate');
 assert.equal(result.structure.review_required,true);
 assert.equal(result.structure.assemblies[0].children[0].refId,'seat');
});
test('modern PART/ASSY remains unchanged',()=>{
 const s={objectId:'TABLE_001',rootAssemblyId:'T',parts:[],assemblies:[{id:'T',children:[]}]};
 assert.equal(normalizeObjectStructure(s,'TABLE_001').structure,s);
});
test('cross-object structure is rejected',()=>{
 assert.throws(()=>normalizeObjectStructure({assetId:'OTHER',parts:[]},'BENCH_001'),/identity mismatch/);
});
test('unknown schema is reported, not silently accepted',()=>{
 const r=normalizeObjectStructure({objectId:'X',parts:[]},'X');
 assert.equal(r.structure,null);assert.equal(r.diagnostics[0].code,'UNSUPPORTED_STRUCTURE_SCHEMA');
});
