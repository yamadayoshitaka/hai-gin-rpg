import {resolveEffects} from './resolve-effects.mjs';
export function connectPhysicsEffects(bus, registry, output, getOverrides = () => ({})) {
  return bus.subscribe(event => {
    const key = event.instanceId ?? event.objectId;
    if (event.eventId === 'drag_end') output.stopLoop(key, 'drag_loop');
    const binding = resolveEffects(event, registry, getOverrides(event));
    if (!binding) return;
    if (event.eventId.endsWith('_loop')) output.updateLoop(key, event.eventId, binding);
    else output.play(binding);
  });
}
