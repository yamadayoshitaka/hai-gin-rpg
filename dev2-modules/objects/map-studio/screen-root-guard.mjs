// Every DEV2 screen must be declared in the canonical screen root before initialization.
export async function requireRegisteredScreen(screenId,masterUrl='./screen-object-master.json'){
 const response=await fetch(masterUrl,{cache:'no-store'});
 if(!response.ok)throw Error('画面構成マスタ取得失敗: '+response.status);
 const root=await response.json();
 const screen=root.screens?.find(s=>s.id===screenId);
 if(!screen)throw Error('画面構成マスタ未登録: '+screenId);
 return {screen,root};
}
