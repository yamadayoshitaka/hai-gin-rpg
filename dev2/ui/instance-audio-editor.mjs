// Isolated DEV2 audio binding editor: optimistic concurrency, fixed repository/branch/path.
import {REPO,BRANCH} from '../objects/base-save-transaction.mjs';
export const AUDIO_BINDINGS_PATH='dev2/objects/instance-audio-bindings.json';
export function assignInstanceBgm(bindings,instanceId,bgmId,master){
 const next=structuredClone(bindings);
 const tracks=master?.tracks?.filter(t=>t.id===bgmId)||[];
 if(tracks.length!==1||!tracks[0].licenseVerified||!tracks[0].commercialUse||!tracks[0].redistributionAllowed)throw Error('未承認・未登録BGM');
 if(!next||!Array.isArray(next.stages)||!Array.isArray(next.objectInstances))throw Error('音源割当正本形式不正');
 const instances=[next.continent,...next.stages,...next.objectInstances];
 const matches=instances.filter(x=>x?.instanceId===instanceId);
 if(matches.length!==1)throw Error(matches.length?'インスタンスID重複':'未登録インスタンス');
 const target=matches[0];
 target.bgmId=bgmId;
 return next;
}
export function assignSectorStage(bindings,sectorId,stageInstanceId,knownSectorIds){
 const next=structuredClone(bindings);
 if(typeof sectorId!=='string'||!sectorId||['__proto__','prototype','constructor'].includes(sectorId)||!Array.isArray(knownSectorIds)||!knownSectorIds.includes(sectorId))throw Error('未登録区画');
 if(typeof stageInstanceId!=='string'||!stageInstanceId)throw Error('未登録ステージ');
 if(!next||!Array.isArray(next.stages))throw Error('音源割当正本形式不正');
 const stageMatches=next.stages.filter(x=>x?.instanceId===stageInstanceId&&x.kind==='stage');
 if(!stageMatches.length)throw Error('未登録ステージ');
 if(stageMatches.length!==1)throw Error('重複ステージ');
 if(!next.sectorStages||typeof next.sectorStages!=='object'||Array.isArray(next.sectorStages))next.sectorStages={};
 next.sectorStages[sectorId]=stageInstanceId;
 return next;
}
export async function saveInstanceAudioBindings({token,expectedSha,bindings,fetchImpl=fetch}){
 if(!token||!(/^[a-f0-9]{40}$/).test(expectedSha))throw Error('認証またはファイルSHAが不正');
 const url='https://api.github.com/repos/'+REPO+'/contents/'+AUDIO_BINDINGS_PATH;
 const headers={Authorization:'Bearer '+token,Accept:'application/vnd.github+json','Content-Type':'application/json','X-GitHub-Api-Version':'2022-11-28'};
 const current=await fetchImpl(url+'?ref='+encodeURIComponent(BRANCH),{headers,cache:'no-store',credentials:'omit',redirect:'error'});
 if(!current.ok)throw Error('保存前照合 HTTP '+current.status);
 const snapshot=await current.json();
 if(snapshot.sha!==expectedSha)throw Error('音源割当が他の変更と競合しました。再読込してください');
 const text=JSON.stringify(bindings,null,2) + String.fromCharCode(10);
 const bytes=new TextEncoder().encode(text);let binary='';for(let i=0;i<bytes.length;i+=8192)binary+=String.fromCharCode(...bytes.subarray(i,i+8192));
 const response=await fetchImpl(url,{method:'PUT',headers,cache:'no-store',credentials:'omit',redirect:'error',body:JSON.stringify({message:'DEV2: update object-instance BGM bindings [isolated]',branch:BRANCH,sha:expectedSha,content:btoa(binary)})});
 if(!response.ok)throw Error('音源割当保存 HTTP '+response.status);
 const result=await response.json();
 if(!result.commit?.sha||!result.content?.sha)throw Error('保存応答不正');
 return {revision:result.commit.sha,sha:result.content.sha};
}
