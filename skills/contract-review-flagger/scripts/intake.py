#!/usr/bin/env python3
"""Draft the one intake message sent to the user before the review starts.

Usage: intake.py <document.json> [start2_entities.json]

Collects everything the review needs from the user, so it can run without stopping again:
  1. Start2 entity and role: known Start2 entities found, and any other "Start2" names to confirm.
  2. Outside documents the contract names (general conditions, bid, policies, links): can the user supply them?
  3. Only when the file has comments: should they be considered? (summary.consider_comments)
Text in another language is not mentioned at intake; it is flagged on the Checks sheet (rubric section 0).
Every contract is treated as not yet signed, so the purpose of the review is not asked. Legal terms are always explained
in plain words (summary.explain_terms true), so that is not asked either; set it false only if the requester asks.
Prints a draft of the questions only. Claude fills the bracketed prompts (the role guess, documents the patterns missed)
inside the questions and deletes the brackets, then sends the questions as one message with nothing
else: no introduction, no first-read summary or observations, no notes, no closing line. It waits for the answer and
records it in review.json (summary.consider_comments, documents_not_supplied).
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from match_entities import START2, classify, known_in, load as load_entities, n  # noqa: E402
from run_checks import ANNEX_HEAD, ANNEX_PLURAL, ANNEX_REF, doc_refs  # noqa: E402

UPPER = re.compile(r"START2(?:\s+[A-Z0-9&.,'()-]+){0,4}")  # cover pages often print the name in capitals
EDGE = {"address", "about", "sent", "to", "a", "b", "c", "d", "the", "our", "and", "of", "company"}
TRIGGER = re.compile(r"^(?:apply to|forms? part|incorporated|as amended|available|constitutes?|shall form|forms? (?:an? )?integral)", re.I)  # wording, not a document name


def core(name):
    """'Start2 Group Pte. Ltd. Sent' and 'About Start2 Group' both become 'start2 group'."""
    words = n(name).split()
    while words and words[0] in EDGE: words.pop(0)
    while words and words[-1] in EDGE: words.pop()
    return " ".join(words)


def snippet(text, start):
    """The sentence around a trigger phrase, cut to about 100 characters."""
    a = max(text.rfind(". ", 0, start) + 2, 0)
    return re.sub(r"\s+", " ", text[a:a + 100]).strip() + "..."


def main(doc_path, ent_path=None):
    doc = json.load(open(doc_path))
    ents, keys = load_entities(ent_path)

    known, flagged, docs = {}, {}, {}
    for p in doc["paragraphs"]:
        listed = known_in(p["text"], keys)  # listed entities, including names without "Start2" in them
        for ent, _ in listed:
            known.setdefault(ent, set()).add(p["page"])
        for m in list(START2.finditer(p["text"])) + list(UPPER.finditer(p["text"])):
            cand = m.group(0).strip(" ,.")
            if classify(cand, keys) or listed:
                continue
            key = core(cand) or n(cand)
            flagged.setdefault(key, [cand, set()])[1].add(p["page"])
        for m in doc_refs(p["text"]):
            name = re.sub(r"\s+", " ", m.group(0)).strip()
            if TRIGGER.match(name):
                name = snippet(p["text"], m.start())
            docs.setdefault(name.lower(), (name, set()))[1].add(p["page"])
    heads = {(m.group(1).lower(), m.group(2)) for p in doc["paragraphs"] for m in [ANNEX_HEAD.match(p["text"])] if m and len(p["text"]) <= 140}
    for p in doc["paragraphs"]:  # annexes cited but not present
        for m in ANNEX_REF.finditer(p["text"]):
            if (m.group(1).lower(), m.group(2)) not in heads:
                docs.setdefault(f"{m.group(1)} {m.group(2)}".lower(), (f"{m.group(1)} {m.group(2)} (cited, not attached)", set()))[1].add(p["page"])
        if not heads:
            for m in ANNEX_PLURAL.finditer(p["text"]):
                docs.setdefault(m.group(1).lower(), (f"{m.group(1)} (cited, none attached)", set()))[1].add(p["page"])
    comments = doc.get("comments") or []

    def pp(pages):
        pages = sorted(p for p in pages if p is not None)
        return ("p. " if len(pages) == 1 else "pp. ") + ", ".join(map(str, pages)) if pages else "no page numbers"
    if known:  # shorthand for the listed entity already named ("Start2", "Start2 Group's", "About Start2 Group")
        flagged = {k: v for k, v in flagged.items() if re.sub(r"\b(?:s|group|website|team|office)\b", "", k).strip() != "start2"}
    listed = [f"{name} ({pp(pages)})" for name, pages in known.items()]
    other = [f"'{name}' ({pp(pages)})" for name, pages in flagged.values()]
    role = "[the party and role you guess, for example the Provider]"
    if listed:
        head = f"{', '.join(listed)} {'is a listed Start2 entity' if len(listed) == 1 else 'are listed Start2 entities'}. "
        head += f"Is {', '.join(other)} ours too, and is Start2 {role}?" if other else f"Is Start2 {role}?"
    else:
        head = (f"Is {', '.join(other)} our entity" if other else "Which Start2 entity is ours") + f", and is Start2 {role}?"
    out = ["1. Start2 entity and role: " + head]
    out += ["", "2. Can you send any of these documents the contract names but does not attach?"]
    for name, pages in sorted(docs.values(), key=lambda x: min((p or 0) for p in x[1])):
        out.append(f"   - {name} ({pp(pages)})")
    out.append("   [Remove names that are attached or are only statutes or arbitration rules; add any the patterns missed.]")
    if comments:
        authors = ", ".join(sorted({c.get("author") or "unknown" for c in comments}))
        out += ["", f"3. Should the {len(comments)} comment(s) in the file (by {authors}) be considered? (Yes or No)"]
    print("\n".join(out))


if __name__ == "__main__":
    main(*sys.argv[1:3])
