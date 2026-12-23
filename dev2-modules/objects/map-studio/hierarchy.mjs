export function validateHierarchy(doc){
 if(doc.version!==1||!Array.isArray(doc.nodes))throw Error('invalid hierarchy');
 const kinds=['world','continent','town','block','map','site'],byId=new Map();
 for(const n of doc.nodes){if(typeof n.id!=='string'||!n.id||byId.has(n.id)||!kinds.includes(n.kind))throw Error('invalid node');byId.set(n.id,n);}
 for(const n of doc.nodes){const level=kinds.indexOf(n.kind);if(level===0){if(n.parentId!=null)throw Error('world parent');}else if(n.kind!=='site'){const p=byId.get(n.parentId);if(!p||kinds.indexOf(p.kind)!==level-1)throw Error('invalid parent '+n.id);}if(n.kind==='site'&&(!byId.has(n.parentId)||byId.get(n.parentId).kind!=='continent'))throw Error('invalid site parent '+n.id);if(n.kind==='map'&&(typeof n.compiledPath!=='string'||!/^maps\/[a-zA-Z0-9_-]+\.json$/.test(n.compiledPath)))throw Error('invalid map path');}
 return byId;
}
export function children(doc,id){return [...validateHierarchy(doc).values()].filter(n=>n.parentId===id);}
