// DEV2 face-local stack evaluator. Pure data layer; no renderer/physics side effects.
export const FACES = Object.freeze(["top","front","right"]);
export function validateFaceStack(config) {
  if (!config || config.objectId !== "COMMON_TERRAIN_BASE_V2") throw Error("invalid terrain base");
  const d=config.dimensionsM ?? {width:4,depth:4,height:1};
  for (const key of ["width","depth","height"]) if (!Number.isFinite(d[key]) || d[key]<=0) throw Error("invalid "+key);
  const out={dimensionsM:d,faces:{}};
  for (const face of FACES) {
    const layers=config.faces?.[face]?.layers ?? [];
    const ids=new Set();
    out.faces[face]=layers.map((layer,index)=>{
      if (!layer.id || ids.has(layer.id)) throw Error("duplicate or missing layer id");
      ids.add(layer.id);
      const uv=layer.regionUV ?? [0,0,1,1];
      if (uv.length!==4 || uv.some(v=>!Number.isFinite(v)||v<0||v>1) || uv[0]>=uv[2] || uv[1]>=uv[3]) throw Error("invalid regionUV");
      return {...layer,regionUV:uv,order:Number.isFinite(layer.order)?layer.order:index};
    }).sort((a,b)=>a.order-b.order);
    for (const layer of out.faces[face]) if(layer.parentLayerId && !ids.has(layer.parentLayerId)) throw Error("missing parent layer");
  }
  return out;
}
export function evaluateFaceLayers(config,environment={},state={}) {
  const validated=validateFaceStack(config);
  const faces={};
  for(const face of FACES) faces[face]=validated.faces[face].map(layer=>{
    const response=layer.environmentResponse??{};
    const active=!(layer.destructible && state[layer.id]?.destroyed);
    const snow=environment.snowCoverage??0, wet=environment.wetness??0;
    const effects={snowCoverage:response.snow===false?0:snow,wetness:response.wetness===false?0:wet};
    return {...layer,active,effects,collisionEnabled:active&&Boolean(layer.collision?.enabled),walkable:active&&Boolean(layer.walkable)};
  });
  return {dimensionsM:validated.dimensionsM,faces};
}
