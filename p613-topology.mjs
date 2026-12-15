// P613 separate hairstyle topology from fiber type and length.
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
export const TOPOLOGIES=['auto','half','tie','bun','braid','loose'];
export const TOPOLOGY_DEFAULTS={topologyMode:'auto',rearGather:.60,tieTailLength:.36,bunRadius:.12};
const mean=a=>a.reduce((s,x)=>s+x,0)/Math.max(1,a.length);
export function analyzeTopology(analysis,cal,meta,character,settings,global,manual=false){
 const H=meta.head_height;
 // Row width + inward tangent convergence: weak geometric evidence,
 // not semantic classification. Do not label occluded junctions proven.
 const views={};
 for(const v of ['back','left','right']){
  const f=analysis[v],c=cal[v],rows=f.rows.filter(r=>r.n>2&&r.y>=c.y+c.scale*.22&&r.y<=c.y+c.scale*1.4);
  let best={score:0,y:c.y+.48*c.scale,x:c.x,waist:1,lower:1,convergence:0};
  for(let i=3;i<rows.length-3;i++){
   const r=rows[i],up=mean(rows.slice(Math.max(0,i-5),i).map(q=>q.hi-q.lo+1)),down=mean(rows.slice(i+1,i+6).map(q=>q.hi-q.lo+1)),width=r.hi-r.lo+1;
   if(up<5||down<3)continue;
   const waist=clamp(1-width/Math.max(up,down,1),0,1);
   let inward=0,weight=0;
   for(let y=Math.max(0,r.y-9);y<r.y;y++)for(let x=Math.max(0,r.lo-6);x<=Math.min(f.width-1,r.hi+6);x++){
    const k=(y*f.width+x)*3,conf=f.flow[k+2];if(!(conf>.3))continue;
    const angle=.5*Math.atan2(f.flow[k+1],f.flow[k]),sign=Math.sign(r.c-x);
    const dir=Math.sin(angle)<0?-1:1;inward+=Math.max(0,Math.cos(angle)*dir*sign)*conf;weight+=conf;
   }
   const convergence=weight?inward/weight:0,score=.65*waist+.35*convergence;
   if(score>best.score)best={score,y:r.y,x:r.c,waist,lower:down/Math.max(1,up),convergence};
  }
  views[v]=best;
 }
 const back=views.back,profile=views.left.score>=views.right.score?views.left:views.right;
 const confidence=clamp(back.score*.65+profile.score*.35,0,1);
 const depth=clamp((back.y-cal.back.y)/cal.back.scale,.2,.75),tieY=1-depth;
 const tieX=clamp(-(back.x-cal.back.x)/cal.back.scale*2,-.5,.5);
 let mode=TOPOLOGIES.includes(global.topologyMode)?global.topologyMode:'auto',provenance='explicit-user-mode';
 if(mode==='auto'){
  // A previously selected non-loose topology is authoritative.
  if(['half','tie','bun','braid'].includes(settings.rear.arrange)){mode=settings.rear.arrange;provenance='preserved-existing'}
  else if(!manual&&['lucia','altea'].includes(character)){
   mode='half';provenance='user-reported-tied-style-unverified-subtype';
  }else if(confidence>=.5){mode='half';provenance='estimated-convergence'}
  else {mode='loose';provenance='undetermined-review-required'}
 }
 return {mode,confidence,tieY,tieX,views,provenance,reviewRequired:true,sourceBraidVerified:false};
}
export function applyTopology(settings,global,topology){
 const rear=settings.rear,side=settings.side;
 rear.arrange=topology.mode;
 if(topology.mode==='loose')return;
 const tieY=topology.confidence>=.38?topology.tieY:clamp(rear.tieY||.65,.35,.8);
 const tieX=topology.confidence>=.38?topology.tieX:(rear.tieX||0);
 Object.assign(rear,{visible:true,tieY,tieX,tieZ:-1,cut:'natural'});
 Object.assign(side,{visible:true,tieY,tieX,tieZ:-1,gather:Math.max(.65,side.gather||0),cut:'natural'});
 global.rearGather=clamp(global.rearGather??.60,.25,.9);
 global.topologyConstraint=topology.mode;
}
export function validTopology(settings,global,topology){
 if(settings.rear.arrange!==topology.mode)return false;
 if(topology.mode!=='loose'&&(!settings.rear.visible||!settings.side.visible||settings.side.gather<.5||settings.side.length<.25||settings.rear.length<.25))return false;
 if(topology.mode!=='loose'&&Math.abs(settings.side.tieY-settings.rear.tieY)>1e-6)return false;
 return true;
}
export function topologyScore(groups,mode){
 const rear=groups.rear||{},side=groups.side||{},n=rear.count||0,g=rear.tiedCount||0,free=n-g,sideCount=side.count||0;
 const connected=(side.gathered||0)+(side.braidLeft||0)+(side.braidRight||0);
 if(mode==='loose')return {score:1,valid:true,rearTied:g,rearFree:free,sideConnected:connected};
 const fraction=g/Math.max(1,n),sideRatio=connected/Math.max(1,sideCount),junction=rear.junctionCount||0;
 const valid=mode==='half'?fraction>=.15&&fraction<=.90&&free>0&&sideRatio>=.20&&junction>=g*.9:fraction>=.95&&sideRatio>=.2&&junction>=g*.9;
 const target=mode==='half'?.60:1;
 return {score:clamp((1-Math.abs(fraction-target))*.45+Math.min(1,sideRatio/.65)*.25+Math.min(1,junction/Math.max(1,g))*.30,0,1),valid,rearTied:g,rearFree:free,sideConnected:connected};
}
