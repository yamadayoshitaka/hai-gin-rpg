import {compileBuilding} from './building-compiler.mjs';
import {mobileTextureLimit} from './optimization-legacy-settings.mjs';
const procedural=new Set(['procedural-guardrail','ramp','step','cliff','stairs','signpost','milestone']);
export function objectMasterRevision(master){
 const {objects=[],architectureMaterials={},physicsMaster={}}=master;
 // Runtime-resolved profiles are not source authoring data.
 const raw=JSON.stringify([objects.map(({resolvedProfile,optimization,...o})=>o),architectureMaterials,physicsMaster]);let h=2166136261;for(let i=0;i<raw.length;i++){h^=raw.charCodeAt(i);h=Math.imul(h,16777619);}return 'object-v2-'+(h>>>0).toString(16)+'-'+raw.length;
}
export function objectOptimizationPolicy(o){
 const type=o?.model?.type;if(type==='building-assembly'||type==='building-part')return {method:'compiled-shape-material-batch',textureMax:mobileTextureLimit('building'),sourceProtected:true,collision:'original'};
 if(procedural.has(type))return {method:'procedural-instance',textureMax:mobileTextureLimit('building'),sourceProtected:true,collision:'original'};
 if(type==='enemy-placement'||type==='character'||type==='skinned-glb')return {method:'protected-rig',textureMax:1024,sourceProtected:true,collision:'original'};
 if(type==='glb'&&(o.model.skinned===true||o.model.animated===true||o.model.morphTargets===true||['character','human','person','npc','enemy'].includes(o.category)))return {method:'protected-rig',textureMax:1024,sourceProtected:true,collision:'original'};
 if(type==='glb')return {method:'offline-glb-candidate',textureMax:mobileTextureLimit('building'),sourceProtected:true,collision:'original',requiresOfflineQA:true};
 return {method:'unsupported',sourceProtected:true,requiresOfflineQA:true};
}
export function prepareObjectRegistry(master,{ids=null}={}){
 const revision=objectMasterRevision(master),records={},definitions={},selected=ids?new Set(ids):null;
 for(const o of master.objects||[]){if(selected&&!selected.has(o.id))continue;const policy=objectOptimizationPolicy(o),record={id:o.id,...policy,status:'prepared'};
  if(policy.method==='compiled-shape-material-batch'&&o.model.type==='building-assembly'){
   const c=compileBuilding(master,o.id),{groups,...definition}=c;definitions[o.id]=definition;record.metrics={parts:c.stats.parts,drawBefore:c.stats.drawCallsBefore,drawAfter:c.stats.drawCallsAfter};record.buckets=groups.map(g=>g.map(p=>p.path));
  }else if(policy.method==='compiled-shape-material-batch'||policy.method==='procedural-instance'){const d=o.dimensions;if(!d||![d.width,d.height,d.depth].every(v=>Number.isFinite(v)&&v>0))throw Error('Invalid registered dimensions: '+o.id);record.geometry={dimensions:structuredClone(d),model:structuredClone(o.model),material:o.material,collision:structuredClone(o.collision??null)};}
  else if(policy.requiresOfflineQA){record.status='pending-offline-qa';}else record.status='protected-source';
  records[o.id]=record;
 }
 return {version:1,revision,records,definitions};
}
export function registeredBuildingDefinition(master,id){
 const r=master?.optimizationRegistry;if(r?.version!==1||r.revision!==objectMasterRevision(master))return null;
 const d=r.definitions?.[id];if(r.records?.[id]?.status!=='prepared'||d?.objectId!==id||!Array.isArray(d.leaves)||!d.leaves.length)return null;const byPath=new Map(d.leaves.map(p=>[p.path,p]));const groups=(r.records[id].buckets||[]).map(g=>g.map(path=>byPath.get(path)));return groups.length&&groups.flat().every(Boolean)?{...d,groups}:null;
}
export function registerOptimizedMaster(master,options){const optimizationRegistry=prepareObjectRegistry(master,options);return {...master,optimizationRegistry};}
async function openRegistryDB(){return new Promise((resolve,reject)=>{const r=indexedDB.open('sr-dev-object-registration-v1',1);r.onupgradeneeded=()=>r.result.createObjectStore('registrations');r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error);});}
export async function saveLocalObjectRegistration(master,base){const value=registerOptimizedMaster(master),db=await openRegistryDB();try{await new Promise((resolve,reject)=>{const tx=db.transaction('registrations','readwrite');tx.objectStore('registrations').put({baseRevision:objectMasterRevision(base),master:value},'current');tx.oncomplete=resolve;tx.onerror=()=>reject(tx.error);});return value;}finally{db.close();}}
export async function loadLocalObjectRegistration(base){try{const db=await openRegistryDB();try{const r=await new Promise((resolve,reject)=>{const req=db.transaction('registrations').objectStore('registrations').get('current');req.onsuccess=()=>resolve(req.result);req.onerror=()=>reject(req.error);});if(r?.baseRevision===objectMasterRevision(base)&&r.master?.optimizationRegistry?.revision===objectMasterRevision(r.master))return r.master;}finally{db.close();}}catch(e){console.warn('Object registration cache',e);}return base;}
