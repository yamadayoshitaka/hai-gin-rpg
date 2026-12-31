// A fail-closed allowlist for the isolated DEV2 development branch.
// The PR gate compares the merge-base against dev2; push gate compares HEAD^.
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const allowed=[
 /^dev2\//,
 /^src\/dev2\/object-master\.mjs$/,
 /^qa\/dev2-[\w.-]+\.test\.mjs$/,
 /^qa\/dev2-isolated-scope-gate\.mjs$/,
 /^qa\/dev2-(?:release-quality-gate|map-dependency-gate)\.mjs$/,
 /^\.github\/workflows\/dev2-(?:base-map-isolated-qa|isolated-editor-qa)\.yml$/,
 /^docs\/design\/(?:DEV2-700-WORK-LEDGER|DETAIL-DESIGN|CHECKPOINT)\.md$/,
 /^data\/map-studio\/objects\.json$/
];
const protectedLine=/(?:^|\/)(?:mannequin|face-regression|model-jobs)(?:\/|[-.])/i;
// Map-only commits cannot edit the mannequin upload UI or its pinned private API.
const protectedModelUi=/^dev2\/(?:character-model-(?:creator\.(?:html|mjs)|preview\.html)|model-creator-api\.mjs|characters\/)/;
export function auditIsolatedScope(files){
 if(!Array.isArray(files)||!files.length)throw Error('DEV2_SCOPE_NO_CHANGED_FILES');
 const denied=[];
 for(const path of files){
  if(typeof path!=='string'||!path||path.includes('\\')||path.includes('..')||path.startsWith('/')||protectedLine.test(path)||protectedModelUi.test(path)||!allowed.some(re=>re.test(path)))
   denied.push(path);
 }
 return denied;
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 const files=readFileSync(0,'utf8').split(/\r?\n/).filter(Boolean);
 const denied=auditIsolatedScope(files);
 if(denied.length){
  console.error('PROTECTED_LEGACY_OR_UNSCOPED_CHANGE: '+denied.join(', '));
  process.exitCode=1;
 }else console.log('Isolated DEV2 path gate accepted '+files.length+' changed files');
}
