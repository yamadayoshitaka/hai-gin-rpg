import {createSpiralStairPlan} from './spiral-staircase.js';
export function createTowerPlan({floors=5,radius=9,rise=4.8,bridgeFloors=[2,4],bridgeAngle=0,lift=true}={}){
 if(!Number.isInteger(floors)||floors<2||floors>12||radius<(lift?7.5:6)||rise<3.6)throw Error('Invalid tower dimensions');
 const stair=createSpiralStairPlan({innerRadius:.8,outerRadius:3.2,steps:Math.ceil(rise/.16),rise,turns:.9},{floors});
 const liftX=-radius+2.2;
 const levels=Array.from({length:floors},(_,i)=>{
 const level=i+1,y=i*rise,bridge=bridgeFloors.includes(level);
 const openings=[...(i===0?[{kind:'door',angle:Math.PI,width:2.4,height:3}]:[]),...(bridge?[{kind:'bridge',angle:bridgeAngle,width:4,height:3.3}]:[])];
 for(const angle of [Math.PI/2,Math.PI*1.5])openings.push({kind:'window',angle,width:1.25,height:2.1,sill:1.25});
 const walls=Array.from({length:64},(_,j)=>{const angle=(j+.5)*Math.PI/32;const opening=openings.find(o=>Math.abs(Math.atan2(Math.sin(angle-o.angle),Math.cos(angle-o.angle)))<Math.asin(o.width/(2*radius)));return {angle,y:y+(opening?.height??0)+(opening?.sill??0),height:rise-(opening?.height??0)-(opening?.sill??0),radius,thickness:.65,sill:opening?.sill??0,baseY:y};});
 return {level,y,walls,openings,deck:{outerRadius:radius-.3,innerRadius:i===0?0:3.6,thickness:.35,liftOpening:lift&&i>0?{x:liftX,z:0,width:2.8,depth:2.8}:null},landing:{catalogId:'tower_stair_landing_001',radius:3.1,angles:[stair.bottom.angle,stair.top.angle]},bridge:bridge?{angle:bridgeAngle,width:4,length:12,y,catalogId:'tower_skybridge_roofed_001'}:null};
 });
 return {lift:lift?{kind:'medieval_platform',x:liftX,z:0,platformId:'tower_lift_platform_001',winchId:'tower_lift_winch_001',winchY:floors*rise,width:2.4,depth:2.4,stops:levels.map(l=>({level:l.level,y:l.y})),shaft:{width:2.8,depth:2.8},requiresFloorOpenings:true}:null,kind:'circular_tower',radius,rise,floors,levels,stair,roof:{y:floors*rise,radius:radius+.5},materials:{wall:'stone',floor:'stone',roof:'roof'}};
}
