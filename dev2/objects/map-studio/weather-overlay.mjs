// Lightweight screen-space precipitation. No WebGL draw calls or external assets.
export function mountWeatherOverlay(host,weather='clear'){
 const canvas=document.createElement('canvas');canvas.setAttribute('aria-hidden','true');
 canvas.style.cssText='position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:12';
 host.append(canvas);const ctx=canvas.getContext('2d');let frame=0,raf=0,active=true;
 const seed=i=>((Math.imul(i+17,2654435761)>>>0)%10000)/10000;
 const count=weather==='snow'?65:weather==='storm'?130:weather==='rain'?95:0;
 const dots=Array.from({length:count},(_,i)=>({x:seed(i*3),y:seed(i*3+1),speed:.3+seed(i*3+2)*.8}));
 const resize=()=>{const w=Math.max(1,host.clientWidth),h=Math.max(1,host.clientHeight);if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h}};
 function draw(){if(!active)return;resize();const w=canvas.width,h=canvas.height;ctx.clearRect(0,0,w,h);
  if(weather==='storm'){ctx.fillStyle='rgba(8,13,24,.13)';ctx.fillRect(0,0,w,h);}
  for(const p of dots){const x=(p.x*w+frame*(weather==='snow'?.12:.8)*p.speed)%w,y=(p.y*h+frame*(weather==='snow'?.55:2.7)*p.speed)%h;
   if(weather==='snow'){ctx.fillStyle='rgba(242,250,255,.78)';ctx.beginPath();ctx.arc(x,y,1.1+p.speed*1.3,0,Math.PI*2);ctx.fill();}
   else{ctx.strokeStyle=weather==='storm'?'rgba(198,225,255,.64)':'rgba(171,209,241,.48)';ctx.lineWidth=weather==='storm'?1.35:1;ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x-(weather==='storm'?7:4),y+(weather==='storm'?22:15));ctx.stroke();}
  }
  if(weather==='storm'&&frame%230<2){ctx.fillStyle='rgba(228,239,255,.24)';ctx.fillRect(0,0,w,h);}
  frame++;raf=requestAnimationFrame(draw);
 }
 if(count)raf=requestAnimationFrame(draw);
 return {dispose(){active=false;cancelAnimationFrame(raf);canvas.remove()}};
}
