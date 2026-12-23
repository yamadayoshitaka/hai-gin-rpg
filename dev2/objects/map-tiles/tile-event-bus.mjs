// DEV2 map-tile preview event bus. No game runtime side effects.
export function createTileEventBus(){
 const handlers=new Map();
 return {
  on(type,fn){if(!handlers.has(type))handlers.set(type,new Set());handlers.get(type).add(fn);return ()=>handlers.get(type)?.delete(fn)},
  emit(type,detail={}){for(const fn of handlers.get(type)||[])fn({type,detail});}
 };
}
