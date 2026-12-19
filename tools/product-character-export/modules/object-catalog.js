import {renderTwinTower} from './tower-renderer.mjs';
import * as THREE from 'three';
import {makeTreeAsset,makeFenceAsset} from './shared-stage-assets.js?v=arena755';
import {tuneWorldQualityMaterial} from './world-quality-pbr.js';
import {BATTLE_BRIDGE_WIDTH_CELLS,BATTLE_BRIDGE_HALF_WIDTH_CELLS} from './battle-wide-bridge-clearance.js';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {createCatalogBuildingStructure,renderCatalogBuildingStructure,renderSpiralStairBOM} from './building-structure.js?v=7.9.8';
import {createSpiralStairPlan} from './spiral-staircase.js';
import {roofAccessPlan} from './building-floor-navigation.js?v=7.7.3';


const _cottageTextureCache=new Map();
function propBox(w,h,d){const r=Math.min(.025,Math.min(w,h,d)*.13);return r>.004?new RoundedBoxGeometry(w,h,d,2,r):new THREE.BoxGeometry(w,h,d)}
function cottageSurface(type){
 if(_cottageTextureCache.has(type))return _cottageTextureCache.get(type);
 const N=1024,paint=document.createElement('canvas'),height=document.createElement('canvas');
 paint.width=paint.height=height.width=height.height=N;
 const ctx=paint.getContext('2d'),hc=height.getContext('2d');
 let seed=type==='stone'?19:type==='roof'?71:113;
 const rnd=()=>{seed=(1664525*seed+1013904223)>>>0;return seed/4294967296};
 const rgb=(r,g,b)=>'rgb('+[r,g,b].map(v=>Math.max(0,Math.min(255,Math.round(v)))).join(',')+')';
 ctx.fillStyle=type==='wood'?'#795438':type==='roof'?'#39444d':'#77786f';ctx.fillRect(0,0,N,N);
 hc.fillStyle='#555';hc.fillRect(0,0,N,N);
 if(type==='wood'){
  for(let i=0;i<2700;i++){
   const y=rnd()*N,drift=(rnd()-.5)*23;
   ctx.strokeStyle=rnd()>.5?'rgba(31,16,9,.20)':'rgba(250,206,145,.16)';
   ctx.lineWidth=.4+rnd()*2.8;ctx.beginPath();ctx.moveTo(0,y);
   ctx.bezierCurveTo(N*.25,y+drift,N*.7,y-drift,N,y+drift*.4);ctx.stroke();
   hc.strokeStyle=rnd()>.5?'#777':'#999';hc.lineWidth=.6+rnd()*2;
   hc.beginPath();hc.moveTo(0,y);hc.bezierCurveTo(N*.3,y+drift,N*.6,y-drift,N,y+drift*.4);hc.stroke();
  }
  for(let i=0;i<65;i++){
   const x=rnd()*N,y=rnd()*N,rx=3+rnd()*16;
   ctx.strokeStyle='rgba(35,19,11,.55)';ctx.lineWidth=1.5+rnd()*2;
   for(let k=0;k<3;k++){ctx.beginPath();ctx.ellipse(x,y,rx+k*4,2+k*2,0,0,Math.PI*2);ctx.stroke()}
   hc.fillStyle='#393939';hc.beginPath();hc.ellipse(x,y,rx,3,0,0,Math.PI*2);hc.fill();
  }
 }else{
  const rows=type==='roof'?24:15,cols=type==='roof'?18:13,w=N/cols,h=N/rows;
  for(let row=0;row<rows;row++)for(let col=-1;col<cols;col++){
   const x=(col+(row%2)*.5)*w,y=row*h,variation=(rnd()-.5)*66;
   const base=type==='roof'?[66,77,87]:[143,138,124];
   ctx.fillStyle=rgb(...base.map(v=>v+variation));ctx.fillRect(x+2,y+2,w-4,h-4);
   ctx.fillStyle='rgba(238,227,202,.18)';ctx.fillRect(x+4,y+3,w-8,3);
   ctx.fillStyle='rgba(19,25,26,.32)';ctx.fillRect(x+3,y+h-7,w-6,4);
   hc.fillStyle=rgb(145+variation,145+variation,145+variation);hc.fillRect(x+3,y+3,w-6,h-6);
   hc.strokeStyle='#333';hc.lineWidth=3;hc.strokeRect(x+2,y+2,w-4,h-4);
   for(let i=0;i<100;i++){
    const px=x+3+rnd()*(w-6),py=y+3+rnd()*(h-6),rad=.6+rnd()*3;
    ctx.fillStyle=rnd()>.55?'rgba(245,235,206,.23)':'rgba(22,29,28,.22)';
    ctx.fillRect(px,py,rad*2,rad);
    hc.fillStyle=rnd()>.5?'#aaa':'#666';hc.fillRect(px,py,rad,rad);
   }
   if(rnd()>.56){
    ctx.fillStyle=type==='roof'?'rgba(82,110,35,.42)':'rgba(56,92,40,.36)';
    for(let j=0;j<14;j++){const px=x+rnd()*w,py=y+rnd()*h;ctx.beginPath();ctx.arc(px,py,1+rnd()*4,0,Math.PI*2);ctx.fill()}
   }
   if(rnd()>.78){
    ctx.strokeStyle='rgba(28,27,24,.35)';ctx.lineWidth=1+rnd()*1.5;
    ctx.beginPath();ctx.moveTo(x+w*rnd(),y+3);ctx.lineTo(x+w*rnd(),y+h*.7);ctx.stroke();
   }
  }
 }
 const hdata=hc.getImageData(0,0,N,N).data;
 const normal=document.createElement('canvas');normal.width=normal.height=N;
 const nc=normal.getContext('2d'),nd=nc.createImageData(N,N);
 for(let y=0;y<N;y++)for(let x=0;x<N;x++){
  const at=(xx,yy)=>hdata[((yy+N)%N*N+(xx+N)%N)*4];
  const dx=(at(x-1,y)-at(x+1,y))/255*2.5,dy=(at(x,y-1)-at(x,y+1))/255*2.5;
  const len=Math.hypot(dx,dy,1),i=(y*N+x)*4;
  nd.data[i]=Math.round(128+127*dx/len);nd.data[i+1]=Math.round(128+127*dy/len);
  nd.data[i+2]=Math.round(128+127/len);nd.data[i+3]=255;
 }
 nc.putImageData(nd,0,0);
 const make=(source,srgb=false)=>{const t=new THREE.CanvasTexture(source);t.wrapS=t.wrapT=THREE.RepeatWrapping;t.anisotropy=8;if(srgb)t.colorSpace=THREE.SRGBColorSpace;return t};
 const rough=document.createElement('canvas');rough.width=rough.height=N;
 const rc=rough.getContext('2d'),roughPixels=rc.createImageData(N,N);
 const colorPixels=ctx.getImageData(0,0,N,N).data;
 for(let i=0;i<N*N;i++){
  const p=i*4,lum=(colorPixels[p]*.21+colorPixels[p+1]*.72+colorPixels[p+2]*.07)/255;
  const relief=Math.abs(hdata[p]-128)/128;
  const base=type==='wood'?.73:type==='roof'?.9:.85;
  const value=Math.round(255*Math.max(.42,Math.min(.99,base+(1-lum)*.12+relief*.07)));
  roughPixels.data[p]=roughPixels.data[p+1]=roughPixels.data[p+2]=value;
  roughPixels.data[p+3]=255;
 }
 rc.putImageData(roughPixels,0,0);
 const result={map:make(paint,true),normal:make(normal),bump:make(height),roughness:make(rough)};
 _cottageTextureCache.set(type,result);return result;
}

