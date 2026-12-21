export function resolveActionTarget(spec,context){
 const root=context.objectInstance;
 if(!root||root.instanceId!==context.instanceId||!spec)return null;
 const parts=Array.isArray(root.parts)?root.parts:[];
 if(spec.kind==='assembly')return root.assemblyId===spec.assemblyId?root:null;
 if(spec.kind==='part'){
  const matches=parts.filter(p=>p.partId===spec.partId);
  const selected=context.partInstanceId;
  const part=selected?matches.find(p=>p.instanceId===selected):matches.length===1?matches[0]:null;
  return part??null;
 }
 if(spec.kind==='contactPart'){
  const id=context.contact?.partInstanceId;
  if(!id||context.contact.objectInstanceId!==root.instanceId)return null;
  return parts.find(p=>p.instanceId===id)??null;
 }
 return null;
}
