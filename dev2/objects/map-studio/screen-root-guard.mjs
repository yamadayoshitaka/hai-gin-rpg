// All DEV2 screens resolve components against the single canonical screen root.
export function validateRegisteredScreen(root,screenId){
 const screens=root?.screens||[],components=root?.components||[];
 if(screens.filter(s=>s.id===screenId).length!==1)throw Error('画面構成マスタ未登録または重複: '+screenId);
 const componentIds=new Set();
 for(const component of components){if(!component.id||componentIds.has(component.id))throw Error('画面部品ID重複/不正: '+component.id);componentIds.add(component.id);}
 const screen=screens.find(s=>s.id===screenId),placed=new Set();
 for(const slot of screen.components||[]){const id=slot.ref||slot.id;if(!componentIds.has(id)||placed.has(id))throw Error('未登録または重複した画面部品: '+id);placed.add(id);}
 return screen;
}
export async function requireRegisteredScreen(screenId,masterUrl='./screen-object-master.json'){
 const response=await fetch(masterUrl,{cache:'no-store'});
 if(!response.ok)throw Error('画面構成マスタ取得失敗: '+response.status);
 const root=await response.json();
 const screen=validateRegisteredScreen(root,screenId);
 return {screen,root};
}
