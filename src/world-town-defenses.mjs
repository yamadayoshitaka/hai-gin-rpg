import * as T from 'three';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
export const WORLD_DEFENSE_OBJECTS=Object.freeze([
 {id:'world-town-wall',name:'城下町・石造外周壁',group:'town_wall:'},
 {id:'world-town-river-arch',name:'城下町・河川用開口',group:'river_arch:'},
 {id:'world-town-tower',name:'城下町・防御塔',group:'town_tower:'},
 {id:'world-town-gate-arch',name:'城下町・正門アーチ',group:'town_gate_arch'},
 {id:'world-town-gate-leaf',name:'城下町・開閉門扉',group:'town_gate_leaf:'},
 {id:'world-castle-gate-portal',name:'本城・入口補強門構',group:'main_gate_portal'}
]);
export function composeWorldTownDefenses(town,origin,castle,audit){
 const g=new T.Group();g.name="world_town_defenses";g.position.set(origin.x,0,origin.z);town.add(g);
 const materials={};castle.traverse(o=>{if(!o.isMesh||!o.material||Array.isArray(o.material))return;if(!materials.stone&&/stone.*(?:outer_wall|wall)/i.test(o.name)&&o.material.map)materials.stone=o.material;if(!materials.wood&&/wood.*(?:door|gate)/i.test(o.name)&&o.material.map)materials.wood=o.material;});
 const stone=materials.stone||new T.MeshStandardMaterial({color:0x77736b,roughness:.95}),wood=materials.wood||new T.MeshStandardMaterial({color:0x49352a,roughness:.9}),iron=new T.MeshStandardMaterial({color:0x393e43,metalness:.65,roughness:.55}),roof=new T.MeshStandardMaterial({color:0x354652,roughness:.8});
 const unit=new T.BoxGeometry(1,1,1);let count=0;
 function part(parent,name,x,y,z,w,h,d,mat,group,hp=150){const m=new T.Mesh(unit.clone(),mat);m.geometry.scale(w,h,d);const uv=m.geometry.attributes.uv;for(let i=0;i<uv.count;i++){const face=Math.floor(i/4);const u=face<2?d:w,v=face===2||face===3?d:h;uv.setXY(i,uv.getX(i)*u/2,uv.getY(i)*v/2);}uv.needsUpdate=true;m.position.set(x,y,z);m.name=name+"_"+count++;m.userData={townAsset:"world-town-defense",damageable:true,damage_hp:hp,damage_group:group};m.castShadow=true;m.receiveShadow=true;parent.add(m);return m;}
 function wall(x,z,len,side=false){const p=new T.Group();p.position.set(x,0,z);p.rotation.y=side?Math.PI/2:0;g.add(p);const k="town_wall:"+x+":"+z;part(p,"stone_outer_wall",0,2.4,0,len,4.8,1.25,stone,k,240);part(p,"stone_wall_coping",0,4.95,0,len,.35,1.55,stone,k,240);const tops=[];for(let u=-len/2+.75;u<len/2;u+=1.5){const m=part(p,"stone_wall_merlon",u,5.45,0,.75,.75,1.15,stone,k,240);tops.push(m);}const pieces=tops.map(m=>m.geometry.clone().translate(m.position.x,m.position.y,m.position.z));const merged=mergeGeometries(pieces,false);pieces.forEach(m=>m.dispose());if(merged){const cap=tops[0];cap.geometry.dispose();cap.geometry=merged;cap.position.set(0,0,0);for(const m of tops.slice(1)){p.remove(m);m.geometry.dispose();}}}
 // 6 m wall segments, with a 6 m navigable gate and river culverts.
 for(let x=-51;x<=51;x+=6)if(Math.abs(x)>3)wall(x,153,6);
 for(const x of [-54,54])for(let z=3;z<=147;z+=6){if(z===63){const k="river_arch:"+x;part(g,"stone_wall_river_lintel",x,4.7,z,1.25,1.1,6,stone,k,240);continue;}wall(x,z,6,true);}
 // Close the northern side except the castle access corridor.
 for(let x=-51;x<=51;x+=6)if(Math.abs(x)>=15)wall(x,0,6);
 function tower(x,z){const k="town_tower:"+x+":"+z;part(g,"stone_outer_wall_tower",x,3.6,z,4.6,7.2,4.6,stone,k,340);part(g,"stone_tower_cornice",x,7.25,z,5,.4,5,stone,k,340);const m=new T.Mesh(new T.ConeGeometry(3.6,3.1,8),roof);m.position.set(x,9,z);m.name="town_tower_roof_"+count++;m.userData={townAsset:"world-town-defense",damageable:true,damage_group:k,damage_hp:340};m.castShadow=true;g.add(m);}
 for(const x of [-54,54])for(const z of [0,39,87,123,153])tower(x,z);
 for(const x of [-5,5])tower(x,153);
 part(g,"stone_gate_lintel",0,5.55,153,6.2,1.1,2,stone,"town_gate_arch",300);
 for(const sign of [-1,1]){const p=new T.Group();p.name="town_gate_hinge_"+sign;p.position.set(sign*3,0,153);p.userData={interactive_door:true,hinge_pivot:true,dynamicCollision:true,door_sign:sign,worldTownGate:true};g.add(p);const k="town_gate_leaf:"+sign;const mid=-sign*1.5;part(p,"wood_town_gate_leaf",mid,2.25,0,2.96,4.5,.38,wood,k,180);for(const y of [.55,2.25,3.95])part(p,"metal_town_gate_band",mid,y,0,2.96,.15,.43,iron,k,180);}
 const mainGate=new T.Box3();castle.traverse(o=>{if(/^castle_gate_leaf(?:[._]\d+)?$/.test(o.name))mainGate.union(new T.Box3().setFromObject(o));});if(!mainGate.isEmpty()){const size=mainGate.getSize(new T.Vector3()),mid=mainGate.getCenter(new T.Vector3());if(size.x>=1&&size.x<=14&&size.y>=1&&size.y<=12){const x=mid.x-origin.x,z=mid.z-origin.z+.65,y=mainGate.min.y,half=size.x/2+.55,h=size.y+.8,k="main_gate_portal";for(const side of [-1,1]){part(g,"stone_gate_buttress",x+side*half,y+h/2,z,.85,h,1.45,stone,k,300);part(g,"stone_gate_pilaster_cap",x+side*half,y+h,z,1.1,.32,1.65,stone,k,300);}part(g,"stone_gate_lintel",x,y+h+.35,z,size.x+2,.7,1.55,stone,k,300);}}let meshCount=0;g.traverse(o=>{if(o.isMesh)meshCount++;});unit.dispose();audit.defenses={segments:g.children.filter(o=>o.isGroup&&!o.userData.worldTownGate).length,towers:12,gateLeaves:2,meshes:meshCount,entry:[0,.05,162]};
}
export function previewWorldDefense(id,castle){
 const def=WORLD_DEFENSE_OBJECTS.find(x=>x.id===id);if(!def)throw Error('Unknown defense '+id);
 const town=new T.Group(),audit={};
 composeWorldTownDefenses(town,new T.Vector3(),castle,audit);
 town.updateMatrixWorld(true);const found=[];town.traverse(o=>{if(o.isMesh&&String(o.userData.damage_group||'').startsWith(def.group))found.push(o);});
 const key=found[0]?.userData.damage_group;if(!key)throw Error('No matching defense '+id);
 const g=new T.Group();for(const o of found.filter(o=>o.userData.damage_group===key)){const mesh=new T.Mesh(o.geometry.clone(),o.material);mesh.applyMatrix4(o.matrixWorld);g.add(mesh);}
 const box=new T.Box3().setFromObject(g),center=box.getCenter(new T.Vector3());for(const o of g.children)o.position.sub(new T.Vector3(center.x,box.min.y,center.z));return g;
}
