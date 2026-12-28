import {objectState,damageObject,repairObject} from './world-physics.mjs';
export function createWorldState(definitions,snapshot={version:1,objects:[]}){
 if(snapshot.version!==1||!Array.isArray(snapshot.objects))throw Error('save version');
 const defs=new Map(),states=new Map();
 for(const d of definitions){objectState(d);if(defs.has(d.id))throw Error('duplicate id');defs.set(d.id,d)}
 for(const s of snapshot.objects){if(!defs.has(s.id)||states.has(s.id))throw Error('invalid saved id');const d=defs.get(s.id);states.set(s.id,objectState(d,d.storyProtected?undefined:s))}
 const get=id=>{if(!defs.has(id))throw Error('unknown id');return objectState(defs.get(id),states.get(id))};
 const apply=(id,amount,fn)=>{const next=fn(defs.get(id),get(id),amount);states.set(id,next);return {...next}};
 return {get,damage:(id,n)=>apply(id,n,damageObject),repair:(id,n)=>apply(id,n,repairObject),snapshot:()=>({version:1,objects:[...states.values()].map(s=>({...s}))})};
}
export function saveWorld(storage,key,state){storage.setItem(key,JSON.stringify(state.snapshot()))}
export function loadWorld(storage,key,definitions){const raw=storage.getItem(key);return createWorldState(definitions,raw===null?undefined:JSON.parse(raw))}
