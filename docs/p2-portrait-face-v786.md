# P2 portrait face pass v7.8.6

Visual inspection of existing 2D references, not calibrated measurements. The oblique images cannot establish exact unseen geometry.

- Female commander: assets/story/characters/commander/female-master.webp; preserve original selected master bytes.
- Male commander: preserve selected male master bytes; no new likeness claim.
- Lucia: assets/story/characters/lucia/master.webp (registered master takes precedence over scene portrait); narrow tapered jaw, defined nose, restrained narrow eyes and lips, silver ash hair.
- Iris: assets/story-cinema/cast/iris.webp; softer fuller cheek, shorter chin, open eyes, small nose, pale ash blonde.
- Garan: assets/story-cinema/cast/garan.webp; wide angular jaw, prominent nose, deep-set narrow eyes, age contours, ash gray. Beard and wrinkles require subsequent dedicated mesh/texture pass.
- Shion: assets/story-cinema/cast/shion.webp; narrow sharp jaw, narrow tilted eyes, low brow, dark hair. Lower face obscured by mask, estimated only.

P2 applies coherent local deformation to existing face geometry and expression endpoints, retains topology, source UVs, and original hair geometry; individual hairstyles, beard, shading and precise likeness remain open. Old registrations are marked stale by portrait revision. Real user masters reside locally; fixture CI is not visual acceptance.

## v7.8.7 realism follow-up

Reduce exaggerated eye-opening targets, retain rigid eyeball geometry, transform existing split normals through the local deformation Jacobian, preserve mapped PBR materials and use bounded roughness on derivative skin/sclera. No real-device or rendered likeness claim. The unrelated stage performance failure remains a release blocker; Chromium regression will still run for this candidate so its results are independently visible.
