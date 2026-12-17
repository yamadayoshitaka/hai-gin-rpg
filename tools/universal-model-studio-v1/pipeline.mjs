import {readFile,mkdir,writeFile,rename} from 'node:fs/promises';
import {join} from 'node:path';
import {createHash,randomUUID} from 'node:crypto';
export async function runPipeline({directory,inputFingerprint,stages}){
 if(!/^[a-f0-9]{64}$/.test(inputFingerprint))throw Error('invalid input fingerprint');
 if(!Array.isArray(stages)||new Set(stages.map(s=>s.id)).size!==stages.length||stages.some(s=>!/^[a-z0-9_-]+$/.test(s.id)||typeof s.run!=='function'||typeof s.version!=='string'))throw Error('invalid stages');
 await mkdir(directory,{recursive:true});
 const signature=createHash('sha256').update(JSON.stringify([inputFingerprint,stages.map(s=>[s.id,s.version])])).digest('hex');
 const path=join(directory,'checkpoint.json');let state={signature,completed:[],status:'pending'};
 try{const old=JSON.parse(await readFile(path,'utf8'));if(old.signature===signature&&Array.isArray(old.completed))state=old;}catch(e){if(e.code!=='ENOENT')throw e;}
 async function save(){const tmp=path+'.'+randomUUID();await writeFile(tmp,JSON.stringify(state,null,2));await rename(tmp,path);}
 for(const stage of stages){
 const cached=state.completed.find(s=>s.id===stage.id);
 if(cached&&typeof stage.verify==='function'&&await stage.verify(cached.output))continue;
 const index=stages.indexOf(stage);state.completed=state.completed.filter(s=>stages.findIndex(t=>t.id===s.id)<index);
 state.status='running';state.current=stage.id;delete state.error;await save();
 try{const output=await stage.run({directory,previous:structuredClone(state.completed)});if(output===undefined)throw Error('missing stage output');if(typeof stage.verify==='function'&&!await stage.verify(output))throw Error('output verification failed');state.completed.push({id:stage.id,output});await save();}
 catch(e){state.status='failed';state.error=String(e.message||e);await save();throw e;}
 }
 state.status='complete';state.current=null;await save();return state;
}
