import {createTowerPlan} from './tower-structure.mjs';
import {renderSpiralStairBOM} from './building-structure.js';
export function renderTower(THREE,{plan=createTowerPlan(),mergeGeometries,stone,stairMaterial}={}){
 const root=new THREE.Group();root.name='circular_tower';
 const mat=stone??new THREE.MeshStandardMaterial({color:0x89857c,roughness:.9});
 const attach=(parent,geos,name)=>{
 const merged=mergeGeometries?.(geos,false);
 if(merged){geos.forEach(g=>g.dispose());geos=[merged]}
 for(const g of geos){const m=new THREE.Mesh(g,mat);m.name=name;m.castShadow=true;m.receiveShadow=true;parent.add(m)}
 };
 for(const l of plan.levels){
 const group=new THREE.Group();group.name='tower_floor_'+l.level;root.add(group);
 const walls=l.walls.filter(w=>w.height>0).map(w=>{const g=new THREE.BoxGeometry(2*w.radius*Math.tan(Math.PI/l.walls.length)+.025,w.height,w.thickness);g.rotateY(Math.PI/2-w.angle);g.translate(w.radius*Math.cos(w.angle),w.y+w.height/2,w.radius*Math.sin(w.angle));return g});
 attach(group,walls,'tower_wall');
 const d=l.deck,shape=new THREE.Shape();shape.absarc(0,0,d.outerRadius,0,Math.PI*2,false);
 if(d.innerRadius){const h=new THREE.Path();h.absarc(0,0,d.innerRadius,0,Math.PI*2,true);shape.holes.push(h)}
 if(d.liftOpening){const o=d.liftOpening,h=new THREE.Path(),x=o.x-o.width/2,z=-o.z-o.depth/2;h.moveTo(x,z);h.lineTo(x,z+o.depth);h.lineTo(x+o.width,z+o.depth);h.lineTo(x+o.width,z);h.closePath();shape.holes.push(h)}
 const g=new THREE.ExtrudeGeometry(shape,{depth:d.thickness,bevelEnabled:false,curveSegments:48});g.rotateX(Math.PI/2);g.translate(0,l.y,0);attach(group,[g],'tower_deck');
 }
 renderSpiralStairBOM(THREE,root,{stair:plan.stair,cellSize:1},{mergeGeometries,material:stairMaterial??mat});
 const roof=new THREE.Mesh(new THREE.ConeGeometry(plan.roof.radius,4.2,64),new THREE.MeshStandardMaterial({color:0x39444d,roughness:.88}));roof.position.y=plan.roof.y+2.1;roof.name='tower_conical_roof';roof.castShadow=true;root.add(roof);
 const cap=new THREE.Mesh(new THREE.CylinderGeometry(plan.roof.radius,plan.roof.radius,.35,64),mat);cap.position.y=plan.roof.y-.175;cap.name='tower_roof_cornice';root.add(cap);
 for(const l of plan.levels){
 for(const angle of new Set(l.landing?.angles??[])){
 const g=new THREE.BoxGeometry(2.2,.22,2.4);g.rotateY(Math.PI/2-angle);g.translate(3.1*Math.cos(angle),l.y-.11,3.1*Math.sin(angle));attach(root,[g],'tower_landing_'+l.level);
 }
 }
 root.userData.towerPlan=plan;return root;
}
