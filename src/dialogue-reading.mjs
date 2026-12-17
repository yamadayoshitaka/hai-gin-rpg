export function validateDialogue(line){
 const errors=[];
 if(!line||typeof line!=='object')return ['Dialogue object required'];
 for(const key of ['dialogueId','speakerId','text','reading'])if(typeof line[key]!=='string'||!line[key].trim())errors.push(key+' is required');
 if(typeof line.reading==='string'&&!/^[\p{Script=Hiragana}\p{Script=Katakana}\sー、。！？!?…・「」『』（）()、,.〜～]+$/u.test(line.reading))errors.push('reading must use kana and punctuation');
 return errors;
}
export function prepareDialogueSynthesis(line){
 const errors=validateDialogue(line);if(errors.length)throw new Error(errors.join('; '));
 return {dialogueId:line.dialogueId,speakerId:line.speakerId,displayText:line.text,synthesisText:line.reading,emotion:line.emotion??'neutral',voiceOverrides:structuredClone(line.voiceOverrides??{}),pauses:structuredClone(line.pauses??[])};
}
export function dialogueNeedsRegeneration(previous,next){
 return JSON.stringify(prepareDialogueSynthesis(previous))!==JSON.stringify(prepareDialogueSynthesis(next));
}
