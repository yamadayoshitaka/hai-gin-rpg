import * as THREE from 'three';
import {bindExplorationInput,createExplorationActor} from './world-exploration.mjs';
import {createEryndorAreaRegistry} from './world-area-eryndor-adapter.mjs';
import {createWorldAreaSession} from './world-area-session.mjs';
import {createWorldOverviewRenderer} from './world-overview-renderer.mjs';
import {createWorldOverviewController} from './world-overview-controller.mjs';
export async function mountOverview(){document.body.innerHTML="\n<canvas id=\"view\"></canvas><div id=\"status\">読み込み中</div><div id=\"stick\"><div id=\"knob\"></div></div><button id=\"enter\" disabled>進入検証</button>\n";const style=document.createElement('style');style.textContent="body{margin:0;background:#17212a;color:white;font:14px sans-serif}canvas#view{display:block;width:100vw;height:100dvh;touch-action:none}#status{position:fixed;top:12px;left:12px;background:#18232ddd;padding:10px}#stick{position:fixed;bottom:24px;left:24px;width:116px;height:116px;border:2px solid #ffffff88;border-radius:50%;background:#0005;display:grid;place-items:center;touch-action:none}#knob{width:42px;height:42px;border-radius:50%;background:#ddd9;pointer-events:none}#enter{position:fixed;right:24px;bottom:30px;padding:14px}";document.head.append(style);

const $=id=>document.getElementById(id);
try{
 const response=await fetch('./data/map-studio/chapter-01-eryndor-terrain.json');if(!response.ok)throw Error('Terrain '+response.status);const terrain=await response.json();
 const start=(terrain.locations.find(l=>l.type==='capital')??terrain.locations[0]).position;
 // Test-only entry coordinates: no actual destination activation in this screen.
 const registry=createEryndorAreaRegistry(terrain,{revision:'overview-dev',worldSpawn:start,resolveEntrySpawn:()=>[0,0,0],resolveAssetRefs:()=>[]});
 const session=createWorldAreaSession(registry,'eryndor:world',start),renderer=new THREE.WebGLRenderer({canvas:$('view'),antialias:true});renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));
 const view=createWorldOverviewRenderer(THREE,renderer,terrain),input=bindExplorationInput($('stick'),$('knob'),$('view'));
 let request='',actorStatus='';const avatar=createExplorationActor(view.scene,m=>{actorStatus=m;});view.attachActor(avatar);void avatar.load();const controller=createWorldOverviewController({terrain,registry,session,view,follow:true,readStick:()=>input.read(),onEnter:a=>{request='進入要求: '+a.name;}});
 function resize(){renderer.setSize(innerWidth,innerHeight,false);controller.resize(innerWidth,innerHeight);}addEventListener('resize',resize);resize();
 $('enter').onclick=()=>controller.enterNearest();let last=performance.now(),sample=last,frames=0;
 renderer.setAnimationLoop(now=>{controller.tick(Math.max(0,(now-last)/1000));last=now;frames++;const entry=controller.getEntry();$('enter').disabled=!entry;if(now-sample>=500){$('status').textContent='エリンドル俯瞰 DEV | FPS '+(frames*1000/(now-sample)).toFixed(1)+' | Tri '+renderer.info.render.triangles+' | Draw '+renderer.info.render.calls+' | '+(entry?.area.name??'移動中')+' '+request+' | '+actorStatus;frames=0;sample=now;}});
 addEventListener('pagehide',()=>{renderer.setAnimationLoop(null);controller.dispose();renderer.dispose();},{once:true});
}catch(e){$('status').textContent='エラー: '+e.message;console.error(e);}

}
