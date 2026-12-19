import fs from 'node:fs';
import assert from 'node:assert/strict';
const file='map-studio.html';let s=fs.readFileSync(file,'utf8');
function replace(a,b){if(s.includes(b))return;assert.equal(s.split(a).length,2,a);s=s.replace(a,b);}
replace('<div id="sr-transition" hidden>','<dialog id="sr-region-confirm"><p id="sr-region-destination"></p><button id="sr-region-go">移動する</button><button id="sr-region-cancel">キャンセル</button></dialog><div id="sr-transition" hidden>');
replace('boundaryBlocked=key;\n runRegionTask(async()=>{','boundaryBlocked=key;\n const destination=regionFactory(continent,terrainData,ox+12+dx,oz+12+dz);if(destination.region[0]===ox&&destination.region[1]===oz)return;\n const dialog=document.querySelector("#sr-region-confirm");document.querySelector("#sr-region-destination").textContent="移動先："+(destination.name||destination.region.join(", "));stopStick();\n const cancel=()=>{dialog.close();boundaryRetry={key,x,z};};\n document.querySelector("#sr-region-cancel").onclick=cancel;dialog.oncancel=e=>{e.preventDefault();cancel();};\n document.querySelector("#sr-region-go").onclick=()=>{dialog.close();runRegionTask(async()=>{');
replace('await renderer.prepare(old,()=>{},{environmentOnly:false});throw e;}\n });\n}','await renderer.prepare(old,()=>{},{environmentOnly:false});throw e;}\n });};dialog.showModal();\n}');
replace("if(document.querySelector('#fieldItemPanel').open||npcDialog.open){","if(document.querySelector('#fieldItemPanel').open||npcDialog.open||document.querySelector('#sr-region-confirm').open){");
replace('function canMove(a,b){','function canMove(a,b){if(map.region&&!map.interior&&((a<3.8&&a<x)||(a>map.width-3.8&&a>x)||(b<3.8&&b<z)||(b>map.height-3.8&&b>z)))return false;');
replace('function startTraversal(a,b){','function startTraversal(a,b){if(map.region&&!map.interior&&((x<4&&a<0)||(x>map.width-4&&a>0)||(z<4&&b<0)||(z>map.height-4&&b>0)))return false;');
replace('if(!traversal&&!combat?.active&&groundSpeed>.012)streamRegion(x-oldX,z-oldZ)','if(!traversal&&!combat?.active&&magnitude>.08)streamRegion(a,b)');
fs.writeFileSync(file,s);

const rendererFile='src/product-game/map-studio-renderer.mjs';s=fs.readFileSync(rendererFile,'utf8');
replace('const scene=new THREE.Scene();','const scene=new THREE.Scene();const boundary=new THREE.Group();scene.add(boundary);const boundaryGeometry=new THREE.PlaneGeometry(1,1);const boundaryMaterial=new THREE.MeshBasicMaterial({color:0x38aaff,transparent:true,opacity:.23,side:THREE.DoubleSide,depthWrite:false});for(let i=0;i<4;i++)boundary.add(new THREE.Mesh(boundaryGeometry,boundaryMaterial));');
replace('const indoor=!!(indoors||map.interior),profile=','boundary.visible=!!map.region&&!map.interior&&!indoors;if(boundary.visible){const X=map.width*tileSize,Z=map.height*tileSize,k=4*tileSize;for(let i=0;i<4;i++){const m=boundary.children[i],side=i<2;m.rotation.y=side?Math.PI/2:0;m.scale.set(side?Z:X,12,1);m.position.set(side?(i===0?k:X-k):X/2,actor.position.y+4,side?Z/2:(i===2?k:Z-k));}}\nconst indoor=!!(indoors||map.interior),profile=');
fs.writeFileSync(rendererFile,s);
