/** Pure, reusable architectural BOM for all three occupied castle floors.
 * Coordinates are local metres. A wall is made from ordinary solid modules;
 * each doorway is a genuine gap rather than a transparent decal.
 */
const ROOM_NAMES_1=['衛兵詰所','武器庫','食堂','厨房','食糧庫','執務室','来客待合室','兵舎','訓練室','警備室','医務室','書庫'];
const ROOM_NAMES_2=['兵舎','武器庫','軍議室','書庫','医務室','食堂','備蓄室','訓練室','警備室','客室'];
const ROOM_NAMES_3=['王族の居室','貴賓室','宝物庫','衣装室','宮廷書庫','侍従室','礼拝室','貴族客室'];

export function createCastleUpperRoomPlan(structure){
 if(structure?.id!=='castle_001')return [];
 const {width,depth}=structure.floors[0].footprint;
 const sx=width/220,sz=depth/220;
 const xs=[[-102,-58],[-48,-8],[8,48],[58,102]].map(([a,b])=>[a*sx,b*sx]);
 const zs=[[-102,-58],[-48,-8],[8,48],[58,102]].map(([a,b])=>[a*sz,b*sz]);
 const stair=structure.stair.stair,human=structure.cellSize<=1.05;
 const results=[];

 for(const floor of structure.floors){
  const y=floor.baseY,wallHeight=floor.index===1?Math.min(9.6,floor.height*.80):Math.min(7.3,floor.height*.65);
  const wallThickness=.38,doorHeight=human?2.25:3.5,doorWidth=human?1.65:3.8;
  const rooms=[],parts=[],uniqueWalls=new Set();
  const add=(name,material,w,h,d,x,cy,z,shape='box')=>{
   if(w<=0||h<=0||d<=0)return;
   if(human){const isColumn=/column|architrave/.test(name);if(isColumn){const max=floor.height-.18,low=Math.max(y,cy-h/2);if(low>=y+max)return;h=Math.min(h,y+max-low);cy=low+h/2;}if(/banner|tapestry|heraldic|candle_holder|candle_flame/.test(name)){h=Math.min(h,2.5);cy=Math.min(cy,y+floor.height-h/2-.18);} }
   parts.push({name,material,width:w,height:h,depth:d,x,y:cy,z,shape});
  };
  const column=(x,z,h=6.3,royal=false,diameter=1.5)=>{
   if(human){h=floor.height-.55;diameter=Math.min(diameter,diameter>=4?1.35:.85)}const finish=royal?'marble':'stone',base=diameter*1.24;
   add('round_column_shaft',finish,diameter,h,diameter,x,y+h/2,z,'cylinder');
   add('round_column_base',finish,base,.70,base,x,y+.35,z,'cylinder');
   add('round_column_capital',royal?'gold':finish,base,.68,base,x,y+h+.18,z,'cylinder');
   if(diameter>=4||(human&&diameter>=1.3)){
    // A monumental circular shaft with real longitudinal fluting, not a
    // rectangular beam disguised as a column. All pieces batch per material.
    for(let i=0;i<16;i++){
     const theta=2*Math.PI*i/16,r=diameter*.465;
     add('grand_column_flute',finish,human?.095:.30,h*.92,human?.095:.30,
      x+Math.cos(theta)*r,y+h*.52,z+Math.sin(theta)*r,'cylinder');
    }
    for(const lift of [1.0,h-.45])add('grand_column_gold_band','gold',diameter*1.05,.24,diameter*1.05,x,y+lift,z,'cylinder');
   }
  };
  const wall=(axis,min,max,fixed,door=false,gapWidth=doorWidth)=>{
   const key=[axis,min.toFixed(3),max.toFixed(3),fixed.toFixed(3)].join(':');
   if(uniqueWalls.has(key))return;
   uniqueWalls.add(key);
   const length=max-min,center=(max+min)/2;
   const solid=(a,b,cy,hh)=>{
    if(b-a<.08)return;
    if(axis==='x')add('room_stone_wall','plaster',b-a,hh,wallThickness,(a+b)/2,cy,fixed);
    else add('room_stone_wall','plaster',wallThickness,hh,b-a,fixed,cy,(a+b)/2);
   };
   if(!door){solid(min,max,y+wallHeight/2,wallHeight);return}
   const gap=Math.min(gapWidth,length*.30),left=center-gap/2,right=center+gap/2;
   solid(min,left,y+wallHeight/2,wallHeight);
   solid(right,max,y+wallHeight/2,wallHeight);
   solid(left,right,y+doorHeight+(wallHeight-doorHeight)/2,wallHeight-doorHeight);
   if(axis==='x'){
    for(const x of [left,right])add('door_jamb','timber',.24,doorHeight,.48,x,y+doorHeight/2,fixed);
    add('door_lintel','gold',gap+.6,.22,.6,center,y+doorHeight+.12,fixed);
   }else{
    for(const z of [left,right])add('door_jamb','timber',.48,doorHeight,.24,fixed,y+doorHeight/2,z);
    add('door_lintel','gold',.6,.22,gap+.6,fixed,y+doorHeight+.12,center);
   }
  };
  const furniture=(room)=>{
   const {minX,maxX,minZ,maxZ}=room.bounds;
   const cx=(minX+maxX)/2,cz=(minZ+maxZ)/2,
    halfW=(maxX-minX)/2,halfD=(maxZ-minZ)/2;
   const types=room.kind;const furnish=(anchorX,anchorZ,scale,fn)=>{const first=parts.length;fn();if(human)for(const p of parts.slice(first)){p.x=anchorX+(p.x-anchorX)*scale;p.z=anchorZ+(p.z-anchorZ)*scale;p.y=y+(p.y-y)*scale;p.width*=scale;p.height*=scale;p.depth*=scale}};
   const shelf=(x,z)=>furnish(x,z,.66,()=>{
    for(const level of [0,1,2])add('cabinet_shelf','timber',3.9,.19,.82,x,y+(.58+level*.92),z);
    for(const edge of [-1,1])add('cabinet_post','wood',.20,3.2,.82,x+edge*1.85,y+1.65,z);
    add('cabinet_cornice','wood',4.05,.16,.94,x,y+3.22,z);add('cabinet_back','timber',3.7,3.02,.09,x,y+1.62,z-.40);for(const side of [-1,1])add('cabinet_gilt_frame','gold',.065,3.15,.10,x+side*1.86,y+1.65,z+.45);for(let level=0;level<3;level++)for(let k=0;k<13;k++){const hh=.36+(k%5)*.055,xx=x+(k-6)*.255,yy=y+.70+level*.92+hh/2;add('stored_book',k%3===0?'royalVelvet':k%3===1?'textile':'wood',.19,hh,.48,xx,yy,z+.08);add('book_gilt_spine','gold',.18,.025,.025,xx,yy+hh*.28,z+.33)}
   });
   const bed=(x,z)=>furnish(x,z,.44,()=>{
    add('regal_bed_frame','timber',3.4,.5,5.3,x,y+.45,z);
    add('regal_mattress','linen',3.08,.28,4.92,x,y+.82,z);
    add('bed_cover','royalVelvet',3.13,.11,2.5,x,y+1.03,z+.76);
    add('bed_headboard','timber',3.5,2.0,.30,x,y+1.25,z-2.55);add('bed_headboard_upholstery','royalVelvet',2.84,1.36,.14,x,y+1.48,z-2.34);for(const side of [-1,1]){add('bed_turn_post','wood',.22,2.25,.22,x+side*1.55,y+1.15,z-2.43,'cylinder');add('bed_gilt_finial','gold',.30,.30,.30,x+side*1.55,y+2.38,z-2.43,'sphere');add('bed_pillow','linen',1.28,.23,.82,x+side*.74,y+1.10,z-1.69,'sphere');add('bed_cover_border','gold',.07,.035,2.45,x+side*1.48,y+1.10,z+.76)}add('bed_footboard','wood',3.4,.62,.20,x,y+.69,z+2.55);
   });
   const table=(x,z)=>furnish(x,z,.61,()=>{
    add('carved_table_top','wood',4.2,.26,2.4,x,y+1.30,z);
    for(const dx of [-1.6,1.6])for(const dz of [-.85,.85])
     add('table_support','timber',.22,1.24,.22,x+dx,y+.63,z+dz);
    for(const side of [-1,1]){add('table_apron','timber',3.9,.22,.12,x,y+1.08,z+side*1.06);add('table_gilt_edge','gold',4.0,.045,.07,x,y+1.40,z+side*1.14)}for(const dx of [-1.6,1.6])for(const dz of [-.85,.85]){add('table_turned_leg','wood',.31,.76,.31,x+dx,y+.62,z+dz,'cylinder');add('table_foot','gold',.31,.13,.31,x+dx,y+.095,z+dz,'cylinder')}for(const dx of [-.42,0,.42]){add('candle_base','gold',.28,.10,.28,x+dx,y+1.47,z,'cylinder');add('candle_stem','linen',.09,.38,.09,x+dx,y+1.70,z,'cylinder');add('candle_flame','glow',.08,.14,.08,x+dx,y+1.95,z,'sphere')}
   });
   // Each chamber has an entrance aisle along its central axis, with its
   // usable furniture set back from the doorway.
   for(const side of [-1,1]){
    add('wall_tapestry',floor.index===3?'royalVelvet':'textile',2.8,3.1,.10,
     cx+side*halfW*.63,y+3.9,minZ+.32);
    add('wall_tapestry_hem','gold',2.9,.16,.12,cx+side*halfW*.63,y+5.5,minZ+.38);
   }
   for(const x of [cx-halfW*.64,cx+halfW*.64]){
    if(['兵舎','客室','王族の居室','貴賓室','貴族客室','医務室','衛兵詰所'].includes(types))bed(x,cz-halfD*.28);
    else if(['書庫','宮廷書庫','武器庫','備蓄室','食糧庫','厨房','衣装室','宝物庫'].includes(types))shelf(x,cz-halfD*.48);
    else table(x,cz-halfD*.30);
   }
   if(['軍議室','食堂','礼拝室','侍従室','来客待合室','執務室'].includes(types))table(cx,cz+halfD*.12);
   if(['武器庫','警備室','訓練室'].includes(types))for(const x of [cx-halfW*.58,cx+halfW*.58]){
    add('armory_rack','metal',.25,3.2,3.4,x,y+1.75,cz+halfD*.24);
    add('armory_rack_back','timber',.18,human?1.55:3.05,3.20,x,y+(human?.84:1.65),cz+halfD*.24);for(let j=0;j<5;j++){const z=cz+halfD*.24+(j-2)*.48,scale=human?1:1.65,base=y+.14,blade=scale*(.64+j%3*.075),guardY=base+blade+.12*scale;add('armory_sword_blade','metal',.032*scale,blade,.085*scale,x+.20,base+blade*.5+.09*scale,z);add('armory_sword_point','metal',.025*scale,.12*scale,.085*scale,x+.20,base+.05*scale,z,'cone');add('armory_sword_fuller','wood',.008*scale,blade*.78,.013*scale,x+.223,base+blade*.53+.09*scale,z);add('armory_sword_crossguard','gold',.075*scale,.047*scale,.27*scale,x+.20,guardY,z);add('armory_sword_grip','timber',.057*scale,.18*scale,.057*scale,x+.20,guardY+.115*scale,z,'cylinder');add('armory_sword_pommel','gold',.088*scale,.09*scale,.088*scale,x+.20,guardY+.235*scale,z,'sphere');for(let k=0;k<3;k++)add('armory_sword_grip_ring','gold',.064*scale,.012*scale,.064*scale,x+.20,guardY+(.065+k*.055)*scale,z,'cylinder')}add('armory_spear','wood',.035,human?1.8:3.45,.035,x+.43,y+(human?.98:1.84),cz+halfD*.24+1.45,'cylinder');add('armory_spear_head','metal',.08,.21,.08,x+.43,y+(human?1.96:3.65),cz+halfD*.24+1.45,'cone');
   }
   if(['王族の居室','貴賓室','宝物庫'].includes(types)){
    add('chamber_rug','royalVelvet',Math.min(8,halfW*1.2),.065,Math.min(10,halfD*.95),cx,y+.16,cz);
    for(const side of [-1,1])add('rug_golden_border','gold',.13,.07,Math.min(10,halfD*.95),
     cx+side*Math.min(4,halfW*.6),y+.22,cz);
   }
   add('wall_candle_holder','gold',.28,.9,.25,cx,y+3,minZ+.54);
   add('wall_candle_flame','glow',.21,.40,.22,cx,y+3.68,minZ+.59);
  };

  let number=0;
  // Ground-floor chambers are smaller and more numerous than the royal suites.
  // Each 22m bay is usable, while the entrance hall remains open and clear.
  const zBays=floor.index===1?zs.flatMap(([lo,hi])=>[[lo,(lo+hi)/2],[(lo+hi)/2,hi]]):zs;
  for(let zi=0;zi<zBays.length;zi++)for(let xi=0;xi<xs.length;xi++){
   const [xMin,xMax]=xs[xi], [minZ,maxZ]=zBays[zi];
   const midpoint=(xMin+xMax)/2;
   for(let half=0;half<2;half++){
    const minX=half===0?xMin:midpoint,maxX=half===0?midpoint:xMax;
    const nearestX=Math.max(minX,Math.min(maxX,stair.x));
    const nearestZ=Math.max(minZ,Math.min(maxZ,stair.z));
    const nearStair=Math.hypot(nearestX-stair.x,nearestZ-stair.z)<stair.outerRadius+5.3;
    const centralHall=floor.index!==2&&minX<56*sx&&maxX>-56*sx&&minZ<56*sz&&maxZ>-56*sz;
    if(nearStair||centralHall)continue;
    const roomNames=floor.index===1?ROOM_NAMES_1:floor.index===2?ROOM_NAMES_2:ROOM_NAMES_3;
    const kind=roomNames[number%roomNames.length];
    const room={id:'castle-'+floor.index+'f-room-'+(++number),floor:floor.index,label:kind,kind,
     bounds:{minX,maxX,minZ,maxZ},door:{side:minZ<0?'south':'north',width:doorWidth}};
    rooms.push(room);
    const entranceNorth=room.door.side==='north';
    // Adjacent ground-floor chambers connect to each other through real
    // door openings; upper storeys retain their existing single entrance.
    wall('x',minX,maxX,minZ,floor.index===1||entranceNorth);
    wall('x',minX,maxX,maxZ,floor.index===1||!entranceNorth);
    wall('z',minZ,maxZ,minX);
    wall('z',minZ,maxZ,maxX);
    furniture(room);
   }
  }

  if(floor.index===1){
   // Ground-level reception hall remains open from the south entrance to
   // the spiral stair landing. Side chambers have real walls and open doors.
   const hallX=55*sx,hallZ=55*sz;
   rooms.push({id:'castle-1f-great-hall',floor:1,label:'城の大広間',kind:'greatHall',
    bounds:{minX:-hallX,maxX:hallX,minZ:-hallZ,maxZ:hallZ},door:{side:'south',width:10}});
   add('entrance_red_carpet','textile',8,.075,hallZ*1.65,0,y+.16,hallZ*.10);
   for(const side of [-1,1]){
    add('carpet_gilded_edge','gold',.20,.08,hallZ*1.65,side*4.0,y+.21,hallZ*.10);
    for(const z of [-36,-18,0,18,36]){
     if(Math.hypot(side*24*sx-stair.x,z*sz-stair.z)<stair.outerRadius+8.5)continue;
     column(side*24*sx,z*sz,11.2,false,6.4);
     add('reception_lantern','glow',.75,1.10,.75,side*24*sx,y+8.3,z*sz);
    }
    for(const z of [-30,0,30]){
     const x=side*36*sx;
     add('guard_station_desk','wood',human?2.1:5.5,human?.76:1.45,human?.85:2.2,x,y+(human?.42:.80),z*sz);
     add('guard_station_rack','metal',.50,human?1.9:3.0,human?1.4:3.0,x+side*(human?1.6:3.4),y+(human?1:1.65),z*sz);
    }
   }
   for(const z of [-36,-18,0,18,36]){
    // Stone entablatures visually tie the paired giants into a hall arcade.
    if(Math.hypot(24*sx-stair.x,z*sz-stair.z)<stair.outerRadius+8.5)continue;
    add('great_hall_architrave','stone',48*sx,1.0,2.0,0,y+11.65,z*sz);
   }
   add('castle_entry_crest','gold',4.5,.13,4.5,0,y+.13,0);
   for(const z of [-hallZ+.3,hallZ-.3])for(const x of [-35,-17,17,35]){
    add('entrance_hall_banner','textile',3.0,5.1,.12,x*sx,y+4.6,z);
    add('entrance_hall_banner_trim','gold',3.15,.18,.15,x*sx,y+7.0,z);
   }
  }else if(floor.index===2){
   // The north/south and east/west open corridors join all wings to the
   // spiral atrium. Decorative floor strips visibly distinguish the route.
   for(const x of [-53,-3,53])add('hallway_runner','textile',2.0,.055,depth*.78,x*sx,y+.15,0);
   for(const z of [-53,-3,53])add('hallway_runner','textile',width*.78,.055,2.0,0,y+.15,z*sz);
   for(const [x,z] of [[-55,-55],[-55,55],[55,-55],[55,55]])column(x*sx,z*sz,6.8);
  }else{
   // A grand open audience hall, four working archways and a raised royal
   // dais. The throne faces the long carpeted approach from the south.
   const hallX=55*sx,hallZ=55*sz;
   const frontDoor=10;
   for(const z of [-hallZ,hallZ])wall('x',-hallX,hallX,z,true,frontDoor);
   for(const x of [-hallX,hallX])wall('z',-hallZ,hallZ,x,true,7);
   rooms.push({id:'castle-3f-royal-audience',floor:3,label:'王の謁見の間',kind:'royalAudience',
    bounds:{minX:-hallX,maxX:hallX,minZ:-hallZ,maxZ:hallZ},
    door:{side:'south',width:frontDoor}});
   const aisle=Math.min(10,hallX*.2),carpetLength=hallZ*1.75;
   add('royal_audience_carpet','royalVelvet',aisle,.075,carpetLength,0,y+.17,0);
   for(const x of [-aisle/2+.16,aisle/2-.16])add('royal_carpet_border','gold',.22,.080,carpetLength,x,y+.22,0);
   for(let step=-5;step<=5;step++)add('royal_carpet_crest','gold',4.2,.085,.30,0,y+.23,step*7.5*sz);
   const throneZ=-hallZ+12*sz;const throneStart=parts.length;
   add('royal_dais_lower','marble',22,.55,13,0,y+.38,throneZ);
   add('royal_dais_upper','marble',15,.50,8.5,0,y+.88,throneZ-1.2);
   for(const z of [throneZ+6.6,throneZ+7.4])add('dais_approach_step','marble',15,.27,.74,0,y+.3,z);
   add('grand_throne_seat','gold',5.0,1.0,3.5,0,y+1.66,throneZ-1.5);
   add('grand_throne_back','gold',5.6,6.8,.55,0,y+4.3,throneZ-3.20);
   add('throne_back_velvet','royalVelvet',4.3,5.65,.22,0,y+4.0,throneZ-2.81);
   for(const x of [-2.5,2.5]){
    add('throne_armrest','gold',.70,1.65,3.7,x,y+2.36,throneZ-1.5);
    add('throne_lion_head','gold',.78,.82,.79,x,y+3.0,throneZ+.30,'sphere');
   }
   add('royal_crown_ornament','gold',3.4,1.35,1.2,0,y+8.0,throneZ-3.22,'cone');
   if(human)for(const p of parts.slice(throneStart)){p.x*=.45;p.z=throneZ+(p.z-throneZ)*.45;p.y=y+(p.y-y)*.45;p.width*=.45;p.height*=.45;p.depth*=.45;}
   for(const x of [-41,-27,27,41])for(const z of [-37,-13,13,37]){
    if(Math.hypot(x*sx-stair.x,z*sz-stair.z)<stair.outerRadius+5)continue;
    column(x*sx,z*sz,7.25,true);
   }
   for(const z of [-29,0,29]){
    const k=human?.36:1, ceiling=y+floor.height,cy=ceiling-(human?.78:5.0),cz=z*sz,r=2.7*k,stem=ceiling-cy;
    add('crystal_chandelier_stem','gold',.22*k,stem,.22*k,0,cy+stem/2,cz,'cylinder');
    add('crystal_chandelier_ring','gold',6*k,.15*k,6*k,0,cy,cz,'torus');
    add('chandelier_upper_ring','gold',3.5*k,.10*k,3.5*k,0,cy+.7*k,cz,'torus');
    add('chandelier_central_finial','gold',.48*k,.46*k,.48*k,0,cy-.24*k,cz,'cone');
    for(let index=0;index<8;index++){
     const a=index*Math.PI/4,x=Math.cos(a)*r,zz=cz+Math.sin(a)*r;
     add('chandelier_candle_cup','gold',.48*k,.14*k,.48*k,x,cy+.12*k,zz,'cylinder');
     add('chandelier_candle','plaster',.19*k,.53*k,.19*k,x,cy+.39*k,zz,'cylinder');
     add('chandelier_flame','glow',.15*k,.26*k,.15*k,x,cy+.76*k,zz,'sphere');
     add('chandelier_crystal','glow',.30*k,.76*k,.30*k,x,cy-.43*k,zz,'crystal');
     const b=a+Math.PI/8;
     add('chandelier_prism','glow',.18*k,.40*k,.18*k,Math.cos(b)*r,cy-.27*k,cz+Math.sin(b)*r,'crystal');
    }
   }
   for(const x of [-46,-34,-22,22,34,46]){
    add('royal_banner','royalVelvet',4.2,6.2,.12,x*sx,y+wallHeight-2.9,-hallZ+.52);
    add('royal_banner_filigree','gold',4.4,.21,.15,x*sx,y+wallHeight+.10,-hallZ+.59);
   }
   for(const x of [-20,20]){
    add('heraldic_shield','gold',3.1,4.4,.35,x*sx,y+4.3,hallZ-.30);
    add('heraldic_center','royalVelvet',2.3,3.3,.42,x*sx,y+4.2,hallZ-.25);
   }
  }
  results.push({floor:floor.index,rooms,parts,corridorWidth:6*Math.min(sx,sz),
   stairAtrium:{x:stair.x,z:stair.z,radius:stair.outerRadius+5.3}});
 }
 return results;
}
