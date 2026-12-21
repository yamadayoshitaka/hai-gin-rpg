export function createPhysicsEventBus(contract) {
  const ids = new Set(contract.events.map(e => e.id));
  const listeners = new Set();
  return {
    subscribe(fn) { listeners.add(fn); return () => listeners.delete(fn); },
    emit(event) {
      if (!ids.has(event.eventId)) throw new Error('Unknown physics event');
      for (const key of contract.required) if (event[key] == null) throw new Error('Missing '+key);
      for (const fn of [...listeners]) fn(event);
    }
  };
}
