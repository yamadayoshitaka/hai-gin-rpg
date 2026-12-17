import {createAudioAssetEditorApi} from './audio-asset-editor-api.mjs';
export async function openAudioAssetStorage({storage=globalThis.localStorage,key='silver-reign.audio-assets.dev.v1',assetsUrl,registryUrl,fetcher=globalThis.fetch,assets={},registry={}}={}){
 async function load(url,fallback){
  if(!url)return fallback;
  const response=await fetcher(url);
  if(!response.ok)throw new Error('Master load failed: '+url+' ('+response.status+')');
  return response.json();
 }
 const [base,profiles]=await Promise.all([load(assetsUrl,assets),load(registryUrl,registry)]);
 const raw=storage.getItem(key);
 let initial=base;
 if(raw!==null){
  const saved=JSON.parse(raw);
  if(saved.version!==1||!saved.assets||typeof saved.assets!=='object'||Array.isArray(saved.assets))throw new Error('Invalid saved audio master');
  initial=saved.assets;
 }
 return createAudioAssetEditorApi({assets:initial,registry:profiles,persist:async next=>storage.setItem(key,JSON.stringify({version:1,assets:next}))});
}
