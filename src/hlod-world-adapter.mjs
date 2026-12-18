import {createHlodController} from './hlod-controller.mjs';
// Proxies are outside the gameplay root. Never change source visibility or collision geometry.
export function attachWorldHlod({root,scene,loader,manifest,baseUrl,camera,disposeProxy}){
 const sources=new Map(),duplicates=new Set(),hidden=new Map(),proxyMaterials=new WeakMap(),proxyAlpha=new WeakMap();
 root.traverse(o=>{if(!o.isMesh)return;if(sources.has(o.name))duplicates.add(o.name);else sources.set(o.name,o);});
 const available=name=>{const o=sources.get(name);return !!o&&!duplicates.has(name)&&!o.userData.broken&&!o.userData.damageable&&!o.userData.interactive_door;};
 const controller=createHlodController({manifest,baseUrl,sourceAvailable:available,
 load:async url=>{const g=await loader.loadAsync(url);g.scene.visible=false;const materials=new Map();g.scene.traverse(o=>{if(!o.isMesh)return;for(const m of (Array.isArray(o.material)?o.material:[o.material]))if(m&&!materials.has(m))materials.set(m,{opacity:m.opacity,transparent:m.transparent,depthWrite:m.depthWrite});});proxyMaterials.set(g.scene,materials);scene.add(g.scene);return g.scene;},
 showProxy:(o,a)=>{if(proxyAlpha.get(o)===a)return;proxyAlpha.set(o,a);o.visible=a>0;for(const [m,b] of proxyMaterials.get(o)??[]){const fading=a>0&&a<1;const transparent=fading||b.transparent;if(m.transparent!==transparent){m.transparent=transparent;m.needsUpdate=true;}m.opacity=b.opacity*a;m.depthWrite=fading?false:b.depthWrite;}},
 showSources:(names,a)=>{for(const name of names){const o=sources.get(name);if(!o)continue;if(a<=0&&available(name)){if(!hidden.has(o))hidden.set(o,o.layers.mask);o.layers.mask&=~camera.layers.mask;if(!o.layers.mask)o.layers.mask=4;}else if(hidden.has(o)){o.layers.mask=hidden.get(o);hidden.delete(o);}}},
 dispose:o=>{scene.remove(o);disposeProxy?.(o);}
 });
 function restore(){for(const [o,mask] of hidden)o.layers.mask=mask;hidden.clear();}
 return {beforeCull:restore,update(position,dt){controller.update([position.x,position.y,position.z],dt);},invalidate:controller.invalidate,close(){controller.close();restore();}};
}
