// Extract explicit names and readings without inventing readings for kanji.
const kana=/^[\p{Script=Hiragana}\p{Script=Katakana}ー\s・]+$/u;
export function collectPronunciationCandidates(sources,dictionary={entries:[]}){
 const existing=new Set((dictionary.entries??[]).map(e=>JSON.stringify([e.category,e.text,e.reading])));
 const result=new Map();
 for(const {category,records} of sources){
 for(const record of records??[]){
 const text=record.name??record.displayName;if(typeof text!=='string'||!text.trim())continue;
 const explicit=record.reading??record.furigana??record.kana;
 const reading=typeof explicit==='string'&&kana.test(explicit)?explicit:kana.test(text)?text:null;
 const key=JSON.stringify([category,text,reading]);if(existing.has(key))continue;
 const item=result.get(key)??{category,text,reading,status:'reviewRequired',sources:[]};
 item.sources.push(record.id??text);result.set(key,item);
 }}
 return [...result.values()];
}
export async function suggestDialogueReading(text,dictionary,{converter}={}){
 if(typeof text!=='string'||!text.trim())throw new Error('Text required');
 const entries=(dictionary.entries??[]).filter(e=>e.status==='approved'&&typeof e.text==='string'&&e.text&&typeof e.reading==='string'&&kana.test(e.reading));
 const matches=entries.filter(e=>text.includes(e.text));
 const ambiguous=[...new Set(matches.map(e=>e.text))].filter(t=>new Set(matches.filter(e=>e.text===t).map(e=>e.reading)).size>1);
 const reading=converter?await converter(text,{dictionary:matches.filter(e=>!ambiguous.includes(e.text))}):null;
 return {text,reading:typeof reading==='string'?reading:null,ambiguous,matchedEntries:matches,reviewRequired:true};
}
