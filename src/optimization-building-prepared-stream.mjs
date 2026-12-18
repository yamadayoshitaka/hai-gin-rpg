// Queue prepared chunks outside the frame loop. The caller owns visibility swaps.
export function createPreparedBuildingStream(builder,{schedule,dispose,prepare=async()=>{},maxResident=8}={}){
 if(typeof schedule!=='function'||typeof dispose!=='function'||!Number.isSafeInteger(maxResident)||maxResident<1)throw Error('Invalid stream options');
 const available=new Set(builder.keys()),resident=new Map();
 let desired=new Set(),pending=false,closed=false;
 let lastError=null;
 function pump(){
  if(closed||pending)return;
  const key=[...desired].find(k=>!resident.has(k));
  if(key===undefined||resident.size>=maxResident)return;
  pending=true;
  schedule(async()=>{
   try{if(!closed&&desired.has(key)&&!resident.has(key)&&resident.size<maxResident){
    const mesh=builder.build(key);
    try{await prepare(mesh);if(!closed&&desired.has(key)&&resident.size<maxResident){mesh.userData.preparedGpuReady=true;resident.set(key,mesh);}else dispose(mesh);}
    catch(error){dispose(mesh);throw error;}
   }}
   catch(error){lastError=String(error.message??error);desired.delete(key);}
   finally{pending=false;}
  });
 }
 return {
  request(keys){
   if(closed)return;
   desired=new Set([...keys].filter(k=>available.has(k)).slice(0,maxResident));
   for(const [key,mesh] of resident)if(!desired.has(key)){dispose(mesh);resident.delete(key);}
   pump();
  },
  get:key=>resident.get(key),
  entries:()=>[...resident.entries()],
  stats:()=>({resident:resident.size,pending,lastError}),
  tick:pump,
  close(){closed=true;desired.clear();for(const mesh of resident.values())dispose(mesh);resident.clear();}
 };
}
