# Foliage007 27-image review — FAIL and RGBA export correction

- Run 51705858195: success; artifact 17817845951 (27,764,921 bytes). Reviewed all 27 exported-GLB Cycles PNGs, three LODs x three distances x original/no-card-shadows/unlit-alpha.
- Actual near/mid/far close views: dark rectangular clumps persist under original, no-shadow, and unlit. Thus neither cast shadows nor PBR lighting alone causes the issue. **Visual verdict FAIL**, no approval or registry/2D changes.
- Verified source atlas: 1024x1024; alpha>97 pixels ~2.31%; opaque color average ~RGB(120,139,76), with no dark-black opaque source pixels by RGB mean <40. This supports a GLB alpha/texture export path defect over source-color darkness, though final cause requires rerender confirmation.
- Fix commits 0b11781d (derived color-alpha.png), ca9b5067 (regenerate derived atlas even when source cached), ad71b564 (connect single RGBA texture's Alpha output directly to Principled BSDF Alpha). These are hypotheses under test, **not proof of quality**.
- Mandatory next steps: CI run success; inspect GLB alphaMode/alphaCutoff/embedded RGBA and 27 rendered images; assess grass density/geometry/seams/mobile; keep status UNAPPROVED until real quality evidence passes.
