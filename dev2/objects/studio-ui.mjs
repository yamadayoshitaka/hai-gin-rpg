// Object-centric navigation. Unimplemented views remain disabled.
export const views=Object.freeze([
["list","一覧","registry.html"],["detail","詳細","detail.html"],["reference","原画・採寸","structure.html"],["structure","PART・ASSY","structure.html"],["model","3Dビューア","model-inspection.html"],["materials","材質","model-inspection.html"],["physics","物理・破壊","model-inspection.html"],["lod","LOD","model-inspection.html"],["actions","アクション","behavior.html"],["motions","モーション","behavior.html"],["audio","音源・エフェクト","behavior.html"],["register","一括登録","register.html"],["review","検証・承認・履歴","review.html"]]);
export function objectId(value){if(typeof value!=="string"||!/^[A-Za-z0-9_-]{1,100}$/.test(value))throw Error("不正なオブジェクトID");return value;}
export function href(view,id){
 const row=views.find(v=>v[0]===view);
 if(!row||!row[2])return null;
 if(view==="list")return "./"+row[2];

 return "./"+row[2]+"?"+new URLSearchParams({objectId:objectId(id)});
}
export function element(tag,label,attrs={}){
 const node=document.createElement(tag);node.textContent=label;
 for(const [key,value] of Object.entries(attrs))node.setAttribute(key,String(value));
 return node;
}
export function navigation(id,current,available=["model","actions"]){
 const nav=element("nav","",{"aria-label":"オブジェクト管理"});
 for(const [key,label] of views){
 const url=available.includes(key)?href(key,id):null;
 const node=url?element("a",label,{href:url}):element("span",label,{"aria-disabled":"true"});
 if(key===current)node.setAttribute("aria-current","page");
 nav.append(node);
 }return nav;
}
export async function loadJSON(path){const r=await fetch(path);if(!r.ok)throw Error(path+" HTTP "+r.status);return r.json();}

export async function generationAssets(id){
 objectId(id);
 const registry=await loadJSON('./registry.json');
 const item=registry.items.find(x=>x.id===id);
 if(!item)throw Error('未登録オブジェクト: '+id);
 return (item.generationAssetRefs??[]).map(ref=>({...ref,assetId:objectId(ref.assetId)}));
}
export function matchesCandidate(data,id,refs=[]){
 return data?.status==='candidate'&&(data.objectId===id||refs.some(r=>r.status==='candidate'&&r.assetId===data.objectId));
}
