import {createTowerPlan} from './tower-structure.mjs';
import {renderSpiralStairBOM} from './building-structure.js';
export function renderTower(THREE,{plan=createTowerPlan(),mergeGeometries,stone,stairMaterial,createObject,includeBridges=true}={}){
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
 for(const w of l.walls)if(w.sill>0){const g=new THREE.BoxGeometry(2*w.radius*Math.tan(Math.PI/l.walls.length)+.025,w.sill,w.thickness);g.rotateY(Math.PI/2-w.angle);g.translate(w.radius*Math.cos(w.angle),w.baseY+w.sill/2,w.radius*Math.sin(w.angle));walls.push(g)}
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
 const wood=new THREE.MeshStandardMaterial({color:0x684a32,roughness:.86}),iron=new THREE.MeshStandardMaterial({color:0x45413d,metalness:.6,roughness:.5});
 for(const l of plan.levels)for(const o of l.openings){
 const frame=new THREE.Group();frame.name='tower_portal_'+l.level+'_'+o.kind;frame.position.set(plan.radius*Math.cos(o.angle),l.y+(o.sill??0),plan.radius*Math.sin(o.angle));frame.rotation.y=Math.PI/2-o.angle;root.add(frame);
 const box=(w,h,d,x,y,z,material)=>{const m=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),material);m.position.set(x,y,z);m.castShadow=true;m.receiveShadow=true;frame.add(m);return m};
 for(const side of [-1,1])box(.22,o.height,.85,side*(o.width/2+.11),o.height/2,0,mat);
 box(o.width+.44,.25,.85,0,o.height+.125,0,mat);
 if(o.kind==='window'){box(o.width+.55,.18,1.05,0,-.09,0,mat);for(const x of [-.3,0,.3])box(.045,o.height,.045,x,o.height/2,0,iron);}
 if(o.kind==='door'){
 const pivot=new THREE.Group();pivot.name='tower_door_hinge';pivot.position.x=-o.width/2;frame.add(pivot);
 const leaf=new THREE.Mesh(new THREE.BoxGeometry(o.width-.08,o.height-.08,.16),wood);leaf.position.set((o.width-.08)/2,(o.height-.08)/2,0);pivot.add(leaf);
 for(const y of [.65,2.1]){const bar=new THREE.Mesh(new THREE.BoxGeometry(o.width-.16,.09,.2),iron);bar.position.set(o.width/2,y,0);pivot.add(bar)}
 pivot.userData.door={open:false,angle:Math.PI/2};
 }
 }
 if(plan.lift){
 const l=plan.lift,platform=new THREE.Group();platform.name='tower_lift_platform';platform.position.set(l.x,0,l.z);root.add(platform);
 const deck=new THREE.Mesh(new THREE.BoxGeometry(l.width,.24,l.depth),wood);deck.position.y=-.12;platform.add(deck);
 for(const x of [-1,1]){const rail=new THREE.Mesh(new THREE.BoxGeometry(.1,1,l.depth),iron);rail.position.set(x*(l.width/2-.05),.5,0);platform.add(rail)}
 const rope=new THREE.Mesh(new THREE.CylinderGeometry(.035,.035,plan.roof.y,8),new THREE.MeshStandardMaterial({color:0x9b815a,roughness:1}));rope.position.set(l.x,plan.roof.y/2,l.z);rope.name='tower_lift_rope';root.add(rope);
 platform.userData.lift={stops:l.stops,currentFloor:1,shaft:l.shaft};
 }
 if(createObject){
 const place=(id,x,y,z,angle=0)=>{const m=createObject(id,{cellSize:1});m.position.set(x,y,z);m.rotation.y=angle;root.add(m);return m};
 for(const l of plan.levels)if(l.level>1){
 const rail=place('tower_opening_rail_001',0,l.y,0);
 rail.name='tower_floor_rail_'+l.level;
 // Two access directions are required by the stair flight.
 const angles=l.landing?.angles??[0];rail.rotation.y=-angles[0];
 }
 for(const l of plan.levels){
 const ids=l.level===plan.floors?['treasure_chest_001','cottage_chair_001']:l.level%2?['cottage_barrel_001','cottage_shelf_001']:['cottage_chair_001','cottage_shelf_001'];
 for(let i=0;i<ids.length;i++){
 const angle=i===0?2.35:5.5,r=plan.radius-1.5;
 const x=r*Math.cos(angle),z=r*Math.sin(angle);
 if(plan.lift&&Math.hypot(x-plan.lift.x,z-plan.lift.z)<2.5)continue;
 const obj=place(ids[i],x,l.y,z,Math.PI/2-angle);obj.name='tower_furniture_'+l.level+'_'+ids[i];
 }
 }
 if(plan.lift){
 const l=plan.lift;
 const platform=place(l.platformId,l.x,0,l.z);
 platform.name='tower_lift_platform';platform.userData.stops=l.stops;
 place(l.winchId,l.x,l.winchY,l.z);
 }
 for(const l of plan.levels)if(includeBridges&&l.bridge){
 const b=l.bridge,a=b.angle,r=plan.radius+b.length/2;
 place(b.catalogId,r*Math.cos(a),b.y,r*Math.sin(a),Math.PI/2-a);
 }
 }
 const brass=new THREE.MeshStandardMaterial({color:0x9b7540,metalness:.65,roughness:.5});
 const glow=new THREE.MeshStandardMaterial({color:0xffb45c,emissive:0xff8a32,emissiveIntensity:1.2});
 for(const l of plan.levels){
 const decor=new THREE.Group();decor.name='tower_decor_'+l.level;root.add(decor);
 for(const a of [.75,2.35,3.9,5.5]){
 const r=plan.radius-.85,x=r*Math.cos(a),z=r*Math.sin(a);
 const bracket=new THREE.Mesh(new THREE.BoxGeometry(.18,.65,.18),iron);bracket.position.set(x,l.y+2.2,z);decor.add(bracket);
 const lantern=new THREE.Mesh(new THREE.CylinderGeometry(.19,.14,.32,8),brass);lantern.position.set(x,l.y+2.65,z);decor.add(lantern);
 const flame=new THREE.Mesh(new THREE.SphereGeometry(.13,8,6),glow);flame.position.set(x,l.y+2.9,z);decor.add(flame);
 }
 }
 if(createObject){
 for(const l of plan.levels){
 const furniture=l.level===plan.floors?['treasure_chest_001','cottage_shelf_001']:l.level%2?['cottage_table_001','cottage_chair_001','cottage_barrel_001']:['cottage_shelf_001','cottage_barrel_001','cottage_barrel_001'];
 for(let i=0;i<furniture.length;i++){
 const a=[.85,2.25,5.35][i],r=plan.radius-1.6;
 const obj=createObject(furniture[i],{cellSize:1});obj.position.set(r*Math.cos(a),l.y,r*Math.sin(a));obj.rotation.y=Math.PI/2-a;obj.name='tower_furniture_'+l.level+'_'+i;root.add(obj);
 }
 }
 }
 root.userData.enemySpawns=plan.levels.flatMap(l=>Array.from({length:10},(_,i)=>{const angle=(i+.5)*Math.PI*2/10,r=plan.radius-2.8;return {id:'tower_guard_'+l.level+'_'+i,floor:l.level,x:r*Math.cos(angle),y:l.y,z:r*Math.sin(angle),role:l.level===plan.floors&&i===0?'boss':i%3===0?'ranged':'guard'}}).filter(p=>!plan.lift||Math.hypot(p.x-plan.lift.x,p.z-plan.lift.z)>2.2));
 root.userData.floorThemes=plan.levels.map(l=>({level:l.level,name:l.level===plan.floors?'ボスの間':l.level===1?'守衛詰所':l.level%2===0?'魔法研究室':'物資倉庫'}));
 root.userData.navigation={floors:plan.levels.map(l=>({level:l.level,y:l.y,outerRadius:l.deck.outerRadius,innerRadius:l.deck.innerRadius,liftOpening:l.deck.liftOpening,openings:l.openings,wallSegments:l.walls,landing:l.landing})),stair:plan.stair,lift:plan.lift,bridges:plan.levels.filter(l=>l.bridge).map(l=>l.bridge)};
 root.userData.navigationFloors=plan.levels.map(l=>({level:l.level,y:l.y,outerRadius:l.deck.outerRadius,innerRadius:l.deck.innerRadius,liftOpening:l.deck.liftOpening,landings:l.landing.angles.map(a=>({x:3.1*Math.cos(a),z:3.1*Math.sin(a),width:2.4,depth:2.2})),bridge:l.bridge}));
 root.userData.towerPlan=plan;return root;
}

