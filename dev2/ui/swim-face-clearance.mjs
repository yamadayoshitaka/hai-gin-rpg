// Face-height reference is a measured character offset, not the character root.
export const SURFACE_FACE_CLEARANCE_M=0.12;
export function swimFaceState({feetY,faceOffsetM,waterY,diving=false}){
 if(![feetY,faceOffsetM,waterY].every(Number.isFinite)||faceOffsetM<=0)throw Error('invalid face/water height');
 const faceY=feetY+faceOffsetM;
 if(!Number.isFinite(faceY)||!Number.isFinite(faceY-waterY))throw Error('face height overflow');
 const submerged=faceY<waterY;
 return {faceY,waterY,submerged,breathable:!submerged,mode:diving?'dive':submerged?'surfacing':'surface_swim',clearanceM:faceY-waterY};
}
