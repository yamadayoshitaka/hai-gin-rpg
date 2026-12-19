export function createCharacterDialogueAudio({characters,dialogues,audioEngine}){
 function lookup(table,id,label){
  if(!id||!Object.hasOwn(table,id))throw new Error(label+' not registered: '+id);
  return table[id];
 }
 async function play(characterId,dialogueId,{instanceId}={}){
  const character=lookup(characters,characterId,'Character');
  const line=lookup(dialogues,dialogueId,'Dialogue');
  if(line.characterId&&line.characterId!==characterId)throw new Error('Dialogue character mismatch');
  if(typeof line.text!=='string'||!line.text.trim())throw new Error('Dialogue text required');
  if(typeof line.reading!=='string'||!line.reading.trim())throw new Error('Dialogue reading required');
  return audioEngine.playDialogue({category:'human',classId:character.audioClassId,masterId:character.audioMasterId??characterId,instanceId},{text:line.text,reading:line.reading,voice:line.voice});
 }
 return {play};
}
