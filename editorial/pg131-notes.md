# PG131 editorial edition — The Pilgrim's Progress (Part One)

Status: source/content validated; Android reader and offline TTS integration still pending.

- The current catalog provides Gutenberg ebook 131, Part One. It is not a combined edition of Part One and Part Two. The source edition was updated October 29, 2024.
- Compared every word in the source text (including the original introduction, author apology, all narrative, verse, references, and conclusion) against the current Gutenberg web edition: https://www.gutenberg.org/cache/epub/131/pg131-images.html. Normalized word sequence matches exactly (58,695 words). All 1,451 original paragraph records and the original ordered-text integrity hash remain unchanged.
- Added 20 source-backed navigation targets, including authored headings and clearly marked editorial landmarks; no fictitious chapter headings inserted into the text or narration. The old five EPUB fragments remain for compatibility. Gutenberg itself states that its section markers were assigned for reference; their duplicate/missing numbers are retained as published. Stable paragraph IDs and legacyOrder are unique.
- Default narration reads title, subtitle, author, Part One, author's apology, narrative, verse, and conclusion. Editorial notes, repeated title/author material, repeated web header, TOC, selected marginal summaries, two footnotes, cover metadata and source license are retained but skipped in audiobook mode. For uncertain marginalia, keep it narrated rather than risk losing legitimate content.
- 625 speaker labels given explicit names; expand abbreviation only when it is not redundant with explicit speaker attribution already in the prose. 257 bracketed narrative scripture citations and 405 numbered reference markers are preserved visually but excluded from speech. Citations/footnotes should be optional in study mode.
- 408 verse records assigned semantic verse grouping. Legacy role/skip/ttsText are retained. New optional fields should be imported explicitly. Missing presentation.visibleInMainReader defaults to true; omitted narration.pauseAfterMs on a read record defaults to 200 ms.
- speechEdits is a sorted array of [displayStartInclusive, displayEndExclusive, replacement] in UTF-16 units. Applying these edits reconstructs the exact ttsText; untouched ranges map 1:1 and replacements map to the original source span. Removed annotations should never receive spoken highlighting. The mobile player must implement the mapping rather than assuming speech offsets equal display offsets; do not trust old highlighting until verified.
- The manifest retains the original text SHA-256 (unchanged), plus jsonSha256 over the exact UTF-8 payload, editionProfile and editionRevision to distinguish curated builds/cache revisions.
- Full EPUB layout/illustrations were not verified. New pacing/verse grouping and skip policies need native offline listening and app rendering tests. The original text/source license remain available; rights and source/trademark terms should be checked before any commercial release.

## Validate

From repo root: `python scripts/validate_pg131_edition.py`

This passed on the actual bytes retrieved from the editorial branch after committing; validates source word digest, source-record hash, whole JSON payload hash, navigation, every speech edit/offset and skipped content classification. See editorial/pg131-validation.json for counts and reproducible source digest.

## Release checklist

Keep staged until the app importer supports the presentation, narration and speechEdits profile. Test chapter navigation, title announcement, author apology, verse grouping, study-mode citations, saved position, and offline word highlighting. Confirm app fallback is safe for earlier JSON variants. The legacy enrich_books.py guard protects curated JSON from heuristic rewrites.
