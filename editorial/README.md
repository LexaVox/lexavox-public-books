# Editorial pilot — pg11 (Alice's Adventures in Wonderland)

Status: draft, content-validated, not app-validated. Do not merge or deploy until mobile integration is tested.

## What changed
- Restore chapter sequence I–XII based on the actual chapter headings, not lexicographic filenames. Move end matter after chapter XII.
- Preserve every one of the 1,067 legacy records, including the original licensing and source material. Every row includes a stable id and legacyOrder; revised display text retains sourceText when different.
- Compare each chapter word sequence against the Millennium Fulcrum 3.0 edition at https://www.gutenberg.org/cache/epub/11/pg11-images.html. All 12 match after correcting two split occurrences of Unimportant; 60 rows have source-verified whitespace/word-spacing fixes overall. The EPUB itself was unavailable through the connector. Full style fidelity (including original inline italics, illustrations, and stanza geometry) has not been established.
- Title and author are narrated once; a separate navigation list points to the twelve real chapter headings. TOC, repeated web headers, license/metadata, and decorative stars are not spoken. End matter is retained. Scene break metadata suggests pauses.
- New additive fields: edition, sections, navigation, id, legacyOrder, sectionId, presentation, narration, headingLevel, sourceText when applicable. Legacy text, role, skip, ttsText and ttsSentenceEnds remain available. Existing clients may ignore new fields. Narration pauses, verse grouping, alternative highlighting, and display roles require explicit application support. The timings are recommendations, not engine measurements.
- Replace broad automated TTS rewrites with the verified text and explicit heading overrides (chapter number pronounced as a word). Sentence endpoints are UTF-16 offsets. When pronunciation differs from display text, use block highlighting unless a precise alignment mapping is implemented.
- Update only the pg11 manifest entry, recomputing the existing SHA-256 of the ordered paragraph texts separated by two line feeds. Old versions must not be overwritten until a reader-position migration is verified using legacyOrder and sourceText.
- Protect curated editions from the legacy heuristic enrichment script.

## Validation
From the repository root: python scripts/validate_alice_edition.py

This checks all twelve stored independent source word-sequence hashes, navigation/section order, recoverability of the original record sequence and digest, skip rules, sentence boundaries and book/manifest integrity. Source word hashes and counts are in editorial/pg11-validation.json. This check passed in the editing environment; it does not represent Android playback or rendering testing.

The preparation script is a pilot-specific deterministic tool. It takes the original schema-v1 pg11 JSON, original manifest, and a locally obtained source transcript structured as an array of 12 records with heading (for example ## CHAPTER I.) and lines (title and chapter text lines, with THE END in chapter XII). It writes separate outputs. The transcript itself is not duplicated here; obtain it independently from the cited edition. The legacy library-wide validator may flag intentional curated TTS overrides as drift; update it to use profile-specific validation before release. Referenced EPUB and legacy helper files were not available through the connector, so the full library-wide validator was not executed.

## Release gates
1. Verify the existing app imports the corrected JSON and respects title, chapter and legacy skip fields.
2. Support the optional presentation and narration profile in the canonical reader model and native TTS planner. Test reflowed verse, grouped lines, silence, natural pacing, chapter navigation, source license access and offline playback.
3. Verify saved positions, highlights and bookmarks migrate safely from old record order. Use a versioned catalog/edition rather than silently swapping content for existing users.
4. Confirm the curated edition's source/trademark/redistribution terms and visual asset rights for commercial distribution.
5. Run the complete catalog audit and tests. Publish only after approval.

Never rerun generic conversion against the pilot's curated file without a migration plan. Main remains the production baseline.
