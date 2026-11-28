// Original gait v4: continuous ankle targets, independent contact and swing phases.
export const STYLES=Object.freeze({natural:{label:'自然',tempo:1,stride:1,lift:1,gesture:1,emotion:'neutral'},calm:{label:'穏やか',tempo:.84,stride:.85,lift:.82,gesture:.76,emotion:'joy'},energetic:{label:'元気',tempo:1.12,stride:1.06,lift:1.12,gesture:1.17,emotion:'fun'},strong:{label:'力強い',tempo:1.04,stride:1.05,lift:1,gesture:1.12,emotion:'anger'},tired:{label:'疲労',tempo:.72,stride:.70,lift:.65,gesture:.65,emotion:'sad'}});
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const smooth=x=>x*x*(3-2*x);
const lerp=(a,b,t)=>a+(b-a)*t;
const R=Math.PI/180;
export function gaitTargets(action,phase,{ageAmp=1,style='natural',build='normal',combat=false,speed=null,height=1.58,period=null}={}){
 const run=action==='run'&&!combat,s=STYLES[style]||STYLES.natural,heavy=build==='fat'?.86:1,amp=clamp(ageAmp,.45,1.2),duty=run?.40:combat?.66:.62;
 const stride=run?.21:combat?.135:.16,step=speed!==null&&period?clamp(speed*period*duty/(2*Math.max(.7,height)),.018,run?.27:.20):stride*amp*s.stride*heavy;
 const raise=(run?.095:combat?.034:.052)*amp*s.lift*heavy,cycle=((phase%1)+1)%1;
 function foot(u){const stance=u<duty;let z,y,pitch;if(stance){const f=u/duty;z=lerp(step,-step,f);y=0;pitch=f<.22?lerp(run?5:10,0,smooth(f/.22)):lerp(0,run?-19:-15,smooth((f-.22)/.78))}else{const f=(u-duty)/(1-duty),m=-2*step*(1-duty)/duty;z=lerp(-step,step,smooth(f))+m*(2*f*f*f-3*f*f+f);y=raise*Math.sin(Math.PI*f)**2;pitch=lerp(run?-19:-15,run?5:10,smooth(f))}return {z,y,pitch:pitch*R,contact:stance}}
 const feet=[foot(cycle),foot((cycle+.5)%1)],half=cycle%.5,flight=run&&half>duty?Math.sin(Math.PI*(half-duty)/(.5-duty))**2:0;
 const bob=(run?-.055:combat?-.046:-.025)+(run?.011:.008)*Math.cos(4*Math.PI*(cycle-.10))+.033*flight;
 const sway=Math.cos(2*Math.PI*(cycle-.18))*(run?.008:combat?.011:.014),twist=Math.sin(2*Math.PI*cycle)*(run?.15:combat?.055:.09);
 return {feet,bob,roll:sway,twist,phase:cycle,duty,step,flight};
}
export function actionEmotion(action,style){if(style!=='natural')return STYLES[style]?.emotion||'neutral';return ({wave:'joy',punch:'anger',run:'neutral',jump:'fun',point:'neutral',grasp:'neutral',pickup:'neutral'})[action]||'neutral'}
