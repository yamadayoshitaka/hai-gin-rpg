const KEY='silver-reign:product:inventory:v1';
export const FIELD_ITEMS=Object.freeze([{id:'potion',name:'ポーション',description:'HPを40回復'},{id:'ether',name:'エーテル',description:'MPを35回復'}]);
export function readInventory(storage){try{const v=JSON.parse(storage.getItem(KEY));if(v&&FIELD_ITEMS.every(i=>Number.isInteger(v.inventory?.[i.id])&&v.inventory[i.id]>=0))return v;}catch{}return {inventory:{potion:3,ether:3}};}
export function writeInventory(storage,value){if(!FIELD_ITEMS.every(i=>Number.isInteger(value.inventory?.[i.id])&&value.inventory[i.id]>=0))throw Error('不正な所持品データ');storage.setItem(KEY,JSON.stringify(value));}
