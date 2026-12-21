export function createPhysicsStateEvents(bus,{dragThreshold=0.05,impactThresholdJ=0.5}={}) {
  const states=new Map();
  return {
    update(s){
      if(!s.instanceId) throw new Error('instanceId required');
      const p=states.get(s.instanceId) ?? {};
      const emit=(eventId,extra={})=>bus.emit({...s,...extra,eventId});
      const dragging=!!s.grounded && !!s.dragging && s.speedMps>=dragThreshold && !s.destroyed;
      if(dragging&&!p.dragging)emit('drag_start');
      if(dragging)emit('drag_loop');
      if(!dragging&&p.dragging)emit('drag_end');
      if(s.impactId!=null&&s.impactId!==p.impactId&&s.energyJ>=impactThresholdJ)emit('impact');
      if(s.held&&!p.held)emit('lift');
      if(p.held&&!s.held&&s.grounded)emit('place');
      if(s.toppled&&!p.toppled)emit('topple');
      if(s.occupied&&!p.occupied)emit('sit');
      if(s.breakId!=null&&s.breakId!==p.breakId)emit('part_break');
      if(s.destroyed&&!p.destroyed)emit('assembly_collapse');
      if(s.burning&&!s.destroyed)emit('burn_loop');
      if(s.burnCollapsed&&!p.burnCollapsed)emit('burn_collapse');
      states.set(s.instanceId,{...s,dragging});
    },
    remove(instanceId){const p=states.get(instanceId);if(p?.dragging)bus.emit({...p,eventId:'drag_end'});states.delete(instanceId);}
  };
}