// Poly Haven CC0 photo-scanned maps. Browser downloads them on demand; the
// procedural material remains visible if the network/CDN is unavailable.
const _localStonePhoto=new Map();
function localStonePhoto(){if(typeof document==='undefined')return null;const available=(document.querySelector('meta[name="arena-photo-ground"]')?.content||'').split(',');if(!available.includes('cobblestone_floor_001'))return null;const id='cobblestone_floor_001';if(!_localStonePhoto.has(id)){const loader=new THREE.TextureLoader(),load=(ch,srgb)=>new Promise(resolve=>loader.load(new URL('assets/arena-ground/'+id+'-'+ch+'.webp',document.baseURI).href,t=>{t.wrapS=t.wrapT=THREE.RepeatWrapping;t.anisotropy=8;if(srgb)t.colorSpace=THREE.SRGBColorSpace;resolve(t)},undefined,()=>resolve(null)));_localStonePhoto.set(id,Promise.all([load('color',true),load('surface',false)]).then(([map,roughness])=>({map,normal:null,roughness})));}return _localStonePhoto.get(id)}
const COTTAGE_PHOTO_ASSETS={
 stone:'large_sandstone_blocks_01',
 roof:'stone_wall_02',
 wood:'synthetic_wood'
};
const _cottagePhotoCache=new Map();
function cottagePhotoSurface(type){
 if(type==='stone'){const local=localStonePhoto();if(local)return local}
 if(_cottagePhotoCache.has(type))return _cottagePhotoCache.get(type);
 const id=COTTAGE_PHOTO_ASSETS[type];if(!id)return null;
 const base='https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/'+id+'/'+id+'_';
 const loader=new THREE.TextureLoader();
 const load=(suffix,srgb)=>new Promise(resolve=>{
  loader.load(base+suffix+'_1k.png',t=>{
   t.wrapS=t.wrapT=THREE.RepeatWrapping;t.anisotropy=8;
   if(srgb)t.colorSpace=THREE.SRGBColorSpace;
   resolve(t);
  },undefined,()=>resolve(null));
 });
 const promise=Promise.all([load('diff',true),load('nor_gl',false),load('rough',false)])
  .then(([map,normal,roughness])=>{
   const result={map,normal,roughness};
   const state=globalThis.__cottageTextureStatus||(globalThis.__cottageTextureStatus={});
   state[type]={ok:!!map,normal:!!normal,roughness:!!roughness,url:base+'diff_1k.png'};
   window.dispatchEvent(new CustomEvent('cottage-texture-status',{detail:{type,...state[type]}}));
   if(!map)console.warn('[PBR] photo texture unavailable; procedural fallback active:',type,state[type].url);
   return result;
  });
 _cottagePhotoCache.set(type,promise);return promise;
}
function cottageMaterial(type,color=0xffffff){
 const tex=cottageSurface(type);
 const material=new THREE.MeshStandardMaterial({color,map:tex.map,normalMap:tex.normal,normalScale:new THREE.Vector2(.85,.85),bumpMap:tex.bump,bumpScale:type==='stone'?.065:type==='roof'?.045:.025,roughnessMap:tex.roughness,roughness:1,metalness:0});
 cottagePhotoSurface(type)?.then(photo=>{
  if(!photo.map)return;
  material.map=photo.map;
  if(photo.normal){material.normalMap=photo.normal;material.bumpMap=null}
  if(photo.roughness)material.roughnessMap=photo.roughness;
  material.needsUpdate=true;
 });
 return material;
}
export const OBJECT_CATALOG=Object.freeze({
 tree_deciduous_001:{id:'tree_deciduous_001',name:'広葉樹',category:'自然',kind:'vegetation',widthCells:1,depthCells:1,passable:false},
 flower_tree_001:{id:'flower_tree_001',name:'花木',category:'自然',kind:'vegetation',widthCells:1,depthCells:1,passable:false},
 wood_fence:{id:'wood_fence',name:'木柵（短）',category:'街の設備',kind:'short_fence',widthCells:2,depthCells:1,passable:false},
 cottage_table_001:{id:'cottage_table_001',name:'木製食卓',category:'室内家具',kind:'furniture',widthCells:2,depthCells:2,passable:false},
 cottage_chair_001:{id:'cottage_chair_001',name:'木製椅子',category:'室内家具',kind:'furniture',widthCells:1,depthCells:1,passable:false},
 cottage_bed_001:{id:'cottage_bed_001',name:'寝台',category:'室内家具',kind:'furniture',widthCells:2,depthCells:3,passable:false},
 cottage_shelf_001:{id:'cottage_shelf_001',name:'本棚',category:'室内家具',kind:'furniture',widthCells:2,depthCells:1,passable:false},
 cottage_fireplace_001:{id:'cottage_fireplace_001',name:'石造暖炉',category:'室内家具',kind:'furniture',widthCells:2,depthCells:1,passable:false},
 cottage_barrel_001:{id:'cottage_barrel_001',name:'木樽',category:'室内家具',kind:'furniture',widthCells:1,depthCells:1,passable:false},
 treasure_chest_001:{id:'treasure_chest_001',name:'宝箱（開閉式）',category:'宝箱・アイテム',kind:'furniture',widthCells:1,depthCells:1,passable:false,openable:true,lootTable:'room_default'},
 cottage_stairs_001:{id:'cottage_stairs_001',name:'木製階段',category:'室内家具',kind:'furniture',widthCells:2,depthCells:4,passable:false},
 spiral_stairs_2f_001:{id:'spiral_stairs_2f_001',name:'螺旋階段（2階建て用）',category:'建築部品',kind:'building_component',widthCells:4,depthCells:4,passable:false,floors:2},
 tower_skybridge_roofed_001:{id:'tower_skybridge_roofed_001',name:'塔の屋根付き石造渡り廊下',category:'建築部品',kind:'building_component',widthCells:4,depthCells:12,passable:true,skybridge:true,roofed:true},
 tower_lift_winch_001:{id:'tower_lift_winch_001',name:'中世式昇降機・巻き上げ滑車',category:'建築部品',kind:'building_component',widthCells:3,depthCells:2,passable:false,towerWinch:true},
 tower_lift_platform_001:{id:'tower_lift_platform_001',name:'中世式昇降機・乗降台',category:'建築部品',kind:'building_component',widthCells:3,depthCells:3,passable:true,towerLift:true},
 tower_opening_rail_001:{id:'tower_opening_rail_001',name:'塔の円形開口部転落防止柵',category:'建築部品',kind:'building_component',widthCells:8,depthCells:8,passable:false,towerRail:true},
 tower_stair_landing_001:{id:'tower_stair_landing_001',name:'塔の螺旋階段用踊り場',category:'建築部品',kind:'building_component',widthCells:3,depthCells:3,passable:true,towerLanding:true},
 tower_round_floor_001:{id:'tower_round_floor_001',name:'塔の円形床・螺旋階段開口付き',category:'建築部品',kind:'building_component',widthCells:14,depthCells:14,passable:true,towerFloor:true},
 tower_twin_complex_001:{id:'tower_twin_complex_001',name:'双塔・渡り廊下付き',category:'建造物',kind:'tower_complex',enterable:true,widthCells:24,depthCells:10,passable:false},
 tower_round_shell_001:{id:'tower_round_shell_001',name:'円筒形石造塔（1階分）',category:'建築部品',kind:'building_component',widthCells:14,depthCells:14,passable:false,towerShell:true},
 tower_skybridge_001:{id:'tower_skybridge_001',name:'塔の石造渡り廊下',category:'建築部品',kind:'building_component',widthCells:4,depthCells:12,passable:true,skybridge:true},
 spiral_stairs_tower_001:{id:'spiral_stairs_tower_001',name:'塔の螺旋階段（階高4.8m）',category:'建築部品',kind:'building_component',widthCells:8,depthCells:8,passable:false,floors:2,towerStair:true},
 spiral_stairs_castle_3f_001:{id:'spiral_stairs_castle_3f_001',name:'城の螺旋階段（3階建て用）',category:'建築部品',kind:'building_component',widthCells:12,depthCells:12,passable:false,floors:3},
 entry_door_lv1_001:{id:'entry_door_lv1_001',name:'入口扉（鍵Lv.1）',category:'建築部品',kind:'building_component',widthCells:2,depthCells:1,passable:false,lockLevel:1},
 entry_door_lv2_001:{id:'entry_door_lv2_001',name:'入口扉（鍵Lv.2）',category:'建築部品',kind:'building_component',widthCells:2,depthCells:1,passable:false,lockLevel:2},
 entry_door_lv3_001:{id:'entry_door_lv3_001',name:'入口扉（鍵Lv.3）',category:'建築部品',kind:'building_component',widthCells:2,depthCells:1,passable:false,lockLevel:3},
 entry_door_lv4_001:{id:'entry_door_lv4_001',name:'入口扉（鍵Lv.4）',category:'建築部品',kind:'building_component',widthCells:2,depthCells:1,passable:false,lockLevel:4},
 entry_door_lv5_001:{id:'entry_door_lv5_001',name:'城門扉（鍵Lv.5）',category:'建築部品',kind:'building_component',widthCells:3,depthCells:1,passable:false,lockLevel:5},
 fountain_001:{id:'fountain_001',name:'石造噴水',category:'街の設備',kind:'town_prop',widthCells:7,depthCells:7,passable:false},
 market_stall_001:{id:'market_stall_001',name:'市場の露店',category:'街の設備',kind:'town_prop',widthCells:5,depthCells:4,passable:false},
 street_lamp_001:{id:'street_lamp_001',name:'街灯',category:'街の設備',kind:'town_prop',widthCells:1,depthCells:1,passable:false},
 town_bench_001:{id:'town_bench_001',name:'街のベンチ',category:'街の設備',kind:'town_prop',widthCells:3,depthCells:1,passable:false},
 town_well_001:{id:'town_well_001',name:'石造井戸',category:'街の設備',kind:'town_prop',widthCells:3,depthCells:3,passable:false},
 town_planter_001:{id:'town_planter_001',name:'花壇',category:'街の設備',kind:'town_prop',widthCells:3,depthCells:2,passable:false},
 town_crate_001:{id:'town_crate_001',name:'荷箱',category:'街の設備',kind:'town_prop',widthCells:1,depthCells:1,passable:false},
 town_notice_001:{id:'town_notice_001',name:'掲示板',category:'街の設備',kind:'town_prop',widthCells:2,depthCells:1,passable:false},
 town_fence_001:{id:'town_fence_001',name:'木柵',category:'街の設備',kind:'town_prop',widthCells:3,depthCells:1,passable:false},
 stone_fence_001:{id:'stone_fence_001',name:'石の柵',category:'街の設備',kind:'town_prop',widthCells:3,depthCells:1,passable:false},
 town_trash_bin_001:{id:'town_trash_bin_001',name:'街のゴミ箱',category:'街の設備',kind:'town_prop',widthCells:1,depthCells:1,passable:false},
 town_handcart_001:{id:'town_handcart_001',name:'木製荷車',category:'街の設備',kind:'town_prop',widthCells:4,depthCells:3,passable:false},
 stone_archway_001:{id:'stone_archway_001',name:'石造アーチ門',category:'建築部品',kind:'town_prop',widthCells:5,depthCells:2,passable:true},
 stone_steps_001:{id:'stone_steps_001',name:'石造玄関階段',category:'建築部品',kind:'town_prop',widthCells:4,depthCells:3,passable:true},
 wooden_watchtower_001:{id:'wooden_watchtower_001',name:'木製見張り塔',category:'建造物',kind:'town_prop',widthCells:4,depthCells:4,passable:false},
 stone_column_001:{id:'stone_column_001',name:'彫刻石柱',category:'建築部品',kind:'town_prop',widthCells:1,depthCells:1,passable:false},
 wall_torch_001:{id:'wall_torch_001',name:'鍛鉄の松明',category:'街の設備',kind:'town_prop',widthCells:1,depthCells:1,passable:false},
 haystack_001:{id:'haystack_001',name:'干し草の山',category:'農地',kind:'town_prop',widthCells:3,depthCells:3,passable:false},
 inn_sign_001:{id:'inn_sign_001',name:'宿屋の吊り看板',category:'街の設備',kind:'town_prop',widthCells:2,depthCells:1,passable:false},
 rice_paddy_001:{id:'rice_paddy_001',name:'水田',category:'農地',kind:'town_prop',widthCells:8,depthCells:8,passable:true},
 vegetable_field_001:{id:'vegetable_field_001',name:'畑',category:'農地',kind:'town_prop',widthCells:8,depthCells:8,passable:true},
 town_firewood_001:{id:'town_firewood_001',name:'薪の山',category:'街の設備',kind:'town_prop',widthCells:3,depthCells:2,passable:false},
 town_water_trough_001:{id:'town_water_trough_001',name:'家畜用水槽',category:'街の設備',kind:'town_prop',widthCells:3,depthCells:2,passable:false},
 town_signpost_001:{id:'town_signpost_001',name:'街道の道標',category:'街の設備',kind:'town_prop',widthCells:1,depthCells:1,passable:false},
 town_sacks_001:{id:'town_sacks_001',name:'麻袋の積荷',category:'街の設備',kind:'town_prop',widthCells:2,depthCells:2,passable:false},
 town_stone_pile_001:{id:'town_stone_pile_001',name:'石材の山',category:'地形',kind:'town_prop',widthCells:3,depthCells:2,passable:false},
 town_brazier_001:{id:'town_brazier_001',name:'野営の火鉢',category:'街の設備',kind:'town_prop',widthCells:2,depthCells:2,passable:false},
 town_herb_garden_001:{id:'town_herb_garden_001',name:'薬草園',category:'農地',kind:'town_prop',widthCells:4,depthCells:3,passable:true},

 castle_001:{id:'castle_001',name:'城',category:'建造物',kind:'town_building',enterable:true,widthCells:100,depthCells:100,passable:false},
 church_001:{id:'church_001',name:'教会',category:'建造物',kind:'town_building',enterable:true,widthCells:11,depthCells:13,passable:false},
 weapon_shop_001:{id:'weapon_shop_001',name:'武器屋',category:'建造物',kind:'town_building',enterable:true,widthCells:10,depthCells:10,passable:false},
 inn_001:{id:'inn_001',name:'宿屋',category:'建造物',kind:'town_building',enterable:true,widthCells:12,depthCells:11,passable:false},
 item_shop_001:{id:'item_shop_001',name:'道具屋',category:'建造物',kind:'town_building',enterable:true,widthCells:11,depthCells:10,passable:false},
 town_house_001:{id:'town_house_001',name:'民家',category:'建造物',kind:'town_building',enterable:true,widthCells:10,depthCells:10,passable:false},
 manor_noble_001:{id:'manor_noble_001',name:'貴族の石造屋敷',category:'建造物',kind:'town_building',enterable:true,widthCells:17,depthCells:15,passable:false},
 manor_merchant_001:{id:'manor_merchant_001',name:'豪商の屋敷',category:'建造物',kind:'town_building',enterable:true,widthCells:16,depthCells:14,passable:false},
 manor_garden_001:{id:'manor_garden_001',name:'庭園付き領主館',category:'建造物',kind:'town_building',enterable:true,widthCells:19,depthCells:17,passable:false},
 small_hill_001:{id:'small_hill_001',name:'小山',category:'地形',kind:'hill',widthCells:20,depthCells:20,passable:true},
 stone_hut_001:{id:'stone_hut_001',name:'石小屋',category:'建造物',kind:'building',widthCells:20,depthCells:20,passable:true,enterable:true,entrance:{side:'south',widthCells:2},rangedAttackFromInside:true,openings:[{side:'south',kind:'door',widthCells:2},{side:'west',kind:'window',widthCells:2},{side:'east',kind:'window',widthCells:2}]},
 swamp_001:{id:'swamp_001',name:'沼地',category:'地形',kind:'swamp',widthCells:9,depthCells:9,passable:true,moveSpeedMultiplier:0.55},
 rocky_mountain_001:{id:'rocky_mountain_001',name:'岩山',category:'地形',kind:'mountain',widthCells:9,depthCells:9,passable:false},
 timber_bridge_001:{id:'timber_bridge_001',name:'木製の橋',category:'建造物',kind:'bridge',widthCells:15,depthCells:BATTLE_BRIDGE_WIDTH_CELLS,passable:true},
 stone_bridge_001:{id:'stone_bridge_001',name:'石橋',category:'建造物',kind:'bridge',widthCells:15,depthCells:BATTLE_BRIDGE_WIDTH_CELLS,passable:true},
 timber_bridge_broken_001:{id:'timber_bridge_broken_001',name:'壊れた木橋',category:'建造物',kind:'bridge',widthCells:15,depthCells:BATTLE_BRIDGE_WIDTH_CELLS,passable:false},
 stone_bridge_broken_001:{id:'stone_bridge_broken_001',name:'崩れた石橋',category:'建造物',kind:'bridge',widthCells:15,depthCells:BATTLE_BRIDGE_WIDTH_CELLS,passable:false},
});
export function createObjectById(id,{cellSize=2.2}={}){
 if(!OBJECT_CATALOG[id])throw Error('Unknown object: '+id);
 if(id==='tower_twin_complex_001'){const surface=cottageSurface('stone');return renderTwinTower(THREE,{mergeGeometries,stone:new THREE.MeshStandardMaterial({map:surface.map,normalMap:surface.normal,roughnessMap:surface.roughness,roughness:.9}),createObject:createObjectById});}

 if(OBJECT_CATALOG[id].kind==='building_component'){
  const definition=OBJECT_CATALOG[id],root=new THREE.Group();root.name=id;
  if(definition.towerWinch){
   const wood=new THREE.MeshStandardMaterial({color:0x795438,roughness:.85}),iron=new THREE.MeshStandardMaterial({color:0x45413d,metalness:.65,roughness:.48}),rope=new THREE.MeshStandardMaterial({color:0x9b815a,roughness:1});
   const add=(g,mat,x,y,z)=>{const m=new THREE.Mesh(g,mat);m.position.set(x,y,z);m.castShadow=true;root.add(m);return m};
   for(const x of [-1.05,1.05])add(new THREE.BoxGeometry(.22,1.8,.65),wood,x,.9,0);
   add(new THREE.CylinderGeometry(.28,.28,1.9,24),wood,0,1.25,0).rotation.z=Math.PI/2;
   for(const x of [-.85,.85])add(new THREE.CylinderGeometry(.43,.43,.12,24),iron,x,1.25,0).rotation.z=Math.PI/2;
   for(let i=0;i<15;i++)add(new THREE.TorusGeometry(.29,.025,6,24),rope,-.7+i*.1,1.25,0).rotation.y=Math.PI/2;
   add(new THREE.CylinderGeometry(.045,.045,1.2,8),rope,0,.6,.29);
   root.userData.winch={axis:'x',ropeExit:[0,0,.29],drumRadius:.28};
  }else if(definition.towerLift){
   const wood=new THREE.MeshStandardMaterial({color:0x795438,roughness:.85}),iron=new THREE.MeshStandardMaterial({color:0x45413d,metalness:.65,roughness:.48});
   const add=(w,h,d,x,y,z,mat)=>{const m=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),mat);m.position.set(x,y,z);m.castShadow=true;m.receiveShadow=true;root.add(m)};
   for(let i=0;i<8;i++)add(.29,.22,2.4,-1.05+i*.3,-.11,0,wood);
   for(const x of [-1.15,1.15]){add(.1,1,.1,x,.5,-1.1,iron);add(.1,1,.1,x,.5,1.1,iron);add(.1,.1,2.4,x,1,0,iron);}
   add(2.4,.1,.1,0,1,-1.1,iron);
   root.userData.liftPlatform={width:2.4,depth:2.4,deckY:0,entrySide:'south'};
  }else if(definition.towerRail){
   const metal=new THREE.MeshStandardMaterial({color:0x45413d,metalness:.65,roughness:.48});
   const radius=3.65,parts=[],start=.65,end=Math.PI*2-.65;
   const points=Array.from({length:65},(_,i)=>{const a=start+(end-start)*i/64;return new THREE.Vector3(radius*Math.cos(a),1.05,radius*Math.sin(a))});
   parts.push(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(points),64,.055,8,false));
   for(let i=0;i<=24;i++){const a=start+(end-start)*i/24;const g=new THREE.CylinderGeometry(.035,.055,1.05,8);g.translate(radius*Math.cos(a),.525,radius*Math.sin(a));parts.push(g)}
   const geometry=mergeGeometries(parts,false);parts.forEach(g=>g.dispose());
   const mesh=new THREE.Mesh(geometry,metal);mesh.name='tower_opening_rail';mesh.castShadow=true;root.add(mesh);
   root.userData.rail={radius,height:1.05,openingAngle:1.3,openingDirection:0};
  }else if(definition.towerLanding){
   const surface=typeof document!=='undefined'?cottageSurface('stone'):null;
   const stone=new THREE.MeshStandardMaterial({color:surface?0xffffff:0x89857c,roughness:.92,map:surface?.map??null,normalMap:surface?.normal??null,roughnessMap:surface?.roughness??null});
   const geometry=new THREE.BoxGeometry(2.4,.22,2.2);
   geometry.translate(0,-.11,0);
   const mesh=new THREE.Mesh(geometry,stone);mesh.name='tower_stair_landing';mesh.receiveShadow=true;root.add(mesh);
   root.userData.landing={width:2.4,length:2.2,deckY:0,radialCenter:3.1};
  }else if(definition.towerFloor){
   const surface=typeof document!=='undefined'?cottageSurface('stone'):null;
   const stone=new THREE.MeshStandardMaterial({color:surface?0xffffff:0x89857c,roughness:.92,map:surface?.map??null,normalMap:surface?.normal??null,roughnessMap:surface?.roughness??null});
   const shape=new THREE.Shape();shape.absarc(0,0,6.6,0,Math.PI*2,false);
   const hole=new THREE.Path();hole.absarc(0,0,3.6,0,Math.PI*2,true);shape.holes.push(hole);
   const geometry=new THREE.ExtrudeGeometry(shape,{depth:.35,bevelEnabled:false,curveSegments:48});geometry.rotateX(Math.PI/2);
   const p=geometry.attributes.position,uv=geometry.attributes.uv;
   for(let i=0;i<p.count;i++)uv.setXY(i,p.getX(i)/2,p.getZ(i)/2);
   const mesh=new THREE.Mesh(geometry,stone);mesh.name='tower_annular_floor';mesh.receiveShadow=true;root.add(mesh);
   root.userData.towerFloor={outerRadius:6.6,openingRadius:3.6,deckY:0,thickness:.35};
  }else if(definition.towerShell){
   const surface=typeof document!=='undefined'?cottageSurface('stone'):null;
   const stone=new THREE.MeshStandardMaterial({color:surface?0xffffff:0x89857c,roughness:.92,map:surface?.map??null,normalMap:surface?.normal??null,roughnessMap:surface?.roughness??null});
   const parts=[],radius=6.6,count=48;
   for(let i=0;i<count;i++){
    const a=i*Math.PI*2/count;
    const door=Math.abs(Math.atan2(Math.sin(a-Math.PI/2),Math.cos(a-Math.PI/2)))<.23;
    const window=i%12===0;
    const add=(bottom,top)=>{const g=new THREE.BoxGeometry(2*radius*Math.tan(Math.PI/count)+.025,top-bottom,.65);g.rotateY(Math.PI/2-a);g.translate(radius*Math.cos(a),(top+bottom)/2,radius*Math.sin(a));parts.push(g)};
    if(door)add(2.8,4.8);else if(window){add(0,1.5);add(3.2,4.8)}else add(0,4.8);
   }
   const geometry=mergeGeometries(parts,false);parts.forEach(g=>g.dispose());
   const mesh=new THREE.Mesh(geometry,stone);mesh.name='tower_round_wall';mesh.castShadow=true;mesh.receiveShadow=true;root.add(mesh);
   root.userData.towerShell={radius,height:4.8,segments:count,doorAngle:Math.PI/2};
  }else if(definition.skybridge){
   const surface=typeof document!=='undefined'?cottageSurface('stone'):null;
   const stone=new THREE.MeshStandardMaterial({color:surface?0xffffff:0x89857c,roughness:.92,map:surface?.map??null,normalMap:surface?.normal??null,roughnessMap:surface?.roughness??null});
   const parts=[];
   const add=(w,h,d,x,y,z)=>{const g=new THREE.BoxGeometry(w,h,d);const p=g.attributes.position,n=g.attributes.normal,uv=g.attributes.uv;for(let i=0;i<p.count;i++){const px=p.getX(i)+x,py=p.getY(i)+y,pz=p.getZ(i)+z;uv.setXY(i,Math.abs(n.getX(i))>.5?pz/2:px/2,Math.abs(n.getY(i))>.5?pz/2:py/2);}g.translate(x,y,z);parts.push(g)};
   add(4,.45,12,0,-.225,0);
   for(const side of [-1,1]){
    add(.35,.35,12,side*1.825,.175,0);
    add(.35,.22,12,side*1.825,1.12,0);
    for(let z=-5.5;z<=5.5;z+=1)add(.24,.85,.24,side*1.825,.65,z);
   }
   if(definition.roofed){
    for(const side of [-1,1])for(let z=-5.5;z<=5.5;z+=2)add(.38,2.6,.38,side*1.825,2.05,z);
    for(const side of [-1,1])add(.4,.4,12,side*1.825,3.35,0);
    add(4.5,.32,12.5,0,3.65,0);
   }
   const geometry=mergeGeometries(parts,false);parts.forEach(g=>g.dispose());
   const mesh=new THREE.Mesh(geometry,stone);mesh.name='skybridge_stone';mesh.castShadow=true;mesh.receiveShadow=true;root.add(mesh);
   root.userData.bridge={width:4,length:12,walkableWidth:3.3,deckY:0};
  }else if(definition.floors){
   // The standalone catalogue item uses the same BOM as the actual building.
   const source=OBJECT_CATALOG[definition.floors===3?'castle_001':'town_house_001'];
   const structure=definition.towerStair?{cellSize:1,floors:[{index:1},{index:2}],stair:createSpiralStairPlan({innerRadius:0.8,outerRadius:3.2,steps:30,rise:4.8,turns:.9},{floors:2})}:createCatalogBuildingStructure(source,{cellSize});
   const stairs=renderSpiralStairBOM(THREE,root,structure,{mergeGeometries});
   stairs.position.set(-structure.stair.stair.x,0,-structure.stair.stair.z);
   root.userData.stairBOM=structure.stair;
   root.userData.floorCount=structure.floors.length;
  }else{
   const level=definition.lockLevel,c=cellSize;
   const width=(level===5?2.5:1.65)*c,height=(level===5?2.8:2.05)*c;
   const darkWood=new THREE.MeshStandardMaterial({color:level>=4?0x48392c:0x765038,roughness:.85});
   const iron=new THREE.MeshStandardMaterial({color:level>=4?0x313c4a:0x55545a,metalness:.7,roughness:.38});
   const ornament=new THREE.MeshStandardMaterial({color:level===5?0xd6bd7a:0x9f8e6c,metalness:.65,roughness:.4});
   const add=(w,h,d,x,y,z,material,name)=>{const mesh=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),material);mesh.position.set(x,y,z);mesh.castShadow=true;mesh.receiveShadow=true;mesh.name=name;root.add(mesh);return mesh};
   add(width,height,.17*c,0,height/2,0,darkWood,'door_leaf');
   for(const sign of [-1,1])add(.16*c,height+.16*c,.27*c,sign*(width/2+.07*c),(height+.16*c)/2,0,iron,'door_frame');
   add(width+.36*c,.18*c,.30*c,0,height+.06*c,0,iron,'door_lintel');
   for(let i=0;i<level;i++)add(width*.90,.055*c,.095*c,0,height*(i+1)/(level+1),.13*c,iron,'reinforcing_bar');
   const ring=new THREE.Mesh(new THREE.TorusGeometry(.12*c,.03*c,8,20),ornament);
   ring.name='door_handle';ring.position.set(width*.26,height*.51,.22*c);root.add(ring);
   const keyhole=new THREE.Mesh(new THREE.CylinderGeometry(.048*c,.048*c,.028*c,12),ornament);
   keyhole.name='key_level_'+level;keyhole.rotation.x=Math.PI/2;keyhole.position.set(width*.26,height*.39,.21*c);root.add(keyhole);
   root.userData.entryDoor={lockLevel:level,side:'south',entranceOnly:true};
  }
  root.userData.catalogId=id;
  root.userData.footprint={lengthCells:definition.widthCells,widthCells:definition.depthCells};
  root.userData.passable=false;
  return root;
 }

 if(OBJECT_CATALOG[id].kind==='furniture'){
  const root=new THREE.Group();root.name=id;
  const timber=cottageMaterial('wood',0xffffff);
  const dark=cottageMaterial('wood',0x8a7664);
  const stone=cottageMaterial('stone');
  const linen=new THREE.MeshStandardMaterial({color:0xc7b7a0,roughness:1});
  const fire=new THREE.MeshStandardMaterial({color:0xff9e31,emissive:0xe65a0c,emissiveIntensity:2});
  const b=(w,h,d,x,y,z,m=timber)=>{const o=new THREE.Mesh(cellSize<=1.05?propBox(w,h,d):new THREE.BoxGeometry(w,h,d),m);o.position.set(x,y,z);o.castShadow=true;o.receiveShadow=true;root.add(o);return o};
  const c=cellSize;
  if(id==='cottage_table_001'){
   if(c<=1.05){for(let j=0;j<5;j++)b(.393*c,.13*c,1.25*c,(j-2)*.4*c,.85*c,0,j%3===1?dark:timber)}else b(2*c,.13*c,1.25*c,0,.85*c,0);
   for(const x of [-.82,.82])for(const z of [-.46,.46])b(.15*c,.78*c,.15*c,x*c,.4*c,z*c,dark);
   // Four working aprons join the legs beneath the continuous planked top.
   for(const z of [-.46,.46])b(1.68*c,.16*c,.095*c,0,.72*c,z*c,dark);
   for(const x of [-.82,.82])b(.095*c,.16*c,.83*c,x*c,.72*c,0,dark);
   for(let i=0;i<6;i++)b(.012*c,.009*c,1.23*c,(i-2.5)*.3*c,.922*c,0,dark);
   // Drawbored tenons and visible end-grain pegs tie the aprons into the legs.
   for(const x of [-.82,.82])for(const z of [-.46,.46]){
    const peg=new THREE.Mesh(new THREE.CylinderGeometry(.024*c,.024*c,.017*c,8),dark);
    peg.rotation.x=Math.PI/2;peg.position.set(x*c,.72*c,(z>0?.523:-.523)*c);root.add(peg);
   }
  }
  if(id==='cottage_chair_001'){
   if(c<=1.05){for(let j=0;j<4;j++)b(.17*c,.11*c,.65*c,(j-1.5)*.175*c,.48*c,0)}else b(.7*c,.11*c,.65*c,0,.48*c,0);
   for(const x of [-.27,.27]){
    for(const z of [-.23,.23])b(.11*c,.47*c,.11*c,x*c,.23*c,z*c,dark);
    b(.11*c,.82*c,.11*c,x*c,1.0*c,-.29*c,dark);
    b(.08*c,.08*c,.5*c,x*c,.26*c,0,dark);
   }
   for(const z of [-.23,.23])b(.54*c,.09*c,.09*c,0,.23*c,z*c,dark);
   for(const y of [.91,1.37])b(.66*c,.1*c,.09*c,0,y*c,-.29*c);
   for(const x of [-.14,0,.14])b(.065*c,.41*c,.08*c,x*c,1.14*c,-.29*c,dark);
   // A curved backrest is carried by both rear posts, not floating trim.
   const back=new THREE.Mesh(new THREE.TorusGeometry(.34*c,.045*c,6,16,Math.PI),timber);
   back.rotation.z=Math.PI;back.position.set(0,1.39*c,-.29*c);root.add(back);
  }
  if(id==='cottage_bed_001'){
   b(1.6*c,.22*c,2.5*c,0,.36*c,0,dark);
   b(1.5*c,.23*c,2.25*c,0,.59*c,0,linen);if(c<=1.05){const blanket=new THREE.MeshStandardMaterial({color:0x65434a,roughness:.97});b(1.48*c,.075*c,1.35*c,0,.745*c,.39*c,blanket);for(let j=0;j<8;j++){const fold=new THREE.Mesh(new THREE.SphereGeometry(1,10,6),blanket);fold.position.set((j-3.5)*.18*c,.78*c,.54*c);fold.scale.set(.115*c,.039*c,.65*c);root.add(fold)}}
   for(const x of [-.71,.71]){
    b(.12*c,.36*c,2.45*c,x*c,.29*c,0);
    for(const z of [-1.18,1.18])b(.16*c,.97*c,.16*c,x*c,.49*c,z*c,dark);
   }
   b(1.51*c,.18*c,.14*c,0,1.0*c,-1.18*c);
   for(const x of [-.45,-.15,.15,.45])b(.075*c,.53*c,.12*c,x*c,.71*c,-1.18*c);
   if(c<=1.05){const pillow=new THREE.Mesh(new THREE.SphereGeometry(1,16,10),linen);pillow.scale.set(.55*c,.095*c,.25*c);pillow.position.set(0,.77*c,-.78*c);root.add(pillow)}else b(1.1*c,.14*c,.5*c,0,.77*c,-.78*c,linen);
   // Slatted underframe supports the mattress across the bed rails.
   for(let i=0;i<7;i++)b(1.39*c,.055*c,.12*c,0,.49*c,(-.94+i*.31)*c,timber);
  }
  if(id==='cottage_shelf_001'){
   for(const x of [-.8,.8])b(.14*c,2.8*c,.73*c,x*c,1.4*c,0,dark);
   for(const y of [.56,1.48,2.4])for(const x of [-.72,.72])
    b(.07*c,.15*c,.70*c,x*c,y*c,0,dark);
   b(1.79*c,.1*c,.1*c,0,2.69*c,-.33*c,dark);
   // Continuous diagonal back straps stop the tall shelf from racking.
   for(const x of [-.68,.68]){
    const strap=b(.075*c,2.54*c,.045*c,x*c,1.40*c,-.395*c,dark);
    strap.rotation.z=x>0?.20:-.20;
   }
   for(let y=.3;y<2.8;y+=.62){
    b(1.8*c,.12*c,.8*c,0,y*c,0);
    for(let i=0;i<5;i++){if(c<=1.05){const width=(.115+(i%3)*.025)*c,height=(.25+(i%4)*.045)*c,x=(i-2)*.29*c,bookMat=new THREE.MeshStandardMaterial({color:[0x493b30,0x5a3c3b,0x3e4c48,0x766144,0x393e48][i],roughness:.87});b(width,height,.32*c,x,y*c+.06*c+height/2,0,bookMat);b(width*.74,height*.84,.306*c,x,y*c+.06*c+height/2,.006*c,linen);b(width,.022*c,.026*c,x,y*c+.06*c+height*.8,.167*c,bookMat)}else b(.17*c,.36*c,.36*c,(i-2)*.31*c,(y+.23)*c,0,i%2?dark:linen)}
   }
  }
  if(id==='cottage_fireplace_001'){b(2.6*c,.3*c,1*c,0,.15*c,0,stone);for(const x of [-1.1,1.1])b(.42*c,2.5*c,.9*c,x*c,1.25*c,0,stone);b(2.65*c,.4*c,1.05*c,0,2.5*c,0,stone);b(1.2*c,.45*c,.4*c,0,.48*c,.1*c,fire)}
  if(id==='cottage_barrel_001'){
   // Actual coopered belly profile; no straight cylinder masquerading as staves.
   const profile=[[0,0],[.43,0],[.49,.15],[.54,.45],[.55,.60],[.53,.82],[.49,1.01],[.43,1.15],[0,1.15]]
    .map(([r,y])=>new THREE.Vector2(r*c,y*c));
   const body=new THREE.Mesh(new THREE.LatheGeometry(profile,32),timber);
   body.name='coopered_barrel_body';body.castShadow=true;root.add(body);
   const ironHoop=new THREE.MeshStandardMaterial({color:0x55534d,metalness:.64,roughness:.59});
   for(const [y,r] of [[.16,.49],[.60,.55],[1.0,.49]]){
    const hoop=new THREE.Mesh(new THREE.TorusGeometry(r*c,.027*c,7,32),ironHoop);
    hoop.rotation.x=Math.PI/2;hoop.position.y=y*c;root.add(hoop);
   }
   // Hoop rivets and stave end grain make the cooperage joints legible.
   for(const y of [.16,.60,1.0])for(let k=0;k<12;k++){
    const a=k*Math.PI/6;
    const rivet=new THREE.Mesh(new THREE.SphereGeometry(.021*c,6,4),ironHoop);
    rivet.position.set(Math.cos(a)*.55*c,y*c,Math.sin(a)*.55*c);root.add(rivet);
   }
   for(let k=0;k<12;k++){
    const theta=k*Math.PI/6;
    const seam=new THREE.Mesh(new THREE.CylinderGeometry(.006*c,.006*c,.99*c,4),dark);
    seam.position.set(Math.cos(theta)*.533*c,.57*c,Math.sin(theta)*.533*c);root.add(seam);
   }
  }
  if(id==='treasure_chest_001'){
   const metal=new THREE.MeshStandardMaterial({color:0xa1874c,metalness:.70,roughness:.36});
   const body=b(.88*c,.38*c,.70*c,0,.30*c,0,dark);body.name='treasure_chest_body';
   for(const x of [-.35,.35])b(.08*c,.46*c,.73*c,x*c,.32*c,0,metal);
   const lid=new THREE.Group();lid.name='treasure_chest_lid';lid.position.set(0,.54*c,-.34*c);
   const cap=new THREE.Mesh(c<=1.05?propBox(.92*c,.16*c,.73*c):new THREE.BoxGeometry(.92*c,.16*c,.73*c),timber);
   cap.position.set(0,.03*c,.35*c);cap.castShadow=true;lid.add(cap);
   for(const x of [-.34,.34]){
    const band=new THREE.Mesh(new THREE.BoxGeometry(.07*c,.19*c,.75*c),metal);
    band.position.set(x*c,.03*c,.35*c);lid.add(band);
   }
   if(c<=1.05){for(const x of [-.34,.34])for(const y of [.18,.40]){const stud=new THREE.Mesh(new THREE.SphereGeometry(.022*c,8,5),metal);stud.position.set(x*c,y*c,.372*c);root.add(stud)}const lock=b(.15*c,.20*c,.065*c,0,.48*c,.375*c,metal);lock.name='treasure_chest_lock';}root.add(lid);root.userData.openable=true;root.userData.opened=false;
   root.userData.lidName='treasure_chest_lid';
  }
  if(id==='cottage_stairs_001'){for(let i=0;i<9;i++)b(1.8*c,.16*c,.48*c,0,(i+.5)*.34*c,(i-4)*.43*c);for(const x of [-.85,.85])b(.12*c,3.2*c,.12*c,x*c,1.6*c,0,dark)}
  // Physically richer furniture retains few draw calls through material baking.
  // The animated treasure-chest lid intentionally stays a separate object.
  if(new Set(['cottage_table_001','cottage_chair_001','cottage_bed_001',
    'cottage_shelf_001','cottage_barrel_001']).has(id)){
   const groups=new Map();
   for(const part of [...root.children]){
    if(!part.isMesh||Array.isArray(part.material))continue;
    part.updateMatrix();
    const geometry=c<=1.05&&part.geometry.index?part.geometry.toNonIndexed():part.geometry.clone();geometry.applyMatrix4(part.matrix);
    if(!groups.has(part.material))groups.set(part.material,[]);
    groups.get(part.material).push({part,geometry});
   }
   for(const [material,parts] of groups){
    if(parts.length<2){parts[0].geometry.dispose();continue}
    const combined=mergeGeometries(parts.map(p=>p.geometry),false);
    parts.forEach(p=>p.geometry.dispose());
    if(!combined)continue;
    for(const {part} of parts){root.remove(part);part.geometry.dispose()}
    const mesh=new THREE.Mesh(combined,material);
    mesh.name='optimized_physical_furniture';mesh.castShadow=true;mesh.receiveShadow=true;root.add(mesh);
   }
   root.userData.optimizedPhysicalBOM=true;
  }
  root.userData.catalogId=id;root.userData.passable=false;return root;
 }
 if(OBJECT_CATALOG[id].kind==='town_prop'){
  const root=new THREE.Group();root.name=id;
  const stone=cottageMaterial('stone',0xffffff);
  const iron=new THREE.MeshStandardMaterial({color:0x383b42,metalness:.55,roughness:.5});
  const wood=cottageMaterial('wood',0xffffff);
  const cloth=new THREE.MeshStandardMaterial({color:0x9b4d41,roughness:1,side:THREE.DoubleSide});
  const water=new THREE.MeshStandardMaterial({color:0x5baac4,metalness:.15,roughness:.24,transparent:true,opacity:.85});
  const light=new THREE.MeshStandardMaterial({color:0xffc877,emissive:0xf6a43c,emissiveIntensity:1.2});
  const box=(w,h,d,x,y,z,mat)=>{const m=new THREE.Mesh(c<=1.05&&/crate|bench|notice|signpost|water_trough/.test(id)?propBox(w,h,d):new THREE.BoxGeometry(w,h,d),mat);m.position.set(x,y,z);m.castShadow=true;m.receiveShadow=true;root.add(m);return m};
  // Reusable streetscape assets, authored once in the catalog.
  const c=cellSize;
  if(id==='rice_paddy_001'||id==='vegetable_field_001'){
   const rice=id==='rice_paddy_001',mud=new THREE.MeshStandardMaterial({color:rice?0x493b2b:0x62442c,roughness:1});
   const irrigation=new THREE.MeshStandardMaterial({color:0x5799a3,roughness:.25,metalness:.08,transparent:true,opacity:.78,depthWrite:false});
   const leaf=new THREE.MeshStandardMaterial({color:rice?0x6f9d36:0x54812f,roughness:1,side:THREE.DoubleSide});
   const border=cottageMaterial('stone');
   box(8*c,.15*c,8*c,0,.04*c,0,mud);
   for(const side of [-1,1]){
    box(.35*c,.3*c,8.1*c,side*4*c,.15*c,0,border);
    box(8.1*c,.3*c,.35*c,0,.15*c,side*4*c,border);
   }
   if(rice)box(7.55*c,.025*c,7.55*c,0,.15*c,0,irrigation);
   const stalkGeo=new THREE.ConeGeometry((rice?.13:.23)*c,(rice?.7:.5)*c,5);
   for(let row=0;row<10;row++)for(let col=0;col<10;col++){
    const plant=new THREE.Mesh(stalkGeo,leaf);
    plant.position.set((col-4.5)*.73*c,(rice?.55:.45)*c,(row-4.5)*.73*c);
    plant.rotation.z=((row*17+col*13)%9-4)*.025;
    root.add(plant);
   }
   root.userData.farmland=true;root.userData.passable=true;
  }
  if(id==='town_bench_001'){
   // Mortise-and-tenon rails and angled under-seat braces carry the seat load.
   for(const x of [-1.1,1.1]){
    box(.16*c,.14*c,.66*c,x*c,.31*c,0,wood);
    for(const z of [-.3,.3]){
     const brace=box(.12*c,.43*c,.12*c,x*c,.38*c,z*c,wood);
     brace.rotation.z=x<0?-.38:.38;
    }
   }
   box(2.45*c,.12*c,.13*c,0,.26*c,-.3*c,wood);
   box(2.45*c,.12*c,.13*c,0,.26*c,.3*c,wood);
   for(const z of [-.38,.38])box(2.7*c,.12*c,.18*c,0,.78*c,z*c,wood);
   box(2.8*c,.16*c,.8*c,0,.47*c,0,wood);
   for(const x of [-1.1,1.1])for(const z of [-.3,.3])box(.15*c,.48*c,.15*c,x*c,.24*c,z*c,iron);
  }
  if(id==='town_well_001'){
   const ring=new THREE.Mesh(new THREE.CylinderGeometry(1.2*c,1.2*c,.95*c,20,1,true),stone);
   ring.position.y=.48*c;ring.castShadow=true;root.add(ring);
   const surface=new THREE.Mesh(new THREE.CircleGeometry(1.07*c,24),water);
   surface.rotation.x=-Math.PI/2;surface.position.y=.52*c;root.add(surface);
   for(const y of [.12,.50,.96]){
    const masonry=new THREE.Mesh(new THREE.TorusGeometry(1.19*c,.07*c,7,24),stone);
    masonry.rotation.x=Math.PI/2;masonry.position.y=y*c;root.add(masonry);
   }
   for(const x of [-1,1])box(.19*c,2.6*c,.19*c,x*c,1.5*c,0,wood);
   box(2.4*c,.19*c,.2*c,0,2.75*c,0,wood);
   const roof=new THREE.Mesh(new THREE.ConeGeometry(1.8*c,1.1*c,4),wood);
   roof.position.y=3.2*c;roof.rotation.y=Math.PI/4;root.add(roof);
   // Windlass, suspension rope and tapered bucket, rather than an empty well shell.
   const spindle=new THREE.Mesh(new THREE.CylinderGeometry(.12*c,.12*c,2.14*c,12),wood);
   spindle.rotation.z=Math.PI/2;spindle.position.y=2.23*c;root.add(spindle);
   const rope=new THREE.Mesh(new THREE.CylinderGeometry(.016*c,.016*c,.78*c,6),wood);
   rope.position.y=1.7*c;root.add(rope);
   const bucket=new THREE.Mesh(new THREE.CylinderGeometry(.25*c,.20*c,.36*c,12,1,true),wood);
   bucket.position.y=1.2*c;root.add(bucket);
   box(.16*c,.1*c,.18*c,1.15*c,2.25*c,0,iron);
  }
  if(id==='town_planter_001'){
   box(3*c,.5*c,1.8*c,0,.25*c,0,stone);
   const soil=new THREE.MeshStandardMaterial({color:0x463827,roughness:1});
   box(2.7*c,.07*c,1.5*c,0,.54*c,0,soil);
   const petals=[0xf1a0a7,0xffd05c,0xb68ce5,0xf5f1dc].map(color=>new THREE.MeshStandardMaterial({color,roughness:1}));
   const stem=new THREE.MeshStandardMaterial({color:0x3b793b,roughness:1});
   for(let i=0;i<22;i++){
    const x=((i*7)%23/23-.5)*2.5*c,z=((i*11)%19/19-.5)*1.3*c;
    const stalk=new THREE.Mesh(new THREE.CylinderGeometry(.025*c,.04*c,.3*c,5),stem);
    stalk.position.set(x,.73*c,z);root.add(stalk);
    const bloom=new THREE.Mesh(new THREE.IcosahedronGeometry(.13*c,1),petals[i%4]);
    bloom.position.set(x,.91*c,z);root.add(bloom);
   }
  }
  if(id==='town_crate_001'){
   if(c<=1.05){for(let i=0;i<5;i++){const x=(i-2)*.183*c;box(.177*c,.82*c,.045*c,x,.43*c,-.453*c,wood);box(.177*c,.82*c,.045*c,x,.43*c,.453*c,wood);box(.177*c,.046*c,.90*c,x,.851*c,0,wood);const z=(i-2)*.183*c;box(.045*c,.82*c,.177*c,-.453*c,.43*c,z,wood);box(.045*c,.82*c,.177*c,.453*c,.43*c,z,wood)}box(.88*c,.07*c,.88*c,0,.05*c,0,wood)}else box(.95*c,.85*c,.95*c,0,.43*c,0,wood);
   for(const x of [-.41,.41])box(.09*c,.85*c,.95*c,x*c,.43*c,0,wood);
   for(const z of [-.42,.42])box(.95*c,.105*c,.09*c,0,.76*c,z*c,wood);
   // Braces are actual inclined beams; iron pegs register the timber joints.
   for(const z of [-.49,.49]){
    const brace=new THREE.Mesh(new THREE.BoxGeometry(1.17*c,.09*c,.075*c),wood);
    brace.rotation.z=Math.atan2(.76,.86);brace.position.set(0,.45*c,z*c);root.add(brace);
   }
   for(const x of [-.36,.36])for(const y of [.13,.70])
    box(.05*c,.05*c,.022*c,x*c,y*c,.52*c,iron);
  }
  if(id==='town_notice_001'){
   // Back frame, pegged cross-members and masonry post shoes are real geometry.
   for(const x of [-.8,.8]){
    box(.29*c,.32*c,.31*c,x*c,.16*c,0,stone);
    for(const y of [1.36,2.34])box(.21*c,.15*c,.26*c,x*c,y*c,-.14*c,wood);
   }
   for(const y of [1.27,2.42])box(2.14*c,.13*c,.18*c,0,y*c,-.13*c,wood);
   for(const x of [-.69,0,.69]){
    const peg=new THREE.Mesh(new THREE.CylinderGeometry(.037*c,.037*c,.045*c,8),wood);
    peg.rotation.x=Math.PI/2;peg.position.set(x*c,2.42*c,-.245*c);root.add(peg);
   }
   for(const x of [-.8,.8])box(.16*c,2.5*c,.18*c,x*c,1.25*c,0,wood);
   box(2.1*c,1.25*c,.16*c,0,1.85*c,0,wood);
   const paper=new THREE.MeshStandardMaterial({color:0xe2d3aa,roughness:1});
   for(let i=0;i<3;i++)box(.48*c,.68*c,.025*c,(i-1)*.58*c,1.85*c,.11*c,paper);
   box(2.35*c,.15*c,.55*c,0,2.58*c,0,stone);
  }
  if(id==='town_trash_bin_001'){
   const metalMat=new THREE.MeshStandardMaterial({color:0x55564f,metalness:.68,roughness:.42});
   const body=new THREE.Mesh(new THREE.CylinderGeometry(.4*c,.34*c,1.15*c,12,1,true),metalMat);
   body.position.y=.61*c;body.castShadow=true;root.add(body);
   const bottom=new THREE.Mesh(new THREE.CylinderGeometry(.35*c,.35*c,.07*c,12),metalMat);
   bottom.position.y=.06*c;root.add(bottom);
   // Visible inner wall and dark recessed floor: open top must not show through to terrain.
   const innerMat=new THREE.MeshStandardMaterial({color:0x383a35,metalness:.52,roughness:.7,side:THREE.BackSide});
   const liner=new THREE.Mesh(new THREE.CylinderGeometry(.372*c,.314*c,1.07*c,16,1,true),innerMat);
   liner.position.y=.625*c;root.add(liner);
   const floorMat=new THREE.MeshStandardMaterial({color:0x383a35,metalness:.52,roughness:.7,side:THREE.FrontSide});
   const innerFloor=new THREE.Mesh(new THREE.CylinderGeometry(.314*c,.314*c,.018*c,16),floorMat);
   innerFloor.position.y=.105*c;root.add(innerFloor);
   // Rolled steel lip and three tapered reinforcing hoops follow the bin wall.
   const rim=new THREE.Mesh(new THREE.TorusGeometry(.4*c,.065*c,8,24),metalMat);
   rim.rotation.x=Math.PI/2;rim.position.y=1.19*c;root.add(rim);
   for(const y of [.23,.59,.96]){
    const radius=(.34+(.4-.34)*(y-.035)/1.15)*c;
    const hoop=new THREE.Mesh(new THREE.TorusGeometry(radius,.024*c,5,24),metalMat);
    hoop.rotation.x=Math.PI/2;hoop.position.y=y*c;
    hoop.castShadow=true;root.add(hoop);
   }
   // Forged longitudinal ribs are metal, not wooden strips; follow the tapered wall.
   for(let i=0;i<12;i++){const a=i*Math.PI/6;
    const rib=new THREE.Mesh(new THREE.CylinderGeometry(.017*c,.021*c,.8*c,6),metalMat);
    rib.position.set(Math.cos(a)*.371*c,.62*c,Math.sin(a)*.371*c);
    rib.rotation.z=-Math.cos(a)*.052;
    rib.rotation.x=Math.sin(a)*.052;
    rib.castShadow=true;root.add(rib);
   }
  }
  if(id==='town_handcart_001'){
   // Load-bearing longitudinal chassis rails and axle sleeves, not floating trim.
   for(const z of [-.56,.56])box(3.15*c,.19*c,.18*c,0,.91*c,z*c,wood);
   const axle=new THREE.Mesh(new THREE.CylinderGeometry(.095*c,.095*c,2.26*c,12),iron);
   axle.rotation.x=Math.PI/2;axle.position.y=.58*c;root.add(axle);
   for(const z of [-1.04,1.04]){
    const hub=new THREE.Mesh(new THREE.CylinderGeometry(.21*c,.21*c,.23*c,12),iron);
    hub.rotation.x=Math.PI/2;hub.position.set(0,.58*c,z*c);root.add(hub);
   }
   box(2.8*c,.23*c,1.65*c,0,1.08*c,0,wood);
   for(const z of [-.73,.73])box(2.9*c,.46*c,.14*c,0,1.42*c,z*c,wood);
   for(const x of [-1.33,1.33])box(.13*c,.46*c,1.6*c,x*c,1.42*c,0,wood);
   for(const z of [-1.04,1.04]){
    const wheel=new THREE.Mesh(new THREE.TorusGeometry(.56*c,.15*c,8,16),wood);
    wheel.position.set(0,.58*c,z*c);root.add(wheel);
    for(let i=0;i<6;i++){const a=i*Math.PI/3;
     const spoke=new THREE.Mesh(new THREE.BoxGeometry(.08*c,.95*c,.08*c),wood);
     spoke.position.set(0,.58*c,z*c);spoke.rotation.z=a;root.add(spoke);
    }
   }
   for(const z of [-.5,.5])box(1.8*c,.1*c,.1*c,2*c,.93*c,z*c,wood);
  }
  if(id==='stone_fence_001'){
   // Split coping into bonded courses with recessed vertical mortar joints.
   const mortarJoint=new THREE.MeshStandardMaterial({color:0x68645e,roughness:1});
   for(const y of [.42,.91])for(let i=0;i<8;i++){
    const x=(-1.29+i*.37)*c;
    box(.025*c,.235*c,.255*c,x,y*c,0,mortarJoint);
   }
   for(const x of [-1.3,0,1.3])box(.39*c,.055*c,.39*c,x*c,1.43*c,0,stone);
   for(const x of [-1.3,0,1.3]){
    box(.32*c,1.25*c,.32*c,x*c,.625*c,0,stone);
    box(.43*c,.16*c,.43*c,x*c,1.32*c,0,stone);
   }
   for(const y of [.42,.91])box(3*c,.23*c,.25*c,0,y*c,0,stone);
  }
  if(id==='town_fence_001'){
   // Through-bolted rail/post joints and beveled post caps.
   for(const x of [-1.3,0,1.3]){
    const cap=new THREE.Mesh(new THREE.ConeGeometry(.145*c,.16*c,4),wood);
    cap.rotation.y=Math.PI/4;cap.position.set(x*c,1.37*c,0);root.add(cap);
    for(const y of [.45,.95]){
     const pin=new THREE.Mesh(new THREE.CylinderGeometry(.032*c,.032*c,.2*c,8),iron);
     pin.rotation.x=Math.PI/2;pin.position.set(x*c,y*c,.12*c);root.add(pin);
    }
   }
   for(const x of [-1.3,0,1.3])box(.16*c,1.3*c,.16*c,x*c,.65*c,0,wood);
   for(const y of [.45,.95])box(3*c,.13*c,.15*c,0,y*c,0,wood);
  }
  if(id==='stone_archway_001'){
   for(const sign of [-1,1]){
    box(.68*c,3.5*c,.9*c,sign*2*c,1.75*c,0,stone);
    box(.93*c,.3*c,1.1*c,sign*2*c,3.5*c,0,stone);
   }
   for(let i=0;i<=10;i++){
    const theta=Math.PI-i*Math.PI/10;
    const arch=new THREE.Mesh(new THREE.BoxGeometry(.56*c,.48*c,1.0*c),stone);
    arch.position.set(Math.cos(theta)*2*c,3.4*c+Math.sin(theta)*2*c,0);
    arch.rotation.z=theta-Math.PI/2;arch.castShadow=true;arch.receiveShadow=true;
    root.add(arch);
   }
   box(.65*c,.68*c,1.1*c,0,5.45*c,0,stone).name='arch_keystone';
  }
  if(id==='stone_steps_001'){
   for(let i=0;i<7;i++)box(3.8*c,(i+1)*.16*c,.46*c,0,(i+1)*.08*c,(i-3)*.40*c,stone);
   for(const x of [-1.95,1.95])box(.23*c,1.25*c,3*c,x*c,.65*c,0,stone);
  }
  if(id==='wooden_watchtower_001'){
   for(const x of [-1.65,1.65])for(const z of [-1.65,1.65])box(.28*c,5.1*c,.28*c,x*c,2.55*c,z*c,wood);
   box(3.8*c,.28*c,3.8*c,0,4*c,0,wood);
   for(let i=0;i<9;i++)box(.13*c,.1*c,.25*c,-1.65*c,(i+.5)*.46*c,1.05*c,wood);
   for(const side of [-1,1]){
    box(.16*c,1.1*c,3.9*c,side*1.9*c,4.6*c,0,wood);
    box(3.9*c,1.1*c,.16*c,0,4.6*c,side*1.9*c,wood);
   }
   const cap=new THREE.Mesh(new THREE.ConeGeometry(3*c,2.1*c,4),cottageMaterial('roof'));
   cap.rotation.y=Math.PI/4;cap.position.y=6*c;cap.castShadow=true;root.add(cap);
  }
  if(id==='stone_column_001'){
   box(.94*c,.32*c,.94*c,0,.16*c,0,stone);
   const column=new THREE.Mesh(new THREE.CylinderGeometry(.32*c,.37*c,3.5*c,16),stone);
   column.position.y=2.0*c;column.castShadow=true;root.add(column);
   box(1.05*c,.38*c,1.05*c,0,3.95*c,0,stone);
   for(let i=0;i<12;i++){
    const angle=i*Math.PI/6;
    const flute=new THREE.Mesh(new THREE.CylinderGeometry(.026*c,.026*c,3.15*c,5),stone);
    flute.position.set(Math.cos(angle)*.345*c,2*c,Math.sin(angle)*.345*c);root.add(flute);
   }
  }
  if(id==='wall_torch_001'){
   box(.12*c,2.6*c,.12*c,0,1.3*c,0,iron);
   box(.85*c,.12*c,.22*c,0,2.3*c,0,iron);
   const flame=new THREE.Mesh(new THREE.ConeGeometry(.32*c,1.05*c,12),light);
   flame.position.y=2.98*c;flame.castShadow=false;root.add(flame);
   const ember=new THREE.Mesh(new THREE.IcosahedronGeometry(.17*c,1),new THREE.MeshBasicMaterial({color:0xffc14a}));
   ember.position.y=2.66*c;root.add(ember);
  }
  if(id==='haystack_001'){
   const straw=new THREE.MeshStandardMaterial({color:0xbca05c,roughness:1,flatShading:true});
   const darkStraw=new THREE.MeshStandardMaterial({color:0x88733e,roughness:1,flatShading:true});
   const pile=new THREE.Mesh(new THREE.ConeGeometry(1.45*c,2.6*c,9,3),straw);
   pile.position.y=1.3*c;pile.castShadow=true;root.add(pile);
   for(let i=0;i<12;i++){
    const angle=i*Math.PI/6,r=(.4+(i%4)*.12)*c;
    const strawStem=new THREE.Mesh(new THREE.BoxGeometry(.08*c,.06*c,1.3*c),i%3?straw:darkStraw);
    strawStem.position.set(Math.cos(angle)*r,.6*c+(i%3)*.35*c,Math.sin(angle)*r);
    strawStem.rotation.y=angle;strawStem.rotation.x=.28;root.add(strawStem);
   }
  }
  if(id==='inn_sign_001'){
   box(.18*c,3.4*c,.18*c,-.7*c,1.7*c,0,wood);
   box(1.8*c,.17*c,.17*c,.13*c,3.1*c,0,iron);
   for(const x of [-.38,.8])box(.065*c,.48*c,.06*c,x*c,2.8*c,0,iron);
   const sign=box(1.55*c,1.1*c,.13*c,.22*c,2.13*c,0,wood);sign.name='inn_signboard';
   const emblem=new THREE.Mesh(new THREE.TorusGeometry(.3*c,.065*c,8,18),light);
   emblem.position.set(.22*c,2.15*c,.1*c);root.add(emblem);
  }
  if(id==='fountain_001'){
   for(const [radius,height,y,mat] of [[3.3,.5,.25,stone],[2.8,.14,.58,water],[1.35,.8,.95,stone],[.7,1.6,2.1,stone]]){
    const m=new THREE.Mesh(new THREE.CylinderGeometry(radius*cellSize,radius*cellSize,height*cellSize,24),mat);
    m.position.y=y*cellSize;m.castShadow=true;root.add(m);
   }
   for(let i=0;i<8;i++){const a=i*Math.PI/4;box(.42*cellSize,.9*cellSize,.42*cellSize,Math.sin(a)*2.9*cellSize,.85*cellSize,Math.cos(a)*2.9*cellSize,stone)}
  }else if(id==='market_stall_001'){
   for(const x of [-2,2])for(const z of [-1.4,1.4])box(.18*cellSize,3*cellSize,.18*cellSize,x*cellSize,1.5*cellSize,z*cellSize,wood);
   box(4.4*cellSize,.2*cellSize,2.7*cellSize,0,1.45*cellSize,0,wood);
   for(let i=0;i<8;i++)box(.54*cellSize,.12*cellSize,3.6*cellSize,(i-3.5)*.56*cellSize,3.1*cellSize,0,i%2?cloth:stone);
   for(let i=0;i<9;i++){const m=new THREE.Mesh(new THREE.SphereGeometry(.22*cellSize,6,4),new THREE.MeshStandardMaterial({color:i%2?0xb78a46:0x65944a}));m.position.set(((i%3)-1)*.8*cellSize,1.8*cellSize,(Math.floor(i/3)-1)*.6*cellSize);root.add(m)}
  }else if(id==='street_lamp_001'){
   const metal=new THREE.MeshStandardMaterial({color:0x303b39,metalness:.78,roughness:.42}),brass=new THREE.MeshStandardMaterial({color:0x89734c,metalness:.75,roughness:.38}),glass=new THREE.MeshStandardMaterial({color:0xdabf8d,roughness:.23,metalness:.05,transparent:true,opacity:.32,depthWrite:false,side:THREE.DoubleSide}),flame=new THREE.MeshStandardMaterial({color:0xffdf9b,emissive:0xffaf46,emissiveIntensity:1.6,roughness:.45});
   const mesh=(g,m,x,y,z,name)=>{const o=new THREE.Mesh(g,m);o.position.set(x*c,y*c,z*c);o.name=name;o.castShadow=m!==glass;root.add(o);return o};
   const lathe=(points,m,name)=>mesh(new THREE.LatheGeometry(points.map(([r,y])=>new THREE.Vector2(r*c,y*c)),16),m,0,0,0,name);
   lathe([[.34,0],[.34,.07],[.30,.12],[.23,.16],[.19,.23],[.16,.32],[.12,.48],[.105,.75],[.075,3.13],[.13,3.21],[.16,3.31]],metal,'cast_iron_fluted_post');
   for(const y of [.17,.34,.72,3.12,3.25])mesh(new THREE.CylinderGeometry(.15*c,.15*c,.045*c,16),brass,0,y,0,'cast_brass_collar');
   lathe([[.13,3.27],[.27,3.37],[.28,3.43],[.21,3.49]],metal,'lantern_lower_gallery');
   for(let n=0;n<6;n++){const a=n*Math.PI/3,b=a+Math.PI/3;const x=Math.cos(a),z=Math.sin(a),xx=Math.cos(b),zz=Math.sin(b);const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute([x*.23,3.46,z*.23,xx*.23,3.46,zz*.23,xx*.34,4.08,zz*.34,x*.34,4.08,z*.34].map(v=>v*c),3));g.setIndex([0,1,2,0,2,3]);g.computeVertexNormals();mesh(g,glass,0,0,0,'glazed_lantern_panel');const lo=new THREE.Vector3(x*.23,3.46,z*.23),hi=new THREE.Vector3(x*.34,4.08,z*.34),d=hi.clone().sub(lo),mid=lo.clone().add(hi).multiplyScalar(.5);const bar=mesh(new THREE.CylinderGeometry(.018*c,.018*c,d.length()*c,6),metal,mid.x,mid.y,mid.z,'lantern_frame');bar.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),d.normalize())}
   lathe([[.35,4.06],[.39,4.10],[.35,4.15],[.12,4.38],[.06,4.42]],metal,'six_sided_lantern_roof');
   mesh(new THREE.SphereGeometry(.075*c,12,8),brass,0,4.45,0,'finial');
   mesh(new THREE.CylinderGeometry(.08*c,.11*c,.13*c,10),brass,0,3.57,0,'oil_burner');const f=mesh(new THREE.SphereGeometry(.065*c,10,8),flame,0,3.72,0,'street_lamp_bulb');f.scale.y=2.0;
  }

  // New batch-center catalog assets are authored once for both preview and game.
  if(id==='town_firewood_001'){
   // Split, tapered logs have uneven facets and visible cut end grain; the
   // shared footprint stays unchanged for town placement and collision.
   const endGrain=new THREE.MeshStandardMaterial({color:0xb99a6e,roughness:.94,metalness:0});
   const heartwood=new THREE.MeshStandardMaterial({color:0x765339,roughness:.98,metalness:0});
   for(let row=0;row<3;row++)for(let i=0;i<5-row;i++){
    const n=row*5+i, radius=(.145+(n%3)*.013)*c;
    const length=(2.08+(n%4)*.045)*c;
    const geometry=new THREE.CylinderGeometry(radius*.91,radius,length,9,2);
    const position=geometry.attributes.position;
    // Shift the middle ring to suggest natural bowing, not a perfect dowel.
    for(let v=0;v<position.count;v++){
     const y=position.getY(v);
     if(Math.abs(y)<length*.15)position.setX(v,position.getX(v)+((n%2)?-.045:.045)*c);
    }
    geometry.computeVertexNormals();
    const log=new THREE.Mesh(geometry,wood);
    log.rotation.z=Math.PI/2;
    log.rotation.y=((n%3)-1)*.065;
    log.position.set(0,(.16+row*.29)*c,(i-(4-row)/2)*.35*c);
    log.castShadow=true;root.add(log);
    for(const side of [-1,1]){
     const cut=new THREE.Mesh(new THREE.CircleGeometry(radius*.90,9),endGrain);
     cut.rotation.y=side*Math.PI/2;
     cut.position.set(log.position.x+side*length*.50,log.position.y,log.position.z);
     root.add(cut);
     const ring=new THREE.Mesh(new THREE.TorusGeometry(radius*.54,.012*c,4,9),heartwood);
     ring.rotation.y=Math.PI/2;
     ring.position.set(log.position.x+side*(length*.50+.003*c),log.position.y,log.position.z);
     root.add(ring);
    }
   }
  }
  if(id==='town_water_trough_001'){
   // Realistic stave-built livestock trough: individually beveled horizontal
   // courses, recessed joints and iron tie straps, while retaining footprint.
   box(2.8*c,.15*c,1.4*c,0,.1*c,0,wood);
   const staveGeometry=new THREE.BoxGeometry(1,1,1);
   const jointWood=new THREE.MeshStandardMaterial({color:0x39291d,roughness:.96});
   for(const z of [-.73,.73]){
    for(let course=0;course<3;course++){
     const y=(.23+course*.28)*c;
     const plank=new THREE.Mesh(staveGeometry,wood);
     plank.scale.set(2.9*c,.265*c,.13*c);
     plank.position.set(0,y,z*c);root.add(plank);
     if(course<2)box(2.88*c,.014*c,.136*c,0,(.365+course*.28)*c,z*c,jointWood);
    }
    box(2.96*c,.09*c,.19*c,0,.93*c,z*c,wood);
    for(const x of [-1.05,1.05]){
     box(.075*c,.76*c,.155*c,x*c,.53*c,z*c+(z>0?.08:-.08)*c,iron);
    }
   }
   for(const x of [-1.4,1.4]){
    for(let course=0;course<3;course++)
     box(.14*c,.265*c,1.5*c,x*c,(.23+course*.28)*c,0,wood);
   }
   for(const x of [-1.40,1.40])for(const z of [-.72,.72])
    box(.18*c,1.09*c,.18*c,x*c,.55*c,z*c,wood);
   box(2.67*c,.035*c,1.3*c,0,.61*c,0,water);
  }
  if(id==='town_signpost_001'){
   box(.22*c,3.6*c,.22*c,0,1.8*c,0,wood);
   box(2.55*c,.45*c,.13*c,.45*c,2.75*c,0,wood);
   box(1.9*c,.44*c,.13*c,-.4*c,2*c,0,wood);
   for(const [x,y,direction] of [[1.72,2.75,1],[-1.38,2,-1]]){
    const tip=new THREE.Mesh(new THREE.ConeGeometry(.25*c,.46*c,3),wood);
    tip.rotation.z=direction*-Math.PI/2;tip.position.set(x*c,y*c,0);root.add(tip);
   }
   for(const y of [2,2.75]){
    const peg=new THREE.Mesh(new THREE.CylinderGeometry(.065*c,.065*c,.15*c,8),iron);
    peg.rotation.x=Math.PI/2;peg.position.set(0,y*c,.10*c);root.add(peg);
   }
  }
  if(id==='town_sacks_001'){
   // Shared lathed cloth profile: flat base, stuffed belly, gathered neck and
   // open collar. Unlike the old ellipsoids, the bottom sits on its own plane.
   const burlap=new THREE.MeshStandardMaterial({color:0x9d8867,roughness:.98,metalness:0,side:THREE.DoubleSide});
   const twine=new THREE.MeshStandardMaterial({color:0x66513a,roughness:1,metalness:0});
   const profile=[[0,0],[.24,0],[.30,.025],[.36,.06],[.41,.13],[.43,.18],[.46,.31],[.445,.38],[.46,.43],[.44,.55],[.41,.69],[.355,.76],[.32,.81],[.235,.86],[.19,.88],[.14,.94],[.17,1.00]].map(([r,y])=>new THREE.Vector2(r*c,y*c));
   const bagGeometry=new THREE.LatheGeometry(profile,16);
   const cordGeometry=new THREE.TorusGeometry(.165*c,.022*c,6,16);
   // Twine is actually tied: a raised knot and two short hanging ends.
   // Shared geometries/material avoid a per-sack allocation and preserve the
   // existing batched draw-mesh path for the five sacks.
   const knotGeometry=new THREE.SphereGeometry(.045*c,8,6);
   const tailGeometry=new THREE.CylinderGeometry(.012*c,.018*c,.19*c,6);
   for(let i=0;i<5;i++){
    const x=((i%2)*.86-.43)*c,z=((i%3)-1)*.2*c;
    const y=Math.floor(i/2)*.58*c;
    const sack=new THREE.Mesh(bagGeometry,burlap);
    sack.scale.set(1,1,.85);sack.position.set(x,y,z);sack.castShadow=true;sack.receiveShadow=true;root.add(sack);
    const cord=new THREE.Mesh(cordGeometry,twine);
    cord.rotation.x=Math.PI/2;cord.scale.y=.85;cord.position.set(x,y+.905*c,z);cord.castShadow=true;root.add(cord);
    const knot=new THREE.Mesh(knotGeometry,twine);
    knot.position.set(x+.145*c,y+.916*c,z+.025*c);knot.castShadow=true;root.add(knot);
    for(const side of [-1,1]){
     const tail=new THREE.Mesh(tailGeometry,twine);
     tail.position.set(x+(.145+side*.036)*c,y+.806*c,z+.035*c);
     tail.rotation.z=side*.22;tail.castShadow=true;root.add(tail);
    }
   }
  }
  if(id==='town_stone_pile_001'){
   for(let i=0;i<12;i++){
    const rock=new THREE.Mesh(new THREE.DodecahedronGeometry((.3+(i%4)*.1)*c),stone);
    rock.scale.set(1.2,.72,.94);rock.rotation.set(i*.11,i*.43,i*.09);
    rock.position.set(((i*7)%11-5)*.25*c,(.25+Math.floor(i/7)*.45)*c,((i*3)%7-3)*.28*c);root.add(rock);
   }
  }
  if(id==='town_brazier_001'){
   for(const x of [-.58,.58])for(const z of [-.58,.58])box(.13*c,.9*c,.13*c,x*c,.45*c,z*c,iron);
   const cup=new THREE.Mesh(new THREE.CylinderGeometry(.88*c,.6*c,.4*c,16),iron);
   cup.position.y=1*c;root.add(cup);
   const flame=new THREE.Mesh(new THREE.ConeGeometry(.38*c,.6*c,10),light);
   flame.position.y=1.49*c;root.add(flame);
  }
  if(id==='town_herb_garden_001'){
   const earth=new THREE.MeshStandardMaterial({color:0x58432e,roughness:1});
   const leaves=new THREE.MeshStandardMaterial({color:0x468044,roughness:1});
   box(3.8*c,.15*c,2.8*c,0,.09*c,0,earth);
   for(const x of [-1.9,1.9])box(.15*c,.25*c,2.95*c,x*c,.2*c,0,wood);
   for(const z of [-1.43,1.43])box(3.95*c,.25*c,.15*c,0,.2*c,z*c,wood);
   // Each herb has a tapering stem and six paired leaves, rooted above the soil.
   // Shared geometry and materials keep the 24 plants inexpensive to batch.
   const stemMat=new THREE.MeshStandardMaterial({color:0x52783b,roughness:.92,metalness:0});
   const stemGeo=new THREE.CylinderGeometry(.018*c,.044*c,.52*c,5,3);
   // Pointed, double-sided leaf blades replace the oval sphere primitives.
   // Geometry is shared by all 144 leaves; the raised midrib catches grazing light.
   const leafGeo=new THREE.BufferGeometry();
   leafGeo.setAttribute('position',new THREE.Float32BufferAttribute([
    0,0,0, .42,.07,-.30, 1,0,0,
    0,0,0, 1,0,0, .42,.07,.30,
    0,0,0, 1,0,0, .42,.07,-.30,
    0,0,0, .42,.07,.30, 1,0,0
   ],3));
   leafGeo.computeVertexNormals();
   for(let x=0;x<6;x++)for(let z=0;z<4;z++){
    const px=(x-2.5)*.58*c,pz=(z-1.5)*.58*c;
    const stem=new THREE.Mesh(stemGeo,stemMat);
    stem.position.set(px,.41*c,pz);stem.rotation.z=((x+z)%3-1)*.10;
    root.add(stem);
    for(let n=0;n<6;n++){
     const a=n*Math.PI*2/6+(x+z)*.23;
     const leaf=new THREE.Mesh(leafGeo,leaves);
     leaf.scale.set(.25*c,.25*c,.20*c);
     leaf.position.set(px+Math.cos(a)*.115*c,(.28+n*.055)*c,pz+Math.sin(a)*.115*c);
     leaf.rotation.y=-a;leaf.rotation.z=(n%2?-.20:.20);
     root.add(leaf);
    }
   }
   root.userData.passable=true;
  }
  // New detailed props are authored from many pieces but submitted as just a
  // few material batches. Geometry still comes from the physical object BOM.
  if(new Set(['stone_archway_001','stone_steps_001','wooden_watchtower_001',
   'stone_column_001','wall_torch_001','haystack_001','inn_sign_001',
   'town_well_001','town_crate_001',
    'town_firewood_001','town_water_trough_001','town_signpost_001',
   'town_sacks_001','town_stone_pile_001','town_brazier_001','town_herb_garden_001']).has(id)){
   const batches=new Map();
   for(const child of [...root.children]){
    if(!child.isMesh||Array.isArray(child.material))continue;
    child.updateMatrix();
    const geom=c<=1.05&&child.geometry.index?child.geometry.toNonIndexed():child.geometry.clone();geom.applyMatrix4(child.matrix);
    if(!batches.has(child.material))batches.set(child.material,[]);
    batches.get(child.material).push({child,geom});
   }
   for(const [material,items] of batches){
    if(items.length<2){items[0].geom.dispose();continue}
    const joined=mergeGeometries(items.map(item=>item.geom),false);
    items.forEach(item=>item.geom.dispose());
    if(!joined)continue;
    for(const item of items){root.remove(item.child);item.child.geometry.dispose()}
    const mesh=new THREE.Mesh(joined,material);mesh.name='baked_catalog_parts';
    mesh.castShadow=true;mesh.receiveShadow=true;root.add(mesh);
   }
   root.userData.drawMeshes=root.children.filter(child=>child.isMesh).length;
  }
  root.userData.catalogId=id;root.userData.footprint={lengthCells:OBJECT_CATALOG[id].widthCells,widthCells:OBJECT_CATALOG[id].depthCells};
  root.userData.passable=OBJECT_CATALOG[id].passable===true;
  return root;
 }
 if(OBJECT_CATALOG[id].kind==='town_building'){
  const info=OBJECT_CATALOG[id],root=new THREE.Group();root.name=id;
  const w=info.widthCells*cellSize,d=info.depthCells*cellSize;
  const castle=id==='castle_001',church=id==='church_001',inn=id==='inn_001';
  const h=(castle?18:church?7:5.5)*cellSize,thick=.38*cellSize;
  const mats={
   stone:[0xeeeeea,0xffffff,0xd7ddd9,0xf1eae2].map(color=>cottageMaterial('stone',color)),
   wood:cottageMaterial('wood',0xffffff),
   dark:cottageMaterial('wood',0xc4b9a6),
   glass:new THREE.MeshStandardMaterial({color:0x709aaa,roughness:.29,metalness:.12,transparent:true,opacity:.78}),
   gold:new THREE.MeshStandardMaterial({color:0xc9a65b,roughness:.65}),
   roof:[0xd7d7d7,0xe3e3e3,0xc5c5c5,0xf0f0f0].map(color=>cottageMaterial('roof',color)),
   blue:[0x8c9eb6,0xa4b5cc,0x8196b2].map(color=>cottageMaterial('roof',color))
  };
  const mesh=(parent,ww,hh,dd,x,y,z,mat)=>{const detail=parent.name==='architectural_details'&&Math.min(ww,hh,dd)>.05*cellSize&&Math.max(ww,hh,dd)<3.5*cellSize;const m=new THREE.Mesh(detail?propBox(ww,hh,dd):new THREE.BoxGeometry(ww,hh,dd),mat);m.position.set(x,y,z);m.castShadow=true;m.receiveShadow=true;parent.add(m);return m};
  // Three catalogued mansions with distinctive facades, roofs and grounds.
  if(id.startsWith('manor_')){
   const noble=id==='manor_noble_001',merchant=id==='manor_merchant_001';
   const estate=id==='manor_garden_001';
   const baseH=(noble?7.5:merchant?7:8)*cellSize;
   const masonry=noble?mats.stone[1]:merchant?mats.stone[2]:mats.stone[0];
   const roofMat=noble?mats.blue[0]:merchant?mats.roof[0]:mats.blue[2];
   const walls=new THREE.Group();walls.name='walls';root.add(walls);
   const roof=new THREE.Group();roof.name='removable_roof';root.add(roof);
   const details=new THREE.Group();details.name='architectural_details';root.add(details);
   // Deep continuous plinth hides terrain gaps on sloping/previously unlevelled plots.
   mesh(root,w,2.8*cellSize,d,0,-1.28*cellSize,0,mats.stone[1]).name='manor_foundation';
   mesh(root,w,.22*cellSize,d,0,.04*cellSize,0,mats.stone[0]).name='walkable_floor';
   const bodyW=w-(estate?5:3)*cellSize,bodyD=d-(estate?4:2)*cellSize;
   const front=bodyD/2;
   mesh(walls,bodyW,.3*cellSize,bodyD,0,.15*cellSize,0,mats.stone[0]);
   // Door and second-storey windows are actual voids in the outer wall,
   // not dark decals pasted over an impenetrable masonry slab.
   const manorWallPitch=1.10*cellSize;
   const masonryRows=Math.ceil(baseH/manorWallPitch);
   const secondStoreyWindow=(coord,y,span)=>{
    if(y<baseH*.59||y>baseH*.84)return false;
    const n=Math.round(Math.abs(coord)/(1.6*cellSize));
    return n>0&&n<=3&&Math.abs(Math.abs(coord)-n*1.6*cellSize)<.57*cellSize&&
     Math.abs(coord)<span/2-.65*cellSize;
   };
   for(let row=0;row<masonryRows;row++){
    const yy=(row+.5)*baseH/masonryRows,hh=baseH/masonryRows*.985;
    const colsX=Math.ceil(bodyW/manorWallPitch),colsZ=Math.ceil(bodyD/manorWallPitch);
    for(let col=0;col<colsX;col++){
     const xx=-bodyW/2+(col+.5)*bodyW/colsX;
     const door=Math.abs(xx)<1.5*cellSize&&yy<3.8*cellSize;
     const window=secondStoreyWindow(xx,yy,bodyW);
     if(!door&&!window)mesh(walls,bodyW/colsX*.985,hh,.36*cellSize,xx,yy,front,masonry);
     if(!window)mesh(walls,bodyW/colsX*.985,hh,.36*cellSize,xx,yy,-front,masonry);
    }
    for(let col=0;col<colsZ;col++){
     const zz=-bodyD/2+(col+.5)*bodyD/colsZ;
     if(secondStoreyWindow(zz,yy,bodyD))continue;
     for(const side of [-1,1])mesh(walls,.36*cellSize,hh,bodyD/colsZ*.985,side*bodyW/2,yy,zz,masonry);
    }
   }
   const glass=new THREE.MeshStandardMaterial({color:noble?0x9bbdd0:0x9db6a6,metalness:.15,roughness:.2,transparent:true,opacity:.78});
   for(const side of [-1,1]){
    for(let n=0;n<3;n++){
     const x=side*(3.1+n*1.6)*cellSize;
     if(Math.abs(x)>bodyW/2-cellSize)continue;
     for(const yy of [2.7,5.3]){
      // One open shutter and a half-pane leave the upper-storey aperture clear.
      mesh(details,(yy>4?.39:1.05)*cellSize,1.45*cellSize,.11*cellSize,
       x+(yy>4?.30:0)*cellSize,yy*cellSize,front+.23*cellSize,glass);
      mesh(details,1.25*cellSize,.14*cellSize,.24*cellSize,x,(yy-.8)*cellSize,front+.27*cellSize,mats.stone[0]);
      mesh(details,.11*cellSize,1.5*cellSize,.15*cellSize,x,yy*cellSize,front+.34*cellSize,mats.wood);mesh(details,1.16*cellSize,.10*cellSize,.18*cellSize,x,yy*cellSize,front+.33*cellSize,mats.dark);mesh(details,1.26*cellSize,.16*cellSize,.29*cellSize,x,(yy+.80)*cellSize,front+.28*cellSize,mats.stone[1]);
     }
    }
   }
   for(const side of [-1,1])for(const z of [-bodyD*.24,0,bodyD*.24]){
    if(Math.abs(z)>bodyD/2-1.1*cellSize)continue;
    const x=side*(bodyW/2+.13*cellSize),y=baseH*.72;
    for(const edge of [-1,1])mesh(details,.3*cellSize,1.7*cellSize,.16*cellSize,x,y,z+edge*.75*cellSize,mats.wood);
    mesh(details,.28*cellSize,.14*cellSize,1.6*cellSize,x,y-.89*cellSize,z,mats.stone[0]);
    mesh(details,.28*cellSize,.14*cellSize,1.6*cellSize,x,y+.89*cellSize,z,mats.stone[0]);
   }
   for(const side of [-1,1]){
    mesh(details,.34*cellSize,baseH+.6*cellSize,.45*cellSize,side*bodyW/2,baseH/2,front+.05*cellSize,mats.stone[0]);
    mesh(details,.36*cellSize,3.6*cellSize,.45*cellSize,side*1.5*cellSize,1.8*cellSize,front+.12*cellSize,mats.stone[0]);
   }
   mesh(details,3.3*cellSize,.4*cellSize,1.8*cellSize,0,.25*cellSize,front+1.1*cellSize,mats.stone[0]);
   for(let n=0;n<3;n++)mesh(details,3.3*cellSize,.2*cellSize,.55*cellSize,0,.12*cellSize,front+(1.7+n*.55)*cellSize,mats.stone[1]);
   const rise=(noble?4:merchant?3.1:4.7)*cellSize;
   const half=bodyW/2+.5*cellSize;
   const angle=Math.atan2(rise,half);
   // Roof surface height at any lateral x. Attach roof furniture to this plane.
   const roofYAt=x=>baseH+rise*(1-Math.min(1,Math.abs(x)/half));
   for(const side of [-1,1]){
    const panel=mesh(roof,Math.hypot(half,rise),.23*cellSize,bodyD+1.2*cellSize,side*half/2,baseH+rise/2,0,roofMat);
    panel.rotation.z=-side*angle;
   }
   mesh(roof,.4*cellSize,.32*cellSize,bodyD+1.2*cellSize,0,baseH+rise,0,mats.stone[0]);
   if(noble){
    for(const side of [-1,1]){
     mesh(details,.9*cellSize,3*cellSize,.9*cellSize,side*(bodyW/2-1*cellSize),roofYAt(side*(bodyW/2-1*cellSize))+.85*cellSize,-front+.8*cellSize,mats.stone[1]);
    }
   }
   if(merchant){
    for(let n=-2;n<=2;n++)mesh(details,1.2*cellSize,.7*cellSize,.8*cellSize,n*1.5*cellSize,1.1*cellSize,front+1.1*cellSize,mats.wood);
    mesh(details,4*cellSize,.5*cellSize,.3*cellSize,0,baseH-.7*cellSize,front+.5*cellSize,mats.wood);
   }
   if(estate){
    for(const side of [-1,1]){
     mesh(details,.32*cellSize,1.4*cellSize,bodyD*.7,side*(w/2-.6*cellSize),.7*cellSize,0,mats.stone[1]);
     for(const z of [-bodyD*.3,0,bodyD*.3]){
      mesh(details,1.1*cellSize,.5*cellSize,1.1*cellSize,side*(w/2-1.2*cellSize),.3*cellSize,z,mats.stone[0]);
     }
    }
    mesh(details,3.8*cellSize,.2*cellSize,3*cellSize,0,.12*cellSize,front+2.3*cellSize,mats.stone[1]);
   }
   // Luxury architectural layer: cornices, pediments, gilded entrance,
   // roof dormers, wrought iron balconies and a landscaped forecourt.
   const gilded=new THREE.MeshStandardMaterial({color:0xc6a04b,metalness:.72,roughness:.28});
   const iron=new THREE.MeshStandardMaterial({color:0x2d3238,metalness:.7,roughness:.4});
   const velvet=new THREE.MeshStandardMaterial({color:merchant?0x743e27:0x662d49,roughness:.93});
   const hedge=new THREE.MeshStandardMaterial({color:0x355e34,roughness:1});
   const marble=cottageMaterial('stone',0xe7dfc9);
   const cylinder=(parent,radius,height,x,y,z,mat,segments=12)=>{
    const m=new THREE.Mesh(new THREE.CylinderGeometry(radius,radius,height,segments),mat);
    m.position.set(x,y,z);m.castShadow=true;m.receiveShadow=true;parent.add(m);return m;
   };
   // Classical cornice bands and string courses on every elevation.
   for(const yy of [3.75,baseH/cellSize-.22]){
    mesh(details,bodyW+.65*cellSize,.23*cellSize,.55*cellSize,0,yy*cellSize,front,mats.stone[0]);
    mesh(details,bodyW+.65*cellSize,.23*cellSize,.55*cellSize,0,yy*cellSize,-front,mats.stone[0]);
    for(const side of [-1,1])mesh(details,.55*cellSize,.23*cellSize,bodyD+.6*cellSize,side*bodyW/2,yy*cellSize,0,mats.stone[0]);
   }
   // Deeply recessed double doors, golden fittings, and a portico.
   for(const side of [-1,1]){
    mesh(details,1.25*cellSize,3.15*cellSize,.16*cellSize,side*.67*cellSize,1.7*cellSize,front-.09*cellSize,mats.dark);
    cylinder(details,.09*cellSize,.12*cellSize,side*.28*cellSize,1.7*cellSize,front+.09*cellSize,gilded);
    const colX=side*2.05*cellSize;
    cylinder(details,.29*cellSize,3.8*cellSize,colX,2.05*cellSize,front+1.35*cellSize,marble);
    cylinder(details,.43*cellSize,.34*cellSize,colX,4.08*cellSize,front+1.35*cellSize,marble);
    cylinder(details,.45*cellSize,.34*cellSize,colX,.22*cellSize,front+1.35*cellSize,marble);
   }
   mesh(details,5.1*cellSize,.35*cellSize,2.5*cellSize,0,4.35*cellSize,front+1.3*cellSize,marble);
   mesh(details,4.4*cellSize,.25*cellSize,.3*cellSize,0,4.95*cellSize,front+2.3*cellSize,gilded);
   // Two upper-floor balconies with balusters, flower planters and trim.
   for(const side of [-1,1]){
    const bx=side*Math.min(bodyW*.31,4.3*cellSize);
    mesh(details,2.8*cellSize,.25*cellSize,1.1*cellSize,bx,4.15*cellSize,front+.7*cellSize,marble);
    for(let n=-3;n<=3;n++)cylinder(details,.065*cellSize,.85*cellSize,bx+n*.39*cellSize,4.7*cellSize,front+1.15*cellSize,iron,8);
    mesh(details,2.9*cellSize,.12*cellSize,.13*cellSize,bx,5.16*cellSize,front+1.15*cellSize,iron);
    mesh(details,2.2*cellSize,.3*cellSize,.42*cellSize,bx,4.32*cellSize,front+1.24*cellSize,mats.wood);
    for(let n=-3;n<=3;n++)cylinder(details,.17*cellSize,.42*cellSize,bx+n*.3*cellSize,4.62*cellSize,front+1.25*cellSize,hedge,7);
   }
   // Dormer windows with triangular roof caps.
   for(const x of [-bodyW*.28,0,bodyW*.28]){
    const z=front*.48;
    const dormerBase=roofYAt(x)-.38*cellSize;
    const dormer=mesh(roof,1.55*cellSize,1.55*cellSize,.6*cellSize,x,dormerBase+.75*cellSize,z,mats.stone[0]);
    mesh(roof,1.1*cellSize,.95*cellSize,.12*cellSize,x,dormerBase+.85*cellSize,z+.35*cellSize,glass);
    const cap=mesh(roof,2*cellSize,.18*cellSize,1.2*cellSize,x,dormerBase+1.6*cellSize,z,roofMat);
    cap.rotation.z=x<0?.2:-.2;
   }
   // Roof finials and substantial stone chimneys.
   for(const side of [-1,1]){
    const x=side*(bodyW/2-1.4*cellSize);
    const chimneyBottom=roofYAt(x)-.55*cellSize;
    mesh(roof,.8*cellSize,2.7*cellSize,.8*cellSize,x,chimneyBottom+1.35*cellSize,-bodyD*.23,mats.stone[0]);
    mesh(roof,1.1*cellSize,.24*cellSize,1.1*cellSize,x,chimneyBottom+2.73*cellSize,-bodyD*.23,marble);
    if(noble||estate){
     const finialX=side*(bodyW*.32);
     cylinder(roof,.32*cellSize,1.2*cellSize,finialX,roofYAt(finialX)+.45*cellSize,0,gilded);
    }
   }
   // Monumental frontispiece: triangular stone pediment, carved crest and
   // a tall central belvedere to distinguish the manor silhouette at distance.
   const pediment=new THREE.Group();pediment.name='grand_pediment';details.add(pediment);
   for(const side of [-1,1]){
    const beam=mesh(pediment,3.45*cellSize,.3*cellSize,.45*cellSize,
     side*1.65*cellSize,(baseH/cellSize+1.05)*cellSize,front+.55*cellSize,marble);
    beam.rotation.z=-side*.35;
   }
   mesh(pediment,7.5*cellSize,.27*cellSize,.5*cellSize,0,baseH+.15*cellSize,front+.55*cellSize,marble);
   const crest=mesh(pediment,1.5*cellSize,1.5*cellSize,.18*cellSize,0,baseH+.72*cellSize,front+.83*cellSize,gilded);
   crest.rotation.z=Math.PI/4;
   const crestInset=mesh(pediment,.9*cellSize,.9*cellSize,.2*cellSize,0,baseH+.72*cellSize,front+.98*cellSize,velvet);
   crestInset.rotation.z=Math.PI/4;
   const towerHeight=(estate?4.8:3.5)*cellSize;
   const towerW=(estate?3.6:3.0)*cellSize;
   const towerBase=baseH+rise-.25*cellSize;
   // The tower is structurally connected to the roof ridge, not suspended above it.
   mesh(roof,towerW,towerHeight+.65*cellSize,towerW,0,towerBase+(towerHeight-.65*cellSize)/2,0,mats.stone[0]);
   for(const side of [-1,1]){
    mesh(roof,.7*cellSize,1.35*cellSize,.12*cellSize,side*.75*cellSize,towerBase+towerHeight*.62,towerW/2+.08*cellSize,glass);
    mesh(roof,.12*cellSize,1.45*cellSize,.16*cellSize,side*.75*cellSize,towerBase+towerHeight*.62,towerW/2+.2*cellSize,gilded);
   }
   const spire=new THREE.Mesh(new THREE.ConeGeometry(towerW*.83,2.7*cellSize,4),roofMat);
   spire.rotation.y=Math.PI/4;spire.position.set(0,towerBase+towerHeight+1.3*cellSize,0);
   spire.castShadow=true;roof.add(spire);
   cylinder(roof,.09*cellSize,1.15*cellSize,0,towerBase+towerHeight+3.0*cellSize,0,gilded);
   // Window awnings and wall-mounted lanterns with physically grounded brackets.
   for(const side of [-1,1]){
    for(const xx of [side*3.4*cellSize,side*4.9*cellSize]){
     if(Math.abs(xx)>bodyW/2-cellSize)continue;
     mesh(details,1.5*cellSize,.16*cellSize,.75*cellSize,xx,3.55*cellSize,front+.5*cellSize,roofMat);
    }
    const lampX=side*1.95*cellSize;
    mesh(details,.1*cellSize,.65*cellSize,.1*cellSize,lampX,2.7*cellSize,front+.65*cellSize,iron);
    mesh(details,.55*cellSize,.75*cellSize,.55*cellSize,lampX,2.45*cellSize,front+.65*cellSize,gilded);
   }
   // Deep eaves and roof trim visibly separate the roof from the facade.
   for(const side of [-1,1])mesh(roof,.25*cellSize,.32*cellSize,bodyD+1.6*cellSize,
     side*(bodyW/2+.38*cellSize),baseH+.1*cellSize,0,gilded);
   // Formal forecourt: marble paving, low clipped hedges, and entrance urns.
   const gardenZ=front+2.25*cellSize;
   for(const side of [-1,1]){
    const gx=side*(bodyW*.34);
    mesh(details,1.6*cellSize,.28*cellSize,1.6*cellSize,gx,.16*cellSize,gardenZ,marble);
    cylinder(details,.55*cellSize,.8*cellSize,gx,.65*cellSize,gardenZ,marble);
    cylinder(details,.65*cellSize,.38*cellSize,gx,1.15*cellSize,gardenZ,hedge);
   }
   if(estate){
    // Landscaped courtyard, a small circular basin and symmetrical topiary.
    const basinZ=-front-1.25*cellSize;
    cylinder(details,1.35*cellSize,.3*cellSize,0,.2*cellSize,basinZ,marble,20);
    const water=new THREE.MeshStandardMaterial({color:0x5aafc5,metalness:.1,roughness:.18});
    cylinder(details,1.03*cellSize,.04*cellSize,0,.37*cellSize,basinZ,water,20);
    for(const side of [-1,1]){
     for(const zz of [-bodyD*.2,bodyD*.2]){
      cylinder(details,.35*cellSize,.6*cellSize,side*(w/2-1.5*cellSize),.4*cellSize,zz,marble);
      const crown=new THREE.Mesh(new THREE.SphereGeometry(.65*cellSize,10,8),hedge);
      crown.position.set(side*(w/2-1.5*cellSize),1.05*cellSize,zz);details.add(crown);
     }
    }
   }
   if(merchant){
    // Wealthy merchant guild heraldry and polished storefront awning.
    mesh(details,5.4*cellSize,.2*cellSize,1.9*cellSize,0,4.8*cellSize,front+1.5*cellSize,velvet);
    mesh(details,2.1*cellSize,1.3*cellSize,.18*cellSize,0,5.75*cellSize,front+.38*cellSize,gilded);
    mesh(details,1.8*cellSize,.9*cellSize,.19*cellSize,0,5.75*cellSize,front+.5*cellSize,velvet);
   }
   // Hundreds of window-cut masonry tiles compile into a single draw mesh;
   // castle-scale battles must not pay a draw call per stone block.
   const wallMeshes=walls.children.filter(child=>child.isMesh);
   if(wallMeshes.length>1){
    const pieces=wallMeshes.map(child=>{
     child.updateMatrix();const geometry=child.geometry.clone();geometry.applyMatrix4(child.matrix);return geometry;
    });
    const joined=mergeGeometries?.(pieces,false);
    pieces.forEach(geometry=>geometry.dispose());
    if(joined){for(const child of wallMeshes){walls.remove(child);child.geometry.dispose()}
     const merged=new THREE.Mesh(joined,masonry);merged.name='window_cut_masonry';
     merged.castShadow=true;merged.receiveShadow=true;walls.add(merged)}
   }
   const structure=createCatalogBuildingStructure(info,{cellSize});
   renderCatalogBuildingStructure(THREE,root,structure,{mergeGeometries,
    floorMaterials:{2:cottageMaterial('stone',0xc9c0af)}});
   root.userData.catalogId=id;
   root.userData.footprint={lengthCells:info.widthCells,widthCells:info.depthCells};
   root.userData.passable=false;root.userData.enterable=true;
   root.userData.entrance={side:'south',widthCells:3};
   return root;
  }
  const walls=new THREE.Group();walls.name='walls';root.add(walls);
  const roof=new THREE.Group();roof.name='removable_roof';root.add(roof);
  const windowFrames=new THREE.Group();windowFrames.name='open_upper_floor_windows';root.add(windowFrames);
  const groundFloor=mesh(root,w-.3*cellSize,.18*cellSize,d-.3*cellSize,0,0,0,mats.stone[1]);
  groundFloor.name='walkable_floor';
  if(castle){
   // Repeat the ground-floor PBR stone across actual metres, just as on 2F/3F.
   const unit=3.2,uv=groundFloor.geometry.getAttribute('uv');
   const normal=groundFloor.geometry.getAttribute('normal'),position=groundFloor.geometry.getAttribute('position');
   for(let i=0;i<uv.count;i++)if(Math.abs(normal.getY(i))>.5)
    uv.setXY(i,position.getX(i)/unit,position.getZ(i)/unit);
   uv.needsUpdate=true;
   groundFloor.userData.surface={floor:1,uvTileMetres:unit,pbr:true};
  }
  const doorWidth=(castle?9:2.4)*cellSize,doorHeight=(castle?6:cellSize<=1.05?2.4:3.5)*cellSize;
  const tile=(castle?3:1.5)*cellSize,rows=Math.ceil(h/tile),colsX=Math.ceil(w/tile),colsZ=Math.ceil(d/tile);
  const floorCount=castle?3:2;
  const windowRow=floor=>Math.floor((floor-.5)*rows/floorCount);
  const fenestration=(row,index,count)=>{
   const storey=Array.from({length:floorCount},(_,i)=>i+1).find(f=>row===windowRow(f));
   return Boolean(storey&&index>0&&index<count-1&&index%(castle?4:3)===1);
  };
  const frame=(x,y,z,side)=>{
   const width=side==='side' ? .30 : w/colsX*.89,height=h/rows*.90;
   const depth=side==='side'?d/colsZ*.89:.30;
   // The right-hand shutter is swung out; the aperture remains physically
   // open for arrows and for the interior-floor camera.
   if(side==='side'){
    for(const dz of [-1,1])mesh(windowFrames,.23*cellSize,height,.24*cellSize,x,y,z+dz*depth*.48,mats.wood);
    mesh(windowFrames,.28*cellSize,.19*cellSize,depth,x,y-height*.48,z,mats.stone[0]);
    mesh(windowFrames,.28*cellSize,.19*cellSize,depth,x,y+height*.48,z,mats.stone[1]);
   }else{
    for(const dx of [-1,1])mesh(windowFrames,.24*cellSize,height,.25*cellSize,x+dx*width*.49,y,z,mats.wood);
    mesh(windowFrames,width,.17*cellSize,.33*cellSize,x,y-height*.49,z,mats.stone[0]);
    mesh(windowFrames,width,.17*cellSize,.33*cellSize,x,y+height*.49,z,mats.stone[1]);
   }
  };
  // Each wall consists of individual masonry blocks; leave real voids for doors and windows.
  for(let row=0;row<rows;row++){
   const yy=(row+.5)*h/rows;
   for(let c=0;c<colsX;c++){
    const xx=-w/2+(c+.5)*w/colsX;
    const door=Math.abs(xx)<doorWidth/2&&yy<doorHeight;
    const window=fenestration(row,c,colsX);
    const mat=mats.stone[(row*3+c)%4];
    if(!door&&!window)mesh(walls,w/colsX*.97,h/rows*.96,thick,xx,yy,d/2-thick/2,mat);
    if(!window)mesh(walls,w/colsX*.97,h/rows*.96,thick,xx,yy,-d/2+thick/2,mat);
    if(window){frame(xx,yy,d/2-thick/2,'front');frame(xx,yy,-d/2+thick/2,'back')}
   }
   for(let c=0;c<colsZ;c++){
    const zz=-d/2+(c+.5)*d/colsZ;
    const window=fenestration(row,c,colsZ);
    const mat=mats.stone[(row*7+c)%4];
    if(!window)for(const side of [-1,1])mesh(walls,thick,h/rows*.96,d/colsZ*.97,side*(w/2-thick/2),yy,zz,mat);
    else for(const side of [-1,1])frame(side*(w/2-thick/2),yy,zz,'side');
   }
  }
  for(const side of [-1,1])mesh(root,.18*cellSize,doorHeight,.35*cellSize,side*doorWidth/2,doorHeight/2,d/2,mats.wood);
  mesh(root,doorWidth+.3*cellSize,.25*cellSize,.4*cellSize,0,doorHeight,d/2,mats.wood);
  // Interior furniture is independent from the collision shell.
  const interior=new THREE.Group();interior.name='interior_furniture';root.add(interior);
  for(let n=0;n<(castle?5:3);n++){
   const xx=(n-(castle?2:1))*w*.17;
   mesh(interior,1.8*cellSize,.16*cellSize,1.2*cellSize,xx,.9*cellSize,-d*.19,mats.wood);if(cellSize<=1.05){for(const dz of [-.52,.52])mesh(interior,1.63,.10,.10,xx,.76,-d*.19+dz,mats.dark);for(const dx of [-.76,.76])mesh(interior,.10,.10,1.0,xx+dx,.76,-d*.19,mats.dark);}
   for(const side of [-1,1])for(const dz of [-.43,.43])mesh(interior,.10*cellSize,.85*cellSize,.10*cellSize,xx+side*.65*cellSize,.43*cellSize,-d*.19+dz*cellSize,mats.dark);
  }
  if(church){for(let n=0;n<4;n++)mesh(interior,w*.6,.35*cellSize,.85*cellSize,0,.85*cellSize,-d*.28+n*1.6*cellSize,mats.wood);
   mesh(interior,2.4*cellSize,2.2*cellSize,1.5*cellSize,0,1.1*cellSize,-d*.43,mats.gold);
  }
  if(castle){
   for(const sx of [-1,1])for(const sz of [-1,1]){
    const tower=new THREE.Group();tower.position.set(sx*(w/2-1.5*cellSize),0,sz*(d/2-1.5*cellSize));root.add(tower);
    const tHeight=h+3*cellSize;
    const shaft=new THREE.Mesh(new THREE.CylinderGeometry(1.6*cellSize,1.8*cellSize,tHeight,12),mats.stone[1]);shaft.position.y=tHeight/2;shaft.castShadow=true;tower.add(shaft);
    for(let k=0;k<12;k++){const theta=k*Math.PI/6;mesh(tower,.65*cellSize,.9*cellSize,.65*cellSize,Math.sin(theta)*1.6*cellSize,tHeight+.3*cellSize,Math.cos(theta)*1.6*cellSize,mats.stone[k%4])}
   }
   for(let i=-5;i<=5;i++)mesh(roof,1.1*cellSize,.8*cellSize,1.1*cellSize,i*w/12,h+.4*cellSize,d/2-.7*cellSize,mats.stone[i+8&3]);
  }else{
   const rise=(church?3.4:2.5)*cellSize,half=w/2+.5*cellSize,rowsRoof=7,colsRoof=Math.max(7,Math.round(info.depthCells*.65));
   const sloped=Math.hypot(half,rise),angle=Math.atan2(rise,half),palette=church||inn?mats.blue:mats.roof;const hatch=cellSize<=1.05?roofAccessPlan(createCatalogBuildingStructure(info,{cellSize})):null;
   for(const side of [-1,1])for(let rr=0;rr<rowsRoof;rr++)for(let cc=0;cc<colsRoof;cc++){
    const t=(rr+.5)/rowsRoof;
    const x=side*half*(1-t),z=-d/2-.5*cellSize+(cc+.5)*(d+cellSize)/colsRoof,ww=half/rowsRoof*1.09,dd=(d+cellSize)/colsRoof*1.05,mat=palette[(rr+cc*3)%palette.length];
    const addTile=(a,b,c,e)=>{if(b-a<.025||e-c<.025)return;const xx=(a+b)/2,zz=(c+e)/2,tile=mesh(roof,(b-a)/Math.cos(angle),.11*cellSize,e-c,xx,h+rise*(1-Math.abs(xx)/half),zz,mat);tile.rotation.z=-side*angle;};
    const a=x-ww/2,b=x+ww/2,c=z-dd/2,e=z+dd/2;
    if(hatch){const hx=hatch.ladderX,hz=hatch.ladderZ,l=hx-1.05,r=hx+1.05,n=hz-1.12,s=hz+1.12;if(b>l&&a<r&&e>n&&c<s){addTile(a,Math.min(b,l),c,e);addTile(Math.max(a,r),b,c,e);addTile(Math.max(a,l),Math.min(b,r),c,Math.min(e,n));addTile(Math.max(a,l),Math.min(b,r),Math.max(c,s),e);continue;}}
    addTile(a,b,c,e);
   }
   mesh(roof,.3*cellSize,.28*cellSize,d+cellSize,0,h+rise,0,palette[0]);
  }
  if(church){
   mesh(roof,.5*cellSize,2.7*cellSize,.5*cellSize,0,h+4.5*cellSize,0,mats.gold);
   mesh(roof,2.2*cellSize,.45*cellSize,.5*cellSize,0,h+5.4*cellSize,0,mats.gold);
  }

  // Modular architectural detailing informed by CC0 medieval building kits.
  // Keep decorative elements separate from collision walls and the walkable floor.
  const trim=new THREE.Group();trim.name='architectural_details';root.add(trim);
  const metal=new THREE.MeshStandardMaterial({color:0x4a4d52,roughness:.52,metalness:.45});
  const plaster=new THREE.MeshStandardMaterial({color:0xc4b7a1,roughness:.96});
  const foliage=new THREE.MeshStandardMaterial({color:0x3e6546,roughness:1});
  const accent=church?mats.blue[1]:castle?mats.blue[0]:mats.roof[1];
  // Stone quoins, timber beams, windowsills and lintels.
  for(const side of [-1,1]){
   for(let y=1;y<Math.ceil(h/cellSize);y+=2){
    mesh(trim,.62*cellSize,.8*cellSize,.65*cellSize,side*(w/2-.25*cellSize),y*cellSize,d/2-.2*cellSize,mats.stone[y%4]);
   }
   mesh(trim,.23*cellSize,h,.26*cellSize,side*(w/2-.15*cellSize),h/2,d/2+.05*cellSize,mats.wood);
   for(const x of [side*w*.30]){
    mesh(trim,2.2*cellSize,.16*cellSize,.48*cellSize,x,2.3*cellSize,d/2+.35*cellSize,mats.stone[2]);
    mesh(trim,2.2*cellSize,.16*cellSize,.48*cellSize,x,4.4*cellSize,d/2+.35*cellSize,mats.stone[1]);
    mesh(trim,.1*cellSize,2*cellSize,.17*cellSize,x,3.35*cellSize,d/2+.22*cellSize,mats.wood);
   }
  }
  // Layered 2F facade: structural floor bands, deep window reveals, shutters
  // and window grilles. All ornament is baked by material, not per-frame meshes.
  if(!castle){
   mesh(trim,w+.25*cellSize,.25*cellSize,.68*cellSize,0,h*.50,d/2+.13*cellSize,mats.stone[0]);
   for(const side of [-1,1]){
    const x=side*w*.30,front=d/2+.43*cellSize;
    for(const offset of [-1.1,1.1]){
     const shutter=mesh(trim,.50*cellSize,1.85*cellSize,.17*cellSize,x+offset*cellSize,3.34*cellSize,front,mats.dark);
     shutter.rotation.y=side*offset*.11;
     for(const yy of [-.48,0,.48])mesh(trim,.48*cellSize,.065*cellSize,.19*cellSize,x+offset*cellSize,(3.34+yy)*cellSize,front+.06*cellSize,mats.wood);
    }
    for(let j=-1;j<=1;j++)mesh(trim,.065*cellSize,1.72*cellSize,.07*cellSize,x+j*.42*cellSize,3.33*cellSize,front+.1*cellSize,metal);
    mesh(trim,2.7*cellSize,.23*cellSize,.75*cellSize,x,4.43*cellSize,front-.02*cellSize,mats.stone[2]);
    mesh(trim,2.55*cellSize,.25*cellSize,.48*cellSize,x,2.30*cellSize,front+.08*cellSize,mats.stone[1]);
    if(!church){
     const planter=new THREE.Mesh(new THREE.BoxGeometry(2.1*cellSize,.36*cellSize,.5*cellSize),mats.wood);
     planter.position.set(x,2.18*cellSize,front+.29*cellSize);planter.castShadow=true;trim.add(planter);
     for(let p=-2;p<=2;p++){
      const shrub=new THREE.Mesh(new THREE.DodecahedronGeometry(.22*cellSize,0),foliage);
      shrub.position.set(x+p*.39*cellSize,2.50*cellSize,front+.30*cellSize);trim.add(shrub);
     }
    }
   }
   // Corbels support roof overhangs; staggered timber beams articulate the
   // elevations even when the camera is far from the house.
   for(let x=-w*.45;x<w*.48;x+=1.7*cellSize){
    mesh(trim,.28*cellSize,.56*cellSize,.65*cellSize,x,h-.19*cellSize,d/2+.28*cellSize,mats.wood);
    mesh(trim,.28*cellSize,.56*cellSize,.65*cellSize,x,h-.19*cellSize,-d/2-.28*cellSize,mats.wood);
   }
  }
  if(castle){
   // Turrets, pitched spires, fortified gate, banners and arched colonnade.
   for(const level of [1,2]){
    const y=level*h/3;
    for(const z of [-d/2,d/2])mesh(trim,w+.4*cellSize,.35*cellSize,.85*cellSize,0,y,z,mats.stone[0]);
    for(const x of [-w/2,w/2])mesh(trim,.85*cellSize,.35*cellSize,d+.4*cellSize,x,y,0,mats.stone[1]);
   }
   for(const side of [-1,1])for(let level=0;level<3;level++){
    const y=(level+.5)*h/3,xx=side*w*.33;
    mesh(trim,.33*cellSize,1.85*cellSize,.15*cellSize,xx,y,d/2+.13*cellSize,metal);
    mesh(trim,.88*cellSize,.22*cellSize,.40*cellSize,xx,y+1.02*cellSize,d/2+.23*cellSize,mats.stone[2]);
    mesh(trim,.88*cellSize,.25*cellSize,.40*cellSize,xx,y-.98*cellSize,d/2+.23*cellSize,mats.stone[0]);
   }
   for(const sx of [-1,1])for(const sz of [-1,1]){
    const tx=sx*(w/2-3*cellSize),tz=sz*(d/2-3*cellSize);
    const towerHeight=h+9*cellSize;
    const shaft=new THREE.Mesh(new THREE.CylinderGeometry(3.1*cellSize,3.7*cellSize,towerHeight,12),mats.stone[2]);
    shaft.position.set(tx,towerHeight/2,tz);shaft.castShadow=true;trim.add(shaft);
    const spire=new THREE.Mesh(new THREE.ConeGeometry(4.3*cellSize,8*cellSize,12),mats.blue[0]);
    spire.position.set(tx,towerHeight+4*cellSize,tz);spire.castShadow=true;roof.add(spire);
    mesh(roof,.15*cellSize,3.4*cellSize,.15*cellSize,tx,towerHeight+9.2*cellSize,tz,metal);
    mesh(roof,1.8*cellSize,1.1*cellSize,.12*cellSize,tx+1.0*cellSize,towerHeight+10*cellSize,tz,accent);
   }
   // Match the real nine-cell castle sortie corridor. Keep the iron leaves
   // folded beside the jambs instead of barring the passage.
   const gateZ=d/2+.3*cellSize,gateHalf=doorWidth/2;
   for(const side of [-1,1]){
    mesh(trim,1.4*cellSize,8*cellSize,2*cellSize,side*(gateHalf+1.2*cellSize),4*cellSize,gateZ,mats.stone[1]);
    mesh(trim,.35*cellSize,7*cellSize,.15*cellSize,side*(gateHalf+.25*cellSize),3.5*cellSize,gateZ+.35*cellSize,metal);
    mesh(trim,2*cellSize,4.4*cellSize,.14*cellSize,side*8*cellSize,h-4*cellSize,gateZ,accent);
    for(let i=0;i<4;i++)mesh(trim,.12*cellSize,6*cellSize,.13*cellSize,
      side*(gateHalf+(.7+i*.45)*cellSize),3.1*cellSize,gateZ+.6*cellSize,metal);
   }
   mesh(trim,doorWidth+3*cellSize,1.6*cellSize,2*cellSize,0,8*cellSize,gateZ,mats.stone[0]);

  }else{
   // Timber framing, eaves, gutters, shop sign and a small chimney.
   for(const side of [-1,1]){
    mesh(trim,.22*cellSize,h,.25*cellSize,side*(w/2-.35*cellSize),h/2,d/2+.16*cellSize,mats.wood);
    mesh(trim,.3*cellSize,.3*cellSize,d+.7*cellSize,side*w*.48,h+.14*cellSize,0,mats.wood);
   }
   if(!church){
    mesh(trim,2.6*cellSize,.95*cellSize,.24*cellSize,w*.2,4.5*cellSize,d/2+.8*cellSize,accent);
    mesh(trim,.15*cellSize,1.1*cellSize,.16*cellSize,w*.2,5.1*cellSize,d/2+.6*cellSize,metal);
    mesh(roof,1.2*cellSize,2.2*cellSize,1.2*cellSize,-w*.29,h+2.2*cellSize,-d*.16,mats.stone[2]);
   }else{
    for(const side of [-1,1]){
     mesh(trim,.8*cellSize,4.4*cellSize,1.1*cellSize,side*(w/2+.18*cellSize),h*.48,0,mats.stone[1]);
    }
    const apse=new THREE.Mesh(new THREE.CylinderGeometry(2.1*cellSize,2.1*cellSize,5*cellSize,10),mats.stone[0]);
    apse.position.set(0,2.5*cellSize,-d/2);trim.add(apse);
   }
  }
  // Facility-specific geometry is catalog-owned, so preview and game share it.
  if(id==='weapon_shop_001'){
   const steel=new THREE.MeshStandardMaterial({color:0x9da9b0,metalness:.78,roughness:.29});
   const leather=cottageMaterial('wood',0x8a624b);
   const display=new THREE.Group();display.name='weapon_shop_displays';root.add(display);
   for(const side of [-1,1]){
    const x=side*w*.31;
    mesh(display,2.6*cellSize,.22*cellSize,.85*cellSize,x,1.35*cellSize,-d*.30,mats.wood);
    for(let i=0;i<3;i++){
     const wx=x+(i-1)*.65*cellSize,z=-d*.30;
     mesh(display,.13*cellSize,2.5*cellSize,.13*cellSize,wx,2.7*cellSize,z,steel);
     mesh(display,.72*cellSize,.13*cellSize,.22*cellSize,wx,1.7*cellSize,z,steel);
     mesh(display,.22*cellSize,.5*cellSize,.22*cellSize,wx,1.38*cellSize,z,leather);
    }
   }
   const anvil=new THREE.Mesh(new THREE.CylinderGeometry(.85*cellSize,.65*cellSize,.65*cellSize,10),steel);
   anvil.position.set(-w*.28,.65*cellSize,d*.12);anvil.castShadow=true;display.add(anvil);
   mesh(display,1.7*cellSize,.24*cellSize,.6*cellSize,-w*.28,1.08*cellSize,d*.12,steel);
   const shield=new THREE.Mesh(new THREE.CylinderGeometry(1.05*cellSize,1.05*cellSize,.18*cellSize,12),steel);
   shield.rotation.x=Math.PI/2;shield.position.set(0,2.4*cellSize,-d/2+.5*cellSize);display.add(shield);
   root.userData.facilityDetails=['weapon-rack','swords','anvil','shield'];
  }
  if(church){
   const glassColors=[0x386eb3,0xa23c61,0xe1b74f,0x4d9e81];
   const panes=glassColors.map(color=>new THREE.MeshStandardMaterial({color,emissive:color,emissiveIntensity:.3,transparent:true,opacity:.78,roughness:.18,side:THREE.DoubleSide}));
   const sacred=new THREE.Group();sacred.name='church_stained_glass_and_bell';root.add(sacred);
   for(const side of [-1,1])for(let i=0;i<4;i++){
    const z=-d*.29+i*d*.19,x=side*(w/2+.07*cellSize);
    for(let j=0;j<4;j++)mesh(sacred,.045*cellSize,.62*cellSize,.38*cellSize,x,(2.35+j*.62)*cellSize,z,panes[(i+j)%panes.length]);
    mesh(sacred,.16*cellSize,2.9*cellSize,.1*cellSize,x,3.55*cellSize,z,mats.gold);
   }
   const bellMetal=new THREE.MeshStandardMaterial({color:0xb69a55,metalness:.72,roughness:.35});
   const bell=new THREE.Mesh(new THREE.CylinderGeometry(.6*cellSize,.85*cellSize,1.2*cellSize,16,1,true),bellMetal);
   bell.position.set(0,h+3.25*cellSize,d*.30);bell.castShadow=true;sacred.add(bell);
   mesh(sacred,1.7*cellSize,.18*cellSize,.2*cellSize,0,h+4.0*cellSize,d*.30,mats.wood);
   root.userData.facilityDetails=['stained-glass','bell','pews','altar'];
  }
  const bake=(layer)=>{
   const batches=new Map(),old=[];
   root.updateMatrixWorld(true);
   layer.traverse(m=>{
    if(!m.isMesh||!m.geometry||Array.isArray(m.material))return;
    const g=m.geometry.clone();
    g.applyMatrix4(new THREE.Matrix4().copy(root.matrixWorld).invert().multiply(m.matrixWorld));
    if(!batches.has(m.material))batches.set(m.material,[]);
    batches.get(m.material).push(g);old.push(m);
   });
   const geos=[],mats=[];
   for(const [mat,list] of batches){const g=mergeGeometries(list,false);list.forEach(v=>v.dispose());if(g){geos.push(g);mats.push(mat)}}
   const combined=geos.length?mergeGeometries(geos,true):null;
   geos.forEach(g=>g.dispose());
   if(!combined)return;
   old.forEach(m=>m.parent.remove(m));
   const m=new THREE.Mesh(combined,mats);m.castShadow=true;m.receiveShadow=true;layer.add(m);
  };
  for(const layer of [walls,interior,trim,windowFrames,roof])bake(layer);
  const structure=createCatalogBuildingStructure(info,{cellSize});
  renderCatalogBuildingStructure(THREE,root,structure,{mergeGeometries,
   floorMaterials:{2:cottageMaterial('stone',castle?0xc6b9a8:0xb6b2aa),
    3:castle?cottageMaterial('stone',0xf8e5c4):undefined}});
  root.userData.catalogId=id;
  root.userData.footprint={lengthCells:info.widthCells,widthCells:info.depthCells};
  root.userData.passable=true;root.userData.enterable=true;
  root.userData.entrance={side:'south',widthCells:castle?9:2.4,clearHeight:doorHeight};
  root.userData.interior={width:w-2*thick,depth:d-2*thick,height:h,roofGroup:'removable_roof'};
  root.userData.openings=[{side:'south',kind:'door',widthCells:castle?9:2.4},...['south','north','east','west'].map(side=>({side,kind:'open-window',floors:floorCount,pattern:'repeated'}))];
  return root;
 }
 const broken=id.includes('_broken_'),stoneBridge=id.startsWith('stone_');
 if(id==='small_hill_001'){
  const root=new THREE.Group();root.name=id;
  const material=new THREE.MeshStandardMaterial({color:0x71815a,roughness:1,flatShading:true,side:THREE.DoubleSide});
  const rock=new THREE.MeshStandardMaterial({color:0x77766e,roughness:1,flatShading:true});
  const size=20*cellSize,segments=40,vertices=[],indices=[];
  const height=(x,z)=>{const d=Math.hypot(x/(size*.51),z/(size*.51));return Math.max(0,1-d*d)*cellSize*4.4*(1+.13*Math.sin(x*.51)*Math.cos(z*.47))};
  for(let z=0;z<=segments;z++)for(let x=0;x<=segments;x++){const xx=(x/segments-.5)*size,zz=(z/segments-.5)*size;vertices.push(xx,height(xx,zz),zz)}
  for(let z=0;z<segments;z++)for(let x=0;x<segments;x++){const a=z*(segments+1)+x,b=a+1,c=a+segments+1,d=c+1;indices.push(a,c,b,b,c,d)}
  const geometry=new THREE.BufferGeometry();geometry.setAttribute('position',new THREE.Float32BufferAttribute(vertices,3));geometry.setIndex(indices);geometry.computeVertexNormals();
  const hill=new THREE.Mesh(geometry,material);hill.castShadow=true;hill.receiveShadow=true;root.add(hill);
  for(let i=0;i<22;i++){const angle=i*2.4,r=size*(.13+(i%9)*.035),x=Math.cos(angle)*r,z=Math.sin(angle)*r;
   const stone=new THREE.Mesh(new THREE.DodecahedronGeometry(cellSize*(.14+(i%4)*.07),0),rock);stone.position.set(x,height(x,z),z);stone.rotation.y=i;root.add(stone)}
  root.userData.catalogId=id;root.userData.footprint={lengthCells:20,widthCells:20};root.userData.passable=true;root.userData.heightAt=(x,z)=>height(x,z);return root;
 }
 if(id==='stone_hut_001'){
  const root=new THREE.Group();root.name=id;
  const W=20*cellSize,D=20*cellSize,H=5*cellSize,wall=.44*cellSize;
  const stoneColors=[0x97978d,0x898c85,0xa4a397,0x7c817e,0xb0aea1];
  const stones=stoneColors.map(color=>{const m=cottageMaterial('stone',color);m.polygonOffset=true;m.polygonOffsetFactor=1;m.polygonOffsetUnits=1;return m});
  const mortar=new THREE.MeshStandardMaterial({color:0x555b58,roughness:1});
  const roofColors=[0xc7c7c7,0xd2d2d2,0xbcbcbc,0xe0e0e0];
  const roofMats=roofColors.map(color=>{const m=cottageMaterial('roof',color);m.polygonOffset=true;m.polygonOffsetFactor=1;m.polygonOffsetUnits=1;return m});
  const wood=cottageMaterial('wood',0xd2b99a);
  const add=(parent,w,h,d,x,y,z,mat)=>{const mesh=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),mat);mesh.position.set(x,y,z);mesh.castShadow=true;mesh.receiveShadow=true;parent.add(mesh);return mesh};
  // A 20x20 cell footprint with a true walkable interior and a two-cell south entrance.
  add(root,W,.16,D,0,-.20,0,mortar).name='foundation';
  const doorWidth=2*cellSize,doorHeight=3.3*cellSize;
  const windowWidth=2*cellSize,windowBottom=1.7*cellSize,windowTop=3.3*cellSize;
  const rows=10,cols=40,tileH=H/rows,tileW=W/cols,tileD=D/cols;
  const windowTrim=new THREE.Group();windowTrim.name='open_upper_floor_windows';root.add(windowTrim);
  const opening=(row,col)=>[4,7].includes(row)&&col%9>=3&&col%9<=5;
  for(let row=0;row<rows;row++)for(let col=0;col<cols;col++){
   const y=(row+.5)*tileH,shift=(row%2)*tileW*.45;
   const x=-W/2+(col+.5)*tileW+shift,z=-D/2+(col+.5)*tileD+shift;
   const mat=stones[(row*7+col*3)%stones.length];
   if(x<W/2-tileW*.5){
    const entrance=Math.abs(x)<doorWidth/2&&y<doorHeight;
    if(!entrance&&!opening(row,col))add(root,tileW*.98,tileH*.98,wall,x,y,D/2-wall/2,mat);
    if(!opening(row,col))add(root,tileW*.96,tileH*.94,wall,x,y,-D/2+wall/2,mat);
   }
   if(z<D/2-tileD*.5){
    const window=opening(row,col)||(Math.abs(z)<windowWidth/2&&y>windowBottom&&y<windowTop);
    if(!window)add(root,wall,tileH*.98,tileD*.98,-W/2+wall/2,y,z,mat);
    if(!window)add(root,wall,tileH*.94,tileD*.96,W/2-wall/2,y,z,mat);
   }
  }
  for(const row of [4,7])for(let col=0;col<cols;col+=9){
   const x=-W/2+(col+4.5)*tileW,y=(row+.5)*tileH,z=-D/2+(col+4.5)*tileD;
   for(const side of [-1,1]){
    const faceZ=side*(D/2+wall*.09),faceX=side*(W/2+wall*.09);
    for(const dx of [-1,1])add(windowTrim,.12*cellSize,.55*cellSize,.20*cellSize,x+dx*.78*cellSize,y,faceZ,wood);
    add(windowTrim,1.67*cellSize,.13*cellSize,.28*cellSize,x,y-.28*cellSize,faceZ,wood);
    for(const dz of [-1,1])add(windowTrim,.20*cellSize,.55*cellSize,.12*cellSize,faceX,y,z+dz*.78*cellSize,wood);
    add(windowTrim,.28*cellSize,.13*cellSize,1.67*cellSize,faceX,y-.28*cellSize,z,wood);
   }
  }
  // Timber doorway frame without a blocking door panel.
  for(const side of [-1,1])add(root,.16*cellSize,doorHeight,.22*cellSize,side*(doorWidth/2+.06*cellSize),doorHeight/2,D/2+.04*cellSize,wood);
  add(root,doorWidth+.3*cellSize,.18*cellSize,.26*cellSize,0,doorHeight,D/2+.04*cellSize,wood);
  const floor=add(root,W-wall*2,.08,D-wall*2,0,.065*cellSize,0,stones[1]);floor.name='interior_floor';floor.material=stones[1].clone();floor.material.polygonOffset=true;floor.material.polygonOffsetFactor=-2;floor.material.polygonOffsetUnits=-2;

  // Modular furnishing: each piece is a standalone catalog object, assembled
  // into the building master. Keep the south doorway and central aisle clear.
  const furnishings=new THREE.Group();furnishings.name='modular_furnishings';root.add(furnishings);
  const placements=[
   ['cottage_table_001',-4,0],['cottage_chair_001',-7,0],['cottage_chair_001',-1,0],
   ['cottage_bed_001',-7,-7],['cottage_shelf_001',7,-8],
   ['cottage_fireplace_001',0,-8],['cottage_barrel_001',8,7],
   ['cottage_barrel_001',7,7]
  ];
  for(const [part,x,z] of placements){
   const item=createObjectById(part,{cellSize});
   item.position.set(x*cellSize,.13*cellSize,z*cellSize);
   furnishings.add(item);
  }
  root.userData.componentIds=placements.map(p=>p[0]);
  // Individual overlapping roof tiles follow a continuous gable profile.
  const roof=new THREE.Group();roof.name='stone_hut_roof';root.add(roof);
  const eave=H+.35*cellSize,rise=3.2*cellSize,half=W/2+.7*cellSize;
  const tileRows=18,tileCols=28,slopeLength=Math.hypot(half,rise);
  const slopeAngle=Math.atan2(rise,half);
  for(const side of [-1,1])for(let row=0;row<tileRows;row++)for(let col=0;col<tileCols;col++){
   const t=(row+.5)/tileRows;
   const x=side*(half*(1-t)),y=eave+rise*t;
   const z=-D/2-.6*cellSize+(col+.5)*(D+1.2*cellSize)/tileCols;
   const tile=add(roof,slopeLength/tileRows*1.09,.09*cellSize,(D+1.2*cellSize)/tileCols*1.06,x,y,z,roofMats[(row+col*3)%roofMats.length]);
   tile.rotation.z=-side*slopeAngle;
  }
  add(roof,.35*cellSize,.3*cellSize,D+1.3*cellSize,0,eave+rise+.06*cellSize,0,roofMats[2]);

  // Catalog-owned cottage architecture and decoration. All decorative pieces
  // remain children of the master object; the tactical doorway stays open.
  const architecture=new THREE.Group();architecture.name='cottage_architectural_details';root.add(architecture);
  const iron=new THREE.MeshStandardMaterial({color:0x30363a,metalness:.65,roughness:.42});
  const ivy=new THREE.MeshStandardMaterial({color:0x385c36,roughness:1,side:THREE.DoubleSide});
  const glass=new THREE.MeshStandardMaterial({color:0xe5aa54,emissive:0xff9c39,emissiveIntensity:.45,roughness:.24,transparent:true,opacity:.72});
  const plank=cottageMaterial('wood');
  const lanternGlow=new THREE.MeshStandardMaterial({color:0xffcc76,emissive:0xffa43b,emissiveIntensity:1.8});
  // Raised timber beams, roof ridge and ornamental window frames.
  for(const side of [-1,1]){
   const sx=side*(W/2+.09*cellSize);
   for(const z of [-D*.35,D*.35]){
    add(architecture,.17*cellSize,H,.22*cellSize,sx,H/2,z,wood);
    for(const y of [1.6,3.5])add(architecture,.2*cellSize,.15*cellSize,2.3*cellSize,sx,y*cellSize,z,wood);
   }
   for(const z of [-D*.29,D*.29]){
    add(architecture,.09*cellSize,1.5*cellSize,1.6*cellSize,sx,2.5*cellSize,z,glass);
    add(architecture,.14*cellSize,1.7*cellSize,.13*cellSize,sx,2.5*cellSize,z,wood);
    for(const y of [1.7,3.3])add(architecture,.14*cellSize,.13*cellSize,1.8*cellSize,sx,y*cellSize,z,wood);
   }
  }
  // Stone arch around the actual south doorway, with a clear central opening.
  for(const side of [-1,1]){
   for(let i=0;i<9;i++){
    const theta=(side<0?Math.PI:0)+(i/8)*(Math.PI/2);
    const x=side*(doorWidth*.5+.27*cellSize)+Math.sin(theta)*.05*cellSize;
    const y=(.35+i*.35)*cellSize;
    if(y<doorHeight)add(architecture,.42*cellSize,.36*cellSize,.54*cellSize,x,y,D/2+.17*cellSize,stones[i%stones.length]);
   }
   add(architecture,.28*cellSize,.42*cellSize,.42*cellSize,side*(doorWidth/2+.25*cellSize),doorHeight+.18*cellSize,D/2+.19*cellSize,stones[2]);
  }
  for(let i=0;i<7;i++)add(architecture,(doorWidth+.5*cellSize)/7,.23*cellSize,.52*cellSize,
   (i-3)*(doorWidth+.5*cellSize)/7,doorHeight+.26*cellSize,D/2+.17*cellSize,stones[i%5]);
  // Interior plank floor: offset from stone foundation to prevent z-fighting.
  for(let i=0;i<34;i++)add(architecture,W-wall*2,.025*cellSize,.39*cellSize,0,.14*cellSize,
   -D/2+wall+(i+.5)*(D-wall*2)/34,plank);
  // Two warm exterior lanterns, without blocking the doorway.
  for(const side of [-1,1]){
   const x=side*(doorWidth/2+1.2*cellSize),z=D/2+.4*cellSize;
   add(architecture,.12*cellSize,.85*cellSize,.12*cellSize,x,3.6*cellSize,z,iron);
   add(architecture,.44*cellSize,.57*cellSize,.44*cellSize,x,3.2*cellSize,z,lanternGlow);
   add(architecture,.6*cellSize,.1*cellSize,.6*cellSize,x,3.55*cellSize,z,iron);
  }
  // Stone chimney and projecting courses, placed on the rear roof.
  const chimneyX=-W*.29,chimneyZ=-D*.26;
  add(roof,1.4*cellSize,3.4*cellSize,1.35*cellSize,chimneyX,H+2.2*cellSize,chimneyZ,stones[1]);
  for(let i=0;i<5;i++)add(roof,1.55*cellSize,.14*cellSize,1.5*cellSize,
   chimneyX,H+(3.25+i*.16)*cellSize,chimneyZ,stones[i%5]);
  // Seeded ivy clusters on the outside walls; each is catalog geometry.
  for(let i=0;i<85;i++){
   const t=i*2.399963,side=i%3===0?-1:1;
   const x=side*(W/2+.15*cellSize),z=Math.sin(t)*D*.46;
   const y=(.25+((i*37)%89)/89*4.5)*cellSize;
   const leaf=new THREE.Mesh(new THREE.IcosahedronGeometry((.08+(i%4)*.025)*cellSize,1),ivy);
   leaf.position.set(x,y,z);leaf.scale.set(.32,.9,1.25);leaf.rotation.set(i*.13,t,i*.19);
   leaf.castShadow=true;architecture.add(leaf);
  }
  // Roof is a separately named group for hiding it when viewing the interior.
  root.userData.catalogId=id;root.userData.footprint={lengthCells:20,widthCells:20};
  root.userData.passable=true;root.userData.enterable=true;
  root.userData.entrance={side:'south',widthCells:2,clearHeight:doorHeight};
  root.userData.openings=[{side:'south',kind:'door',widthCells:2,bottom:0,top:doorHeight},{side:'west',kind:'window',widthCells:2,bottom:windowBottom,top:windowTop},{side:'east',kind:'window',widthCells:2,bottom:windowBottom,top:windowTop}];
  root.userData.rangedAttackFromInside=true;
  root.userData.rangedJobs=['弓使い','魔法使い','召喚士'];
  root.userData.occupancy={interiorCells:18*18,entranceSide:'south'};
  root.userData.interior={width:W-wall*2,depth:D-wall*2,height:H};
  const structure=createCatalogBuildingStructure(OBJECT_CATALOG[id],{cellSize});
  renderCatalogBuildingStructure(THREE,root,structure,{mergeGeometries,
   floorMaterials:{2:cottageMaterial('stone',0xaaa9a3)}});
  return root;
 }
 if(id==='swamp_001'){
  const root=new THREE.Group();root.name=id;
  const soil=new THREE.MeshStandardMaterial({color:0x454b34,roughness:1});
  const water=new THREE.MeshStandardMaterial({color:0x3c5946,roughness:.38,metalness:.08,transparent:true,opacity:.83,side:THREE.DoubleSide});
  const mud=new THREE.MeshStandardMaterial({color:0x38382c,roughness:1});
  const reed=new THREE.MeshStandardMaterial({color:0x879067,roughness:1,side:THREE.DoubleSide});
  const size=cellSize*9;
  const base=new THREE.Mesh(new THREE.PlaneGeometry(size,size,12,12),soil);base.rotation.x=-Math.PI/2;base.position.y=-.12;base.receiveShadow=true;root.add(base);
  const pond=new THREE.Mesh(new THREE.CircleGeometry(size*.46,44),water);pond.rotation.x=-Math.PI/2;pond.scale.y=.87;pond.position.y=.025;pond.name='swamp_water';root.add(pond);
  for(let i=0;i<26;i++){
   const angle=i*2.399963,r=(.25+.72*Math.sqrt((i+.5)/26))*size*.5;
   const x=Math.cos(angle)*r,z=Math.sin(angle)*r;
   const mound=new THREE.Mesh(new THREE.DodecahedronGeometry(.2+(i%5)*.13,0),mud);
   mound.scale.set(1.6,.28,1.1);mound.position.set(x,-.01,z);root.add(mound);
  }
  // Reeds share a tapered, slightly bowed stalk mesh: 65 instances, one draw call.
  // The cattail heads are a second instanced draw call rather than 65 meshes.
  const reedStalk=new THREE.CylinderGeometry(.009,.032,1,5,4);
  const stalkPositions=reedStalk.attributes.position;
  for(let v=0;v<stalkPositions.count;v++){
   const y=stalkPositions.getY(v);
   stalkPositions.setX(v,stalkPositions.getX(v)+.095*(y+.5)*(y+.5));
  }
  reedStalk.computeVertexNormals();
  const stems=new THREE.InstancedMesh(reedStalk,reed,65);
  const heads=new THREE.InstancedMesh(new THREE.CapsuleGeometry(.042,.15,3,6),mud,65);
  const dummy=new THREE.Object3D();
  for(let i=0;i<65;i++){
   const angle=i*2.399963,r=(.65+.35*((i*13)%17)/17)*size*.48;
   const x=Math.cos(angle)*r,z=Math.sin(angle)*r,h=.45+(i%7)*.12;
   const lean=Math.sin(i*4)*.16;
   dummy.position.set(x,h/2,z);dummy.rotation.set(0,angle,lean);
   dummy.scale.set(1,h,1);dummy.updateMatrix();stems.setMatrixAt(i,dummy.matrix);
   dummy.position.set(x+Math.sin(lean)*h*.35,h+.12,z);
   dummy.rotation.set(0,angle,lean);dummy.scale.set(.85,.75,.85);
   dummy.updateMatrix();heads.setMatrixAt(i,dummy.matrix);
  }
  stems.instanceMatrix.needsUpdate=true;heads.instanceMatrix.needsUpdate=true;
  stems.castShadow=true;heads.castShadow=true;root.add(stems,heads);
  for(let i=0;i<14;i++){
   const a=i*1.91,r=(.2+(i%6)*.1)*size*.43;
   const bubble=new THREE.Mesh(new THREE.SphereGeometry(.07+(i%3)*.025,8,5),water);
   bubble.scale.y=.22;bubble.position.set(Math.cos(a)*r,.07,Math.sin(a)*r);root.add(bubble);
  }
  root.userData.catalogId=id;root.userData.footprint={lengthCells:9,widthCells:9};
  root.userData.passable=true;root.userData.moveSpeedMultiplier=.55;root.userData.terrainType='swamp';return root;
 }
 if(id==='rocky_mountain_001'){
  const root=new THREE.Group();root.name=id;
  const rockMaterials=[0x777b79,0x666d70,0x8a8880,0x515c61].map(color=>new THREE.MeshStandardMaterial({color,roughness:1,flatShading:true}));
  // Interlocking low-poly ridges form a single solid, steep mountain mass.
  const peaks=[[-2.2,-1.6,5.6,2.8],[-.3,.4,8.5,3.4],[2.5,-.7,6.4,2.7],[-1.5,2.1,4.4,2.3],[1.8,2.4,5.1,2.4]];
  for(let i=0;i<peaks.length;i++){
   const [x,z,h,r]=peaks[i],geometry=new THREE.ConeGeometry(r*cellSize,h,6,3);
   const pos=geometry.attributes.position;
   for(let j=0;j<pos.count;j++){const yy=pos.getY(j);if(yy>0)pos.setY(j,yy*(.88+.13*Math.sin(j*7+i)));else pos.setX(j,pos.getX(j)*(1+.1*Math.sin(j*3+i)))}
   geometry.computeVertexNormals();const mesh=new THREE.Mesh(geometry,rockMaterials[i%rockMaterials.length]);mesh.position.set(x*cellSize,h/2,z*cellSize);mesh.rotation.y=i*.61;mesh.castShadow=true;mesh.receiveShadow=true;root.add(mesh);
  }
  const scree=new THREE.MeshStandardMaterial({color:0x77736c,roughness:1,flatShading:true});
  for(let i=0;i<48;i++){const a=i*2.399963,r=Math.sqrt((i+.5)/48)*4.4*cellSize;const size=.22+(i%6)*.13;
   const stone=new THREE.Mesh(new THREE.DodecahedronGeometry(size*cellSize,0),scree);stone.position.set(Math.cos(a)*r,size*cellSize*.35,Math.sin(a)*r);stone.rotation.set(i*.17,i*.71,i*.24);stone.castShadow=true;root.add(stone)}
  root.userData.catalogId=id;root.userData.footprint={lengthCells:9,widthCells:9};root.userData.passable=false;return root;
 }
 const root=new THREE.Group();root.name=id;
 if(stoneBridge){
  const stone=new THREE.MeshStandardMaterial({color:0x919995,roughness:.93}),mortar=new THREE.MeshStandardMaterial({color:0x565d58,roughness:1}),coping=new THREE.MeshStandardMaterial({color:0xb8b7aa,roughness:.88});
  const add=(w,h,d,x,y,z,mat)=>{const m=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),mat);m.position.set(x,y,z);m.castShadow=true;m.receiveShadow=true;root.add(m)};
  const L=15*cellSize,W=BATTLE_BRIDGE_WIDTH_CELLS*cellSize;
  // Nine collision and walking lanes; the wide stone model matches battle navigation.
  for(let x=0;x<15;x++)for(let z=0;z<3;z++){
   // Each rendered stone course spans three passable lanes.
   // Fewer decorative meshes preserve phone FPS on nine-lane bridges.
   const px=(x-7)*cellSize,pz=(z-1)*W/3;
   if(!broken||x<6||x>9){add(cellSize*.985,.30,W/3-.045,px,0,pz,stone)}
   if(!broken||x<6||x>9)for(let k=0;k<3;k++)add(cellSize*.3,.018,.035,px+(k-1)*cellSize*.3,.164,pz+W/6-.065,mortar);
  }
  for(const side of [-1,1]){
   const z=side*(W/2+.13);
   if(!broken){add(L,.6,.48,0,-.4,z,mortar);add(L,.2,.65,0,1.08,z,coping)}
   for(let x=0;x<15;x++)if(!broken||x<6||x>9){add(cellSize*.94,.72,.38,(x-7)*cellSize,.55,z,stone);if(broken)add(cellSize*.94,.2,.65,(x-7)*cellSize,1.08,z,coping)}
   for(let x=0;x<15;x+=3)if(!broken||x<6||x>9)add(.52,1.25,.52,(x-7)*cellSize,.53,z,coping);
  }
  // Visible masonry arch spandrels with three openings under the deck.
  for(const side of [-1,1])for(let x=0;x<15;x++){
   const px=(x-7)*cellSize,z=side*(W/2-.3),phase=(x%5-2)/2;
   const arch=Math.sqrt(Math.max(0,1-phase*phase));
   if(!broken||x<6||x>9)add(cellSize*.98,.65+1.1*(1-arch),.4,px,-.54-.55*(1-arch),z,stone);
  }
  for(const x of [-5,0,5])for(const side of [-1,1])add(.85,2.3,.85,x*cellSize,-1.4,side*(W/2-.45),mortar);
  if(broken)for(let i=0;i<13;i++){const x=((i*7)%17-8)*cellSize*.35,z=((i*5)%7-3)*cellSize*.4;const rubble=new THREE.Mesh(new THREE.DodecahedronGeometry(.2+(i%4)*.12,0),i%3?stone:mortar);rubble.position.set(x,-1.4-(i%3)*.2,z);rubble.rotation.set(i*.4,i*.7,i*.2);root.add(rubble)}
  root.userData.catalogId=id;root.userData.footprint={lengthCells:15,widthCells:BATTLE_BRIDGE_WIDTH_CELLS};root.userData.passable=!broken;return root;
 }

 const deck=new THREE.MeshStandardMaterial({color:0x8b6540,roughness:.92}),wood=new THREE.MeshStandardMaterial({color:0x4f3828,roughness:.95});
 const box=(w,h,d,x,y,z,mat)=>{const m=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),mat);m.position.set(x,y,z);m.castShadow=true;m.receiveShadow=true;root.add(m)};
 const length=15*cellSize,W=BATTLE_BRIDGE_WIDTH_CELLS*cellSize;
 // Three longitudinal stringers keep the expanded timber deck supported.
 if(!broken)for(const fraction of [-.32,0,.32])box(length,.32,.38,0,-.34,fraction*W,wood);
 for(let i=0;i<15;i++)if(!broken||i<6||i>9)box(cellSize*.97,.25,W*.99,(i-7)*cellSize,0,0,i%3===0?wood:deck);
 for(const side of [-1,1]){const z=side*(W/2+.13);
 if(!broken){box(length,.25,.23,0,-.3,side*(W/2-.35),wood);box(length,.16,.16,0,1.1,z,wood);box(length,.1,.13,0,.57,z,wood)}
 for(let i=0;i<15;i++)if(broken&&(i<6||i>9)){box(cellSize*.96,.25,.23,(i-7)*cellSize,-.3,side*(W/2-.35),wood);box(cellSize*.96,.16,.16,(i-7)*cellSize,1.1,z,wood);box(cellSize*.96,.1,.13,(i-7)*cellSize,.57,z,wood)}
 for(let i=0;i<15;i+=2)if(!broken||i<6||i>9)box(.18,1.2,.18,(i-7)*cellSize,.57,z,wood);
 for(const i of [-5,0,5])box(.34,2.7,.34,i*cellSize,-1.4,side*(W/2-.45),wood);
 }
 if(broken)for(let i=0;i<9;i++){const plank=new THREE.Mesh(new THREE.BoxGeometry(cellSize*.6,.13,.28),deck);plank.position.set(((i*7)%11-5)*cellSize*.35,-1.1-(i%3)*.14,((i*3)%5-2)*cellSize*.4);plank.rotation.y=i*.41;root.add(plank)}
 root.userData.catalogId=id;root.userData.footprint={lengthCells:15,widthCells:BATTLE_BRIDGE_WIDTH_CELLS};root.userData.passable=!broken;return root;
}


