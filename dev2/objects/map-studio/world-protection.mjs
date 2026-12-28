export function protectedIds(definitions,dependencies=[]){
 const ids=new Set(definitions.map(d=>d.id)),protectedSet=new Set(definitions.filter(d=>d.storyProtected||d.destructible===false).map(d=>d.id));
 for(const [dependent,support] of dependencies)if(!ids.has(dependent)||!ids.has(support))throw Error('unknown dependency');
 let changed=true;while(changed){changed=false;for(const [dependent,support] of dependencies)if(protectedSet.has(dependent)&&!protectedSet.has(support)){protectedSet.add(support);changed=true}}
 return protectedSet;
}
export function protectDefinitions(definitions,dependencies){const p=protectedIds(definitions,dependencies);return definitions.map(d=>({...d,storyProtected:p.has(d.id)}))}
