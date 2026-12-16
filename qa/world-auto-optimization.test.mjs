import test from 'node:test';import assert from 'node:assert/strict';
import {indexPlacements,planVisuals,pressureSample,PIXEL8A} from '../src/world-asset-budget.mjs';
import {createVisualStream} from '../src/world-asset-stream.mjs';
const variants=[{level:0,url:'source',triangles:400000,bytes:20e6,draws:50},{level:1,url:'mid',triangles:40000,bytes:2e6,draws:10},{level:2,url:'far',triangles:4000,bytes:2e5,draws:2},{level:3,url:'image',triangles:2,bytes:50000,draws:1}];
test('placement registration, distance, pressure, no collision input mutation',()=>{const rows=[{key:'a',id:'tree',x:0,z:0},{key:'b',id:'tree',x:170,z:0},{key:'c',id:'tree',x:350,z:0},{key:'d',id:'tree',x:6000,z:0}];const original=JSON.stringify(rows);const cells=indexPlacements(rows);const assets={tree:{variants}};const plan=planVisuals(cells,assets,{x:0,z:0});assert.equal(plan.wanted.get('a').level,0);assert(!plan.wanted.has('d'));assert(plan.overBudget);const far=planVisuals(cells,assets,{x:0,z:100},{occluded:p=>p.key==='b'});assert(!far.wanted.has('b'));assert.equal(far.wanted.get('c').level,3);assert.equal(JSON.stringify(rows),original)});
test('shared resource bytes and draw budgets',()=>{const cells=indexPlacements(Array.from({length:60},(_,i)=>({key:String(i),id:'x',x:250+i,z:0})));const a=planVisuals(cells,{x:{variants}},{x:0,z:0});assert.equal(a.bytes,50000);assert.equal(a.wanted.size,60);let p={avg:17,level:0,high:0,low:0};for(let i=0;i<80;i++)p=pressureSample(p,45);assert.equal(p.level,2)});
test('stream shares templates, keeps old model until replacement and disposes',async()=>{let resolve;const disposed=[],removed=[];const s=createVisualStream({load:d=>d.url==='slow'?new Promise(r=>resolve=r):Promise.resolve(d.url),instantiate:(t,p)=>({t,p}),remove:n=>removed.push(n.t),dispose:t=>disposed.push(t)});const tick=()=>new Promise(r=>setTimeout(r,0));s.update(new Map([['a',{url:'fast',p:1}],['b',{url:'fast',p:2}]]));await tick();assert.equal(s.stats().active,2);s.update(new Map([['a',{url:'slow',p:1}]]));await tick();assert.equal(s.stats().active,1);resolve('slow');await tick();assert(disposed.includes('fast'));s.close();assert(disposed.includes('slow'))});

test('static material batching does not encode texture pixels and keeps distinct textures separate',async()=>{
 const {readFile}=await import('node:fs/promises');
 let serial=0;
 class Texture {constructor(){this.uuid='tex'+(++serial);this.isTexture=true;this.source={toJSON(){throw Error('pixel serialization must not be called')}}}}
 class Material {onBeforeCompile(){}}
 class MeshStandardMaterial extends Material {constructor({map}){super();this.uuid='mat'+(++serial);this.map=map;this.isMeshStandardMaterial=true;}clone(){return new MeshStandardMaterial({map:this.map})}toJSON(meta){if(!meta.textures[this.map.uuid])this.map.source.toJSON();return {uuid:this.uuid,map:this.map.uuid,type:'MeshStandardMaterial'}}}
 const T={Texture,Material,MeshStandardMaterial};
 const source=await readFile(new URL('../silver-reign-field.html',import.meta.url),'utf8');
 const code=source.match(/const worldBatchMaterialKeys=new WeakMap\(\);\nfunction worldBatchMaterialKey[^\n]+/)[0];
 const key=new Function('T',code+';return worldBatchMaterialKey;')(T);
 const tex=new T.Texture();
 const a=new T.MeshStandardMaterial({map:tex}),b=a.clone(),c=a.clone();c.map=new T.Texture();
 const obj=material=>({material,userData:{damageable:false}});
 assert.equal(key(obj(a)),key(obj(b)));
 assert.notEqual(key(obj(a)),key(obj(c)));
 assert.notEqual(key({material:a,userData:{damageable:true}}),key({material:b,userData:{damageable:true}}));
});
