import * as THREE from 'https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js';
import {ENEMY_PREVIEW,selectPreviewEnemies} from './world-area-enemy-preview.mjs';
import {mobileActorGeometry,mobileActorMaterial,animateMobileGeometry} from './world-mobile-actor.mjs';
// Shared animated pose buffers, two instanced draws and one nearby detail draw.
export function createPreviewEnemyView(renderer,scene){
 const root=new THREE.Group();root.name='dev-enemies';scene.add(root);
 const ringGeo=new THREE.RingGeometry(.39,.54,16);ringGeo.rotateX(-Math.PI/2);const max=ENEMY_PREVIEW.maxVisible;
 const rings=new THREE.InstancedMesh(ringGeo,new THREE.MeshBasicMaterial({color:0xe44a36,depthWrite:false,side:THREE.DoubleSide}),max);rings.count=0;rings.frustumCulled=false;root.add(rings);
 let asset=null,groups={},detailMesh=null,detailId=null,selection={visible:[],detail:null},last=-Infinity,lastAnim=-Infinity,oldPlacements;
 const dummy=new THREE.Object3D();
 function setAsset(a){if(!a||a===asset)return;asset=a;for(const mesh of [...Object.values(groups),detailMesh].filter(Boolean)){root.remove(mesh);mesh.geometry.dispose();mesh.material.dispose();}
 groups={};for(const name of ['idle','walk']){const mesh=new THREE.InstancedMesh(mobileActorGeometry(THREE,a.enemy),mobileActorMaterial(THREE,0xffc0b2),max);mesh.count=0;mesh.frustumCulled=false;root.add(mesh);groups[name]=mesh;}
 detailMesh=new THREE.Mesh(mobileActorGeometry(THREE,a.player),mobileActorMaterial(THREE,0xffc0b2));detailMesh.visible=false;detailMesh.frustumCulled=false;root.add(detailMesh);last=-Infinity;}
 function update({placements=[],x,z,now,quality=0,enabled=true}){
 if(placements!==oldPlacements||now-last>=100||!enabled){oldPlacements=placements;last=now;selection=selectPreviewEnemies(placements,x,z,{previousDetail:detailId,quality,enabled});}
 const {visible,detail}=selection;detailId=asset&&detail?detail.id:null;
 if(detailMesh){detailMesh.visible=!!detailId;if(detailId){detailMesh.position.fromArray(detail.position);detailMesh.rotation.y=detail.yaw;}}
 const count={idle:0,walk:0};let i=0;
 for(const e of visible){dummy.position.set(e.position[0],e.position[1]+.025,e.position[2]);dummy.rotation.set(0,0,0);dummy.updateMatrix();rings.setMatrixAt(i++,dummy.matrix);
 if(!asset||e.id===detailId)continue;const name=e.speed>.1?'walk':'idle';dummy.position.fromArray(e.position);dummy.rotation.y=e.yaw;dummy.updateMatrix();groups[name].setMatrixAt(count[name]++,dummy.matrix);}
 rings.count=i;rings.instanceMatrix.needsUpdate=true;
 for(const name of Object.keys(groups)){groups[name].count=count[name];groups[name].instanceMatrix.needsUpdate=true;}
 if(asset&&now-lastAnim>=66){lastAnim=now;for(const name of Object.keys(groups))if(count[name])animateMobileGeometry(groups[name].geometry,asset.enemy,name,now/1000);if(detailId)animateMobileGeometry(detailMesh.geometry,asset.player,detail.speed>.1?'walk':'idle',now/1000);}
 return {placed:placements.length,visible:visible.length,detail:detailId?1:0,impostors:0,modelReady:!!asset};
 }
 return {setAsset,update,root};
}
