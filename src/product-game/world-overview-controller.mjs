import {createWorldOverviewMovement} from './world-overview-movement.mjs';
import {createWorldOverviewProximity} from './world-overview-proximity.mjs';
// Host supplies existing joystick axes and owns the animation loop.
export function createWorldOverviewController({terrain,registry,session,view,readStick,onPreload,onCancel,onEnter,speed=12,follow=false}){
 const initial=session.snapshot();if(initial.type!=='world')throw Error('Overview requires active world');
 const proximity=createWorldOverviewProximity(registry,initial.areaId,{onPreload,onCancel,onEnter});
 const movement=createWorldOverviewMovement(terrain,session,{speed});
 let active=true,nearby;
 function sync(position){view.setActorPosition(position,{follow});nearby=proximity.update(position);}
 sync(initial.position);
 return Object.freeze({
  tick(dt){if(!active||session.snapshot().type!=='world')return;const axes=readStick();const p=movement.tick(axes.x,axes.y,dt);sync(p);view.render();},
  enterNearest(){if(!active||session.snapshot().pending||session.snapshot().type!=='world'||!nearby?.entry)return false;return proximity.enter(nearby.entry.area.areaId);},
  getEntry(){return nearby?.entry??null;},
  resize(w,h){view.resize(w,h);},
  dispose(){if(!active)return;active=false;proximity.clear();view.dispose();}
 });
}
