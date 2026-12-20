// Run after existing product export/recovery integration, never regenerate GLBs
// or voice audio solely to obtain an inventory. Output a small reusable report.
import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
const read=p=>JSON.parse(fs.readFileSync(p,'utf8'));
function glbHeader(file){
 const fd=fs.openSync(file,'r');
 try{
  const h=Buffer.alloc(20);if(fs.readSync(fd,h,0,h.length,0)!==20||h.toString('ascii',0,4)!=='glTF'||h.readUInt32LE(4)!==2||h.readUInt32LE(8)!==fs.fstatSync(fd).size||h.toString('ascii',16,20)!=='JSON')throw Error('Invalid GLB '+file);
  const length=h.readUInt32LE(12);if(length>32*1024*1024||length+20>h.readUInt32LE(8))throw Error('Invalid GLB JSON length');
  const json=Buffer.alloc(length);if(fs.readSync(fd,json,0,length,20)!==length)throw Error('Truncated GLB JSON');
  return JSON.parse(json.toString('utf8'));
 }finally{fs.closeSync(fd);}
}
const root=process.argv[2]??'prepared-building-regions/characters/product';
const file=path.join(root,'commander-female/master.glb');
const g=glbHeader(file);
const clips=new Set(),duplicates=[];
for(const a of g.animations??[]){
 if(!a.name||!a.channels?.length||!a.samplers?.length)continue;
 if(clips.has(a.name))duplicates.push(a.name);
 clips.add(a.name);
}
const registry=read('job-motion-registry.json').jobs.find(j=>j.name==='剣士'),command=read('job-command-motion-map.json').jobs['剣士'];
const bank=read('data/map-studio/field-voices.json'),validated=[];
for(const line of bank.lines.filter(l=>!l.subtitleOnly)){
 const b=fs.readFileSync(path.join('data/map-studio',line.file));
 const gitBlob=createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');
 if(b.length!==line.bytes||b.toString('ascii',0,4)!=='RIFF'||b.toString('ascii',8,12)!=='WAVE'||gitBlob!==line.sourceGitBlob)throw Error('Voice byte mismatch '+line.file);
 validated.push({event:line.event,text:line.text,file:line.file,gitBlob});
}
const oldVoice=read('audio/voicevox/manifest.json');
const candidateKeys=Object.keys(oldVoice.clips).filter(k=>/^(剣士|軍師)::(start|attack|guard|critical|hit|victory|dead)::.+::female::九州そら$/.test(k));
const uniqueVoices=new Set(validated.map(v=>v.gitBlob)).size;
const report={sourceSHA:process.env.GITHUB_SHA??null,motion:{target:84,actualUniqueNamedClips:clips.size,duplicateNames:duplicates,clips:[...clips].sort(),swordRegistryActions:registry.actions.map(a=>({id:a.id,status:a.status})),legacyCommandCandidates:command.map(a=>({command:a.command,clip:a.clip,presentInProduct:clips.has(a.clip)})),approved84Mapping:null,note:'All named product clips are not necessarily sword techniques; 84 exact IDs require approved mapping. No fake completion.'},voices:{target:150,realUniqueRecordings:uniqueVoices,remaining:Math.max(0,150-uniqueVoices),subtitles:bank.lines.filter(l=>l.subtitleOnly).length,candidatesSameCharacterVoice:candidateKeys.length,validated,note:'DEV candidate only; per-voice release license and artistic approval separate.'}};
fs.writeFileSync('dev-resume-asset-audit.json',JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify({motionClips:clips.size,swordRegistry:registry.actions.length,commandCandidates:command.length,realUniqueRecordings:uniqueVoices,voiceRemaining:report.voices.remaining,subtitles:report.voices.subtitles}));
