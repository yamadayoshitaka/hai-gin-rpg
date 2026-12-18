// Visual-only HLOD controller. Host supplies loader and source visibility adapter.
export function createHlodController({manifest,load,showProxy,showSources,dispose,baseUrl,fadeSeconds=.35,maxResident=32,maxConcurrent=2,maxDistance=600,sourceAvailable=()=>true}) {
 const entries=manifest.clusters.map(c=>({...c,state:"idle",mesh:null,alpha:0,wanted:false}));
 const near=manifest.levels["1"].distance,far=manifest.levels["2"].distance;
 let closed=false,loading=0;const invalid=new Set();
 const ordered=[...entries].sort((a,b)=>b.level-a.level);
 const sourceAlpha=new Map();
 function request(e){
  if(e.state!=="idle"||loading>=maxConcurrent||entries.filter(x=>x.state==="ready"||x.state==="loading").length>=maxResident)return;
  loading++;
  e.state="loading";
  Promise.resolve().then(()=>load(new URL(e.file,baseUrl).href)).then(mesh=>{
   if(closed){dispose(mesh);return;}
   e.mesh=mesh;e.state="ready";showProxy(mesh,0);
  }).catch(()=>{e.state="failed";}).finally(()=>{loading--;});
 }
 function update(position,dt){
  if(closed)return;
  const covered=new Set(),desired=[],prefetchQueue=[];
  const p=manifest.coordinate_system==="blender_z_up"?[position[0],-position[2],position[1]]:position;
  for(const e of ordered){
   const size=manifest.levels[String(e.level)].cell;
   const distance=Math.hypot(...e.cell.map((v,i)=>Math.max(0,Math.abs(p[i]-(v+.5)*size)-size/2)));
   const threshold=e.level===2?far:near;
   const eligible=distance<maxDistance+(e.wanted?8:0)&&e.sources.every(s=>!invalid.has(s)&&sourceAvailable(s));
   e.prefetch=eligible&&distance>threshold-30;
   if(e.prefetch&&e.state==="idle")prefetchQueue.push({e,distance});
   e.wanted=eligible&&distance>threshold+(e.wanted?-8:8);
   if(e.wanted&&e.state==="ready"&&!e.sources.some(s=>covered.has(s))){
    desired.push(e);e.sources.forEach(s=>covered.add(s));
   }
  }
  prefetchQueue.sort((a,b)=>Number(b.e.wanted)-Number(a.e.wanted)||a.distance-b.distance||b.e.level-a.e.level);
  for(const {e} of prefetchQueue){if(loading>=maxConcurrent)break;request(e);}
  const selected=new Set(desired);sourceAlpha.clear();
  for(const e of entries){
   if(e.state!=="ready")continue;
   const target=selected.has(e)?1:0;
   e.alpha=Math.max(0,Math.min(1,e.alpha+Math.sign(target-e.alpha)*Math.min(Math.abs(target-e.alpha),Math.max(0,dt)/Math.max(.001,fadeSeconds))));
   showProxy(e.mesh,e.alpha);
   for(const s of e.sources)sourceAlpha.set(s,Math.max(sourceAlpha.get(s)||0,e.alpha));
  }
  for(const [s,a] of sourceAlpha)showSources([s],1-a);
  for(const e of entries)if(e.state==="ready"&&!e.wanted&&e.alpha===0&&!e.prefetch){dispose(e.mesh);e.mesh=null;e.state="idle";}
 }
 function close(){closed=true;for(const e of entries){showSources(e.sources,1);if(e.mesh)dispose(e.mesh);}}
 function invalidate(source){invalid.add(source);for(const e of entries)if(e.sources.includes(source)&&e.state==="ready"){e.alpha=0;e.wanted=false;showProxy(e.mesh,0);showSources(e.sources,1);}}
 return {update,close,invalidate};
}
