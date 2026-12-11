// Dedicated studio origin. No game routes or authoring/photo source access.
import release from '../../studio-dist/release.json';
const ROOT='https://raw.githubusercontent.com/yamadayoshitaka/hai-gin-rpg/'+release.sha+'/';
export default {async fetch(req,env){
 const url=new URL(req.url);
 if(!['GET','HEAD'].includes(req.method))return new Response('Method not allowed',{status:405});
 const path=url.pathname;
 const local=await env.ASSETS.fetch(req);
 if(local.status!==404)return local;
 let p;try{p=decodeURIComponent(path.slice(1))}catch{return new Response('Bad path',{status:400})}
 if(!/^(assets|audio|data|src)\//.test(p)||p.split('/').some(x=>x==='..'||x.startsWith('.'))||
 /^(assets\/(face-jobs|master-sources|ai-reference|story)\/|data\/private\/)/.test(p)||
 !/\.(?:m?js|json|glb|gltf|bin|png|jpe?g|webp|svg|css|ogg|mp3|wav|bvh|webm|ktx2)$/i.test(p))return local;
 const h=new Headers();if(req.headers.has('range'))h.set('range',req.headers.get('range'));
 const remote=await fetch(ROOT+p.split('/').map(encodeURIComponent).join('/'),{method:req.method,headers:h});
 if(!remote.ok)return new Response('Runtime asset unavailable',{status:remote.status});
 const headers=new Headers(remote.headers);
 if(/\.m?js$/i.test(p))headers.set('Content-Type','text/javascript; charset=utf-8');
 else if(/\.json$/i.test(p))headers.set('Content-Type','application/json');
 headers.set('Cache-Control','public,max-age=3600');return new Response(remote.body,{status:remote.status,headers});
}};
