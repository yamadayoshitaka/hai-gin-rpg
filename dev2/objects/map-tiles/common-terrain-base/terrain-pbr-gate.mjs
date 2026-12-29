// Strict read-only PBR material gate. Missing, candidate, or partial maps never masquerade as PBR.
import {FACES} from './face-layer-runtime.mjs';
const SAFE=/^map-tiles\/[A-Za-z0-9_/-]+\.(?:png|jpg|jpeg|webp|ktx2)$/i;
export function resolveTerrainPBR(evaluated,registry){
 if(!Array.isArray(registry?.items))throw Error('invalid object registry');
 const byId=new Map(registry.items.map(x=>[x.id,x]));
 const out={};
 for(const face of FACES){
  const surfaces=(evaluated?.faces?.[face]??[]).filter(x=>x.active&&x.type==='pbr_surface');
  if(surfaces.length>1)throw Error('multiple active PBR surfaces on '+face+' require layered shader');
  const layer=surfaces[0];
  if(!layer){out[face]={ready:false,reason:'no active PBR surface'};continue;}
  const asset=byId.get(layer.assetId);
  const ready=asset?.status==='approved'&&asset?.approved===true&&asset?.photorealApproved===true&&asset?.active===true&&asset?.temporaryApproval!==true;
  const maps=asset?.pbrMaps;
  const paths=maps&&['baseColor','normal','roughness'].map(key=>maps[key]);
  const valid=paths&&paths.every(path=>typeof path==='string'&&SAFE.test(path)&&!path.includes('..'));
  out[face]=ready&&valid?{ready:true,assetId:layer.assetId,maps:{baseColor:paths[0],normal:paths[1],roughness:paths[2]}}:
    {ready:false,assetId:layer.assetId,reason:!asset?'PBR asset unregistered':!ready?'PBR asset not formally approved':'required PBR maps missing or unsafe'};
 }
 return out;
}
