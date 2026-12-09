# P478 common hair intake v2
Supersedes P477's external 30-image contract. Keep original approved design reference.
- External inputs: 10 independent full-head views, front, left 45, left profile, left rear 45, back, right rear 45, right profile, right 45, top, bottom. One composite or individually supplied images. The left/right front and rear diagonal views are mandatory.
- Use a character-matched existing bald BLEND checkpoint. The bald images are internally rendered with registered cameras, not external inputs. Obtain hair and accessory masks from the full views internally. Their accuracy must be validated; do not label failed segmentation as hair or fill unknown regions with guessed mesh.
- 512 native pixels minimum shorter dimension per view, 4096 native target. Upscaling is not native detail. A generated view is a reference hypothesis and requires cross-view identity/geometry checks.
- P478 is the intake gate, not the reconstruction implementation. Do not invoke P476 (legacy source, no diagonal fusion) on v2 input. Integrate and validate bald render, mask extraction, 10-view calibration/fusion, coverage-driven spline sweeps and quality metrics before enabling GLB output.
- Manual dispatch only until the full input exists. No recurring schedule, no old-source fallback.
- Current Lucia source is 1448x1086 with six views; four independent views missing, all current crop shorter dimensions below 512. The original file is not yet transferred into the repository.
