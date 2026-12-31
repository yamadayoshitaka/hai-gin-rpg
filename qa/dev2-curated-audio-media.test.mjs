import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,statSync,openSync,readSync,closeSync} from 'node:fs';
const root=new URL('../',import.meta.url);
const curated=JSON.parse(readFileSync(new URL('dev2/objects/curated-audio-proposals.json',root)));
const effects=JSON.parse(readFileSync(new URL('dev2/audio/assets/audio-assets.json',root)));
function checkMedia(path){
 const file=new URL(path,root),size=statSync(file).size;
 assert.ok(size>256,'empty/truncated audio: '+path);
 const head=Buffer.alloc(12),fd=openSync(file,'r');
 try{assert.equal(readSync(fd,head,0,head.length,0),12,'short audio header: '+path)}finally{closeSync(fd)}
 assert.notEqual(head.toString('utf8',0,8),'version ','LFS pointer: '+path);
 if(path.endsWith('.ogg'))assert.equal(head.toString('ascii',0,4),'OggS','invalid Ogg header: '+path);
 else if(path.endsWith('.mp3'))assert.ok(head.toString('ascii',0,3)==='ID3'||(head[0]===0xff&&(head[1]&0xe0)===0xe0),'invalid MP3 header: '+path);
 else assert.fail('unsupported format '+path);
}
test('every curated BGM is present with an audio container signature',()=>{
 for(const item of curated.bgm)checkMedia(item.asset);
});
test('every curated effect is present with an audio container signature',()=>{
 for(const group of curated.effects)for(const id of group.ids){
  const item=effects[id];assert.ok(item,id);checkMedia('dev2/audio/'+item.url);
 }
});
