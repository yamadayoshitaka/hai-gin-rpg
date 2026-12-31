// Read-only, fail-closed DEV2 release gate. No merge, publish or GitHub writes.
// The map editor and private model worker remain isolated development lines.
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {buildRuntimeIndex} from '../dev2/objects/base-save-transaction.mjs';

export function verifyCanonicalRuntimeIndex({world,registry,index,worldBytes}){
 if(!index||!world||!registry||!worldBytes)return false;
 const sha=createHash('sha1').update('blob '+worldBytes.length+'\0').update(worldBytes).digest('hex');
 try{return index.worldBlobSha===sha&&JSON.stringify(index)===JSON.stringify(buildRuntimeIndex(world,registry,sha))}
 catch{return false}
}

export function auditDev2Release({ledger,world,registry,roads,indexPresent=false,indexVerified=false,actualPublishedSha=null,expectedPublishedSha=null,phase='premerge'}){
 const reasons=[];
 const rows=[...String(ledger||'').matchAll(/^\| (\d\d)-(\d\d)-([ABCD]) \|[^\n]*?\| (完了|未監査) \|/gm)];
 const keys=new Set(rows.map(m=>m[1]+'-'+m[2]+'-'+m[3]));
 const expectedIds=new Set(Array.from({length:35},(_,stage)=>Array.from({length:5},(_,sub)=>'ABCD'.split('').map(part=>String(stage+1).padStart(2,'0')+'-'+String(sub+1).padStart(2,'0')+'-'+part)).flat()).flat());
 if(rows.length!==700||keys.size!==700||expectedIds.size!==700||[...expectedIds].some(id=>!keys.has(id)))reasons.push('RELEASE_LEDGER_INCOMPLETE_SCHEMA');
 const complete=rows.filter(m=>m[4]==='完了').length;
 // A completion row without a concrete evidence reference must never authorize release.
 const unproven=String(ledger||'').split('\n').filter(line=>{
  if(!/^\| \d\d-\d\d-[ABCD] \|/.test(line))return false;
  const cells=line.split('|').map(x=>x.trim());
  return cells[4]==='完了'&&(!cells[5]||/^(?:-|—|未確認|未検証|TODO|TBD|N\/A)$/i.test(cells[5]));
 });
 if(unproven.length)reasons.push('RELEASE_COMPLETION_WITHOUT_EVIDENCE:'+unproven.length);
 if(complete!==700)reasons.push('RELEASE_UNVERIFIED_STEPS:'+complete+'/700');
 if(world?.basePlacements?.length!==800||new Set((world?.basePlacements||[]).map(b=>b.sectorId)).size!==800)
  reasons.push('RELEASE_CANONICAL_SECTORS');
 if(roads?.roads?.length!==105)reasons.push('RELEASE_CANONICAL_ROADS');
 const registryItems=registry?.items||[];
 if(new Set(registryItems.map(item=>item.id)).size!==registryItems.length)
  reasons.push('RELEASE_DUPLICATE_REGISTRY_ID');
 if((roads?.roads||[]).some(road=>!road||typeof road.id!=='string'||!road.id.trim()))
  reasons.push('RELEASE_ROAD_ID_MISSING');
 const roadIds=(roads?.roads||[]).map(road=>road?.id);
 if(new Set(roadIds).size!==roadIds.length)
  reasons.push('RELEASE_DUPLICATE_ROAD_ID');
 const items=new Map((registry?.items||[]).map(item=>[item.id,item]));
 const placed=new Set();
 for(const b of world?.basePlacements||[]){
  placed.add(b.baseDefinitionId);
  for(const face of Object.values(b.faces||{}))for(const m of face?.materials||[])placed.add(m.assetId);
  for(const p of b.surfaceObjectPlacements||[])placed.add(p.assetId);
 }
 for(const id of placed){
  const item=items.get(id);
  if(!item||item.photorealApproved!==true||item.approved!==true||item.placementReady!==true)
   reasons.push('RELEASE_UNAPPROVED_PLACED_ASSET:'+id);
 }
 if(!indexPresent)reasons.push('RELEASE_OPTIMIZATION_INDEX_MISSING');
 else if(!indexVerified)reasons.push('RELEASE_OPTIMIZATION_INDEX_UNVERIFIED');
 if(phase==='published'&&(!/^[a-f0-9]{40}$/.test(expectedPublishedSha||'')||actualPublishedSha!==expectedPublishedSha))
  reasons.push('RELEASE_PUBLIC_SHA_UNVERIFIED');
 if(!['premerge','published'].includes(phase))reasons.push('RELEASE_INVALID_PHASE');
 return {ready:reasons.length===0,complete,total:700,placedAssetCount:placed.size,reasons};
}

const isCli=process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url);
if(isCli){
 const json=path=>JSON.parse(readFileSync(path,'utf8'));
 const indexPath='dev2/objects/base-runtime-index.json';
 const {existsSync}=await import('node:fs');
 const worldBytes=readFileSync('dev2/erindor-natural-base-placements.json');
 const world=JSON.parse(worldBytes.toString('utf8'));
 const registry=json('dev2/objects/registry.json');
 const indexPresent=existsSync(indexPath);
 const index=indexPresent?json(indexPath):null;
 const result=auditDev2Release({
  ledger:readFileSync('docs/design/DEV2-700-WORK-LEDGER.md','utf8'),
  world,
  registry,
  roads:json('dev2/erindor-stage-road-network.json'),
  indexPresent,
  indexVerified:verifyCanonicalRuntimeIndex({world,registry,index,worldBytes}),
  expectedPublishedSha:process.env.DEV2_RELEASE_COMMIT_SHA||null,
  actualPublishedSha:process.env.DEV2_PUBLIC_COMMIT_SHA||null,
  phase:process.env.DEV2_RELEASE_PHASE||'premerge'
 });
 console.log(JSON.stringify({ready:result.ready,complete:result.complete,reasons:result.reasons.slice(0,25),suppressed:Math.max(0,result.reasons.length-25)},null,2));
 if(!result.ready)process.exitCode=1;
}