export function renderTwinTower(THREE,{plan=createTowerPlan(),...options}={}){
 const root=new THREE.Group();root.name='twin_tower_complex';
 const a=plan.levels.find(l=>l.bridge)?.bridge;
 if(!a)throw Error('Twin tower requires a bridge');
 const levels=plan.levels.filter(l=>l.bridge).map(l=>l.level);
 const secondary=createTowerPlan({floors:plan.floors,radius:plan.radius,rise:plan.rise,bridgeFloors:levels,bridgeAngle:a.angle+Math.PI,lift:Boolean(plan.lift)});
 for(const l of secondary.levels)l.bridge=null;
 const main=renderTower(THREE,{...options,plan});
 const other=renderTower(THREE,{...options,plan:secondary});
 const distance=plan.radius+secondary.radius+a.length;
 other.position.set(distance*Math.cos(a.angle),0,distance*Math.sin(a.angle));
 root.add(main,other);root.userData.towerComplex={distance,bridgeFloors:levels};
 return root;
}

export function renderTwinTower(THREE,{floors=5,radius=9,rise=4.8,...options}={}){
 const root=new THREE.Group();root.name='twin_tower_complex';
 const bridgeFloors=[2,4].filter(n=>n<=floors);
 const main=renderTower(THREE,{...options,plan:createTowerPlan({floors,radius,rise,bridgeFloors,bridgeAngle:0})});
 const secondaryPlan=createTowerPlan({floors,radius,rise,bridgeFloors,bridgeAngle:Math.PI});
 for(const l of secondaryPlan.levels)l.bridge=null;
 const secondary=renderTower(THREE,{...options,plan:secondaryPlan});
 secondary.position.x=radius*2+12;
 root.add(main,secondary);
 root.userData.enemySpawns=[main,secondary].flatMap((t,i)=>t.userData.enemySpawns.map(p=>({...p,id:i+'_'+p.id,x:p.x+t.position.x})));
 return root;
}

export function renderTwinTower(THREE,options={}){
 const root=new THREE.Group();root.name='twin_tower';
 const mainPlan=createTowerPlan({bridgeAngle:0});
 const sidePlan=createTowerPlan({bridgeAngle:Math.PI,radius:8});
 const main=renderTower(THREE,{...options,plan:mainPlan});
 const side=renderTower(THREE,{...options,plan:sidePlan,includeBridges:false});
 side.position.x=mainPlan.radius+12+sidePlan.radius;
 root.add(main,side);
 root.userData.enemySpawns=[...(main.userData.enemySpawns??[]),...(side.userData.enemySpawns??[]).map(p=>({...p,id:'side_'+p.id,x:p.x+side.position.x}))];
 return root;
}
