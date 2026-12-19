import fs from 'node:fs';
import assert from 'node:assert/strict';
const files={
 'src/product-game/world-area-enemy-preview.mjs':[
 ['if(interior)return nearEnemy?{distance:2.8,height:1}:{distance:3.2,height:.8};','if(interior)return nearEnemy?{distance:1.9,height:.35}:{distance:2.2,height:.25};'],
 ['return {distance:13,height:8};','return {distance:10.4,height:6.4};']],
 'src/product-game/map-studio-renderer.mjs':[
 ['const desired=eye.clone().add(boom);','const desired=eye.clone().add(boom);if(indoor)desired.addScaledVector(new THREE.Vector3(-forward.z,0,forward.x),.55);'],
 ['if(actualDistance<1.8){','if(actualDistance<1.8&&!indoor){'],
 ['camera.lookAt(actor.position.clone().add(new THREE.Vector3(0,1.15,0)).addScaledVector(forward,.35));','camera.lookAt(actor.position.clone().add(new THREE.Vector3(0,indoor?1.5:1.15,0)).addScaledVector(forward,indoor?3:.35));']]
};
for(const [p,changes] of Object.entries(files)){let s=fs.readFileSync(p,'utf8');for(const [a,b] of changes){if(s.includes(b))continue;assert.equal(s.split(a).length,2,p+': '+a);s=s.replace(a,b);}fs.writeFileSync(p,s);}
