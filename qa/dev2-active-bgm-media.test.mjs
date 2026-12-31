import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,statSync,openSync,readSync,closeSync} from 'node:fs';
const root=new URL('../',import.meta.url);
const master=JSON.parse(readFileSync(new URL('dev2/objects/bgm-master.json',root)));
const bindings=JSON.parse(readFileSync(new URL('dev2/objects/instance-audio-bindings.json',root)));
function verify(track){
 assert.equal(track.licenseVerified,true,track.id);
 assert.equal(track.commercialUse,true,track.id);
 assert.equal(track.redistributionAllowed,true,track.id);
 assert.match(track.src,/^\.\/assets\/audio\/[\w/-]+\.(ogg|mp3)$/);
 const file=new URL('dev2/'+track.src.replace(/^\.\//,''),root);
 assert.ok(statSync(file).size>256,track.id+' missing audio bytes');
 const fd=openSync(file,'r'),head=Buffer.alloc(12);
 try{assert.equal(readSync(fd,head,0,12,0),12)}finally{closeSync(fd)}
 if(track.src.endsWith('.ogg'))assert.equal(head.toString('ascii',0,4),'OggS',track.id);
 else assert.ok(head.toString('ascii',0,3)==='ID3'||(head[0]===255&&(head[1]&224)===224),track.id);
}
test('active DEV2 BGM bindings reference existing licensed media',()=>{
 const tracks=new Map(master.tracks.map(t=>[t.id,t]));
 for(const track of master.tracks)verify(track);
 for(const stage of [bindings.continent,...bindings.stages])assert.ok(tracks.has(stage.bgmId),stage.instanceId);
});
