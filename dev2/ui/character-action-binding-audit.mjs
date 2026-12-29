// DEV2 action availability is determined by real clips on the assigned character.
// Candidate GLBs in CI artifacts are NOT automatically approved or bound.
export function auditCharacterActionBindings(character, actions, clipNames) {
 if(!character||!Array.isArray(character.requestedActions)||!Array.isArray(actions)||!Array.isArray(clipNames))
   throw Error('invalid character action audit input');
 const byId=new Map(actions.map(a=>[a.id,a]));
 const clips=new Set(clipNames.map(name=>String(name).toLowerCase()));
 const result={ready:[],missingClip:[],missingDefinition:[],candidate:[]};
 for(const id of character.requestedActions){
  const a=byId.get(id);
  if(!a){result.missingDefinition.push(id);continue;}
  if(!a.clipBinding)continue;
  if(a.candidateOnly===true||a.registrationStatus==='unapproved_motion_candidate')
    result.candidate.push(id);
  if(!clips.has(String(a.clipBinding).toLowerCase()))result.missingClip.push(id);
  else if(a.candidateOnly!==true&&a.registrationStatus!=='unapproved_motion_candidate')
    result.ready.push(id);
 }
 return result;
}
