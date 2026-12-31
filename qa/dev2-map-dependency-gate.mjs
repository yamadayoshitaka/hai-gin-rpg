// Prevent silent build-time coupling between the 2D/3D map and private face jobs.
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
export const CANONICAL_MAP_MODULES=Object.freeze([
 'dev2/objects/registry.html',
 'dev2/objects/base-placement-2d.html',
 'dev2/objects/base-3d.html',
 'dev2/objects/base-save-transaction.mjs',
 'dev2/objects/base-sector-runtime.mjs',
 'dev2/objects/base-layer3-visuals.mjs',
 'dev2/ui/road-vegetation-clearance.mjs'
]);
const forbidden=[
 /hai-gin-rpg-model-jobs/i,
 /model-creator-api\.mjs/i,
 /character-model-(?:creator|preview)\.(?:mjs|html)/i,
 /dev2-modules\/characters\/mannequin/i,
 /(?:\.\.\/)+characters\/mannequin/i,
 /github-model-jobs-template/i
];
export function auditMapDependencySources(sources){
 if(!sources||typeof sources!=='object'||!CANONICAL_MAP_MODULES.every(p=>typeof sources[p]==='string'))
  throw Error('MAP_DEPENDENCY_AUDIT_INCOMPLETE');
 const errors=[];
 for(const [path,content] of Object.entries(sources)){
  if(!CANONICAL_MAP_MODULES.includes(path))throw Error('MAP_DEPENDENCY_UNKNOWN_PATH: '+path);
  for(const re of forbidden)if(re.test(content))errors.push(path+':'+re.source);
 }
 return errors;
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 const sources=Object.fromEntries(CANONICAL_MAP_MODULES.map(path=>[path,readFileSync(path,'utf8')]));
 const errors=auditMapDependencySources(sources);
 if(errors.length){console.error('FORBIDDEN_MAP_TO_MODEL_DEPENDENCY',errors.join('\n'));process.exitCode=1}
 else console.log('Map runtime independent of mannequin batch:',CANONICAL_MAP_MODULES.length,'modules');
}
