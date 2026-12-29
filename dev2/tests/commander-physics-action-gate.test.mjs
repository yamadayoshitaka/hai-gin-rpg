import test from 'node:test';
import assert from 'node:assert/strict';
import {auditCharacterActionBindings} from '../ui/character-action-binding-audit.mjs';

test('T04/T05 candidates never become playable merely because GLB clips exist',()=>{
 const requestedActions=['fall','land','swim','drown'];
 const actions=requestedActions.map(id=>({id,clipBinding:id,candidateOnly:true,registrationStatus:'unapproved_motion_candidate'}));
 const result=auditCharacterActionBindings({requestedActions},actions,requestedActions);
 assert.deepEqual(result.ready,[]);
 assert.deepEqual(result.candidate,requestedActions);
 assert.deepEqual(result.missingClip,[]);
});

test('T04/T05 approved clip is playable only when its exact animation exists',()=>{
 const requestedActions=['fall','land'];
 const actions=[{id:'fall',clipBinding:'fall',candidateOnly:false,registrationStatus:'approved'},
                {id:'land',clipBinding:'land',candidateOnly:false,registrationStatus:'approved'}];
 const result=auditCharacterActionBindings({requestedActions},actions,['fall']);
 assert.deepEqual(result.ready,['fall']);
 assert.deepEqual(result.missingClip,['land']);
});
