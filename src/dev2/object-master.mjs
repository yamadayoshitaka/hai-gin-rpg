// DEV2: independent catalog adapter; no legacy world runtime imports.
export function createObjectMaster(data) {
  if (!Array.isArray(data?.objects)) throw new Error('Invalid object master');
  const index = new Map();
  for (const object of data.objects) {
    if (!object.id || index.has(object.id)) throw new Error(`Invalid or duplicate ID: ${object.id}`);
    index.set(object.id, object);
  }
  for (const object of index.values()) {
    for (const part of object.design?.parts ?? []) {
      if (!index.has(part.objectId)) throw new Error(`Missing part ${object.id}/${part.objectId}`);
    }
  }
  const resolveMaterial = id => {
    const physicsId = data.physicsMaster?.materialBindings?.[id];
    const physics = data.physicsMaster?.materialProfiles?.[physicsId];
    const material = data.architectureMaterials?.[id] ?? null;
    if (!physics) throw new Error(`Unregistered material: ${id}`);
    return { id, physicsId, material, physics };
  };
  return { resolveMaterial, get: id => index.get(id), list: () => [...index.values()], assemblies: () => [...index.values()].filter(o => o.model?.type === 'building-assembly'), physicsMaster: data.physicsMaster, architectureMaterials: data.architectureMaterials };
}
export async function loadObjectMaster(url = new URL('../../data/map-studio/objects.json', import.meta.url), fetcher = fetch) {
  const response = await fetcher(url);
  if (!response.ok) throw new Error(`Object master HTTP ${response.status}`);
  return createObjectMaster(await response.json());
}
