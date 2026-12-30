import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const html=readFileSync(new URL('../dev2/erindor-walk-prototype.html',import.meta.url),'utf8');
const master=JSON.parse(readFileSync(new URL('../dev2/objects/action-master.json',import.meta.url),'utf8'));
test('3D runtime uses the shared registered-clip selection module',()=>{assert.match(html,/import \{selectSwimMotion\} from '\.\/ui\/swim-motion-selection\.mjs'/);assert.match(html,/const swimId=selectSwimMotion\(/);assert.match(html,/availableClipIds:Object\.keys\(actionClips\)/);assert.match(html,/if\(swimId\)playCommanderAction\(swimId\)/);assert.ok(master.actions.find(x=>x.id==='swim_tread'&&x.candidateOnly===true));});
test('3D runtime uses face-offset submersion for breathing',()=>{assert.match(html,/import \{swimFaceState\} from '\.\/ui\/swim-face-clearance\.mjs'/);assert.match(html,/const faceState=Boolean\(avatarRoot\)\?swimFaceState\(/);assert.match(html,/const submerged=faceState\?\.submerged\?\?false/);});
