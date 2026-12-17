import assert from 'node:assert/strict';
import fs from 'node:fs';
import * as T from 'three';
import {GLTFExporter} from 'three/addons/exporters/GLTFExporter.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {compileBuilding,createBuildingModel,disposeBuildingModel} from '../src/building-compiler.mjs';
globalThis.FileReader=class {readAsArrayBuffer(b){b.arrayBuffer().then(v=>{this.result=v;this.onloadend?.()})} readAsDataURL(b){b.arrayBuffer().then(v=>{this.result='data:'+b.type+';base64,'+Buffer.from(v).toString('base64');this.onloadend?.()})}};
const master=JSON.parse(fs.readFileSync('data/map-studio/objects.json','utf8'));
const results=[];
const count=o=>{let calls=0,instances=0;o.traverse(n=>{if(n.isMesh){calls++;instances+=n.isInstancedMesh?n.count:1}});return {calls,instances}};
for(const o of master.objects.filter(o=>o.model?.type==='building-assembly')){
 const c=compileBuilding(master,o.id),raw=createBuildingModel(T,master,c,false),opt=createBuildingModel(T,master,c,true);
 const before=count(raw),after=count(opt);
 assert.equal(before.instances,after.instances);assert.equal(after.calls,c.stats.drawCallsAfter);
 const bytes=await new GLTFExporter().parseAsync(opt,{binary:true});
 const loaded=await new GLTFLoader().parseAsync(bytes,'');
 const saved=count(loaded.scene);
 assert.deepEqual(saved,after,o.id+' GLB instancing regression');
 raw.updateMatrixWorld(true);loaded.scene.updateMatrixWorld(true);
 const a=new T.Box3().setFromObject(raw),b=new T.Box3().setFromObject(loaded.scene);
 assert.ok(a.min.distanceTo(b.min)<.001&&a.max.distanceTo(b.max)<.001,o.id+' bounds regression');
 results.push({id:o.id,before,after,saved,bytes:bytes.byteLength,reductionPercent:100*(1-after.calls/before.calls)});
 disposeBuildingModel(raw);disposeBuildingModel(opt);disposeBuildingModel(loaded.scene);
}
assert.ok(results.length>0);
fs.writeFileSync('building-audit.json',JSON.stringify(results,null,2));console.log(JSON.stringify(results,null,2));
