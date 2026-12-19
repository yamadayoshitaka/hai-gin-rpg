import {applyBuildingDamage} from './building-compiler.mjs';
// Legacy map master never declared physics.destructible. Apply a DEV field-only
// durability profile to walls/doors/fixtures, keep decks and explicit exclusions.
export function fieldDestructiblePart(leaf){
 if(leaf.destruction?.enabled)return leaf;
 if(leaf.destruction?.explicit||!leaf.collision||leaf.collision.walkable||/foundation|ground|terrain/i.test(leaf.path))return null;
 const material=String(leaf.material||''),durability=/glass|fabric|linen|wool/.test(material)?45:/iron|metal|gilt/.test(material)?300:/wood|timber|wicker/.test(material)?120:/stone|masonry|brick|marble/.test(material)?210:140;
 return {...leaf,destruction:{enabled:true,durability,fragmentBodyType:'dynamic'}};
}
export function createFieldDestruction(baked,parts,states=new Map()){
 const leaves=new Map();for(const p of baked?.placements||[])for(const leaf of baked.definitions[p.objectId].leaves){{const part=fieldDestructiblePart(leaf);if(part)leaves.set(p.id+'/'+leaf.path,part);}}
 // Explicit support groups are authored per building instance; never infer four faces from arbitrary decorative meshes.
 const supportGroups=new Map();for(const p of baked?.placements||[]){const definition=baked.definitions[p.objectId];for(const group of definition.supportGroups||[]){if(!Array.isArray(group.faces)||group.faces.length!==4||new Set(group.faces).size!==4)continue;supportGroups.set(p.id+'/'+group.id,{faces:group.faces.map(f=>p.id+'/'+f),dependents:(group.dependents||[]).map(f=>p.id+'/'+f)});}}
 function collapseCandidates(){const result=new Set();for(const g of supportGroups.values())if(g.faces.filter(f=>states.get(f)?.destroyed).length>=2)for(const path of g.dependents)if(!states.get(path)?.destroyed)result.add(path);return [...result];}
 function intact(){return parts.filter(p=>!states.get(p.path)?.destroyed);}
 function nearest(x,y,z,yaw,range=3){let target=null,best=Infinity;const fx=Math.sin(yaw),fz=Math.cos(yaw);for(const p of parts){if(!leaves.has(p.path)||states.get(p.path)?.destroyed||p.max[1]<y+.1||p.min[1]>y+2)continue;const px=Math.max(p.min[0],Math.min(p.max[0],x)),pz=Math.max(p.min[2],Math.min(p.max[2],z)),dx=px-x,dz=pz-z,d=Math.hypot(dx,dz);if(d<=range&&d<best&&(d<.3||(dx*fx+dz*fz)/d>-.15)){target=p;best=d;}}return target;}
 function hit(part,power){const leaf=leaves.get(part?.path);if(!leaf||states.get(part.path)?.destroyed)return null;const state=applyBuildingDamage(leaf,states.get(part.path)||{},power);states.set(part.path,state);return {path:part.path,material:leaf.material,...state};}
 return {nearest,hit,intact,collapseCandidates,destroyed:()=>new Set([...states].filter(([,s])=>s.destroyed).map(([k])=>k))};
}
