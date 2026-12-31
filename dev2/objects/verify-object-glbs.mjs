/** Fail-closed audit of every GLB referenced by the sole object registry. */
import {readFileSync, existsSync, statSync} from 'node:fs';
import {resolve, dirname, relative, isAbsolute, sep} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
const root=dirname(fileURLToPath(import.meta.url));
const registry=JSON.parse(readFileSync(resolve(root,'registry.json'),'utf8'));
if(!Array.isArray(registry.items))throw Error('INVALID_REGISTRY_ITEMS');
const ids=new Set(), errors=[];
function verifyPbrSurface(x){
  if(x.status!=='candidate'||x.temporaryApproval!==true||x.placementReady!==true||x.photorealApproved!==false)errors.push([x.id,'approval','INVALID_PROVISIONAL_SURFACE_STATE']);
  for(const channel of ['baseColor','normal','roughness']){
    const reference=x.pbrMaps?.[channel];
    if(typeof reference!=='string'||!/^map-tiles\/terrain-pbr\/[A-Za-z0-9_./-]+\.(?:webp|png)$/.test(reference)||reference.includes('..')){errors.push([x.id,channel,'INVALID_PBR_REFERENCE',reference]);continue;}
    const absolute=resolve(root,reference),rel=relative(root,absolute);
    if(rel==='..'||rel.startsWith('..'+sep)||!existsSync(absolute)||!statSync(absolute).isFile()){errors.push([x.id,channel,'PBR_FILE_MISSING',reference]);continue;}
    const bytes=readFileSync(absolute);
    const isPng=reference.endsWith('.png');
    const valid=isPng?(bytes.length>=24&&bytes.subarray(0,8).equals(Buffer.from([137,80,78,71,13,10,26,10]))&&bytes.readUInt32BE(16)>0&&bytes.readUInt32BE(20)>0):(bytes.length>=32&&bytes.toString('ascii',0,4)==='RIFF'&&bytes.toString('ascii',8,12)==='WEBP');
    if(!valid)errors.push([x.id,channel,'INVALID_PBR_IMAGE_HEADER',reference]);
  }
}

function check(id,label,reference,expectedSha) {
  if(reference==null)return;
  if(typeof reference!=='string'||!reference.endsWith('.glb')) {
    errors.push([id,label,'INVALID_GLB_REFERENCE',reference]);return;
  }
  const prefix='dev2-modules/objects/';
  const path=reference.startsWith(prefix)?reference.slice(prefix.length):reference;
  const absolute=resolve(root,path), rel=relative(root,absolute);
  if(isAbsolute(path)||rel==='..'||rel.startsWith('..'+sep)||isAbsolute(rel)) {
    errors.push([id,label,'UNSAFE_PATH',reference]);return;
  }
  if(!existsSync(absolute)||!statSync(absolute).isFile()){
    errors.push([id,label,'GLB_MISSING',reference]);return;
  }
  const bytes=readFileSync(absolute);
  if(bytes.length<20||bytes.toString('ascii',0,4)!=='glTF'||bytes.readUInt32LE(4)!==2||bytes.readUInt32LE(8)!==bytes.length){
    errors.push([id,label,'INVALID_GLB_HEADER',reference]);return;
  }
  if(expectedSha && createHash('sha256').update(bytes).digest('hex')!==expectedSha){
    errors.push([id,label,'SHA256_MISMATCH',reference]);
  }
}
for(const x of registry.items){
  if(typeof x?.id!=='string'||!x.id||ids.has(x.id))errors.push([x?.id,'id','INVALID_OR_DUPLICATE_ID']);
  ids.add(x?.id);
  const refs=[
    ['surface',x.surface?.repoPath],
    ['activeModel',x.activeModel,x.activeModelSha256],
    ['candidateModel',x.candidateModel,x.candidateRevision],
    ...Object.entries(x.lodModels??{}).map(([k,v])=>['lodModels.'+k,v?.repoPath,v?.sha256]),
    ...Object.entries(x.candidateLodModels??{}).map(([k,v])=>['candidateLodModels.'+k,v?.repoPath,v?.sha256])
  ];
  const hasGlb=refs.some(([,p])=>typeof p==='string'&&p.endsWith('.glb'));
  if(x.assetType==='pbr_surface'){
    if(hasGlb)errors.push([x.id,'model','PBR_SURFACE_MUST_NOT_DECLARE_GLB']);
    verifyPbrSurface(x);
  } else if(x.assetType==='composite_assy'){
    if(hasGlb)errors.push([x.id,'model','COMPOSITE_MUST_USE_REGISTERED_COMPONENTS']);
    const reference=x.compositeDefinition;
    if(typeof reference!=='string'||!/^unified\/engine\/assemblies\/[A-Za-z0-9_-]+\.json$/.test(reference)||!existsSync(resolve(root,reference)))errors.push([x.id,'assembly','INVALID_COMPOSITE_DEFINITION',reference]);
    if(!Array.isArray(x.components)||!x.components.length||x.components.some(c=>!registry.items.some(item=>item.id===c.assetId&&item.id!==x.id&&(item.activeModel||item.candidateModel))))errors.push([x.id,'assembly','UNREGISTERED_COMPOSITE_COMPONENT']);
  } else if(x.assetType==='procedural_foliage_cluster'){
    // An alpha-texture forest is deliberately instanced at runtime, not a heavyweight GLB.
    // Verify its exact registered rendering/collision contract instead of inventing a GLB.
    if(hasGlb)errors.push([x.id,'model','TEXTURE_FOREST_MUST_NOT_DECLARE_GLB']);
    if(x.renderProfile!=='crossed_alpha_foliage_instanced_v1' ||
       x.active!==true || x.status!=='provisional' ||
       x.temporaryApproval!==true || x.placementReady!==true ||
       x.viewerEnabled!==true)
      errors.push([x.id,'render','INVALID_TEXTURE_FOREST_PROFILE']);
    if(!x.dimensions || ![x.dimensions.height_m,x.dimensions.crown_width_m,x.dimensions.trunk_diameter_m]
      .every(v=>typeof v==='number' && Number.isFinite(v) && v>0))
      errors.push([x.id,'dimensions','INVALID_TEXTURE_FOREST_DIMENSIONS']);
    if(!Array.isArray(x.collisionComponents) || !x.collisionComponents.some(c=>
      c.componentId==='trunk' && c.shape==='registered_trunk_radius' &&
      c.materialId==='timber-oak' && c.approval==='provisional'))
      errors.push([x.id,'collision','MISSING_REGISTERED_FOREST_TRUNK_COLLISION']);
  } else if(!hasGlb)errors.push([x.id,'model','NO_GLB_REFERENCE']);
  for(const [label,path,sha] of refs)check(x.id,label,path,sha);
}
for(const e of errors)console.error(...e);
if(errors.length){console.error('FAIL:',errors.length,'GLB integrity violations');process.exitCode=1;}
else console.log('PASS:',registry.items.length,'registry entries; GLBs verified and PBR-only surfaces verified independently');
