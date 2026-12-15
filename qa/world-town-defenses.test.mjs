import test from 'node:test';
import assert from 'node:assert/strict';
import * as T from 'three';
import {composeWorldTownDefenses,WORLD_DEFENSE_OBJECTS,previewWorldDefense} from '../src/world-town-defenses.mjs';
function build(){
 const castle=new T.Group(),town=new T.Group(),audit={};
 const gate=new T.Mesh(new T.BoxGeometry(5,4,.4),new T.MeshStandardMaterial());
 gate.name='castle_gate_leaf';gate.position.y=2;castle.add(gate);castle.updateMatrixWorld(true);
 composeWorldTownDefenses(town,new T.Vector3(),castle,audit);town.updateMatrixWorld(true);
 return {castle,town,audit,defense:town.getObjectByName('world_town_defenses')};
}
function hit(defense,x,y,z,dx,dz,far=8){
 const meshes=[];defense.traverse(o=>{if(o.isMesh&&o.visible&&!o.userData.broken)meshes.push(o);});
 return new T.Raycaster(new T.Vector3(x,y,z),new T.Vector3(dx,0,dz),0,far).intersectObjects(meshes,false);
}
test('78 wall segments, twelve towers, paired gate and six reusable object types',()=>{
 const {audit,castle}=build();
 assert.equal(audit.defenses.segments,78);assert.equal(audit.defenses.towers,12);assert.equal(audit.defenses.gateLeaves,2);
 for(const d of WORLD_DEFENSE_OBJECTS){const g=previewWorldDefense(d.id,castle);assert.ok(g.children.length>0,d.id);}
});
test('closed gate blocks both lanes, open gate clears central pedestrian passage',()=>{
 const {defense}=build();
 for(const x of [-1.2,1.2])assert.ok(hit(defense,x,1,158,0,-1).length>0);
 for(const p of defense.children.filter(o=>o.userData.worldTownGate))p.rotation.y=p.userData.door_sign*Math.PI/2;
 defense.updateMatrixWorld(true);
 for(const x of [-1.2,0,1.2])assert.equal(hit(defense,x,1,158,0,-1).length,0);
 assert.ok(hit(defense,10,1,158,0,-1).length>0);
});
test('river grates block the crossing and destructible leaves retain separate groups',()=>{
 const {defense}=build();
 for(const x of [-59,59])assert.ok(hit(defense,x,1,63,x<0?1:-1,0).length>0);
 const leaves=defense.children.filter(o=>o.userData.worldTownGate);
 assert.equal(leaves.length,2);
 for(const p of leaves){const groups=new Set();p.traverse(n=>{if(n.isMesh)groups.add(n.userData.damage_group);});assert.equal(groups.size,1);}
 assert.notEqual(leaves[0].children[0].userData.damage_group,leaves[1].children[0].userData.damage_group);
});
