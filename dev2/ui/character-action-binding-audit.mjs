// Candidate may be inspected only with explicit character assignment, matching
// real clip and temporary inspection authorization; quality flags stay false.
export function auditCharacterActionBindings(character,actions,clipNames){
 if(!character||!Array.isArray(character.requestedActions)||!Array.isArray(actions)||!Array.isArray(clipNames))throw Error('invalid character action audit input');
 const byId=new Map(actions.map(a=>[a.id,a])),clips=new Set(clipNames.map(name=>String(name).toLowerCase()));
 const result={ready:[],missingClip:[],missingDefinition:[],candidate:[]};
 for(const id of character.requestedActions){
  const a=byId.get(id);
  if(!a){result.missingDefinition.push(id);continue;}
  if(!a.clipBinding)continue;
  const candidate=a.candidateOnly===true||a.registrationStatus==='unapproved_motion_candidate';
  if(candidate)result.candidate.push(id);
  if(!clips.has(String(a.clipBinding).toLowerCase()))result.missingClip.push(id);
  else if(!candidate||(a.temporaryInspectionAllowed===true&&character.temporaryMotionInspection?.actionIds?.includes(id)))result.ready.push(id);
 }
 return result;
}
