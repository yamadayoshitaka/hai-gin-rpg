// Same-origin application only; never place a token in storage or in URLs.
export const REPO='yamadayoshitaka/hai-gin-rpg-model-jobs';
export const COMMON_TAG='sr-common-v10';
export const COMMON_SHA='9ff052dcbf97991eb4df15d7a56a21efcd9a7272bf8c915df36495429de39b9c';
export const SCHEMA='sr-model-job-v1';
export const idOK=s=>typeof s==='string'&&/^[a-f0-9]{32}$/.test(s);
const hexOK=(s,n)=>typeof s==='string'&&new RegExp('^[a-f0-9]{'+n+'}$').test(s);
export function readMeta(release){
 try{
 const m=JSON.parse(release.body||'{}');
 if(m.schema!==SCHEMA||!idOK(m.job_id)||release.tag_name!=='sr-model-'+m.job_id)return null;
 return m
 }catch{return null}
}
export async function digest(bytes){return [...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))].map(x=>x.toString(16).padStart(2,'0')).join('')}
function encode(bytes){
 let s='';for(let i=0;i<bytes.length;i+=0x4000)s+=String.fromCharCode(...bytes.subarray(i,i+0x4000));return btoa(s)
}
function decode(s){return Uint8Array.from(atob(s.replace(/\s/g,'')),c=>c.charCodeAt(0))}
export class GithubJobs {
 #token;#request;constructor(token,request=fetch){if(!token||!token.trim())throw Error('GitHub接続トークンを入力してください');this.#token=token.trim();this.#request=request;this.ready=false}
 async call(path,method='GET',body){
  if(!path.startsWith('/repos/'+REPO+'/')&&path!=='/repos/'+REPO)throw Error('専用リポジトリ以外へのアクセスは禁止');
  const r=await this.#request('https://api.github.com'+path,{method,redirect:'error',cache:'no-store',headers:{Authorization:'Bearer '+this.#token,Accept:'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28',...(body!==undefined?{'Content-Type':'application/json'}:{})},...(body!==undefined?{body:JSON.stringify(body)}:{})});
  if(!r.ok)throw Object.assign(Error('GitHub '+r.status+'（接続権限・設定を確認）'),{httpStatus:r.status});
  return r.status===204?null:await r.json()
 }
 p(s=''){return '/repos/'+REPO+s}
 async connect(){
  const repo=await this.call(this.p());
  if(repo.full_name!==REPO||repo.private!==true||repo.visibility!=='private')throw Error('非公開専用リポジトリでないため接続を拒否しました');
  const workflow=await this.call(this.p('/actions/workflows/model-create.yml'));
  if(workflow.state!=='active')throw Error('モデル生成ワークフロー未設定');
  const common=await this.call(this.p('/releases/tags/'+COMMON_TAG));
  const asset=common.assets?.find(a=>a.name==='SILVER_REIGN_V10_editable_common.glb'&&a.state==='uploaded');
  if(!asset||asset.size!==170223864||(asset.digest&&asset.digest!=='sha256:'+COMMON_SHA))throw Error('共通GLB未設定・SHA/サイズ不一致');
  this.defaultBranch=repo.default_branch;this.ready=true;return repo
 }
 async list(){
  if(!this.ready)throw Error('未接続');
  const out=[];
  for(let page=1;page<=10;page++){const xs=await this.call(this.p('/releases?per_page=100&page='+page));out.push(...xs.filter(r=>readMeta(r)));if(xs.length<100)break}
  return out.sort((a,b)=>b.id-a.id)
 }
 async get(id){if(!Number.isSafeInteger(id)||id<=0)throw Error('無効なID');const r=await this.call(this.p('/releases/'+id));if(!readMeta(r))throw Error('モデル作成用ジョブではありません');return r}
 async patch(id,m,more={}){
  return this.call(this.p('/releases/'+id),'PATCH',{body:JSON.stringify(m),...more})
 }
 async create(file){
  if(!this.ready)throw Error('未接続');
  if(!['image/jpeg','image/png','image/webp'].includes(file.type)||file.size<1||file.size>16*1024*1024)throw Error('JPEG/PNG/WebP 16MBまで');
  const bytes=new Uint8Array(await file.arrayBuffer());
  const j=crypto.randomUUID().replaceAll('-','');const m={schema:SCHEMA,job_id:j,state:'uploading',registered:false,rounds_cap:5,max_candidates:100,source_sha256:COMMON_SHA,reference_sha256:await digest(bytes),created_at:new Date().toISOString(),name:file.name.slice(0,100),authorization:'import-start-new-frame'};
  let r;
  try{
   r=await this.call(this.p('/releases'),'POST',{tag_name:'sr-model-'+j,name:m.name||'人物モデル',body:JSON.stringify(m),draft:true,prerelease:false,target_commitish:this.defaultBranch});
   const b=await this.call(this.p('/git/blobs'),'POST',{content:encode(bytes),encoding:'base64'});if(!hexOK(b.sha,40))throw Error('原画のGit blob不正');
   const queued={...m,state:'queued',input_blob:b.sha};await this.patch(r.id,queued);
   // Explicit file import constitutes approval for this single fresh job.
   // No automatic retries on uncertain dispatch.
   try{await this.call(this.p('/actions/workflows/model-create.yml/dispatches'),'POST',{ref:this.defaultBranch,inputs:{job_id:j,release_id:String(r.id)}})}
   catch(e){if(e.httpStatus>=400&&e.httpStatus<500)throw e;throw Object.assign(Error('起動結果未確認。ジョブ一覧から確認してください（自動再起動しません）。'),{dispatchUncertain:true,job:r.id})}
   return {...r,body:JSON.stringify(queued)}
  }catch(e){
   if(r&&!e.dispatchUncertain){try{await this.patch(r.id,{...m,state:'failed',error:'画像転送または受付失敗'})}catch{}}
   throw e
  }
 }
 async readBlob(sha){
  if(!hexOK(sha,40))throw Error('GLBチャンクSHA不正');
  const q=await this.call(this.p('/git/blobs/'+sha));if(q.sha!==sha||q.encoding!=='base64')throw Error('GLBチャンク不一致');
  return decode(q.content)
 }
 async model(release,progress=()=>{}){
  const m=readMeta(release);if(!m||m.state!=='completed'||!m.review||!hexOK(m.review.sha256,64)||!Number.isSafeInteger(m.review.size)||m.review.size<12||m.review.size>100*1024*1024)throw Error('生成済GLBなし');
  const chunks=m.review.chunks;if(!Array.isArray(chunks)||!chunks.length||chunks.length>100)throw Error('GLBチャンク不正');
  let done=0;const all=new Array(chunks.length);let next=0;
  await Promise.all(Array.from({length:Math.min(4,chunks.length)},async()=>{while(next<chunks.length){const i=next++;const c=chunks[i];if(!hexOK(c.sha,40)||!Number.isSafeInteger(c.size)||c.size<1||c.size>1024*1024)throw Error('GLBチャンク不正');const p=await this.readBlob(c.sha);if(p.length!==c.size)throw Error('GLBチャンク長不一致');all[i]=p;progress(++done,chunks.length)}}));
  const bytes=new Uint8Array(m.review.size);let offset=0;for(const p of all){bytes.set(p,offset);offset+=p.length}
  if(offset!==bytes.length||String.fromCharCode(...bytes.subarray(0,4))!=='glTF'||await digest(bytes)!==m.review.sha256)throw Error('GLB SHA/形式不一致');
  return bytes.buffer
 }
 async register(id){
  const r=await this.get(id),m=readMeta(r);
  if(m.state!=='completed'||!m.review||!hexOK(m.review.sha256,64)||!r.assets?.some(a=>a.name==='review.glb'&&a.state==='uploaded')||m.registered)throw Error('未検査・登録済のため登録不可');
  return this.patch(id,{...m,registered:true,registered_at:new Date().toISOString()},{draft:false})
 }
 async remove(id){
  const r=await this.get(id),m=readMeta(r);
  if(!['completed','failed'].includes(m.state))throw Error('生成中は削除できません');
  // Remove only this job's generated data ref; never touch the common release or default branch.
  for(const ref of ['heads/model-data/'+m.job_id,...(!r.draft?['tags/'+r.tag_name]:[])]){try{await this.call(this.p('/git/refs/'+ref),'DELETE')}catch(e){if(e.httpStatus!==404&&e.httpStatus!==422)throw e}}
  await this.call(this.p('/releases/'+id),'DELETE');
 }
 async terminalRun(job){
  if(!idOK(job))throw Error('無効なジョブ');
  const rs=await this.call(this.p('/actions/workflows/model-create.yml/runs?per_page=30'));
  return rs.workflow_runs?.find(r=>r.display_title==='SR model '+job&&r.status==='completed')||null
 }
}
