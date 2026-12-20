import { readFileSync } from 'node:fs';
const {objects}=JSON.parse(readFileSync(new URL('../data/map-studio/objects.json',import.meta.url),'utf8'));
const byId=new Map(objects.map(o=>[o.id,o]));
const targets=["arch-assembly-house","arch-assembly-large-house","arch-assembly-royal-castle","arch-assembly-clock-tower"];
let errors=0;
for(const id of targets){const o=byId.get(id);if(!o?.design?.parts){console.error('Missing assembly',id);errors++;continue;}const seen=new Set();for(const p of o.design.parts){if(seen.has(p.id)||!byId.has(p.objectId)){console.error('Invalid part',id,p.id,p.objectId);errors++;}seen.add(p.id);}console.log(id,'parts',seen.size,'curtains',o.design.parts.filter(p=>p.objectId==='arch-assembly-curtain').length,'lights',o.design.lights?.length??0);}
if(errors)process.exitCode=1;
