// Viewer-local reference ownership, independent of Three.js for unit testing.
// Model resources are held once per live cache entry, including overlapping GLBs.
export function collectGpuResources(root){
 const resources=new Set();
 root?.traverse(o=>{
  if(o.geometry?.dispose)resources.add(o.geometry);
  for(const m of [].concat(o.material||[])){
   if(!m?.dispose)continue;
   resources.add(m);
   for(const v of Object.values(m))if(v?.isTexture&&v.dispose)resources.add(v);
   if(m.userData?.terrainIndex?.dispose)resources.add(m.userData.terrainIndex);
  }
  if(o.skeleton?.dispose)resources.add(o.skeleton);
 });
 return resources;
}
export function createViewerGpuOwnership(load){
 const refs=new Map(),entries=new Map(),scopes=new Set();
 let closed=false;
 const retain=r=>{refs.set(r,(refs.get(r)||0)+1);return r;};
 const release=r=>{const n=refs.get(r);if(!n)return;if(n>1)refs.set(r,n-1);else{refs.delete(r);r.dispose();}};
 function retire(key,e){
  if(e.users!==0)return;
  if(entries.get(key)===e)entries.delete(key);
  if(e.resources){for(const r of e.resources)release(r);e.resources=null;}
 }
 function acquire(key){
  let e=entries.get(key);
  if(!e){
   e={users:0,resources:null};entries.set(key,e);
   e.promise=Promise.resolve().then(()=>load(key)).then(model=>{
    e.resources=collectGpuResources(model.scene);
    for(const r of e.resources)retain(r);
    retire(key,e);return model;
   },error=>{if(entries.get(key)===e)entries.delete(key);throw error;});
  }
  e.users++;
  return e;
 }
 function createScope(){
  if(closed)throw Error('GPU ownership closed');
  const local=new Set(),models=new Map();let disposed=false;
  const scope={
   own(r){if(!r?.dispose)throw Error('invalid GPU resource');if(disposed){if(!refs.has(r))r.dispose();throw Error('GPU scope closed');}if(!local.has(r)){local.add(r);retain(r);}return r;},
   ownTree(root){for(const r of collectGpuResources(root))scope.own(r);return root;},
   async loadModel(key,signal){
    signal?.throwIfAborted();if(disposed)throw Error('GPU scope closed');
    if(!models.has(key))models.set(key,acquire(key));
    const e=models.get(key);
    let onAbort;
    const abort=signal&&new Promise((_,reject)=>{onAbort=()=>reject(signal.reason);signal.addEventListener('abort',onAbort,{once:true});if(signal.aborted)onAbort();});
    let result;try{result=await (abort?Promise.race([e.promise,abort]):e.promise);}finally{if(onAbort)signal.removeEventListener('abort',onAbort);}
    signal?.throwIfAborted();if(disposed)throw Error('GPU scope closed');return result;
   },
   dispose(){if(disposed)return;disposed=true;scopes.delete(scope);for(const r of local)release(r);local.clear();for(const [key,e] of models){e.users--;retire(key,e);}models.clear();},
   size:()=>local.size
  };
  scopes.add(scope);return scope;
 }
 return {createScope,stats:()=>({resources:refs.size,models:entries.size,scopes:scopes.size}),close(){if(closed)return;closed=true;for(const scope of [...scopes])scope.dispose();}};
}
