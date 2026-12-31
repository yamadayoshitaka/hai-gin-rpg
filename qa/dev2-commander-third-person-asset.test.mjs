import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,statSync} from 'node:fs';
const root=new URL('../',import.meta.url);
const character=JSON.parse(readFileSync(new URL('dev2/characters/character-master.json',root),'utf8')).characters.find(c=>c.id==='ERD_COMMANDER_FEMALE_001');
const viewer=readFileSync(new URL('dev2/erindor-walk-prototype.html',root),'utf8');
test('registered third-person commander asset exists at exact runtime path',()=>{
 const model=character.temporaryMotionInspection.generatedModel;
 assert.equal(model,'./objects/map-studio/models/commander-female.glb');
 const asset=new URL('dev2/'+model.replace(/^\.\//,''),root);
 assert.ok(statSync(asset).size>100000);
 assert.match(viewer,/publishedMotionModel!=='\.\/objects\/map-studio\/models\/commander-female\.glb'/);
 assert.match(viewer,/avatarRoot\.add\(commander\)/);
 assert.match(viewer,/scene\.add\(avatarRoot\)/);
 assert.match(viewer,/cameraDistance=Math\.max\(8,cameraDistance\)/);
 assert.match(viewer,/cameraPose\(x,z,h,viewHeading,cameraDistance,pitch\)/);
});
