// DEV2 face-local layer evaluator: data-only, no renderer or physics engine side effects.
export const FACES = Object.freeze(['top','front','right','back','left','bottom']);
const BASE_IDS = new Set(['COMMON_TERRAIN_BASE_V2','COMMON_TERRAIN_LAYERED_V1']);
const TYPES = new Set(['pbr_surface','instanced_object','environment','collision','walkability','destruction']);
const validObject = x => x !== null && typeof x === 'object' && !Array.isArray(x);
function fraction(value, name) {
  if (!Number.isFinite(value) || value < 0 || value > 1) throw Error('invalid '+name);
  return value;
}
export function validateFaceStack(config) {
  if (!validObject(config) || !BASE_IDS.has(config.objectId)) throw Error('invalid terrain base');
  const d = config.dimensionsM ?? {width:4,depth:4,height:1};
  if (!validObject(d)) throw Error('invalid dimensions');
  for (const key of ['width','depth','height'])
    if (!Number.isFinite(d[key]) || d[key] <= 0) throw Error('invalid '+key);
  if (config.faces != null && !validObject(config.faces)) throw Error('invalid faces');
  for (const face of Object.keys(config.faces ?? {}))
    if (!FACES.includes(face)) throw Error('unknown face '+face);
  const out = {dimensionsM:{width:d.width,depth:d.depth,height:d.height},faces:{}};
  for (const face of FACES) {
    const layers = config.faces?.[face]?.layers ?? [];
    if (!Array.isArray(layers)) throw Error('invalid layers');
    const ids = new Set();
    const normalized = layers.map((layer,index) => {
      if (!validObject(layer) || typeof layer.id !== 'string' || !layer.id.trim() || ids.has(layer.id))
        throw Error('duplicate or missing layer id');
      ids.add(layer.id);
      if (layer.type != null && !TYPES.has(layer.type)) throw Error('unknown layer type');
      // Optional fourth layer is a visual/environment overlay, never a replacement
      // for canonical layer-3 placements or terrain collision.
      if (layer.layerIndex != null && (!Number.isInteger(layer.layerIndex) || layer.layerIndex<1 || layer.layerIndex>4)) throw Error('invalid layerIndex');
      if (layer.layerIndex===4 && !['environment','pbr_surface'].includes(layer.type)) throw Error('layer4 must be a visual overlay');
      if (layer.layerIndex===4 && (layer.collision?.enabled===true || layer.walkable===true || layer.destructible===true)) throw Error('layer4 cannot own physics');
      const uv = layer.regionUV ?? [0,0,1,1];
      if (!Array.isArray(uv) || uv.length !== 4 || uv.some(v=>!Number.isFinite(v)||v<0||v>1) || uv[0]>=uv[2] || uv[1]>=uv[3])
        throw Error('invalid regionUV');
      if (layer.parentLayerId != null && (typeof layer.parentLayerId !== 'string' || !layer.parentLayerId))
        throw Error('invalid parent layer');
      if (layer.order != null && !Number.isFinite(layer.order)) throw Error('invalid order');
      return {...layer,regionUV:[...uv],order:layer.order??index};
    });
    const byId = new Map(normalized.map(layer=>[layer.id,layer]));
    const visited = new Set(), visiting = new Set();
    function visit(id) {
      if (visiting.has(id)) throw Error('cyclic layer dependency');
      if (visited.has(id)) return;
      const layer=byId.get(id);
      if (!layer) throw Error('missing parent layer');
      visiting.add(id);
      if (layer.parentLayerId) visit(layer.parentLayerId);
      visiting.delete(id);
      visited.add(id);
    }
    for (const id of byId.keys()) visit(id);
    out.faces[face] = normalized.sort((a,b)=>a.order-b.order);
  }
  return out;
}
export function evaluateFaceLayers(config,environment={},state={}) {
  const validated=validateFaceStack(config);
  if (!validObject(environment) || !validObject(state)) throw Error('invalid environment/state');
  const snow=fraction(environment.snowCoverage??0,'snowCoverage');
  // Snow overlay is visual-only: compute per-face coverage, never mutate terrain physics.
  const snowBias={top:1,front:.25,right:.25,back:.25,left:.25,bottom:0};
  const wet=fraction(environment.wetness??0,'wetness');
  const faces={};
  for (const face of FACES) {
    const layers=validated.faces[face], byId=new Map(layers.map(x=>[x.id,x]));
    const activeCache=new Map();
    function isActive(layer) {
      if (activeCache.has(layer.id)) return activeCache.get(layer.id);
      // State is face-scoped to prevent same-named layers on different faces colliding.
      const faceState=state[face]?.[layer.id] ?? state[layer.id] ?? {};
      const active=!(layer.destructible && faceState.destroyed===true)
        && (!layer.parentLayerId || isActive(byId.get(layer.parentLayerId)));
      activeCache.set(layer.id,active);
      return active;
    }
    faces[face]=layers.map(layer=>{
      const response=layer.environmentResponse??{};
      const active=isActive(layer);
      return {...layer,active,effects:{snowCoverage:response.snow===false?0:layer.layerIndex===4?Math.min(1,snow*(snowBias[face]??0)):snow,wetness:response.wetness===false?0:wet},
        collisionEnabled:active&&layer.collision?.enabled===true,
        walkable:active&&layer.walkable===true};
    });
  }
  return {dimensionsM:validated.dimensionsM,faces};
}
