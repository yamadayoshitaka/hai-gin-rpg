import {validateDialogue} from './dialogue-reading.mjs';
export function mountDialogueFields(root,line={}, {onChange=()=>{},dictionary={entries:[]}}={}){
 const draft=structuredClone(line),doc=root.ownerDocument;
 root.replaceChildren();
 const status=doc.createElement('pre'),matches=doc.createElement('pre');
 function refresh(){status.textContent=validateDialogue(draft).join('\n')||'入力形式OK';matches.textContent=(dictionary.entries??[]).filter(e=>typeof e.text==='string'&&e.text&&draft.text?.includes(e.text)).map(e=>e.text+' → '+e.reading).join('\n');}
 for(const [key,label] of [['dialogueId','台詞ID'],['speakerId','話者ID'],['text','表示用台詞'],['reading','読み仮名（必須）'],['emotion','感情']]){
 const row=doc.createElement('label'),input=doc.createElement(key==='text'||key==='reading'?'textarea':'input');row.style.display='block';row.textContent=label;input.value=draft[key]??'';input.required=key!=='emotion';input.oninput=()=>{draft[key]=input.value;refresh();onChange(structuredClone(draft));};row.append(input);root.append(row);
 }
 const heading=doc.createElement('h4');heading.textContent='共通辞書の該当語（確認用）';root.append(heading,matches,status);refresh();
}
