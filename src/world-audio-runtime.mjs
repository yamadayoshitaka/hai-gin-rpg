import {createAudioEngine} from './audio-engine.mjs';
import {createSpatialAudioAdapter} from './audio-spatial-adapter.mjs';
import {createEnvironmentAudioBus} from './audio-environment-bus.mjs';
import {resolveAudioProfile} from './audio-profile-resolver.mjs';
export function createWorldAudioRuntime(context,registry,options={}){
 const environment=createEnvironmentAudioBus(context,registry);
 const spatial=createSpatialAudioAdapter(context,{destination:environment.input});
 const engine=createAudioEngine(registry,{...options,spatial});
 return {engine,
  resume:()=>context.resume(),
  setEnvironment:identity=>environment.apply(resolveAudioProfile(registry,identity).settings),
  updateListener:(position,forward,up)=>engine.updateListener(position,forward,up),
  updateEmitter:(id,position,distance)=>{engine.updateEmitterPosition(id,position);engine.updateEmitterDistance(id,distance);},
  dispose:()=>{engine.stopAll();engine.clearCache();environment.dispose();}
 };
}
