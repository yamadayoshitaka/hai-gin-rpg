import {buildGroom,buildBaseHair,PARTS,DEFAULTS,GLOBAL_DEFAULTS} from './p607-groom.mjs';
// Provisional profiles, not reference-measured. Explicit overrides win.
const silver={color:'#bfc4d1',tip:'#e2e5ed'};
const profiles={
 lucia:{global:{partAngle:25},parts:{fringe:{length:.37,direction:25},antenna:{length:.93,width:.55},rear:{length:1.65,arrange:'braid'}}},
 altea:{global:{partAngle:0},parts:{fringe:{length:.37},antenna:{length:.75,width:.7},rear:{length:1.35}}}
};
export function characterProfile(character,overrides={}){
 const p=profiles[character];if(!p)throw Error('Unsupported character: '+character);
 const settings={};for(const id of PARTS)settings[id]={...DEFAULTS[id],...silver,...p.parts[id],...overrides.parts?.[id]};
 for(const id of ['antenna_L','antenna_R','side_L','side_R'])settings[id]={...p.parts[id],...overrides.parts?.[id]};
 return {character,settings,global:{...GLOBAL_DEFAULTS,...p.global,...overrides.global},baseColor:overrides.baseColor??silver.color};
}
export function assembleCharacterHair(character,groom,{count=12000,parting=0,overrides={}}={}){
 const p=characterProfile(character,overrides);
 if(groom.meta.character&&groom.meta.character!==character)throw Error('Character groom mismatch');
 return {profile:p,groups:buildGroom(groom,p.settings,parting,count,false,p.global),base:buildBaseHair(groom,{forehead:p.global.forehead,color:p.baseColor})};
}
