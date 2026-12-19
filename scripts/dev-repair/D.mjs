import fs from 'node:fs';import assert from 'node:assert/strict';
const p='map-studio.html';let s=fs.readFileSync(p,'utf8');
function replace(a,b){if(s.includes(b))return;assert.equal(s.split(a).length,2,a);s=s.replace(a,b);}
replace("const value='HP '+Math.ceil(state.hp)+' / MP '+Math.floor(state.mp)+' / 敵 HP '+Math.ceil(state.target?.hp||0);","const value='';");
replace('bottom:160px;left:50%;transform:translateX(-50%);max-width:90vw;','top:24%;bottom:auto;left:50%;transform:translateX(-50%);max-width:70vw;');
replace('nearEnemy:!!combat?.active,','nearEnemy:!!combat?.active&&!!locked,');
fs.writeFileSync(p,s);
