# SILVER REIGN — Audio and dialogue policy

## External audio
- Use only no-cost tracks and effects whose individual licenses allow commercial game use, bundling, modification and distribution. Prefer CC0-1.0; CC-BY only when required attribution is included. Reject NC, ND, unclear provenance and unlicensed extraction.
- Record local path, original title, author, exact asset URL, license/version, acquisition date, license evidence and SHA-256 for each adopted asset. Verify both composition and recording rights; distinguish download candidates from installed files. Audit legacy assets before commercial release.
- Preferred verified source candidates (not yet installed): Kenney audio packs, https://kenney.nl/support (CC0); OpenGameArt Fantasy Orchestral Theme, https://opengameart.org/content/fantasy-orchestral-theme (CC0); Orchestral and World Music Pack, https://opengameart.org/content/orchestral-and-world-music-pack (CC0). Each downloaded asset must be checked individually.
- Confirm town/castle/field/battle/boss tracks, destruction, combat, footsteps, UI effects and voice provider output rights. No assumed rights for legacy audio; no silent waiver of license or existence checks.

## Japanese dialogue
- Store subtitle `text` and explicit full Japanese kana `reading` separately; keep the original subtitle. Use `reading` as TTS input; do not pronounce furigana in addition to its kanji. NPC lines, choices and events may use `{text, reading}` or the relevant event reading field. Unverified kanji readings are not spoken in the world preview; subtitle still displays.
- Examples: ここは通さん！ → ここはとおさん！ / ここから先へは通さん！ → ここからさきへはとおさん！ / この城は渡さん！ → このしろはわたさん！
- Apply the same rule to future AI-generated lines, battle voice, spells, names, narration and lip sync; validate reading presence and test actual Japanese TTS before release.
