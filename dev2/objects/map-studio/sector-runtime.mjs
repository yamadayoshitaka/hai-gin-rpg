import {createSectorCache} from './sector-cache.mjs';
import {createSectorTransitions} from './sector-transition.mjs';
import {sectorLod} from './sector-lod.mjs';

// Renderer-independent controller. A synchronous atomic activate callback must
// install terrain, collision and camera state together or throw before mutation.
export function createSectorRuntime(sectors,{load,dispose,activate}){
 const cache=createSectorCache(sectors,load,{dispose});
 const transition=createSectorTransitions(sectors);
 let state=null,closed=false,epoch=0;
 const ready=data=>data!=null&&data.collisionReady!==false&&(!data.renderResources||!!data.renderGroup);
 async function start(id,x,z){
  if(closed||state)throw Error('runtime unavailable');
  const token=++epoch;
  const next=transition(id,x,z);
  if(!next.allowed||next.changed)throw Error('invalid start');
  const data=await cache.focus(id).current;
  if(!ready(data))throw Error('initial collision not ready');
  if(closed||token!==epoch)throw Error('start superseded');
  activate({next,data,lod:sectorLod(sectors,id),previous:null});
  state=next;return {...state};
 }
 function move(x,z){
  if(closed||!state)throw Error('runtime unavailable');
  const next=transition(state.sectorId,x,z);
  if(!next.allowed)return {...next};
  if(next.changed){
   if(!cache.has(next.sectorId)||!ready(cache.get(next.sectorId)))return {allowed:false,reason:'sector-not-ready',sectorId:state.sectorId};
   activate({next,data:cache.get(next.sectorId),lod:sectorLod(sectors,next.sectorId),previous:{...state}});
   cache.focus(next.sectorId);
  }
  state=next;return {...state};
 }
 return {start,move,getData:id=>cache.get(id),getReadyNeighbors:()=>state?cache.neighbors(state.sectorId).filter(s=>ready(cache.get(s.id))).map(s=>({sector:s,data:cache.get(s.id)})):[],getState:()=>state&&({...state}),close(){closed=true;epoch++;cache.close();}};
}
