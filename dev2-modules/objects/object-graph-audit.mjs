import {readFileSync,writeFileSync,existsSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {dirname,resolve} from 'node:path';
import {buildObjectGraph} from './object-graph.mjs';
const base=dirname(fileURLToPath(import.meta.url));
const read=p=>JSON.parse(readFileSync(resolve(base,p),'utf8'));
const registry=read('registry.json'), transfers=read('asset-transfer.json');
const structures={}, variants=[], missingFiles=[];
for(const file of transfers.files.filter(f=>f.role==='registration-structure')){
  const path=resolve(base,file.path);
  if(!existsSync(path)){missingFiles.push({code:'MISSING_STRUCTURE_FILE',id:file.id,path:file.path});continue;}
  const s=JSON.parse(readFileSync(path,'utf8'));
  if(Array.isArray(s.assemblies)&&s.rootAssemblyId)structures[file.assetId]=s;
  else variants.push({assetId:file.assetId,path:file.path,keys:Object.keys(s),code:'LEGACY_STRUCTURE_SCHEMA'});
}
const graph=buildObjectGraph(registry,transfers,structures);
const report={schemaVersion:1,scope:'dev2-objects',objects:graph.nodes.size,transferFiles:transfers.files.length,validatedAssemblyGraphs:Object.keys(structures).length,legacyVariants:variants,missingFiles,diagnostics:graph.diagnostics,approvalPolicy:'candidate-preview-only'};
const output=process.argv[2];if(output)writeFileSync(output,JSON.stringify(report,null,2)+'\n');
process.stdout.write(JSON.stringify({objects:report.objects,transferFiles:report.transferFiles,validatedAssemblyGraphs:report.validatedAssemblyGraphs,legacyVariants:variants.length,missingFiles:missingFiles.length,diagnostics:report.diagnostics.length})+'\n');
if(missingFiles.length||graph.diagnostics.some(d=>['DUPLICATE_ID','DUPLICATE_FILE_ID','ASSY_CYCLE','MISSING_PART','MISSING_ASSY'].includes(d.code)))process.exitCode=1;
