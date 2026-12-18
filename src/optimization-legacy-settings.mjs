import {NEAR_CHUNK_POLICY} from './near-chunk-policy.mjs';
// Migration baseline. Preserve square chunk semantics; do not silently convert
// chunk radii into Euclidean distance thresholds.
export const ERYNDOR_LEGACY_OPTIMIZATION=Object.freeze({
 building:Object.freeze({chunkSizeM:NEAR_CHUNK_POLICY.size,loadRadiusChunks:NEAR_CHUNK_POLICY.loadRadius,retainRadiusChunks:NEAR_CHUNK_POLICY.retainRadius,maxStartsPerTick:NEAR_CHUNK_POLICY.maxStartsPerTick,tickMs:NEAR_CHUNK_POLICY.tickMs,rangeShape:'chebyshev'}),
 terrain:Object.freeze({initialRadiusM:100,loadRadiusM:180,retainRadiusM:220}),
 grass:Object.freeze({radiusByQualityM:Object.freeze([40,30,20,12,0]),maxInstancesByQuality:Object.freeze([1000,750,450,200,0]),cacheTiles:512,updateIntervalMs:250})
});