// Catalog-wide material upgrade: preserve transparent water/glass, emissive
// lights and vertex-coloured vegetation while improving opaque structural parts.
// Material identity is declared by object role, not guessed solely from brightness.
const CATALOG_SURFACE_ROLES={
 town_fence_001:'wood',town_bench_001:'wood',town_crate_001:'wood',
 town_notice_001:'wood',town_well_001:'stone',town_planter_001:'stone',
 rice_paddy_001:'soil',vegetable_field_001:'soil',
 street_lamp_001:'metal',fountain_001:'stone'
};
const _catalogMaterialVariants=new WeakMap();
function catalogMaterialUpgrade(original,id){
 if(!original||!original.isMeshStandardMaterial||original.map||original.transparent||original.opacity<1||
    original.emissiveIntensity>.2||original.vertexColors||original.metalness>.35)return original;
 const c=original.color, r=c.r,g=c.g,b=c.b;
 const bright=Math.max(r,g,b),dark=Math.min(r,g,b);
 if(bright<.12)return original;
 const green=g>r*1.22&&g>b*1.08;
 const blue=b>r*1.3&&b>g*1.12;
 if(green||blue)return original;
 const isWood=r>g*1.2&&g>b*1.12;
 const isRoof=(id.includes('roof')||original.name?.includes('roof'));
 const role=CATALOG_SURFACE_ROLES[id];
 if(role==='soil'||role==='metal')return original;
 const type=role==='wood'?'wood':role==='stone'?'stone':isWood?'wood':isRoof?'roof':'stone';
 let byType=_catalogMaterialVariants.get(original);
 if(!byType){byType=new Map();_catalogMaterialVariants.set(original,byType)}
 if(byType.has(type))return byType.get(type);
 const material=original.clone(),surface=cottageSurface(type);
 material.map=surface.map;
 material.normalMap=surface.normal;
 material.normalScale=new THREE.Vector2(.55,.55);
 material.bumpMap=surface.bump;
 material.bumpScale=type==='stone'?.025:.012;
 material.roughnessMap=surface.roughness;
 material.roughness=1;
 // Keep authored colors, but avoid multiplying a dark texture by a dark tint.
 material.color.setRGB(Math.max(.65,r),Math.max(.65,g),Math.max(.65,b));
 cottagePhotoSurface(type)?.then(photo=>{
  if(!photo.map)return;
  material.map=photo.map;
  if(photo.normal){material.normalMap=photo.normal;material.bumpMap=null}
  if(photo.roughness)material.roughnessMap=photo.roughness;
  material.needsUpdate=true;
 });
 material.needsUpdate=true;
 byType.set(type,material);
 return material;
}
/**
 * Shared runtime/preview instantiation entry point.
 * The catalog owns geometry, materials and shadow flags; placement and
 * gameplay-specific collision/pathfinding remain the caller's responsibility.
 */
export function createCatalogObject(id,options={}){
 const object=id==='wood_fence'?makeFenceAsset():['tree_deciduous_001','flower_tree_001'].includes(id)?makeTreeAsset(id,options.season||'summer'):createObjectById(id,options);
 const definition=OBJECT_CATALOG[id];
 object.userData.catalogId=id;
 object.userData.catalogDefinition=definition;
 object.traverse(node=>{
  if(!node.isMesh)return;
  node.castShadow=true;
  node.receiveShadow=true;
  if(Array.isArray(node.material))node.material=node.material.map(m=>tuneWorldQualityMaterial(catalogMaterialUpgrade(m,id),id));
  else node.material=tuneWorldQualityMaterial(catalogMaterialUpgrade(node.material,id),id);
 });
 return object;
}
