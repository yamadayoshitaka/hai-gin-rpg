/* DEV2 temporary approval overlay. Never modifies the formal quality registry. */
export const PREVIEW_STATUS = 'temporary_approved';
const VALID_LOD = new Set(['near','mid','far']);
const ID = /^[A-Z0-9][A-Z0-9_-]{1,95}$/;
export function createPreviewRegistry(initial = []) {
  const entries = new Map();
  for (const entry of initial) add(entry);
  function add(entry) {
    if (!entry || !ID.test(entry.id) || !VALID_LOD.has(entry.lod) ||
        typeof entry.glbUrl !== 'string' || !entry.glbUrl.toLowerCase().split('?')[0].endsWith('.glb')) {
      throw new Error('Invalid temporary GLB candidate');
    }
    if (entry.qualityApproved === true) throw new Error('Use formal registry for quality-approved assets');
    const key = entry.id + ':' + entry.lod;
    const previous = entries.get(key);
    const value = Object.freeze({
      id: entry.id, lod: entry.lod, glbUrl: entry.glbUrl,
      status: PREVIEW_STATUS, qualityApproved: false,
      sourceRevision: entry.sourceRevision ?? null,
      placement: entry.placement ?? previous?.placement ?? null
    });
    entries.set(key, value);
    return value;
  }
  function remove(id, lod) { return entries.delete(id + ':' + lod); }
  function clear() { const count = entries.size; entries.clear(); return count; }
  function replaceGlb(id, lod, glbUrl, sourceRevision = null) {
    const old = entries.get(id + ':' + lod);
    if (!old) throw new Error('Temporary candidate not found');
    return add({ ...old, glbUrl, sourceRevision });
  }
  function place(id, lod, placement) {
    const old = entries.get(id + ':' + lod);
    if (!old) throw new Error('Temporary candidate not found');
    if (!placement || ![placement.x, placement.y, placement.z].every(Number.isFinite))
      throw new Error('Invalid placement');
    return add({ ...old, placement: { x: placement.x, y: placement.y, z: placement.z } });
  }
  function list() { return [...entries.values()]; }
  function serialize() { return JSON.stringify({ schema: 1, temporaryOnly: true, entries: list() }); }
  return Object.freeze({ add, remove, clear, replaceGlb, place, list, serialize });
}
