// DEV2 registered guardrail terrain support. Sample the exact first-layer height
// underneath the 2.4 m GLB footprint, not only its pivot. Pure and deterministic.
export function guardrailSupportHeight(height,x,z,dx,dz,halfLengthM=1.2){
 if(typeof height!=='function'||![x,z,dx,dz,halfLengthM].every(Number.isFinite)||halfLengthM<=0)
  throw Error('INVALID_GUARDRAIL_SUPPORT');
 const length=Math.hypot(dx,dz);
 if(!Number.isFinite(length)||length<1e-5)throw Error('INVALID_GUARDRAIL_TANGENT');
 const ux=dx/length,uz=dz/length;
 if(!Number.isFinite(ux)||!Number.isFinite(uz))throw Error('INVALID_GUARDRAIL_TANGENT');
 const frontX=x+ux*halfLengthM,frontZ=z+uz*halfLengthM,backX=x-ux*halfLengthM,backZ=z-uz*halfLengthM;
 if(![frontX,frontZ,backX,backZ].every(Number.isFinite))throw Error('INVALID_GUARDRAIL_SAMPLE_POSITION');
 const center=height(x,z);
 const front=height(frontX,frontZ);
 const back=height(backX,backZ);
 if(![center,front,back].every(Number.isFinite))throw Error('INVALID_TERRAIN_SUPPORT_HEIGHT');
 // The lowest vertex must remain above terrain under the full model footprint.
 // Cap the adjustment to prevent tall floating rails at abrupt cliffs; in those
 // cases retain the canonical base surface rather than inventing support pillars.
 const lift=Math.min(.65,Math.max(0,front-center,back-center));
 const support=center+lift;
 if(!Number.isFinite(support))throw Error('INVALID_TERRAIN_SUPPORT_RESULT');
 return support;
}
