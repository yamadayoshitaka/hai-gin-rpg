import {moveWalker,groundAt} from './walk.mjs';
import {createSectorWalkWindow} from './sector-walk-window.mjs';
// Rebuild only when the center or authoritative data identities change.
export function createSectorWalker(sectors,{runtime,getData,tiles}){
 let window=null,center=null,refs=[];
 function getWindow(id){
  const s=sectors.find(s=>s.id===id);
  if(!s)throw Error('unknown sector');
  const next=sectors.filter(n=>Math.abs(n.x-s.x)<=1&&Math.abs(n.z-s.z)<=1).map(n=>getData(n.id));
  if(!window||center!==id||next.length!==refs.length||next.some((v,i)=>v!==refs[i])){
   window=createSectorWalkWindow(sectors,id,getData);center=id;refs=next;
  }
  return window;
 }
 function move(p,dx,dz){
  const state=runtime.getState();if(!state)throw Error('runtime not started');
  const w=getWindow(state.sectorId);
  const candidate=w.fromWindow(moveWalker(w.map,w.tiles.size?w.tiles:tiles,w.obstacles,w.toWindow(p),dx,dz));
  const next=runtime.move(candidate.x,candidate.z);
  if(!next.allowed)return {...p};
  return {...p,...candidate,x:next.x,z:next.z,sectorId:next.sectorId};
 }
 function floor(p){
  const state=runtime.getState();if(!state)return null;
  const w=getWindow(state.sectorId),q=w.toWindow(p);
  return groundAt(w.map,w.tiles.size?w.tiles:tiles,q.x,q.z);
 }
 return {move,floor,invalidate(){window=null;refs=[];center=null;}};
}

