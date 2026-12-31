import {GithubJobs,readMeta} from './model-creator-api.mjs';
const $=id=>document.getElementById(id);let api=null,selected=null,pollTimer=null,busy=false,previewReady=false,pending=null,token=0,previewURL=null,shown=false,refreshing=false;
const status=(s,error=false)=>{$('status').textContent=s;$('status').dataset.error=String(error)};
const format=x=>Number.isFinite(x)?(100*x).toFixed(1)+'%':'—';
function guard(){const m=selected&&readMeta(selected);$('image').disabled=!api?.ready||busy;$('register').disabled=busy||!m||m.state!=='completed'||m.registered||!shown;$('delete').disabled=busy||!m||!['completed','failed'].includes(m.state);$('disconnect').disabled=!api||busy;$('connect').disabled=busy||!!api?.ready}
window.addEventListener('message',e=>{if(e.source!==$('viewer').contentWindow)return;if(e.data?.type==='sr-preview-listening'){previewReady=true;if(pending){$('viewer').contentWindow.postMessage({type:'sr-model-glb',bytes:pending,requestId:token},'*',[pending]);pending=null}}else if(e.data?.type==='sr-preview-ready'&&e.data.requestId===token&&selected){shown=true;guard();status(readMeta(selected)?.registered?'登録済みモデルを表示中。':'モデル生成・3D表示完了。確認後に登録できます。')}});
function clearPreview(){shown=false;pending=null;$('viewer').contentWindow.postMessage({type:'sr-model-clear'},'*');$('result').textContent=''}
async function select(r){
 selected=r;const m=readMeta(r);if(!m)return;const t=++token;clearPreview();guard();
 if(m.state==='completed'){
  $('result').textContent='可視7領域の投影IoU平均 '+format(m.metrics?.all_7_mean)+' / '+(m.registered?'登録済み':'未登録候補')+' / 正式品質未承認';
  status('生成済みGLBを取得中…');
  try{const bytes=await api.model(r,(done,total)=>{if(t===token)status('3Dデータ取得 '+done+'/'+total)});if(t!==token)return;if(previewReady)$('viewer').contentWindow.postMessage({type:'sr-model-glb',bytes,requestId:t},'*',[bytes]);else pending=bytes;status('生成済みGLBを3D描画中…')}
  catch(e){if(t===token)status('GLB表示データの取得に失敗：'+e.message,true)}
 }else status(m.state==='failed'?(m.error||'生成失敗。画像を確認してください。'):m.state==='uploading'?'画像アップロード中…':'GitHub Actionsで生成中…',m.state==='failed');
}
function renderList(rows){
 $('jobs').replaceChildren();if(!rows.length){const p=document.createElement('p');p.textContent='まだモデルはありません。';$('jobs').append(p);return}
 for(const r of rows){const m=readMeta(r);if(!m)continue;const row=document.createElement('div');row.className='row';const b=document.createElement('button');b.type='button';b.textContent=m.name||m.job_id.slice(0,8);if(selected?.id===r.id)b.className='active';const s=document.createElement('small');s.textContent=m.registered?'登録済み':m.state==='completed'?'生成済み':m.state==='failed'?'失敗':'生成中';b.append(s);b.onclick=()=>{select(r);renderList(rows)};row.append(b);$('jobs').append(row)}
}
async function refresh(){
 if(!api?.ready||refreshing)return;refreshing=true;
 try{
  const rows=await api.list();if(selected){const r=rows.find(v=>v.id===selected.id);if(r){const old=readMeta(selected),next=readMeta(r);if(old.state!==next.state||old.registered!==next.registered){await select(r)}else selected=r;
   if(['queued','running'].includes(next.state)){const run=await api.terminalRun(next.job_id);if(run&&run.conclusion!=='success'){const failed=await api.patch(r.id,{...next,state:'failed',error:'Actionsが終了しました：'+run.conclusion+'。履歴は保持されています。'});rows[rows.indexOf(r)]=failed;await select(failed)}}
  }else{selected=null;clearPreview()}}
  renderList(rows);guard();
 }catch(e){status(e.message,true)}finally{refreshing=false}
}
$('connect').onclick=async()=>{busy=true;guard();const t=$('token').value;$('token').value='';try{const a=new GithubJobs(t);await a.connect();api=a;$('connection').textContent='非公開GitHub接続済み';$('setup').open=false;status('顔画像を選択してください');await refresh();clearInterval(pollTimer);pollTimer=setInterval(()=>{if(!busy)refresh()},9000)}catch(e){status(e.message,true)}finally{busy=false;guard()}};
$('disconnect').onclick=()=>{clearInterval(pollTimer);token++;api=null;selected=null;clearPreview();if(previewURL)URL.revokeObjectURL(previewURL);previewURL=null;$('preview').removeAttribute('src');$('current').hidden=true;$('jobs').replaceChildren();$('connection').textContent='GitHub Actions 未接続';status('接続後に画像を選択してください');guard()};
$('image').onchange=async()=>{
 const f=$('image').files[0];$('image').value='';if(!f||!api?.ready||busy)return;
 busy=true;token++;selected=null;clearPreview();guard();if(previewURL)URL.revokeObjectURL(previewURL);previewURL=URL.createObjectURL(f);$('preview').src=previewURL;$('current').hidden=false;$('currentText').textContent=f.name;status('非公開GitHubへ取り込み中…');
 try{const r=await api.create(f);await select(r);await refresh()}catch(e){status(e.message,true);await refresh()}finally{busy=false;guard()}
};
$('register').onclick=async()=>{if(!selected||busy)return;busy=true;guard();try{const r=await api.register(selected.id);await select(r);await refresh();status('人物モデルを非公開保管庫に登録しました（正式ゲーム登録ではありません）')}catch(e){status(e.message,true)}finally{busy=false;guard()}};
$('delete').onclick=async()=>{if(!selected||busy||!confirm('この生成モデルを削除しますか？ 共通マネキン・他モデルは変更しません。'))return;busy=true;guard();try{await api.remove(selected.id);selected=null;token++;clearPreview();await refresh();status('モデルとリリース資産を削除しました')}catch(e){status(e.message,true)}finally{busy=false;guard()}};
guard();
