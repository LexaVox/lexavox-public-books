#!/usr/bin/env python3
"""Stage and validate the pg11 audiobook edition; never publish or edit files in place.

Inputs: the catalogued pg11 JSON and a local transcription of the verified
Project Gutenberg pg11 chapter text (heading and lines for each chapter).
JSON source snapshots remain the authority for original record identity.
"""
import argparse
import copy
import hashlib
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

PROFILE = "lexavox-curated-audiobook-v1"
ROMANS = "I II III IV V VI VII VIII IX X XI XII".split()
NUMBERS = "one two three four five six seven eight nine ten eleven twelve".split()
# Legacy record ranges reviewed against the chapter text; not generic heuristics.
VERSE = [(430, 437), (488, 531), (620, 651), (734, 740), (742, 747),
         (837, 838), (842, 844), (86, 103), (135, 138), (140, 143),
         (153, 154), (156, 161), (167, 184), (188, 189), (204, 207), (313, 336)]
EDITORIAL = {139, 155}
SCENE_BREAKS = {47, 48, 49, 57, 58, 59, 671, 672, 673}
SOURCE_URL = "https://www.gutenberg.org/cache/epub/11/pg11-images.html"

def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def flatten(items):
    return "\n\n".join(p["text"] for p in items)

def compact(s):
    return re.sub(r"\s+", "", unicodedata.normalize("NFC", s))

def words(s):
    s = unicodedata.normalize("NFKC", s).replace("’", "'").lower()
    s = re.sub(r"【\d+†[^】]*】", "", s)
    return re.findall(r"[^\W_]+(?:'[^\W_]+)*", s)

def clean_source_line(s):
    s = re.sub(r"^#{1,6}\s+", "", s.strip())
    return re.sub(r"\s+", " ", s).strip()

def source_alignment(paragraphs, chapter_lines):
    """Match sequential paragraph records to source lines.
    Only whitespace-only edits are automatic; punctuation and words stay intact.
    Any unmatched paragraph stays exactly as in the stored source.
    """
    lines = [clean_source_line(s) for s in chapter_lines if s.strip()]
    # All chapter lines must be consumed in order; normalise only whitespace
    # for alignment. Some web-rendered paragraphs have different subdivisions.
    target = " ".join(lines)
    pattern = re.compile(r"\S+")
    cursor = 0
    aligned = []
    for p in paragraphs:
        original = p["text"]
        while cursor < len(target) and target[cursor].isspace():
            cursor += 1
        start = cursor
        wanted = compact(original)
        found = ""
        while cursor < len(target) and len(found) < len(wanted):
            ch = target[cursor]
            cursor += 1
            if not ch.isspace():
                found += ch
        if unicodedata.normalize("NFC", found) != wanted:
            # Avoid silently drifting after a non-whitespace source discrepancy.
            return None
        aligned.append(target[start:cursor])
    if target[cursor:].strip():
        return None
    return aligned

