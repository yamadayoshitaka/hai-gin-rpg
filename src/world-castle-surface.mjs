import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
const loader=new GLTFLoader();
function batchStatic(source){
 source.updateMatrixWorld(true);const out=new T.Group(),groups=new Map();
 source.traverse(o=>{if(!o.isMesh||!o.geometry||!o.material)return;const mat=o.material;if(Array.isArray(mat)||o.isSkinnedMesh||o.geometry.morphAttributes.position?.length){const mesh=o.clone();mesh.matrix.copy(o.matrixWorld);mesh.matrixAutoUpdate=false;out.add(mesh);return;}
 const g=o.geometry.clone();g.applyMatrix4(o.matrixWorld);const keys=Object.keys(g.attributes).sort().map(k=>k+':'+g.attributes[k].itemSize+':'+g.attributes[k].array.constructor.name).join('|'),pos=new T.Vector3().setFromMatrixPosition(o.matrixWorld),key=mat.uuid+'|'+keys+'|'+!!g.index+'|'+Math.floor(pos.x/16)+','+Math.floor(pos.y/12)+','+Math.floor(pos.z/16);
 if(!groups.has(key))groups.set(key,{mat,geos:[]});groups.get(key).geos.push(g);});
 for(const {mat,geos} of groups.values()){const merged=geos.length===1?geos[0]:mergeGeometries(geos,false);if(merged){merged.computeBoundingSphere();out.add(new T.Mesh(merged,mat));if(geos.length>1)for(const g of geos)g.dispose();}else for(const g of geos)out.add(new T.Mesh(g,mat));}return out;
}
// Castle interaction belongs exclusively to the copied castle action runtime.
export function castleApproach(localX,localZ,halfX,halfZ,gateX,gateZ){
 const gap=Math.hypot(Math.max(0,Math.abs(localX)-halfX),Math.max(0,Math.abs(localZ)-halfZ));
 return gap<=20||Math.hypot(localX-gateX,localZ-gateZ)<=45;
}
export function createCastleSurface(castle,report){
 let shell=null,floor=null,pending=null,offset=null,gate=new T.Vector3(0,0,20),retryAt=0;const base='./world-preview/castle/';
 async function load(){const g=(await loader.loadAsync(base+'surface.glb')).scene;g.updateMatrixWorld(true);const b=new T.Box3().setFromObject(g);if(b.isEmpty())throw Error('城外装が空');const center=b.getCenter(new T.Vector3());offset=new T.Vector3(-center.x,-b.min.y,-center.z);const gates=[];g.traverse(o=>{if(/^castle_gate_leaf/i.test(o.name))gates.push(o.getWorldPosition(new T.Vector3()));});if(gates.length){gate=gates.reduce((v,p)=>v.add(p),new T.Vector3()).multiplyScalar(1/gates.length).add(offset);}
 shell=batchStatic(g);shell.position.copy(offset);castle.clear();castle.add(shell);const size=b.getSize(new T.Vector3());castle.userData.bounds=new T.Sphere(new T.Vector3(0,size.y/2,0),size.length()/2);castle.userData.shellBounds={x:size.x/2,z:size.z/2};report('城：実外装サーフェス');return true;}
 function distance(pos){return Math.hypot(pos.x-castle.position.x-gate.x,pos.z-castle.position.z-gate.z);}
 async function prefetch(){if(!shell||floor||performance.now()<retryAt)return;if(!pending)pending=loader.loadAsync(base+'first-floor.glb').then(g=>{floor=batchStatic(g.scene);floor.position.copy(offset);floor.visible=false;castle.add(floor);report('城：外装＋1階準備済');}).catch(e=>{pending=null;retryAt=performance.now()+10000;report('城：1階取得失敗');console.warn(e);});return pending;}
 return {load,prefetch,distance,update(pos){const d=distance(pos);if(d<85&&shell&&!floor&&!pending)prefetch();if(floor)floor.visible=d<45;},approaching(x,z){const b=castle.userData.shellBounds;return !!b&&castleApproach(x-castle.position.x,z-castle.position.z,b.x,b.z,gate.x,gate.z);},blocked(x,z){const b=castle.userData.shellBounds??{x:17,z:14};const lx=x-castle.position.x,lz=z-castle.position.z;return Math.abs(lx)<b.x+.45&&Math.abs(lz)<b.z+.45;}};
}
