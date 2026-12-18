#!/usr/bin/env python3
"""Validate a curated pg11 payload against independently recorded source word hashes."""
import argparse
import hashlib
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

def digest(s): return hashlib.sha256(s.encode("utf-8")).hexdigest()
def words(s):
    s=unicodedata.normalize("NFKC",s).replace("’","'").lower()
    return re.findall(r"[^\W_]+(?:'[^\W_]+)*", s)

def main():
    root=Path(__file__).resolve().parents[1]
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--book",type=Path,default=root/"json/children/alice_s_adventures_in_wonderland_by_lewis_carroll.json")
    p.add_argument("--manifest",type=Path,default=root/"json/manifest.json")
    p.add_argument("--report",type=Path,default=root/"editorial/pg11-validation.json")
    args=p.parse_args()
    book,manifest,report=(json.loads(f.read_text(encoding="utf-8-sig")) for f in (args.book,args.manifest,args.report))
    ps=book["paragraphs"]; nav=book["navigation"]
    assert book["source"]["id"]=="pg11" and book["edition"]["profile"]=="lexavox-curated-audiobook-v1"
    assert len(ps)==report["recordCount"]==1067
    assert sorted(x["legacyOrder"] for x in ps)==list(range(len(ps)))
    restored=sorted(ps,key=lambda x:x["legacyOrder"])
    assert digest("\n\n".join(x.get("sourceText",x["text"]) for x in restored))==book["edition"]["sourceOriginalIntegrity"]
    assert len({x["id"] for x in ps})==len(ps)
    assert [x["order"] for x in ps]==list(range(len(ps)))
    assert [x["chapterNumber"] for x in nav]==list(range(1,13))
    assert [x["chapterIndex"] for x in book["chapters"]]==list(range(15))
    assert sum(x["paragraphCount"] for x in book["chapters"])==len(ps)
    for ch,source in zip(nav,report["chapterComparisons"],strict=True):
        h=ps[ch["targetOrder"]]
        assert h["id"]==ch["targetId"] and not h.get("skip") and h["role"]=="heading"
        blocks=[x for x in ps if x["sectionId"]==ch["sectionId"]]
        assert blocks[1]["id"]==h["id"]
        actual=words(" ".join(x["text"] for x in blocks[2:]))
        assert len(actual)==source["wordCount"] and digest(" ".join(actual))==source["sourceWordSequenceSha256"]
        assert all(x["narration"]["mode"]=="read" or x["narration"]["reason"] in {"sceneBreak","sceneBreakContinuation","repeatedWebHeader"} for x in blocks)
    for x in ps:
        assert bool(x.get("skip"))==(x["narration"]["mode"]!="read")
        if x.get("ttsSentenceEnds"):
            end=len(x.get("ttsText",x["text"]).strip().encode("utf-16-le"))//2
            assert x["ttsSentenceEnds"][-1]==end and x["ttsSentenceEnds"]==sorted(set(x["ttsSentenceEnds"]))
    spoken=[x for x in ps if not x.get("skip")]
    assert len(spoken)==report["afterNarrated"] and spoken[-1]["text"]=="THE END"
    assert not any("Project Gutenberg" in x["text"] for x in spoken)
    assert all(not re.fullmatch(r"[\s*]+",x["text"]) for x in spoken)
    assert Counter(x["narration"]["mode"] for x in ps)==Counter(report["narrationModes"])
    flat="\n\n".join(x["text"] for x in ps)
    integrity={"sha256":digest(flat),"characterCount":len(flat),"wordCount":len(flat.split())}
    assert integrity==book["integrity"]==report["integrity"]
    entry=next(x for x in manifest["books"] if x["id"]=="pg11")
    assert all(entry[k]==v for k,v in integrity.items())
    assert entry["paragraphCount"]==len(ps) and entry["chapterCount"]==len(book["chapters"])
    print(f"PASS pg11: {len(nav)} source-verified chapters; {len(ps)} original records recoverable; {len(spoken)} narrated; integrity matches manifest.")
if __name__=="__main__": main()
