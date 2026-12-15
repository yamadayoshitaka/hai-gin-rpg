// Single channel: no overlapping area BGM or duplicate battle playback.
export const WORLD_TRACKS=Object.freeze({town:'./assets/audio/battle/coast.ogg',castle:'./stage-output/audio/alla-hornpipe.opus',field:'./assets/audio/battle/forest.ogg',battle:'./assets/audio/battle/siege.ogg',boss:'./assets/audio/battle/battle.ogg'});
export function worldAreaAt(p,frame,previous='field'){
 if(!frame||!p)return previous;
 const [ox,,oz]=frame.origin;
 const town=frame.townBounds??[ox-33,ox+33,oz,oz+96],castle=frame.castleBounds;
 const inside=(r,pad=0)=>r&&p.x>=r[0]-pad&&p.x<=r[1]+pad&&p.z>=r[2]-pad&&p.z<=r[3]+pad;
 // The gate separates the town extending toward positive Z from the castle.
 if(inside(town)&&p.z>=oz)return 'town';
 if(inside(castle,previous==='castle'?1.2:0)&&p.z<oz)return 'castle';
 if(inside(town,previous==='town'?2:0))return 'town';
 return 'field';
}
export function worldMusicArea(p,frame,previous='town'){return worldAreaAt(p,frame,previous);}
export function worldMusicCue(area,{combat=false,boss=false,event='',silent=false}={}){
 if(silent)return null;
 if(combat)return boss?WORLD_TRACKS.boss:WORLD_TRACKS.battle;
 return event||WORLD_TRACKS[area]||WORLD_TRACKS.town;
}
export function createWorldMusic(channel,now=()=>performance.now()){
 let current=null,target=null,volume=0,pending=false,retryAt=0,enabled=false;
 channel.loop=true;channel.volume=0;
 function pause(){enabled=false;channel.pause();volume=0;channel.volume=0;}
 function play(){if(!enabled||!current||pending||!channel.paused||now()<retryAt)return;pending=true;
 Promise.resolve(channel.play()).catch(()=>{retryAt=now()+2000;}).finally(()=>{pending=false;if(!enabled)channel.pause();});}
 function tick(cue,level,dt,active=true){
 enabled=!!active;target=cue;if(!enabled){pause();return;}
 const seconds=Math.min(.25,Math.max(0,dt));
 if(current!==target){volume=Math.max(0,volume-seconds*.55);channel.volume=volume;if(volume<=.001||!current){channel.pause();current=target;volume=0;channel.volume=0;retryAt=0;if(current){channel.src=current;play();}}}
 else if(current){volume=Math.min(1,Math.max(0,volume+Math.sign(level-volume)*Math.min(Math.abs(level-volume),seconds*.45)));channel.volume=volume;play();}
 else channel.pause();
 }
 function unlock(cue){enabled=true;retryAt=0;if(!current&&cue){current=target=cue;channel.src=cue;}play();}
 return {tick,unlock,pause,get current(){return current;}};
}
