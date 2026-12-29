// T01: Fail-closed registry gate for DEV2 terrain base instances.
// A registered ID alone does not grant permission to place a candidate.
export function validateTerrainBasePlacement(registry, placement, { allowTemporary = false } = {}) {
  const items = registry?.items;
  if (!Array.isArray(items)) throw new Error('object registry unavailable');
  const id = placement?.baseDefinitionId;
  if (typeof id !== 'string' || !id) throw new Error('terrain base ID missing');
  const matches = items.filter(item => item?.id === id);
  if (matches.length !== 1) throw new Error('terrain base not uniquely registered: ' + id);
  const item = matches[0];
  if (item.assetType !== 'terrain_base' || item.placementRole !== 'terrain_foundation')
    throw new Error('registered object is not a terrain foundation: ' + id);
  if (item.placementReady !== true) throw new Error('terrain base is not placement-ready: ' + id);
  if (item.approved !== true && !(allowTemporary && item.temporaryApproval === true))
    throw new Error('terrain base lacks required approval: ' + id);
  if (item.modelAvailability !== 'verified') throw new Error('terrain model not verified: ' + id);
  return item;
}
