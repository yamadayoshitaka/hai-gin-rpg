import {readFile,writeFile,mkdir,rename,rm} from 'node:fs/promises';
import {dirname,resolve} from 'node:path';
import {createHash,randomUUID} from 'node:crypto';
import {prepareBuildingChunkPlan} from '../src/optimization-building-prepared-plan.mjs';

import {prepareBuildingInstanceGroups} from '../src/map-studio-buildings.mjs';

const [input,output,size]=process.argv.slice(2);
if(!input||!output||!size||resolve(input)===resolve(output))throw new Error('Usage: node tools/prepare-building-chunks.mjs input.json output.json chunkSize');
const raw=await readFile(input);
const sourceRevision=createHash('sha256').update(raw).digest('hex');
const parsed=JSON.parse(raw.toString('utf8'));
const baked=parsed.buildings??parsed;
const manifest=prepareBuildingChunkPlan(baked,{chunkSize:Number(size),sourceRevision});
const placements=new Map(baked.placements.map(p=>[p.id,p]));
for(const chunk of manifest.chunks){
 const members=chunk.placementIds.map(id=>{if(!placements.has(id))throw Error('Missing placement '+id);return placements.get(id);});
 chunk.instanceGroups=prepareBuildingInstanceGroups(baked,members,chunk.tier);
}
manifest.instanceGroupsVersion=1;
await mkdir(dirname(resolve(output)),{recursive:true});
const temp=resolve(output)+'.'+randomUUID()+'.tmp';
try{
 await writeFile(temp,JSON.stringify(manifest)+'\n',{flag:'wx'});
 await rename(temp,resolve(output));
}finally{await rm(temp,{force:true});}
console.log(JSON.stringify({sourceRevision,chunks:manifest.chunks.length,placements:baked.placements.length,output}));
