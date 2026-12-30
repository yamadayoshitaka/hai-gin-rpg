// Master-backed swimming action choice. Call only after verifying real character clips.
export function selectSwimMotion({swimming,diving,exhausted,moving,availableClipIds}){
 if(!swimming)return null;
 if(!Array.isArray(availableClipIds))throw Error('available real clip IDs required');
 const clips=new Set(availableClipIds);
 const id=diving||exhausted?'dive':!moving&&clips.has('swim_tread')?'swim_tread':'swim';
 return clips.has(id)?id:null;
}
