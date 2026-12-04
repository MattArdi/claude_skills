#!/usr/bin/env python3
"""Find Start2 entities in the contract (helps the role guess) and flag any that are not on Start2's entity list.

Usage: match_entities.py <document.json> [start2_entities.json]
KNOWN: a listed entity name or alias (references/start2_entities.json) appears in the text, ignoring case and
       punctuation; this also finds names without "Start2" in them (the Chinese entity, Korean and Japanese names).
FLAG:  any other name containing "Start2", in any case, including "Start2" or "Start2 Group" on their own (several
       entities share that name). Ask in the one intake message (rubric section 1a) whether that entity is ours and
       in what role; do not stop the review again for it.
No hit does not mean Start2 is absent: guess the role from the text (see references/rubric.md).
"""
import json
import re
import sys
from pathlib import Path

SUFFIX = re.compile(r"\b(pte\.?|ltd\.?|limited|gmbh|co\.?|inc\.?|llc|corp\.?|company|\(shanghai\)|\(singapore\))\b", re.I)
START2 = re.compile(r"(?:[A-Z][A-Za-z0-9&.'-]*\s+){0,3}(?:Start2|START2)(?:\s+[A-Z][A-Za-z0-9&.,'()-]*){0,5}")


def n(s): return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", SUFFIX.sub(" ", s.lower()))).strip()


def strict(s):
    """Lower case, punctuation to spaces, letters of any script kept: 'START2 GROUP PTE. LTD.' -> 'start2 group pte ltd'."""
    return " ".join(re.sub(r"[^\w]+", " ", s.lower()).replace("_", " ").split())


def load(ent_path=None):
    ent_path = ent_path or Path(__file__).parent.parent / "references" / "start2_entities.json"
    ents = json.load(open(ent_path))["entities"]
    keys = {}
    for e in ents:
        for x in [e["name"]] + e.get("aliases", []):
            if len(strict(x)) >= 4: keys[strict(x)] = e["name"]
    return ents, dict(sorted(keys.items(), key=lambda kv: -len(kv[0])))  # longest alias first


def classify(name, keys):
    """The listed entity a candidate name contains, else None."""
    s = f" {strict(name)} "
    return next((v for k, v in keys.items() if f" {k} " in s), None)


def known_in(text, keys):
    """Listed entities named anywhere in text: [(entity, start offset in strict text)]."""
    s = f" {strict(text)} "
    return [(v, s.find(f" {k} ")) for k, v in keys.items() if f" {k} " in s]


def main(doc_path, ent_path=None):
    doc = json.load(open(doc_path)); ents, keys = load(ent_path)
    known, flagged = {}, {}
    for p in doc["paragraphs"]:
        for ent, _ in known_in(p["text"], keys):
            known.setdefault(ent, (p["page"], p["text"][:100]))
        for m in START2.finditer(p["text"]):
            cand = m.group(0).strip(" ,.")
            if not classify(cand, keys) and not known_in(p["text"], keys):
                flagged.setdefault(cand, (p["page"], p["text"][:100]))
    for name, (pg, snip) in known.items(): print(f"KNOWN {name} p.{pg}: {snip}")
    for name, (pg, snip) in flagged.items(): print(f"FLAG  {name!r} p.{pg}: {snip}")
    if flagged:
        print("ASK IN THE INTAKE MESSAGE: whether the flagged name is a Start2 entity of ours and in what role.")
    if not known and not flagged:
        print("no Start2 name found: guess the role from the text")


if __name__ == "__main__":
    main(*sys.argv[1:3])
