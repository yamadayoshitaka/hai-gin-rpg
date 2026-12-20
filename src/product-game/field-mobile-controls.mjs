// Stick gesture state is independent of world direction and camera. Neutral tap
// arms a jump attack; the second same-direction tilt held activates sprint.
export function createStickGesture({windowMs=330,holdMs=100}={}){
 let recent=null,tilt=null,dash=false,jumpUntil=-Infinity,neutralAt=null;
 return {update(x,z,now,pressed){
  const n=Math.hypot(x,z);
  if(!pressed){if(neutralAt!==null&&now-neutralAt<180)jumpUntil=now+650;neutralAt=null;tilt=null;dash=false;return;}
  if(n<.25){neutralAt??=now;if(tilt){recent={...tilt,end:now};tilt=null;}dash=false;return;}
  if(n<.65)return;neutralAt=null;
  const ux=x/n,uz=z/n;
  if(!tilt||ux*tilt.x+uz*tilt.z<.65){const second=recent&&now-recent.end<=windowMs&&ux*recent.x+uz*recent.z>.85;tilt={x:ux,z:uz,start:now,second:!!second};}
  if(tilt.second&&now-tilt.start>=holdMs)dash=true;
 },release(now){if(tilt)recent={...tilt,end:now};this.update(0,0,now,false);},reset(){recent=null;tilt=null;dash=false;neutralAt=null;jumpUntil=-Infinity;},get dashing(){return dash;},consumeJump(now){if(now>jumpUntil)return false;jumpUntil=-Infinity;return true;}};
}
export function advanceFall({y,speed=0,start=y},dt,gravity,groundAt){
 if(![y,speed,start,dt,gravity].every(Number.isFinite)||dt<0||gravity<0)return null;
 let landed=false,damage=0;
 for(let left=Math.min(dt,.1);left>1e-8;){const step=Math.min(left,1/120);left-=step;const support=groundAt(y,speed>0?0:.35);
  if(!Number.isFinite(support))return null;
  if(speed===0&&y<=support+.08){y=support;start=y;break;}
  if(speed===0)start=y;
  speed=Math.min(45,speed+gravity*step);const next=y-speed*step;
  if(next<=support){const height=Math.max(0,start-support);damage=Math.min(100,Math.floor(Math.max(0,height-2.5)*12));y=support;speed=0;landed=true;break;}
  y=next;
 }
 return {y,speed,start,landed,damage};
}
