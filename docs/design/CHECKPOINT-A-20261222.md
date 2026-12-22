# DEV2 MAP CHECKPOINT A — 2026-12-22 / 2026-12-23

## Scope
Only `dev2-objects` modified. No existing GLB regenerated. No changes to DEV/STAGE/PROD/legacy OW.

## Verified deployment
- Publish repository: `yamadayoshitaka/hai-gin-rpg-dev2`
- Run: 51088659705; publish job success.
- Deployed commit: `3e041be310824b8deb5d461dd81b8e71da15bf86`.
- Artifact: 17559713622.
- Publish log: all 143 served files matched deployment source; this is NOT proof of Android runtime success.

## New changes (not yet integrated/published)
- `b03fb2bdefb77c7b9b9152b1028925351c8f572b`: viewer viewport minimum height reduced, touch-action disabled, retry and diagnostic UI added.
- `6bba2205af9d00caecf603ecc80dfe3206097b26`: recover saved map draft when session preview missing, bypass stale map metadata cache, clarify walk test status.

## Open verification
1. Integrate `dev2-objects` into `dev2` using existing workflow; publish through `hai-gin-rpg-dev2` only.
2. Verify served `objects/map-studio/viewer.html` against integrated file.
3. On Android: open 2D editor, choose 3D preview, press walk-test, confirm swordsman and left-bottom stick; test 360-degree movement, third-person camera and collision.
4. If runtime fails, capture visible status text and console error. Do not claim completion.
5. Continue terrain collision, gravity, destruction, freezing, burning, time, temperature, weather and Erindor terrain optimization.

- `d10d18633830219b4eb5da373a358422d7c1114e`: automatically activate existing `歩行試験` button after 3D scene initialization; retain button for manual restart. Runtime success remains unverified.

- `7e4a6cda4f324c00e7a74dcfad2e74e642b2ec89`: verify automatic walk-test button state after click and surface non-walkable terrain spawn failure instead of falsely reporting success. Integration run 51090073675 was observed with updated viewer on dev2 while job still running.
