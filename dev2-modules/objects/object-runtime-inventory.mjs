import {readFileSync} from 'node:fs';
import {resolveRuntimeModel} from './object-runtime-gate.mjs';

export function auditRuntimeInventory(registry,transfers){
 const rows=registry?.items??[];
 const approved=rows.filter(row=>row.status==='approved');
 const accepted=[],rejected=[];
 for(const row of rows){
  const result=resolveRuntimeModel(registry,transfers,row.id);
  if(result.ok)accepted.push({id:row.id,revision:result.revision,path:result.path});
  else if(row.status==='approved')rejected.push({id:row.id,diagnostics:result.diagnostics});
 }
 return {total:rows.length,approved:approved.length,runtimeReady:accepted.length,
   previewOnly:rows.length-accepted.length,accepted,rejected,
   ok:rejected.length===0};
}
if(process.argv[1]&&import.meta.url===new URL('file://'+process.argv[1]).href){
 const registry=JSON.parse(readFileSync(process.argv[2]||'dev2-modules/objects/registry.json','utf8'));
 const transfers=JSON.parse(readFileSync(process.argv[3]||'dev2-modules/objects/asset-transfer.json','utf8'));
 const report=auditRuntimeInventory(registry,transfers);
 console.log(JSON.stringify(report,null,2));
 if(!report.ok)process.exitCode=1;
}
