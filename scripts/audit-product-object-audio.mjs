import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {mergeAudioProfiles} from '../src/shared-audio-profiles.mjs';
import {buildBgmProfiles} from '../src/bgm-context-router.mjs';
import {auditObjectAudio} from '../src/product-object-audio-policy.mjs';
const load=async path=>JSON.parse(await readFile(new URL('../'+path,import.meta.url),'utf8'));
const master=await load('data/map-studio/objects.json');
const registry=mergeAudioProfiles(await load('data/rpg-effect-profiles.json'),await load('data/procedural-ambience-profiles.json'),buildBgmProfiles(await load('data/bgm-context-master.json')));
const report=auditObjectAudio(master.objects,registry);
const output=new URL('../generated/product-audio/',import.meta.url);
await mkdir(output,{recursive:true});
await writeFile(new URL('object-audio-audit.json',output),JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify({total:report.total,duplicates:report.duplicates,missing:report.missing,suggestions:report.suggestions.length},null,2));
if(report.missing.length||report.duplicates.length){console.error('Master integrity errors; no automatic changes applied');process.exitCode=1;}
else{
 const suggestions=new Map(report.suggestions.map(s=>[s.id,s.profile]));
 const candidate=structuredClone(master);
 for(const o of candidate.objects)if(suggestions.has(o.id)){o.profileRefs??={};o.profileRefs.audio=suggestions.get(o.id);}
 await writeFile(new URL('objects-audio-candidate.json',output),JSON.stringify(candidate,null,2)+'\n');
}
