import {mountAudioProfileFields} from './audio-editor-fields.mjs';
import {createAudioEditorModel} from './audio-editor-model.mjs';
export function mountAudioEditor(root,registry,{onSave}={}){
 const model=createAudioEditorModel(registry);
 const make=(tag,text)=>{const e=document.createElement(tag);if(text)e.textContent=text;return e;};
 const group=make('select'),id=make('input'),json=make('textarea'),status=make('pre'),list=make('select'),category=make('select'),fields=make('div');
 for(const k of registry.categories??[]){const o=make('option',k);o.value=k;category.append(o);}
 function renderFields(){try{const value=JSON.parse(json.value);mountAudioProfileFields(fields,registry,{category:group.value==='categoriesDefaults'?id.value||category.value:value.category??category.value,group:group.value,value,onChange:v=>{json.value=JSON.stringify(v,null,2);}});}catch(e){fields.replaceChildren();status.textContent=e.message;}}
 category.onchange=renderFields;id.onchange=renderFields;json.onchange=renderFields;
 id.placeholder='Profile ID';json.rows=16;json.style.width='100%';
 for(const g of ['categoriesDefaults','classes','masters','instances','voiceProfiles']){const o=make('option',g);o.value=g;group.append(o);}
 function refresh(){list.replaceChildren(make('option','選択'));list.firstChild.value='';for(const k of model.list(group.value)){const o=make('option',k);o.value=k;list.append(o);}}
 function load(){id.value=list.value;json.value=JSON.stringify(model.get(group.value,id.value)??{},null,2);renderFields();}
 function action(label,fn){const b=make('button',label);b.type='button';b.onclick=async()=>{try{await fn();}catch(e){status.textContent=e.message;}};return b;}
 group.onchange=()=>{refresh();id.value='';json.value='{}';renderFields();};list.onchange=()=>{if(list.value)load();};
 root.replaceChildren(make('h2','共通音響設定'),group,list,id,category,fields,json,
 action('登録・更新',()=>{model.set(group.value,id.value,JSON.parse(json.value));refresh();status.textContent='編集中のデータに反映';}),
 action('削除',()=>{model.remove(group.value,id.value);refresh();id.value='';json.value='{}';status.textContent='編集中のデータから削除';}),
 action('検査',()=>{status.textContent=JSON.stringify(model.validate(),null,2);}),
 action('JSON出力',()=>{const url=URL.createObjectURL(new Blob([model.exportJson()],{type:'application/json'}));const a=make('a');a.href=url;a.download='audio-master.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}),
 action('保存',async()=>{if(!onSave)throw new Error('保存先未接続。JSON出力を使用してください');await onSave(model.exportJson());status.textContent='保存完了';}),status);
 refresh();json.value='{}';renderFields();return model;
}
