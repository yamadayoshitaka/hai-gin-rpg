import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {emotionTarget,cueWeights,emotionGain,smoothWeights,VOWELS,EMOTIONS} from '../src/p245-face-action.mjs';
test('12 unique emotion morph names',()=>{
 const names=EMOTIONS.flatMap(e=>['weak','mid','strong'].map(l=>emotionTarget(e,l)));
 assert.equal(new Set(names).size,12);assert.equal(emotionTarget('neutral','strong'),null);
});
test('five vowels, coarticulation and silence',()=>{
 const cues=[{start:0,end:.15,key:'M'},...VOWELS.map((k,i)=>({start:.15+i*.2,end:.35+i*.2,key:k})),{start:1.15,end:1.4,key:'M'}];
 for(let i=0;i<VOWELS.length;i++)assert.ok(cueWeights(cues,.25+i*.2)[VOWELS[i]]>.99);
 for(const t of [-.1,0,.04,1.3,1.4,2])assert.equal(Object.values(cueWeights(cues,t)).reduce((a,b)=>a+b,0),0);
 for(let t=0;t<1.4;t+=.005){const w=cueWeights(cues,t,.8);assert.ok(Object.values(w).every(v=>v>=0&&v<=1));assert.ok(Object.values(w).reduce((a,b)=>a+b,0)<=.800001);assert.ok(emotionGain(w)>=.45&&emotionGain(w)<=1);}
 const b=cueWeights(cues,.35);assert.ok(b.A>0&&b.I>0);
});
test('estimated speech transitions and return to rest',()=>{
 let w={};for(let i=0;i<10;i++)w=smoothWeights(w,'A',.8,.035);assert.ok(w.A>.79);
 w=smoothWeights(w,'I',.8,.035);assert.ok(w.A>0&&w.I>0);
 for(let i=0;i<20;i++)w=smoothWeights(w,'M',.8,.035);assert.ok(Object.values(w).reduce((a,b)=>a+b,0)<.000001);
 assert.equal(emotionGain({}),1);
});
test('viewer contains P245 wiring (source smoke, not browser playback)',()=>{
 const s=readFileSync(new URL('../face-regression-viewer.html',import.meta.url),'utf8');
 for(const k of ['id="emotionLevel"','cueWeights(cues,a.currentTime','smoothWeights(previous,key','updateBlink(performance.now())','restoreEmotion()','blinkPlay\').onclick=blinkOverlay'])assert.ok(s.includes(k),k);
});
