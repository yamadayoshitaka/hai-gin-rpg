import test from 'node:test';
import assert from 'node:assert/strict';
import {auditCharacterActionBindings} from '../ui/character-action-binding-audit.mjs';
test('unapproved fall/land/swim are not playable even if clips exist',()=>{
 const character={requestedActions:['idle','fall','land','swim']};
 const actions=[
 {id:'idle',clipBinding:'idle'},
 ...['fall','land','swim'].map(id=>({id,clipBinding:id,candidateOnly:true,registrationStatus:'unapproved_motion_candidate'}))
 ];
 const audit=auditCharacterActionBindings(character,actions,['idle','fall','land','swim']);
 assert.deepEqual(audit.ready,['idle']);
 assert.deepEqual(audit.candidate,['fall','land','swim']);
 assert.deepEqual(audit.missingClip,[]);
});
test('missing actual clip cannot be treated as available',()=>{
 const audit=auditCharacterActionBindings({requestedActions:['fall']},[{id:'fall',clipBinding:'fall'}],[]);
 assert.deepEqual(audit.ready,[]);
 assert.deepEqual(audit.missingClip,['fall']);
});
