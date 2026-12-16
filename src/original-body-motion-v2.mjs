// Original authored motion v2.0. No external animation or legacy motion data.
export const ACTIONS=Object.freeze({climb_ladder:'梯子を登る',descend_ladder:'梯子を降りる',open_chest:'宝箱を開く',idle:'待機',walk:'歩行',run:'走行',jump:'ジャンプ',sit:'座る',crouch:'しゃがむ',bow:'お辞儀',wave:'手を振る',punch:'パンチ',grasp:'物を握る',pickup:'拾う・持ち上げる',point:'指差し',openclose:'手を開閉',draw_sword:'抜刀',sheathe_sword:'納刀',recover_prone:'うつ伏せから起き上がる',talk:'会話',listen:'聞く・うなずく',greet:'挨拶',explain:'説明',think:'考える',surprise:'驚く',laugh:'笑う',stand_up:'立ち上がる',turn:'方向転換',hit_light:'軽い被弾',hit_low:'下段被弾・膝崩れ',hit_torso:'中段被弾・腹部をかばう',hit_head:'上段被弾・頭をかばう',hit_heavy:'強い被弾',hit_side:'側面被弾',hit_back:'背後被弾',knockback:'吹き飛び',kneel:'片膝をつく',fall_front:'前方転倒',fall_back:'後方転倒',down:'ダウン・仰向け',recover:'仰向けから起き上がる',defeated:'戦闘不能'});
export const AGING=Object.freeze({under10:[1.12,.90,0],teens:[1.04,.97,0],twenties:[1,1,0],thirties:[.98,.98,1],forties:[.94,.94,2],fifties:[.88,.89,3],sixties:[.79,.81,5],seventies:[.68,.72,8],eightyPlus:[.55,.61,12]});
const R=Math.PI/180;
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const mix=(a,b,t)=>a+(b-a)*t;
const smooth=t=>t*t*(3-2*t);
// Pose channels: hips L/R, knees L/R, shoulders L/R, elbows L/R,
// trunk pitch, pelvis rise (fraction of height), torso yaw, wrist, hand curl.
const K=(t,h=[0,0],k=[6,6],a=[4,4],e=[10,10],b=0,y=0,tw=0,w=0,g=0)=>({t,h,k,a,e,b,y,tw,w,g});
const N=t=>K(t);
const symmetric=(t,h,k,a,e,b,y,tw=0,w=0,g=0)=>K(t,[h,h],[k,k],[a,a],[e,e],b,y,tw,w,g);
export const CLIPS=Object.freeze({
 climb_ladder:{duration:1.35,loop:true,keys:[K(0,[40,8],[65,22],[125,83],[22,54],5,-.02),K(.25,[58,4],[85,16],[142,70],[15,63],5,-.025,3),K(.5,[8,40],[22,65],[83,125],[54,22],5,-.02),K(.75,[4,58],[16,85],[70,142],[63,15],5,-.025,-3),K(1,[40,8],[65,22],[125,83],[22,54],5,-.02)]},
 descend_ladder:{duration:1.45,loop:true,keys:[K(0,[8,40],[22,65],[83,125],[54,22],5,-.02),K(.25,[58,4],[85,16],[142,70],[15,63],5,-.025,3),K(.5,[40,8],[65,22],[125,83],[22,54],5,-.02),K(.75,[4,58],[16,85],[70,142],[63,15],5,-.025,-3),K(1,[8,40],[22,65],[83,125],[54,22],5,-.02)]},
 open_chest:{duration:1.65,loop:false,keys:[N(0),symmetric(.28,38,65,45,24,32,-.12),symmetric(.50,54,85,66,35,35,-.18,0,0,.8),symmetric(.70,43,70,86,48,22,-.14,0,0,.7),N(1)]},
 draw_sword:{duration:2.4,loop:false,keys:[N(0),K(.24,[8,-4],[17,12],[28,35],[55,75],9,-.018,-15),K(.66,[6,-5],[13,10],[28,72],[45,95],5,-.008,12),N(1)]},
 sheathe_sword:{duration:2.6,loop:false,keys:[N(0),K(.28,[5,-4],[14,12],[34,65],[60,85],8,-.015,-10),K(.72,[5,-4],[12,10],[28,33],[50,70],6,-.008,-12),N(1)]},
 down:{duration:.85,loop:false,keys:[symmetric(0,4,12,12,15,0,0),symmetric(1,4,12,12,15,0,0)]},
 recover_prone:{duration:3.0,loop:false,keys:[symmetric(0,4,10,26,25,8,0),symmetric(.22,14,28,65,80,25,-.08),K(.48,[65,32],[115,72],[48,30],[75,55],38,-.20,8),K(.72,[40,15],[70,35],[15,15],[30,20],22,-.12),N(1)]},
talk:{duration:3.2,loop:true,keys:[N(0),K(.25,[3,-2],[8,6],[8,24],[15,45],2,-.003,4,9,.13),K(.55,[1,-1],[6,7],[6,37],[15,55],1,0,-3,-5,.12),N(1)]},
listen:{duration:3.4,loop:true,keys:[N(0),symmetric(.4,2,7,6,15,5,-.003),N(.68),N(1)]},
greet:{duration:2.2,loop:false,keys:[N(0),K(.25,[1,4],[7,8],[5,45],[15,62],3,-.002,2,10,.1),K(.55,[3,3],[8,8],[5,40],[15,55],12,-.008,0,-7,.1),N(1)]},
explain:{duration:3.1,loop:true,keys:[N(0),K(.28,[3,-2],[8,7],[14,44],[28,65],2,0,5,10,.08),K(.55,[2,-1],[7,8],[32,25],[48,55],2,-.002,-5,-8,.12),N(1)]},
think:{duration:3,loop:true,keys:[N(0),K(.32,[1,-1],[8,6],[5,48],[10,112],2,0,-6,6,.2),K(.72,[1,-1],[8,6],[5,48],[10,112],2,0,-6,6,.2),N(1)]},
surprise:{duration:1.7,loop:false,keys:[N(0),symmetric(.2,9,18,38,65,1,-.025,-5,0,.08),symmetric(.55,5,10,24,40,2,-.008),N(1)]},
laugh:{duration:2.5,loop:true,keys:[N(0),symmetric(.2,4,10,20,52,7,-.007),symmetric(.45,3,7,18,48,2,0),symmetric(.68,5,12,21,55,8,-.009),N(1)]},
stand_up:{duration:1.8,loop:false,keys:[symmetric(0,85,95,20,45,12,-.25),symmetric(.42,55,70,28,42,28,-.16),symmetric(.7,18,30,10,25,12,-.05),N(1)]},
turn:{duration:1.4,loop:false,keys:[N(0),K(.3,[10,-7],[24,12],[10,6],[18,15],2,-.015,12),K(.65,[-7,10],[12,24],[6,10],[15,18],2,-.01,26),N(1)]},
hit_low:{duration:.78,loop:false,keys:[N(0),K(.10,[15,-5],[34,14],[13,24],[45,65],7,-.05,-7,0,.8),K(.30,[43,12],[82,35],[28,38],[48,75],24,-.16,-12,0,.85),K(.58,[32,8],[58,27],[16,28],[36,56],18,-.09,-6),K(.80,[14,-2],[26,13],[9,18],[20,32],7,-.03),N(1)]},
 hit_torso:{duration:.67,loop:false,keys:[N(0),K(.075,[4,-12],[14,22],[12,28],[24,52],-10,-.015,-7,0,.8),K(.22,[19,-9],[32,36],[20,38],[42,75],12,-.045,-12,0,.85),K(.42,[26,5],[45,34],[27,41],[58,95],24,-.075,-10,0,.85),K(.67,[12,3],[27,19],[17,26],[38,58],11,-.035,-5),N(1)]},
 hit_head:{duration:.88,loop:false,keys:[N(0),K(.075,[0,-14],[12,22],[13,24],[24,48],-13,-.015,10,0,.8),K(.22,[14,-10],[32,37],[23,51],[43,84],-9,-.045,16,0,.85),K(.42,[23,8],[44,31],[25,64],[50,98],9,-.065,10,0,.85),K(.70,[10,1],[24,17],[14,33],[33,54],5,-.025,3),N(1)]},
 hit_light:{duration:.64,loop:false,keys:[N(0),K(.12,[10,-16],[23,16],[13,28],[39,58],0,-.025,-13,0,.8),K(.34,[16,-12],[30,22],[18,24],[42,49],4,-.035,-8,0,.8),K(.69,[4,-8],[15,12],[10,14],[20,28],3,-.012,0),N(1)]},
hit_heavy:{duration:.92,loop:false,keys:[N(0),K(.10,[9,-23],[22,26],[15,43],[42,82],2,-.035,-18,0,.9),K(.30,[27,-12],[56,39],[26,51],[52,97],30,-.13,-25,0,.85),K(.52,[24,7],[48,32],[23,40],[49,77],23,-.085,-12),K(.76,[12,0],[26,15],[13,25],[33,52],10,-.035,-5),N(1)]},
hit_side:{duration:1.4,loop:false,keys:[N(0),K(.08,[8,-9],[20,15],[22,8],[30,20],4,-.02,18),K(.23,[19,-13],[36,18],[40,10],[58,32],9,-.04,32,0,.75),K(.43,[28,5],[48,32],[32,20],[45,38],16,-.08,20),K(.70,[12,2],[25,16],[15,12],[25,22],7,-.025,8),N(1)]},
hit_back:{duration:1.4,loop:false,keys:[N(0),K(.07,[12,-6],[20,15],[20,24],[25,30],16,-.02,5),K(.21,[24,7],[40,22],[35,40],[44,50],32,-.06,10),K(.42,[35,18],[62,42],[45,38],[52,45],40,-.12,8),K(.70,[16,8],[30,22],[20,18],[30,25],15,-.04,3),N(1)]},
knockback:{duration:2,loop:false,keys:[N(0),K(.08,[8,-12],[20,15],[25,35],[40,50],-8,-.025,5),K(.23,[18,26],[30,42],[48,55],[70,65],5,.07,8),K(.5,[34,24],[48,60],[65,55],[80,70],8,.16,5),K(.72,[25,38],[60,75],[35,42],[45,55],18,-.08,3),K(.88,[12,18],[30,40],[18,25],[25,30],8,-.035,1),symmetric(1,8,15,12,18,2,0)]},
kneel:{duration:1.9,loop:false,keys:[N(0),K(.34,[40,5],[65,48],[18,18],[38,40],20,-.12,5,0,.8),K(.72,[82,10],[90,100],[32,22],[65,52],27,-.27,5,0,.85),K(1,[82,10],[90,100],[32,22],[65,52],27,-.27,5,0,.85)]},
fall_front:{duration:1.8,loop:false,keys:[N(0),K(.12,[12,-8],[24,15],[18,12],[25,20],12,-.025,5),K(.30,[32,20],[58,42],[45,35],[65,55],26,-.10,8),K(.48,[48,30],[85,60],[80,65],[35,45],43,-.23,5),K(.60,[33,45],[65,78],[68,75],[40,45],35,-.20,3),K(.78,[12,20],[30,42],[35,28],[22,25],12,-.06,1),symmetric(.92,3,12,18,15,0,0),symmetric(1,3,12,18,15,0,0)]},
fall_back:{duration:1.6,loop:false,keys:[N(0),K(.11,[8,-18],[24,19],[18,25],[29,38],0,-.025,-12),K(.25,[32,-9],[76,47],[30,14],[42,28],5,-.16,-13),K(.40,[57,16],[95,64],[40,24],[36,30],14,-.27,-5),K(.58,[35,48],[62,83],[34,45],[25,39],17,-.19,5),K(.73,[17,30],[35,48],[19,28],[19,25],8,-.09,3),K(.88,[7,11],[18,22],[13,16],[15,17],1,-.01,0),symmetric(1,4,12,12,15,0,0)]},
recover:{duration:3.0,loop:false,keys:[symmetric(0,4,12,12,15,0,0),symmetric(.16,62,90,20,38,12,-.02),symmetric(.32,108,124,35,48,24,-.08),symmetric(.46,95,128,52,66,32,-.16),symmetric(.60,78,120,35,50,36,-.26),symmetric(.75,65,105,29,40,29,-.24),symmetric(.88,30,52,17,26,15,-.10),N(1)]},
defeated:{duration:2.1,loop:false,keys:[N(0),K(.12,[8,-12],[20,25],[18,30],[32,50],-5,-.025,-8),K(.32,[30,12],[55,42],[22,35],[40,55],18,-.11,-10),K(.48,[55,22],[90,65],[36,48],[55,65],30,-.24,8),K(.65,[25,45],[45,72],[35,45],[45,40],25,-.15,5),K(.83,[8,16],[20,30],[18,22],[20,25],5,-.035,2),symmetric(.94,3,10,12,12,0,0),symmetric(1,3,10,12,12,0,0)]},
 idle:{duration:3.6,loop:true,keys:[N(0),K(.3,[1,-1],[7,5],[5,3],[12,9],1,.002,1),K(.7,[-1,1],[5,7],[3,5],[9,12],0,-.001,-1),N(1)]},
 jump:{duration:1.8,loop:false,keys:[N(0),symmetric(.18,35,65,-28,25,19,-.10),symmetric(.30,-7,4,60,18,-3,.03),symmetric(.48,22,43,100,28,4,.22),symmetric(.63,12,22,65,25,5,.13),symmetric(.75,28,55,-5,30,17,-.07),N(1)]},
 sit:{duration:1.9,loop:false,keys:[N(0),symmetric(.22,28,35,14,27,22,-.06),symmetric(.62,75,87,25,45,18,-.24),symmetric(1,88,95,7,55,7,-.25)]},
 crouch:{duration:2.3,loop:false,keys:[N(0),symmetric(.22,35,45,35,25,25,-.10),symmetric(.52,83,115,48,38,41,-.25),symmetric(.75,83,115,48,38,41,-.25),N(1)]},
 bow:{duration:2.0,loop:false,keys:[N(0),symmetric(.23,4,8,4,10,20,-.005),symmetric(.43,8,10,3,10,39,-.012),symmetric(.66,8,10,3,10,39,-.012),N(1)]},
 wave:{duration:2.8,loop:false,keys:[N(0),K(.18,[0,0],[6,6],[75,75],[85,85],0,0,0,-16),K(.34,[0,0],[6,6],[83,83],[93,93],0,0,0,25),K(.48,[0,0],[6,6],[83,83],[90,90],0,0,0,-22),K(.62,[0,0],[6,6],[83,83],[95,95],0,0,0,25),K(.76,[0,0],[6,6],[75,75],[85,85],0,0,0,-15),N(1)]},
 punch:{duration:1.3,loop:false,keys:[N(0),K(.19,[15,-12],[17,23],[38,38],[88,88],8,-.018,-16,0,.88),K(.38,[18,-15],[20,27],[18,18],[105,105],9,-.024,-24,0,.95),K(.57,[22,-10],[24,17],[83,83],[9,9],8,-.012,23,0,1),K(.73,[12,-10],[17,18],[42,42],[84,84],5,-.01,0,0,.92),N(1)]},
 grasp:{duration:2.1,loop:false,keys:[N(0),symmetric(.22,3,8,38,45,4,0),symmetric(.44,3,8,64,38,5,0),symmetric(.58,3,8,64,38,5,0,0,0,.88),symmetric(1,0,6,35,78,0,0,0,0,.88)],attach:.58,reach:[.20,.58]},
 pickup:{duration:3.0,loop:false,keys:[N(0),symmetric(.16,27,43,20,15,24,-.07),symmetric(.38,75,112,35,16,42,-.24),symmetric(.49,80,115,38,18,43,-.26,0,0,.88),symmetric(.69,35,48,42,40,21,-.11,0,0,.88),symmetric(1,0,6,35,78,0,0,0,0,.88)],attach:.49,reach:[.17,.49]},
 point:{duration:2.0,loop:false,keys:[N(0),symmetric(.24,0,6,35,45,0,0,0,0,.65),symmetric(.48,0,6,85,12,0,0,0,0,.9),symmetric(.83,0,6,85,12,0,0,0,0,.9),N(1)]},
 openclose:{duration:2.4,loop:true,keys:[N(0),symmetric(.18,0,6,50,72,0,0),symmetric(.42,0,6,50,72,0,0,0,0,1),symmetric(.64,0,6,50,72,0,0,0,0,1),symmetric(.85,0,6,50,72,0,0),N(1)]}
});
// Authored leg cycle: hip, knee, shoulder, elbow, ankle pitch, support flag.
// Contact and aerial phases are intentionally different for run vs walk.
const gait={
 walk:{duration:1.18,keys:[[0,26,7,-22,16,10,1],[.12,15,17,-10,20,-3,1],[.30,-9,9,8,17,0,1],[.50,-24,13,23,22,-17,1],[.62,-9,52,13,28,-14,0],[.76,15,63,-8,24,8,0],[.90,29,25,-25,19,13,0],[1,26,7,-22,16,10,1]]},
 run:{duration:.78,keys:[[0,43,26,-42,76,11,1],[.15,4,46,-4,82,-4,1],[.31,-39,23,40,75,-24,1],[.38,-34,42,43,72,-18,0],[.53,-12,91,17,89,4,0],[.68,35,104,-28,92,18,0],[.86,53,55,-44,79,13,0],[1,43,26,-42,76,11,1]]}
};
export function originalActionDuration(action){return (gait[action]||CLIPS[action])?.duration||null;}
function interval(keys,t,get=x=>x.t){for(let i=1;i<keys.length;i++)if(t<=get(keys[i])){const a=keys[i-1],b=keys[i];return [a,b,smooth(clamp((t-get(a))/(get(b)-get(a)),0,1))]}return [keys.at(-1),keys.at(-1),0]}
const gaitCache=new WeakMap();
function gaitLeg(c,u){
 let segments=gaitCache.get(c);
 if(!segments){
  const keys=c.keys,last=keys.length-1;
  const slope=(j,k)=>{
   const l=j===0||j===last?last-1:j-1,m=j===last?0:j,r=j===0||j===last?1:j+1;
   const hl=keys[m][0]-keys[l][0]+(m===0?1:0),hr=keys[r][0]-keys[m][0];
   const dl=(keys[m][k]-keys[l][k])/hl,dr=(keys[r][k]-keys[m][k])/hr;
   return dl*dr<=0?0:3*(hl+hr)/((2*hr+hl)/dl+(hr+2*hl)/dr);
  };
  segments=keys.slice(0,-1).map((a,i)=>{const b=keys[i+1],h=b[0]-a[0];return {start:a[0],end:b[0],channels:[1,2,3,4,5].map(k=>[a[k],b[k],h*slope(i,k),h*slope(i+1,k)])}});
  gaitCache.set(c,segments);
 }
 const s=segments.find(q=>u<=q.end)||segments.at(-1),f=clamp((u-s.start)/(s.end-s.start),0,1),f2=f*f,f3=f2*f;
 const [h,k,a,e,ankle]=s.channels.map(([x,y,m,n])=>clamp((2*f3-3*f2+1)*x+(f3-2*f2+f)*m+(-2*f3+3*f2)*y+(f3-f2)*n,Math.min(x,y),Math.max(x,y)));
 return {h,k,a,e,ankle,contact:u<(c===gait.walk?.56:.35)};
}
function sampleGait(action,time){const c=gait[action],u=((time/c.duration)%1+1)%1,l=gaitLeg(c,u),r=gaitLeg(c,(u+.5)%1),air=!l.contact&&!r.contact;const phase=u%.5;const float=action==='run'?(air?.035*Math.sin(Math.PI*clamp((phase-.35)/.15,0,1)):-.018*Math.sin(Math.PI*clamp(phase/.35,0,1))):-.009*Math.cos(4*Math.PI*u);return {h:[l.h,r.h],k:[l.k,r.k],a:[l.a,r.a],e:[l.e,r.e],ankle:[l.ankle,r.ankle],contact:[l.contact,r.contact],b:action==='run'?11:3,y:float,tw:Math.sin(u*2*Math.PI)*(action==='run'?9:5),w:0,g:action==='run'?.23:.08,u,attach:false,reach:0}}
export function sampleOriginal(action,time,{age='twenties',build='normal',side='r'}={}){
 const [tempo,amp,stoop]=AGING[age]||AGING.twenties;const heavy=build==='fat'?.87:1;let p;
 if(gait[action])p=sampleGait(action,time*tempo*heavy);
 else{const c=CLIPS[action]||CLIPS.idle,u=c.loop?((time*tempo*heavy/c.duration)%1+1)%1:clamp(time*tempo*heavy/c.duration,0,1);const [a,b,f]=interval(c.keys,u);p={u,ankle:[0,0],contact:action==='jump'&&u>.30&&u<.70?[false,false]:[true,true]};for(const name of ['h','k','a','e'])p[name]=a[name].map((n,i)=>mix(n,b[name][i],f));for(const name of ['b','y','tw','w','g'])p[name]=mix(a[name],b[name],f);p.attach=c.attach!==undefined&&u>=c.attach;p.reach=c.reach?u<c.reach[0]?0:u>=c.reach[1]?1:smooth((u-c.reach[0])/(c.reach[1]-c.reach[0])):0}
 const selected=['l','r'].map(s=>side==='both'||side===s);
 if(['wave','punch','grasp','pickup','point','openclose'].includes(action))for(let i=0;i<2;i++)if(!selected[i]){p.a[i]=4;p.e[i]=10}
 // Do not reduce the angle needed to sit/grasp merely because of age.
 const scale=['walk','run','jump','punch','wave'].includes(action)?amp*heavy:1;
 const limit=(n,lo,hi)=>clamp(n,lo,hi)*R;
 return {...p,selected,h:p.h.map(n=>limit(n*scale,-50,100)),k:p.k.map(n=>limit(n*scale,0,135)),a:p.a.map(n=>limit(n*scale,-65,120)),e:p.e.map(n=>limit(n,4,140)),ankle:p.ankle.map(n=>limit(n,-30,30)),b:limit(p.b+stoop,0,65),tw:limit(p.tw,-35,35),w:limit(p.w,-35,35),y:p.y*amp,spread:build==='fat'?.19:.12};
}
