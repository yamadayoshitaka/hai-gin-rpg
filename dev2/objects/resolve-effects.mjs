// Pure resolver; audio and effects registries supply binding records.
export function resolveEffects(event, registry, overrides = {}) {
  const {eventId, materialId, contactMaterialId} = event;
  if (!eventId || !materialId) throw new TypeError('eventId and materialId required');
  const a = registry.materialAliases?.[materialId] ?? materialId;
  const b = registry.materialAliases?.[contactMaterialId] ?? contactMaterialId;
  const pair = b ? [a,b].sort().join(':') : null;
  const keys = [pair && eventId+':'+pair, eventId+':'+a, eventId].filter(Boolean);
  const binding = overrides.part?.[eventId] ?? overrides.object?.[eventId] ??
    keys.map(k=>registry.bindings?.[k]).find(v=>v!=null) ?? null;
  if (!binding) return null;
  const energy = Math.max(0, Number(event.energyJ)||0);
  const speed = Math.max(0, Number(event.speedMps)||0);
  const gain = Math.min(1, Math.max(0, binding.gain ?? 1) *
    (eventId==='impact' ? Math.min(1,Math.sqrt(energy/10)) :
     eventId==='drag_loop' ? Math.min(1,speed/0.5) : 1));
  return {...binding,gain,positionM:event.positionM,eventId};
}
