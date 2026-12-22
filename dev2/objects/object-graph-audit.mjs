import {readFileSync,writeFileSync,existsSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {dirname,resolve} from 'node:path';
import {buildObjectGraph} from './object-graph.mjs';
import {normalizeObjectStructure} from './object-structure-adapter.mjs';
const base=dirname(fileURLToPath(import.meta.url));
const read=p=>JSON.parse(readFileSync(resolve(base,p),'utf8'));
const registry=read('registry.json'), transfers=read('asset-transfer.json');
const structures={}, variants=[], missingFiles=[], missingModels=[];
for(const file of transfers.files.filter(f=>f.role==='registration-structure')){
  const path=resolve(base,file.path);
  if(!existsSync(path)){missingFiles.push({code:'MISSING_STRUCTURE_FILE',id:file.id,path:file.path});continue;}
  const s=JSON.parse(readFileSync(path,'utf8'));
  const normalized=normalizeObjectStructure(s,file.assetId);
  if(normalized.structure)structures[file.assetId]=normalized.structure;
  if(normalized.converted||!normalized.structure)variants.push({assetId:file.assetId,path:file.path,sourceSchema:normalized.sourceSchema,converted:normalized.converted,code:normalized.converted?'LEGACY_STRUCTURE_ADAPTED':'UNSUPPORTED_STRUCTURE_SCHEMA'});
}
for(const item of registry.items){
  if(typeof item.candidateModel==='string' && !existsSync(resolve(base,item.candidateModel)))missingModels.push({code:'MISSING_CANDIDATE_MODEL',objectId:item.id,path:item.candidateModel});
}
const graph=buildObjectGraph(registry,transfers,structures);
const report={schemaVersion:1,scope:'dev2-objects',objects:graph.nodes.size,transferFiles:transfers.files.length,validatedAssemblyGraphs:Object.keys(structures).length,legacyVariants:variants,missingFiles,missingModels,diagnostics:graph.diagnostics,approvalPolicy:'candidate-preview-only'};
const output=process.argv[2];if(output)writeFileSync(output,JSON.stringify(report,null,2)+'\n');
process.stdout.write(JSON.stringify({objects:report.objects,transferFiles:report.transferFiles,validatedAssemblyGraphs:report.validatedAssemblyGraphs,legacyVariants:variants.length,missingFiles:missingFiles.length,missingModels:missingModels.length,diagnostics:report.diagnostics.length})+'\n');
if(missingFiles.length||graph.diagnostics.some(d=>['DUPLICATE_ID','DUPLICATE_FILE_ID','ASSY_CYCLE','MISSING_PART','MISSING_ASSY'].includes(d.code)))process.exitCode=1;
