import {resolveAudioProfile} from './audio-profile-resolver.mjs';
import {mountAudioProfileFields} from './audio-editor-fields.mjs';
import {createAudioEditorModel} from './audio-editor-model.mjs';
export function mountAudioEditor(root,registry,{onSave}={}){
 const model=createAudioEditorModel(registry);
 const make=(tag,text)=>{const e=document.createElement(tag);if(text)e.textContent=text;return e;};
 const group=make('select'),id=make('input'),json=make('textarea'),status=make('pre'),list=make('select'),category=make('select'),fields=make('div');
 for(const k of registry.categories??[]){const o=make('option',k);o.value=k;category.append(o);}
 function renderFields(){try{const value=JSON.parse(json.value);mountAudioProfileFields(fields,model.snapshot(),{category:group.value==='categoriesDefaults'?id.value||category.value:value.category??category.value,group:group.value,value,onChange:v=>{json.value=JSON.stringify(v,null,2);}});}catch(e){fields.replaceChildren();status.textContent=e.message;}}
 category.onchange=renderFields;id.onchange=renderFields;json.onchange=renderFields;
 id.placeholder='Profile ID';json.rows=16;json.style.width='100%';
 for(const g of ['categoriesDefaults','classes','masters','instances','voiceProfiles']){const o=make('option',g);o.value=g;group.append(o);}
 function refresh(){list.replaceChildren(make('option','選択'));list.firstChild.value='';for(const k of model.list(group.value)){const o=make('option',k);o.value=k;list.append(o);}}
 function load(){id.value=list.value;json.value=JSON.stringify(model.get(group.value,id.value)??{},null,2);renderFields();}
 function action(label,fn){const b=make('button',label);b.type='button';b.onclick=async()=>{try{await fn();}catch(e){status.textContent=e.message;}};return b;}
 group.onchange=()=>{refresh();id.value='';json.value='{}';renderFields();};list.onchange=()=>{if(list.value)load();};
 const file=make('input');file.type='file';file.accept='.json,application/json';
 const mode=make('select');for(const [v,t] of [['merge','差分追加・更新'],['replace','全体置換']]){const o=make('option',t);o.value=v;mode.append(o);}
 const importButton=action('JSON取り込み',async()=>{const selected=file.files?.[0];if(!selected)throw new Error('JSONファイルを選択してください');if(mode.value==='replace'&&!window.confirm('編集中のマスタ全体を置換しますか？'))return;const raw=await selected.text();if(mode.value==='replace')model.importJson(raw);else model.mergeJson(raw);refresh();id.value='';json.value='{}';renderFields();file.value='';status.textContent='取り込み完了（未保存）';});
 const preview=make('pre'),identity=make('div'),inputs={};for(const key of ['classId','masterId','instanceId']){const e=make('input');e.placeholder=key;inputs[key]=e;identity.append(e);}
 const compare=action('継承結果を比較',()=>{const snapshot=model.snapshot();const target={category:category.value,...Object.fromEntries(Object.entries(inputs).map(([k,e])=>[k,e.value||undefined]))};const before=resolveAudioProfile(snapshot,target);const value=JSON.parse(json.value);if(group.value!=='voiceProfiles'){const key=id.value.trim();if(!key||['__proto__','constructor','prototype'].includes(key))throw new Error('有効なIDを入力してください');(snapshot[group.value]??={})[key]=value;const field={categoriesDefaults:'category',classes:'classId',masters:'masterId',instances:'instanceId'}[group.value];target[field]=key;}preview.textContent=JSON.stringify({registered:before,edited:resolveAudioProfile(snapshot,target)},null,2);});
 root.replaceChildren(make('h2','共通音響設定'),file,mode,importButton,group,list,id,category,fields,json,identity,compare,preview,
 action('登録・更新',()=>{model.set(group.value,id.value,JSON.parse(json.value));refresh();status.textContent='編集中のデータに反映';}),
 action('削除',()=>{model.remove(group.value,id.value);refresh();id.value='';json.value='{}';status.textContent='編集中のデータから削除';}),
 action('検査',()=>{status.textContent=JSON.stringify(model.validate(),null,2);}),
 action('JSON出力',()=>{const url=URL.createObjectURL(new Blob([model.exportJson()],{type:'application/json'}));const a=make('a');a.href=url;a.download='audio-master.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}),
 action('保存',async()=>{if(!onSave)throw new Error('保存先未接続。JSON出力を使用してください');await onSave(model.exportJson());status.textContent='保存完了';}),status);
 refresh();json.value='{}';renderFields();return model;
}
