// Read-only geometry/UV audit for the registered map tile GLBs.
// This tool never regenerates geometry or changes approved assets.
import fs from 'node:fs';
import path from 'node:path';
const root=path.resolve('dev2-modules/objects');
const registry=JSON.parse(fs.readFileSync(path.join(root,'registry.json'),'utf8'));
const tiles=registry.items.filter(x=>x.categoryId==='map_tile'&&x.active!==false);
let failures=0;
for(const tile of tiles){
 const relative=tile.surface?.repoPath?.replace(/^dev2-modules\/objects\//,'');
 if(!relative){console.error(tile.id,'missing GLB path');failures++;continue;}
 const file=path.join(root,relative);
 if(!fs.existsSync(file)){console.error(tile.id,'missing GLB file',file);failures++;continue;}
 const buffer=fs.readFileSync(file);
 if(buffer.toString('ascii',0,4)!=='glTF'){console.error(tile.id,'invalid GLB header');failures++;continue;}
 const length=buffer.readUInt32LE(8),jsonLength=buffer.readUInt32LE(12);
 if(length!==buffer.length||buffer.toString('ascii',16,20)!=='JSON'){console.error(tile.id,'invalid GLB length or JSON chunk');failures++;continue;}
 const doc=JSON.parse(buffer.toString('utf8',20,20+jsonLength));
 const bounds=[],uvs=[];
 for(const mesh of doc.meshes||[])for(const primitive of mesh.primitives||[]){
  const pos=doc.accessors?.[primitive.attributes?.POSITION];
  const uv=doc.accessors?.[primitive.attributes?.TEXCOORD_0];
  if(pos?.min&&pos?.max)bounds.push({min:pos.min,max:pos.max,vertices:pos.count});
  if(uv)uvs.push({count:uv.count,min:uv.min||null,max:uv.max||null});
 }
 if(!bounds.length){console.error(tile.id,'no position bounds');failures++;continue;}
 const min=[0,1,2].map(i=>Math.min(...bounds.map(b=>b.min[i])));
 const max=[0,1,2].map(i=>Math.max(...bounds.map(b=>b.max[i])));
 const extent=max.map((v,i)=>+(v-min[i]).toFixed(3));
 const offset=min.map((v,i)=>+((v+max[i])/2).toFixed(3));
 const flagged=extent[1]>extent[0]*.5||extent[1]>extent[2]*.5||Math.abs(offset[0])>extent[0]*.2||Math.abs(offset[2])>extent[2]*.2;
 console.log(JSON.stringify({id:tile.id,extentM:extent,centerM:offset,uvSets:uvs.length,materials:(doc.materials||[]).length,geometryWarning:flagged}));
}
if(failures)process.exitCode=1;