def sentence_ends(s):
    """Conservative UTF-16 offsets for exact narration text; not a prosody engine."""
    stops = []
    abbreviations = {"mr", "mrs", "ms", "dr", "st", "esq", "etc", "no", "vol", "a", "i"}
    for m in re.finditer(r'[.!?]+[”’"\')\]]*(?=\s|$)', s):
        if m.group().startswith("."):
            word = re.search(r"([A-Za-z]+)$", s[:m.start()])
            if word and word[1].lower() in abbreviations:
                continue
        stops.append(len(s[:m.end()].encode("utf-16-le")) // 2)
    end = len(s.rstrip().encode("utf-16-le")) // 2
    if end and (not stops or stops[-1] != end):
        stops.append(end)
    return stops

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--manifest-output", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    if args.input.resolve() == args.output.resolve() or args.manifest.resolve() == args.manifest_output.resolve():
        parser.error("Outputs must be separate from input files")
    original = json.loads(args.input.read_text(encoding="utf-8-sig"))
    source = json.loads(args.source.read_text(encoding="utf-8-sig"))
    assert original["source"]["id"] == "pg11" and original["schemaVersion"] == 1
    assert "edition" not in original, "Use the original version-1 snapshot"
    assert sha(flatten(original["paragraphs"])) == original["integrity"]["sha256"]
    assert len(source) == 12 and [x["heading"] for x in source] == ["## CHAPTER "+r+"." for r in ROMANS]
    b = copy.deepcopy(original)
    by_number = {}
    for ch in original["chapters"]:
        match = re.search(r"_11-h-(\d+)\.", ch["sourcePath"])
        number = int(match[1]) if match else 14
        assert number not in by_number
        by_number[number] = ch
    assert sorted(by_number) == list(range(15))
    sections, navigation, out, comparisons = [], [], [], []
    chapter_records = {}
    for number in range(15):
        ch = by_number[number]
        ps = [p for p in original["paragraphs"] if p["chapterIndex"] == ch["chapterIndex"]]
        assert len(ps) == ch["paragraphCount"]
        body = 1 <= number <= 12
        kind = "chapter" if body else {0:"frontMatter", 13:"license", 14:"cover"}[number]
        sid = f"pg11-chapter-{number:02d}" if body else f"pg11-{kind}"
        chapter_title = source[number-1]["lines"][0].strip() if body else {"frontMatter":"Title and contents", "license":"Source and license", "cover":"Cover"}[kind]
        if body:
            assert ps[1]["text"] == f"CHAPTER {ROMANS[number-1]}."
            assert ps[2]["text"] == chapter_title
            old_words = words(" ".join(p["text"] for p in ps[2:]))
            source_words = words(" ".join(source[number-1]["lines"]))
            # Two verified inline-format word splits in chapter XII.
            if number == 12:
                old_words = words(" ".join(p["text"].replace("Un important","Unimportant") for p in ps[2:]))
            assert old_words == source_words, f"Source word sequence differs for chapter {number}"
            alignment = source_alignment(ps[2:], source[number-1]["lines"])
        else:
            alignment = None
        begin = len(out)
        for j, old in enumerate(ps):
            p = copy.deepcopy(old)
            ordinal = old["order"]
            p.update(id=f"{sid}-p{j:04d}", legacyOrder=ordinal, chapterIndex=number, order=len(out), sectionId=sid)
            p.pop("skip", None)
            p.pop("ttsText", None)
            p.pop("ttsSentenceEnds", None)
            mode, reason, role, style, pause = "read", None, "paragraph", "paragraph", 210
            if not body:
                if number == 0 and ordinal in (11, 12):
                    role = "title" if ordinal == 11 else "paragraph"
                    style = "bookTitle" if ordinal == 11 else "author"
                    pause = 450
                else:
                    mode, reason = "skip", ("navigation" if number == 0 and 14 <= ordinal <= 26 else "sourceMetadata")
                    style = ("contents" if reason == "navigation" else "sourceInfo")
                    if number == 0 and ordinal == 13:
                        style = "edition"
            elif j == 0:
                mode, reason, style = "skip", "repeatedWebHeader", "sourceInfo"
            elif j == 1:
                role, style, pause = "heading", "chapterNumber", 400
                p["headingLevel"] = 1
                p["ttsText"] = f"Chapter {NUMBERS[number-1]}."
            elif j == 2:
                role, style, pause = "heading", "chapterTitle", 650
                p["headingLevel"] = 2
                p["ttsText"] = old["text"] if old["text"].endswith((".", "!", "?")) else old["text"] + "."
            elif ordinal in SCENE_BREAKS:
                mode, reason, style = ("pause", "sceneBreak", "sceneBreak") if ordinal in {47,57,671} else ("skip","sceneBreakContinuation","sceneBreakContinuation")
                pause = 650 if mode == "pause" else 0
            elif ordinal in EDITORIAL:
                style = "editorialNote"
            elif any(lo <= ordinal <= hi for lo, hi in VERSE):
                style, pause = "verseLine", 80
            elif old["text"] == "THE END":
                role, style, pause = "heading", "closing", 800
                p["ttsText"] = "The end."
            elif ordinal in (420,421,422):
                style, pause = "addressLine", 80
            if body and j >= 2 and alignment is not None:
                corrected = alignment[j-2]
                if corrected != old["text"] and compact(corrected) == compact(old["text"]):
                    p["sourceText"] = old["text"]
                    p["text"] = corrected
            if body and ordinal in (282,283):
                # The Gutenberg text has “Unimportant” as one word.
                fixed = re.sub(r"\bUn important\b","Unimportant",p["text"])
                if fixed != p["text"]:
                    p.setdefault("sourceText",old["text"])
                    p["text"] = fixed
            p["role"] = role
            p["presentation"] = {"style":style, "visibleInMainReader": style not in {"sourceInfo","sceneBreakContinuation"}}
            p["narration"] = {"mode": mode, "pauseAfterMs": pause if mode in {"read","pause"} else 0}
            if mode == "read" and style == "chapterNumber":
                p["narration"]["pauseBeforeMs"] = 550
            if style == "verseLine":
                p["presentation"]["verseGroup"] = next(f"verse-{lo}" for lo,hi in VERSE if lo<=ordinal<=hi)
                if 488 <= ordinal <= 531:
                    p["presentation"]["layoutHint"] = "extended-tail-poem"
                    p["narration"]["pauseAfterMs"] = 0 if ordinal<531 else 250
                    p["narration"]["joinWithNext"] = ordinal < 531
            if reason:
                p["narration"]["reason"] = reason
            if mode != "read":
                p["skip"] = True
            else:
                t = p.get("ttsText", p["text"]).strip()
                ends = sentence_ends(t)
                if len(ends)>1:
                    p["ttsSentenceEnds"] = ends
                if "ttsText" in p and p["ttsText"] != p["text"]:
                    p["narration"]["highlightMode"] = "block"
            out.append(p)
        section = {"id":sid,"chapterIndex":number,"kind":kind,"title":chapter_title,"firstOrder":begin,"endOrderExclusive":len(out),"sourcePath":ch["sourcePath"]}
        sections.append(section)
        chapter_records[number] = out[begin:len(out)]
        if body:
            navigation.append({"chapterNumber":number,"title":chapter_title,"sectionId":sid,"targetId":out[begin+1]["id"],"targetOrder":begin+1})
            comparisons.append({"chapter":number,"title":chapter_title,"wordSequenceMatchesSource":True,"wordCount":len(source_words),"sourceWordSequenceSha256":sha(" ".join(source_words)),"whitespaceAlignment": alignment is not None,"bodyRecords":len(ps)-1,"narratedRecords":sum(not p.get("skip") for p in out[begin:len(out)])})
        ch = dict(ch, chapterIndex=number, sectionId=sid, kind=kind, title=chapter_title)
        b["chapters"][number] = ch
    b["paragraphs"] = out
    b["edition"] = {"profile":PROFILE,"sourceGeneratedAt":original["generatedAt"],"revision":1,"sourceUrl":SOURCE_URL,"sourceEdition":"Millennium Fulcrum Edition 3.0","sourceIdentity":"Project Gutenberg ebook 11","sourceOriginalIntegrity":original["integrity"]["sha256"],"verificationDate":"2026-12-18","contentPolicy":"Retains all source records; visual/navigation and narration roles are separate. Source license retained in end matter.", "offsetUnit":"UTF-16 code units"}
    b["sections"] = sections
    b["navigation"] = navigation
    b["generatedAt"] = "2026-12-18T13:42:00Z"
    b["extraction"]["strategy"] = "curated-verified-chapter-order"
    assert len(out) == len(original["paragraphs"])
    assert [p["order"] for p in out] == list(range(len(out)))
    assert len({p["id"] for p in out}) == len(out)
    assert {p["legacyOrder"] for p in out} == set(range(len(out)))
    for p in out:
        old = original["paragraphs"][p["legacyOrder"]]
        assert p.get("sourceText",p["text"]) == old["text"]
        assert p.get("skip",False) == (p["narration"]["mode"] != "read")
        if not p.get("skip"):
            assert p["text"].strip()
    for item in navigation:
        p = out[item["targetOrder"]]
        assert p["id"] == item["targetId"] and not p.get("skip") and p["role"] == "heading"
    for c in comparisons:
        n=c["chapter"]
        ps=chapter_records[n]
        assert all(not p.get("skip") for p in ps[1:] if p["narration"]["mode"]=="read")
        assert words(" ".join(p["text"] for p in ps[2:])) == words(" ".join(source[n-1]["lines"]))
    flattened = flatten(out)
    b["integrity"] = {"sha256":sha(flattened),"characterCount":len(flattened),"wordCount":len(flattened.split())}
    manifest = json.loads(args.manifest.read_text(encoding="utf-8-sig"))
    entry = next(book for book in manifest["books"] if book["id"]=="pg11")
    assert entry["sha256"] == original["integrity"]["sha256"]
    entry.update(b["integrity"],chapterCount=len(b["chapters"]),paragraphCount=len(out))
    manifest["generatedAt"] = b["generatedAt"]
    report={"bookId":"pg11","sourceUrl":SOURCE_URL,"recordCount":len(out),
            "beforeNarrated":sum(not p.get("skip") for p in original["paragraphs"]),
            "afterNarrated":sum(not p.get("skip") for p in out),
            "sourceRecordsAccountedFor":len(out),"textRepairs":sum("sourceText" in p for p in out),
            "beforeBodyChapters":sum(any(not p.get("skip") for p in original["paragraphs"] if p["chapterIndex"]==by_number[n]["chapterIndex"]) for n in range(1,13)),
            "afterBodyChapters":len(navigation),"chapterComparisons":comparisons,
            "narrationModes":dict(Counter(p["narration"]["mode"] for p in out)),
            "integrity":b["integrity"]}
    for path,data in [(args.output,b),(args.manifest_output,manifest),(args.report,report)]:
        path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
