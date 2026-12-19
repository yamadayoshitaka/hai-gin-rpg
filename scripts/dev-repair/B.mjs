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
replace('if(!traversal&&!combat?.active&&groundSpeed>.012)streamRegion(x-oldX,z-oldZ)','if(!traversal&&!combat?.active&&groundSpeed>.012)streamRegion(x-oldX,z-oldZ)');
fs.writeFileSync(file,s);
