#!/usr/bin/env python3
"""Independently validate the curated Project Gutenberg PG131 edition.

Run: python scripts/validate_pg131_edition.py
Optional: --book/--manifest/--report point to staged files.
"""
import argparse
import hashlib
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

def sha(data):
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()

def words(text):
    text = unicodedata.normalize("NFKC", text).replace("’", "'").replace("‘", "'").lower()
    return re.findall(r"[^\W_]+(?:'[^\W_]+)*", text)

def main():
    root = Path(__file__).resolve().parents[1]
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--book", type=Path, default=root/"json/christian/the_pilgrims_progress_by_john_bunyan.json")
    p.add_argument("--manifest", type=Path, default=root/"json/manifest.json")
    p.add_argument("--report", type=Path, default=root/"editorial/pg131-validation.json")
    args = p.parse_args()
    raw = args.book.read_bytes()
    b = json.loads(raw)
    m = json.loads(args.manifest.read_bytes())
    r = json.loads(args.report.read_bytes())
    assert b["source"]["id"] == r["bookId"] == "pg131"
    ps = b["paragraphs"]
    assert len(ps) == r["recordCount"] == r["originalRecordsUnchanged"] == 1451
    assert [q["order"] for q in ps] == [q["legacyOrder"] for q in ps] == list(range(len(ps)))
    assert len({q["id"] for q in ps}) == len(ps)
    flat = "\n\n".join(q["text"] for q in ps)
    integrity = {"sha256": sha(flat), "characterCount": len(flat), "wordCount": len(flat.split())}
    assert integrity == b["integrity"] == r["integrity"]
    assert integrity["sha256"] == b["edition"]["sourceOriginalIntegrity"]
    # Gutenberg PG131 lines 17-2103 included the original notes, title page,
    # apology, text and conclusion. The EPUB-repeat website header is excluded.
    source_words = words(" ".join(q["text"] for q in ps[11:1390] if q["order"] != 999))
    assert len(source_words) == r["sourceWordCount"] == 58695
    assert sha(" ".join(source_words)) == r["sourceWordSequenceSha256"]
    assert len(b["navigation"]) == r["navigationEntries"] == 20
    previous = 0
    for section in b["sections"]:
        start, end = section["firstOrder"], section["endOrderExclusive"]
        assert start == previous < end <= len(ps)
        assert all(q["sectionId"] == section["id"] for q in ps[start:end])
        previous = end
    assert previous == len(ps)
    for n in b["navigation"]:
        q = ps[n["targetOrder"]]
        assert q["id"] == n["targetId"] and q["sectionId"] == n["sectionId"] and not q.get("skip")
    for q in ps:
        assert bool(q.get("skip")) == (q["narration"]["mode"] != "read")
        if q.get("skip"):
            assert not q.get("ttsText")
            continue
        units = q["text"].encode("utf-16-le")
        prev, parts = 0, []
        for start, end, replacement in q.get("speechEdits", []):
            assert prev <= start <= end <= len(units)//2
            parts.extend((units[prev*2:start*2], replacement.encode("utf-16-le")))
            prev = end
        parts.append(units[prev*2:])
        spoken = b"".join(parts).decode("utf-16-le")
        assert spoken == q.get("ttsText", q["text"]) and spoken.strip()
        assert not re.match(r"^\{\d+\}", spoken)
        for start, end, label in q.get("scriptureReferences", []):
            assert units[start*2:end*2].decode("utf-16-le") == "["+label+"]"
        ends = q.get("ttsSentenceEnds", [])
        if ends:
            assert ends == sorted(set(ends))
            assert ends[-1] == len(spoken.rstrip().encode("utf-16-le"))//2
    assert r["afterNarrated"] == sum(not q.get("skip") for q in ps)
    assert r["speakerLabels"] == sum("speaker" in q for q in ps)
    assert r["scriptureCitations"] == sum(len(q.get("scriptureReferences", [])) for q in ps)
    assert r["narrationOverrides"] == sum("ttsText" in q for q in ps)
    assert Counter(q["narration"]["reason"] for q in ps if q.get("skip")) == Counter(r["skipReasons"])
    assert all(q["narration"].get("reason") in {"marginalSummary","footnote","repeatedWebHeader"} for q in ps[261:1367] if q.get("skip"))
    assert len(m["books"]) == 89
    entry = next(q for q in m["books"] if q["id"] == "pg131")
    assert all(entry[k] == v for k,v in integrity.items())
    assert sha(raw) == entry["jsonSha256"] == r["jsonSha256"]
    assert entry["editionProfile"] == b["edition"]["profile"]
    print(f"PASS: {len(ps)} immutable records; {len(source_words)} verified source words; {len(b['navigation'])} navigation targets; all speech edits and both integrity hashes match.")

if __name__ == "__main__":
    main()
