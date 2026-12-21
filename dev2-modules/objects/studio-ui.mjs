// Object-centric navigation. Unimplemented views remain disabled.
export const views=Object.freeze([
["list","一覧","registry.html"],["detail","詳細","detail.html"],["reference","原画・採寸",null],["structure","PART・ASSY",null],["model","3Dビューア","index.html"],["materials","材質",null],["physics","物理・破壊",null],["lod","LOD",null],["actions","アクション","actions.html"],["motions","モーション",null],["audio","音源・エフェクト",null],["register","一括登録",null],["review","検証・承認・履歴",null]]);
export function objectId(value){if(typeof value!=="string"||!/^[A-Za-z0-9_-]{1,100}$/.test(value))throw Error("不正なオブジェクトID");return value;}
export function href(view,id){
 const row=views.find(v=>v[0]===view);
 if(!row||!row[2])return null;
 if(view==="list")return "./"+row[2];
 if(view==="model"&&id!=="CHAIR_001")return null;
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
