// Offline generation: explicit 2D per-area placements; runtime never invents assets or cells.
import {readFileSync,writeFileSync,mkdirSync,existsSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {mapPreviewObjects} from '../object-graph.mjs';
import {compilePlacements} from './compile.mjs';
import {validateHierarchy} from './hierarchy.mjs';
export const SPEC=Object.freeze({columns:10,rows:5,areaWidth:40,areaHeight:30,cellSizeM:2});
const {columns,rows,areaWidth:W,areaHeight:H,cellSizeM:S}=SPEC;
const round=n=>Math.round(n*1000)/1000,clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const mix=(a,b,t)=>a+(b-a)*t,smooth=t=>{t=clamp(t,0,1);return t*t*(3-2*t)};
const gauss=(x,z,cx,cz,rx,rz)=>Math.exp(-(((x-cx)/rx)**2+((z-cz)/rz)**2));
const riverX=z=>110+12*Math.sin(z/30)+9*Math.sin(z/58);
const roadZ=x=>75+6*Math.sin(x/51)*(1-smooth((x-179)/16)*smooth((248-x)/16)); // smooth landscape road, not repeated seed tiles
const caveX=180,caveZ=75;
function rawHeight(x,z){
 const hills=4.8+2.4*Math.sin(x/29)*Math.cos(z/27)+1.25*Math.sin(z/13+x/21)+.48*Math.sin(x/7+z/9);
 const mountains=18*gauss(x,z,245,29,46,30)+24*gauss(x,z,338,101,38,36)+10*gauss(x,z,175,82,23,25)+12*gauss(x,z,50,120,30,25);
 let elevation=hills+mountains;
 const riverDist=Math.abs(x-riverX(z)), riverLevel=-.35+z*.009;
 elevation=mix(riverLevel,elevation,smooth((riverDist-3.2)/9));
 const roadDist=Math.abs(z-roadZ(x)), grade=5+2.2*Math.sin(x/53)+1.2*Math.cos(x/31);
 if(riverDist>5)elevation=mix(grade,elevation,smooth((roadDist-1.5)/7));
 const caveDist=Math.max(Math.abs(x-caveX)/5,Math.abs(z-caveZ)/7);
 elevation=mix(8.5,elevation,smooth((caveDist-1)/1.5));
 return round(elevation);
}
function tileAt(x,z,heights){
 if(Math.abs(x-riverX(z))<2.4)return 'river';
 if(Math.abs(x-riverX(z))<3.4)return 'shallows';
 const caveDist=Math.hypot(x-caveX,z-caveZ);
 if(caveDist<8)return 'rock';
 if(Math.abs(z-roadZ(x))<1.5)return 'cobblestone';
 const h=heights.reduce((a,b)=>a+b)/4,range=Math.max(...heights)-Math.min(...heights);
 if(h>24)return 'snow';if(range>2.1)return 'cliff';if(h>13||range>1.2)return 'rock';
 if(Math.abs(x-riverX(z))<7)return 'sand';
 if(h<2.2)return 'mud';
 const noise=Math.sin(x/15+z/11)+Math.cos(z/19-x/23);
 if(noise>1.05)return 'forest_floor';
 if(noise< -1.30)return 'flower_meadow';
 if(noise< -.75)return 'soil';
 return 'grass';
}
export function buildContinent(registry){
 const assets=mapPreviewObjects(registry);
 const terrain=new Map([...assets.values()].filter(a=>a.categoryId==='map_tile').map(a=>[a.tileId,a]));
 const object=role=>[...assets.values()].find(a=>a.placementRole===role);
 const rail=object('road_guardrail'),cave=object('cave_tunnel');
 if(!rail||!cave)throw Error('共通オブジェクトマスタにガードレール/洞窟候補未登録');
 const rowsOut=[],all=new Map(),count={terrain:0,guardrails:0,caves:0};
 for(let az=0;az<rows;az++)for(let ax=0;ax<columns;ax++){
  const id='erindor-area-'+String(az*columns+ax+1).padStart(2,'0'),origin={x:ax*W,z:az*H},placements=[];
  for(let z=0;z<H;z++)for(let x=0;x<W;x++){
   const gx=origin.x+x,gz=origin.z+z;
   const h=[rawHeight(gx,gz),rawHeight(gx+1,gz),rawHeight(gx,gz+1),rawHeight(gx+1,gz+1)];
   const type=tileAt(gx+.5,gz+.5,h),a=terrain.get(type);if(!a)throw Error('登録地形なし '+type);
   const height=round(h.reduce((a,b)=>a+b)/4);
   const base={assetId:a.id,x,z,height,rotation:0,pitch:0,roll:0,layer:0,placementType:'map_tile',cornerOffsetsM:h.map(n=>round(n-height))};
   placements.push(base);count.terrain++;
   // Straight adjacent rail segments on an exposed ridge road. The road edge is
   // intentionally level in z here; end heights come from exactly the same global function.
   const railZ=76,atRail=gz===railZ&&gx>=195&&gx<232;
   if(atRail){
    const left=rawHeight(gx,gz+.5),right=rawHeight(gx+1,gz+.5),rise=right-left;
    placements.push({assetId:rail.id,x,z,height:round((left+right)/2),rotation:0,pitch:0,roll:Math.atan2(rise,S)*180/Math.PI,scale:[Math.hypot(S,rise)/S,1,1],layer:1,placementType:'free'});
    count.guardrails++;
   }
   if(gx===caveX&&gz===caveZ){
    placements.push({assetId:cave.id,x,z,height:8.5,rotation:0,pitch:0,roll:0,layer:1,placementType:'free'});count.caves++;
   }
  }
  const doc={version:1,source:'DEV2 offline continent batch',title:'エリンドル '+(az+1)+'-'+(ax+1),mapType:'continent_area',continentId:'erindor',areaId:id,width:W,height:H,cellSizeM:S,originCells:origin,placements};
  const compiled=compilePlacements(placements,assets,{width:W,height:H,cellSizeM:S});
  if(compiled.diagnostics.length)throw Error(id+': '+JSON.stringify(compiled.diagnostics.slice(0,4)));
  rowsOut.push(doc);all.set(id,compiled);
 }
 // All area edges are computed from one global height field. Verify actual rendered
 // land boundary vertices, excluding independent water GLBs, which remain candidates for water ASSY.
 let seams=0,maxError=0;
 const test=(a,b,indicesA,indicesB)=>{
  if(a.shape==='water'||b.shape==='water')return;
  for(let i=0;i<2;i++){const e=Math.abs(a.heightCorners[indicesA[i]]-b.heightCorners[indicesB[i]]);
    maxError=Math.max(maxError,e);seams++;if(e>.0011)throw Error('area seam mismatch '+e);}
 };
 for(let az=0;az<rows;az++)for(let ax=0;ax<columns;ax++){
  const at=(x,z)=>all.get('erindor-area-'+String(z*columns+x+1).padStart(2,'0')).walkCells;
  const a=at(ax,az);
  if(ax+1<columns){const b=at(ax+1,az);for(let z=0;z<H;z++)test(a[z*W+W-1],b[z*W],[1,3],[0,2]);}
  if(az+1<rows){const b=at(ax,az+1);for(let x=0;x<W;x++)test(a[(H-1)*W+x],b[x],[2,3],[0,1]);}
 }
 return {areas:rowsOut,report:{...SPEC,areaCount:rowsOut.length,worldSizeM:[columns*W*S,rows*H*S],...count,landSeamSamples:seams,maxLandSeamErrorM:maxError}};
}
if(process.argv[1]&&import.meta.url===pathToFileURL(resolve(process.argv[1])).href){
 const root=resolve(process.argv[2]||new URL('.',import.meta.url).pathname),write=process.argv.includes('--write');
 const read=p=>JSON.parse(readFileSync(p,'utf8')),registry=read(resolve(root,'../registry.json'));
 const {areas,report}=buildContinent(registry);console.log(JSON.stringify(report,null,2));
 if(write){
  const hierarchyPath=resolve(root,'world-hierarchy.json'),hierarchy=read(hierarchyPath),ids=new Set(hierarchy.nodes.map(n=>n.id));
  for(const area of areas){
   const file=area.areaId+'.json',path=resolve(root,file);
   if(existsSync(path)){const saved=read(path);if(saved.areaId!==area.areaId)throw Error('existing area conflict '+file);continue;}
   if(ids.has(area.areaId))throw Error('existing hierarchy node without saved layout '+area.areaId);
   writeFileSync(path,JSON.stringify(area)+'\n',{flag:'wx'});
   hierarchy.nodes.push({id:area.areaId,name:area.title,kind:'site',siteType:'area',parentId:'erindor',layoutPath:file,originCells:area.originCells,dimensionsCells:[W,H],assetStatus:'dev2-candidate-layout'});
  }
  validateHierarchy(hierarchy);writeFileSync(hierarchyPath,JSON.stringify(hierarchy,null,2)+'\n');
 }
}
