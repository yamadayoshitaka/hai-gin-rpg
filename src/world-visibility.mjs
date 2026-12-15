import * as T from 'three';
export const QUALITY=[
 {ratio:.65,range:150,forest:105,cover:34,detail:0,streamMs:160},
 {ratio:.85,range:220,forest:155,cover:50,detail:2,streamMs:90},
 {ratio:1,range:280,forest:210,cover:70,detail:4,streamMs:65}
];
export function createWorldVisibility(renderer){
 const frustum=new T.Frustum(),matrix=new T.Matrix4(),sphere=new T.Sphere();let level=1,slow=0,fast=0;
 function apply(){renderer.setPixelRatio(Math.min(devicePixelRatio,QUALITY[level].ratio));}
 apply();
 function observe(fps){if(fps<24){slow++;fast=0;}else if(fps>48){fast++;slow=0;}else{slow=fast=0;}if(slow>=2&&level>0){level--;slow=0;apply();}else if(fast>=5&&level<2){level++;fast=0;apply();}}
 function test(o,camera,range){if(!o)return false;o.updateMatrixWorld();const s=o.isInstancedMesh?o.boundingSphere:o.geometry?.boundingSphere;if(!s)return true;sphere.copy(s).applyMatrix4(o.matrixWorld);return camera.position.distanceTo(sphere.center)<=range+sphere.radius&&frustum.intersectsSphere(sphere);}
 return {get profile(){return QUALITY[level];},get level(){return level;},observe,update(camera,active,castle){camera.updateMatrixWorld();matrix.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse);frustum.setFromProjectionMatrix(matrix);let visible=0,drawn=0;const q=QUALITY[level];
 for(const v of active.values()){let any=false;for(const [list,range] of [[[v.ground,v.water],q.range],[v.trees??[],q.forest],[v.cover??[],q.cover]])for(const o of list){if(!o)continue;o.visible=test(o,camera,range);if(o.visible){drawn++;any=true;}}if(any)visible++;}
 if(castle){castle.updateMatrixWorld();const b=castle.userData.bounds;if(b){sphere.copy(b).applyMatrix4(castle.matrixWorld);castle.visible=camera.position.distanceTo(sphere.center)<=q.range+sphere.radius&&frustum.intersectsSphere(sphere);}}
 return {visible,drawn};}};
}
