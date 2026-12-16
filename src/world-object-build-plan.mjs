// Resolve authored designs against existing stage GLBs, without silently substituting missing assets.
export function createWorldObjectBuildPlan(registration,reviewCatalog,objectCatalog={}){
 const models=new Map((reviewCatalog.models??[]).map(m=>[m.id,m]));
 const tasks=[],seen=new Set();
 function resolve(id,source){const m=models.get(source)||models.get(id);return m?.url?{kind:'reuse_glb',url:m.url,lod:m.lod_variants??{},states:m.state_variants??{}}:objectCatalog[id]?{kind:'reuse_catalog',id}:{kind:'generate',id};}
 function task(id,source){if(seen.has(id))return;seen.add(id);tasks.push({id,...resolve(id,source)});}
 for(const a of registration.assets){
  if(!a.design){task(a.id,a.sourceAsset);continue;}
  for(const e of a.design.exterior)task(e.id,e.id);
  for(const f of a.design.floors)for(const r of f.rooms)for(const id of r.furniture)task(id,id);
  tasks.push({id:a.id,kind:'assemble_regional',source:a.sourceAsset,design:a.design,placement:registration.placements.find(p=>p.assetId===a.id),requiresQA:true});
 }
 return {version:1,status:'planned',tasks,counts:tasks.reduce((a,t)=>(a[t.kind]=(a[t.kind]??0)+1,a),{})};
}
