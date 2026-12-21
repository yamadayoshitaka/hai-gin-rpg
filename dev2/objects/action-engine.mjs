export function createActionEngine({master,rules,guards,execute,resolveTarget}){
 const actions=new Map(master.actions.map(a=>[a.id,a]));
 const pending=new Set();
 function check(binding,context){
  const action=actions.get(binding.actionId),rule=rules.rules[binding.actionId];
  if(!action||!rule)return {ok:false,reason:'unknownAction'};
  const target=resolveTarget(binding.target,context);
  if(!target)return {ok:false,reason:'targetUnavailable'};
  const ctx={...context,target};
  for(const id of rule.guards){
   if(typeof guards[id]!=='function'||guards[id](ctx)!==true)return {ok:false,reason:id};
  }
  return {ok:true,action,rule,context:ctx};
 }
 return {
  check,
  async run(binding,context){
   const key=context.instanceId;
   if(!key||pending.has(key))return {ok:false,reason:'busyOrMissingInstance'};
   const result=check(binding,context);
   if(!result.ok)return result;
   pending.add(key);
   try{
    const outcome=await execute({action:result.action,rule:result.rule,binding,context:result.context});
    if(outcome?.ok!==true)return {ok:false,reason:outcome?.reason??'executionFailed'};
    return {ok:true,transition:{...result.rule.transition},outcome};
   }finally{pending.delete(key);}
  }
 };
}
