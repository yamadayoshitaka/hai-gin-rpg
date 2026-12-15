import fs from 'node:fs';
import {JOB_CATALOG} from '../../src/job-catalog.js';
import {PROCEDURAL_OUTFIT_BOM} from '../../src/procedural-outfit-bom.js';
import {FANTASY_JOB_ROSTER,FANTASY_JOB_PALETTES} from '../../src/fantasy-job-roster.js';
import {JOBS,WEAPONS,OUTFITS,partAsset} from '../../src/equipment-studio-catalog.mjs';
import {resolveOccupationEquipment} from '../../src/character-equipment-catalog.js';
const rows=Object.entries(JOB_CATALOG).map(([id,j])=>({id,...j,...PROCEDURAL_OUTFIT_BOM[id],equipment:resolveOccupationEquipment(id)}));
const aliases={shield:'shieldwarrior',regent:'regent',monk:'martial_artist',rogue:'thief',smith:'blacksmith',chef:'cook',ranger:'ranger'};
for(const id of new Set([...Object.keys(JOBS),...Object.keys(FANTASY_JOB_ROSTER)])){
 if(rows.some(x=>x.id===id))continue;
 const base=rows.find(x=>x.id===aliases[id]);
 const j=JOBS[id],f=FANTASY_JOB_ROSTER[id]?.male;
 rows.push({...base,id,name:j?.label??id,category:base?.category??(id==='regent'?'magic':'general'),shell:base?.shell??(id==='regent'?'robe':'tunic'),material:base?.material??'linen',equipment:base?.equipment??{weapon:id==='regent'?'staff':f?.weapon??'none'},palette:FANTASY_JOB_PALETTES[id]??null});
}
const out=process.argv[2];fs.mkdirSync(out,{recursive:true});fs.writeFileSync(out+'/jobs.json',JSON.stringify(rows,null,2));
const existing=[];for(const [job,j] of Object.entries(JOBS)){for(const id of j.weapons??[])existing.push({job,id,asset:WEAPONS[id]?.asset??id});for(const id of j.outfits??[])for(const part of OUTFITS[id]?.parts??[])existing.push({job,id,part,asset:partAsset(id,part)});}
fs.writeFileSync(out+'/studio-catalog.json',JSON.stringify(existing,null,2));console.log('EQUIPMENT JOBS',rows.length,'studio slots',existing.length);
