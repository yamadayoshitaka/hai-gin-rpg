// Context selection is independent of the playback backend.
export function createBgmContextRouter({master,engine,assets}){
 const profiles=new Map(master.profiles.map(p=>[p.id,p]));
 const priority=['boss','battle','room','building','area'];
 let current=null,queue=Promise.resolve();
 function choose(context){
  for(const scope of priority){
   const id=context[scope];
   const profile=profiles.get(id);
   if(!profile)continue;
   if(scope==='boss'||scope==='battle'){if(profile.scope!=='combat')continue;}
   else if(profile.scope!==scope)continue;
   const assetId=profile.assetId??profile.id;
   if(assets[assetId])return {profile,assetId};
  }
  return null;
 }
 function update(context={}){
  const next=choose(context);
  const run=async()=>{
   if(next?.assetId===current&&current!==null)return true;
   const ok=await engine.setBgm(next?{category:'bgm',classId:next.profile.id}:{category:'bgm',classId:'__silence__'});
   current=ok?next?.assetId??null:null;
   return ok;
  };
  const result=queue.then(run,run);queue=result.catch(()=>{});return result;
 }
 function invalidate(){current=null;}
 return {choose,update,invalidate,getCurrent:()=>current};
}
export function buildBgmProfiles(master){
 const classes={};
 for(const p of master.profiles)classes[p.id]={events:{bgm:{assetId:p.assetId??p.id}}};
 classes.__silence__={events:{bgm:{disabled:true}}};
 return {categoriesDefaults:{},classes,masters:{},instances:{}};
}
