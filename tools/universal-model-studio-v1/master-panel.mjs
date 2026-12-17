import {PartRegistry} from './registry.mjs';
const $=id=>document.getElementById(id),key='silver-reign-part-master-v1';
try{
const response=await fetch('./contract.json');if(!response.ok)throw Error('contract unavailable');const contract=await response.json();
let registry=new PartRegistry(contract,JSON.parse(localStorage.getItem(key)||'[]'));
$('partcat').add(new Option('全カテゴリー',''));for(const c of Object.keys(contract.categories))$('partcat').add(new Option(c,c));
function refresh(){const list=$('partlist');list.replaceChildren(new Option('選択',''));for(const r of registry.search($('partcat').value?{category:$('partcat').value}:{}))list.add(new Option(r.id+' / '+r.type,r.id));}
function mutate(fn){try{const next=new PartRegistry(contract,registry.snapshot());fn(next);localStorage.setItem(key,JSON.stringify(next.snapshot()));registry=next;refresh();$('partstatus').textContent='端末内に保存しました';}catch(e){$('partstatus').textContent=e.message;}}
$('partcat').onchange=refresh;$('partlist').onchange=()=>{$('partjson').value=JSON.stringify(registry.get($('partlist').value),null,2);};
$('partnew').onclick=()=>mutate(r=>r.register(JSON.parse($('partjson').value)));
$('partupdate').onclick=()=>mutate(r=>{const p=JSON.parse($('partjson').value);r.update(p.id,p,p.revision);});
$('partdelete').onclick=()=>mutate(r=>{const p=JSON.parse($('partjson').value);r.remove(p.id,p.revision);});refresh();
}catch(e){$('partstatus').textContent=e.message;}
