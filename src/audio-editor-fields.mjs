// Generate category-specific form fields while retaining unedited JSON properties.
export function mountAudioProfileFields(root,registry,{category,group,value={},onChange=()=>{}}={}){
 let draft=structuredClone(value);
 const make=(tag,text)=>{const e=document.createElement(tag);if(text)e.textContent=text;return e;};
 root.replaceChildren();
 function field(label,input,apply){const row=make('label');row.style.display='block';row.append(make('span',label+' '),input);input.onchange=()=>{apply(input);onChange(structuredClone(draft));};root.append(row);}
 function number(label,key,defaultValue,min,max,step){const e=make('input');e.type='number';e.min=min;e.max=max;e.step=step;e.value=draft[key]??defaultValue;field(label,e,i=>{if(i.value!==''&&i.checkValidity())draft[key]=Number(i.value);});}
 if(group==='voiceProfiles'){
  for(const key of ['locale','provider','modelId','speakerId','style']){const e=make('input');e.value=draft[key]??'';field(key,e,i=>{draft[key]=i.value||null;});}
  number('声の高さ','pitchSemitones',0,-24,24,0.1);number('話速','speed',1,0.25,4,0.05);number('音量','volume',1,0,1,0.05);return;
 }
 const events=new Set([...Object.keys(registry.categoriesDefaults?.[category]?.events??{}),...Object.keys(draft.events??{})]);
 for(const event of events){
  const e=make('select');const add=(v,label)=>{const o=make('option',label);o.value=v;e.append(o);};
  add('inherit','継承');add('disabled','無効');
  for(const a of registry.assets??[])if(a.commercialUseVerified===true)add('asset:'+a.audioId,a.name??a.audioId);
  const v=draft.events?.[event];if(typeof v==='string'&&![...e.options].some(o=>o.value==='asset:'+v))add('asset:'+v,v+' (未確認)');
  e.value=v===undefined?'inherit':v===null?'disabled':'asset:'+v;
  field(event,e,i=>{draft.events??={};if(i.value==='inherit')delete draft.events[event];else draft.events[event]=i.value==='disabled'?null:i.value.slice(6);});
 }
 if(category==='human'||category==='monster'){
  const e=make('select');for(const [v,label] of [['inherit','継承'],['disabled','無効'],...Object.keys(registry.voiceProfiles??{}).map(k=>['profile:'+k,k])]){const o=make('option',label);o.value=v;e.append(o);}
  const v=draft.voice?.profileId;e.value=v===undefined?'inherit':v===null?'disabled':'profile:'+v;
  field('声色',e,i=>{draft.voice??={};if(i.value==='inherit')delete draft.voice.profileId;else draft.voice.profileId=i.value==='disabled'?null:i.value.slice(8);});
 }
}
