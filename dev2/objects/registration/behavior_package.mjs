export function buildBehaviorPackage({structure,actions,physics,effects,motions={},rules}){
 const objectId=structure.objectId;
 for(const x of [structure,actions,physics,effects]) if(x?.status!=='candidate'||x.objectId!==objectId) throw new Error('matching candidates required');
 const missing=[...(effects.missing??[]).map(x=>({kind:'effect',...x}))];
 const bindings=actions.bindings.map(b=>{
  const rule=rules.rules[b.actionId];
  if(!rule) throw new Error('missing action rule '+b.actionId);
  const motion=motions[b.actionId];
  if(!motion||!['none','clip'].includes(motion.kind)||(motion.kind==='clip'&&!motion.clipId)) missing.push({kind:'motion',actionId:b.actionId});
  return {...b,guardIds:[...rule.guards],motion:motion??null,physicsCommand:rule.physicsCommand??null};
 });
 if(physics.strengthReady===false) missing.push({kind:'physics',reason:'strength unresolved'});
 return {schemaVersion:1,status:'candidate',objectId,rootAssemblyId:structure.rootAssemblyId,
  actions:bindings,effects:effects.records,missing,warnings:actions.warnings??[],
  coverageReady:missing.length===0,review_required:true,approvalRequired:true,
  policy:{recursiveExecution:false,physicsAuthoritative:true,preserveActiveRevision:true}};
}
