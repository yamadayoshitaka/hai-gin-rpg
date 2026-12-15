// P611 forehead landmark measurement; no inferred hairline is certified.
import {shapeScalp,sampleScalp} from './p609-base.mjs';
export function measureForehead(pairs,cal){
 if(!Number.isFinite(cal?.scale)||cal.scale<=0||!Number.isFinite(cal.y))throw Error('頭部の投影高さを設定してください');
 const samples=pairs.map(({hairline,brow},i)=>{if(!hairline||!brow)throw Error('生え際と眉上端を指定してください');const px=brow[1]-hairline[1];if(px<2||px/cal.scale>.45)throw Error('生え際と眉の位置を確認してください');return {index:i,px,ratio:px/cal.scale,hairline,brow}});
 const ratio=samples.reduce((n,x)=>n+x.ratio,0)/samples.length;
 return {samples,ratio,source:'manual-confirmed-landmarks',scale:cal.scale,calY:cal.y};
}
export function fitForehead(d,global,measurement){
 const H=d.meta.head_height,top=d.meta.center[1],samples=measurement.samples,angles=samples.length===3?[-.48,0,.48]:[0];
 const targets=samples.map(s=>top-H*(s.hairline[1]-measurement.calY)/measurement.scale);
 const evalAt=(forehead,hairlineHeight)=>{const shaped=shapeScalp(d,{...global,forehead,hairlineHeight},0);return angles.reduce((n,a,i)=>n+Math.abs(sampleScalp(shaped,a,1)[0][1]-targets[i])/H,0)/angles.length};
 let best={forehead:global.forehead??0,hairlineHeight:global.hairlineHeight??0,error:Infinity};
 for(let f=-1;f<=1.001;f+=.25)for(let h=-1;h<=1.001;h+=.25){const error=evalAt(f,h);if(error<best.error)best={forehead:f,hairlineHeight:h,error}}
 return {...best,ratio:measurement.ratio,requiresReview:best.error>.035};
}
