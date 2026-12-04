#!/usr/bin/env python3
"""Copy the contract with one comment per flagged quote, so reviewers see each finding where it applies.

Usage: annotate_contract.py <contract.pdf|.docx> <review.json> <out.pdf|.docx> [--author NAME]

Every finding with a real quote (not a placeholder such as "(clause absent)") becomes a comment anchored on each
excerpt of its quote ('...' separates excerpts), formatted:
    Severity: C|H|M|L      (Critical, High, Medium, Low)
    Issue: the finding's first Issue point
    Action: the finding's Action
with the three labels in bold (Word comments; rich text in PDF viewers that support it, plain text elsewhere).
Each PDF comment is written as Acrobat writes its own, so readers treat it as an editable note: a pop-up note window,
a unique ID (/NM), creation and modified dates, and an appearance stream for the highlight or note icon.

PDF: each excerpt is highlighted and the comment sits on the highlight. Word positions come from `pdftotext
-bbox-layout`. A page with no text layer (scanned or image-only) gets a sticky note in the left margin instead,
saying the quote is on that page. The copy is written as an incremental update, so an existing digital signature
still covers the original bytes; viewers may say the document changed after signing.
DOCX: a Word comment is anchored on the quoted words (tracked insertions included); when the words cannot be isolated, on
the whole paragraph. Each new comment is registered as a modern Word comment owned by the author (see register_comments).
The author is the label shown on each comment (default "Contract review"). Anyone can delete or resolve the comments;
whether Word lets another user edit them depends on the Word version (see README).
Prints one line per quote that could not be placed, then a count. Nothing leaves the machine.
"""
import html
import json
import re
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape

SEV_LETTER = {"Critical": "C", "High": "H", "Medium": "M", "Low": "L"}
SEP = re.compile(r"(?:^|\s)(?:\.\.\.|…)(?=\s|$)")
COLOURS = {"Critical": (0.96, 0.55, 0.55), "High": (0.98, 0.78, 0.45), "Medium": (1.0, 0.93, 0.45), "Low": (0.70, 0.85, 0.97)}


def points(v):
    if isinstance(v, list): return [str(x).strip() for x in v if str(x).strip()]
    return [v.strip()] if isinstance(v, str) and v.strip() else []


def comment_lines(f):
    """[(label, text)] for the comment body."""
    issue = points(f.get("issue"))
    action = points(f.get("action"))
    return [("Severity:", SEV_LETTER.get(f.get("severity"), f.get("severity") or "")),
            ("Issue:", issue[0] if issue else ""),
            ("Action:", " ".join(action))]


def excerpts(quote):
    return [s.strip() for s in SEP.split(quote.replace("**", "")) if s.strip()]


def tokens(text):
    """Lower-case alphanumeric tokens; curly quotes and dashes are ignored."""
    return [t for t in re.split(r"[^0-9a-z]+", text.lower().replace("’", "'").replace("'", "")) if t]


def pages_in(where):
    """Page numbers named in a Where cell: '21.6 (p. 7); Annex B (p. 15)' -> [7, 15]."""
    out = []
    for m in re.finditer(r"\bpp?\.\s*([\d,\s–-]+)", where or ""):
        for part in re.split(r"[,\s]+", m.group(1)):
            if re.fullmatch(r"\d+[–-]\d+", part):
                a, b = map(int, re.split(r"[–-]", part)); out += list(range(a, b + 1))
            elif part.isdigit():
                out.append(int(part))
    return out


# ---------------------------------------------------------------- PDF
def pdf_words(pdf):
    """{page: (height, [(token, x0, y0, x1, y1, line_id)])} from pdftotext -bbox-layout (y measured from the top)."""
    xml = subprocess.run(["pdftotext", "-bbox-layout", pdf, "-"], capture_output=True, text=True).stdout
    pages = {}
    for n, pm in enumerate(re.finditer(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', xml, re.S), 1):
        words, line_id = [], 0
        for lm in re.finditer(r"<line [^>]*>(.*?)</line>", pm.group(3), re.S):
            line_id += 1
            for wm in re.finditer(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', lm.group(1)):
                for t in tokens(html.unescape(wm.group(5))):
                    words.append((t, *map(float, wm.groups()[:4]), line_id))
        pages[n] = (float(pm.group(2)), words)
    return pages


def find_span(words, want):
    """(start, end) indexes in words matching the token list want; exact first, then by its first and last tokens."""
    seq = [w[0] for w in words]
    n = len(want)
    if not n: return None
    for i in range(len(seq) - n + 1):
        if seq[i:i + n] == want:
            return i, i + n - 1
    k = min(6, n)
    head, tail = want[:k], want[-k:]
    for i in range(len(seq) - k + 1):
        if seq[i:i + k] != head: continue
        for j in range(i + k - 1, min(len(seq), i + 3 * n + 20)):
            if j - k + 1 >= i and seq[j - k + 1:j + 1] == tail:
                return i, j
    return None


def pdf_annotate(src, review, out, author):
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import (ArrayObject, DictionaryObject, FloatObject, NameObject, NumberObject, TextStringObject)
    reader = PdfReader(src)
    try:
        writer = PdfWriter(src, incremental=True)
    except TypeError:  # older pypdf: full rewrite
        writer = PdfWriter(clone_from=reader)
    words = pdf_words(src)
    missed, placed, notes = [], 0, {}

    from pypdf.annotations import Popup
    from pypdf.generic import BooleanObject, StreamObject
    now = datetime.now(timezone.utc).strftime("D:%Y%m%d%H%M%S+00'00'")
    rc_style = 'style="font-size:10.0pt;text-align:left;color:#000000;font-weight:{w};font-style:normal"'

    def appearance(rect, colour, quads):
        """Appearance stream (what readers draw): the highlight boxes in multiply mode, or a note icon."""
        x0, y0, x1, y1 = rect
        if quads:
            ops = ["/GS0 gs", "{:.3f} {:.3f} {:.3f} rg".format(*colour)]
            for k in range(0, len(quads), 8):
                q = quads[k:k + 8]
                ops.append(f"{q[4]:.2f} {q[5]:.2f} {q[2] - q[0]:.2f} {q[1] - q[5]:.2f} re f")
            res = DictionaryObject({NameObject("/ExtGState"): DictionaryObject({NameObject("/GS0"): DictionaryObject({
                NameObject("/Type"): NameObject("/ExtGState"), NameObject("/BM"): NameObject("/Multiply"),
                NameObject("/CA"): FloatObject(1), NameObject("/ca"): FloatObject(1)})})})
        else:  # a filled speech-bubble square with a border, drawn in the rating colour
            w, h = x1 - x0, y1 - y0
            ops = ["{:.3f} {:.3f} {:.3f} rg 0 0 0 RG 0.6 w".format(*colour), f"0.5 0.5 {w - 1:.2f} {h - 1:.2f} re B",
                   f"3 {h * 0.65:.2f} m {w - 3:.2f} {h * 0.65:.2f} l 3 {h * 0.45:.2f} m {w - 3:.2f} {h * 0.45:.2f} l S"]
            res = DictionaryObject()
        s = StreamObject()
        s.set_data("\n".join(ops).encode())
        s.update({NameObject("/Type"): NameObject("/XObject"), NameObject("/Subtype"): NameObject("/Form"),
                  NameObject("/BBox"): ArrayObject([FloatObject(v) for v in ((x0, y0, x1, y1) if quads else (0, 0, x1 - x0, y1 - y0))]),
                  NameObject("/Resources"): res})
        return writer._add_object(s)

    def add(page_no, subtype, rect, f, quads=None):
        lines = comment_lines(f)
        plain = "\n".join(f"{a} {b}" for a, b in lines)
        rich = ('<?xml version="1.0"?><body xmlns="http://www.w3.org/1999/xhtml" xmlns:xfa="http://www.xfa.org/schema/xfa-data/1.0/" '
                'xfa:APIVersion="Acrobat:23.0.0" xfa:spec="2.0.2">'
                + "".join(f'<p dir="ltr"><span dir="ltr" {rc_style.format(w="bold")}>{escape(a)}</span>'
                          f'<span dir="ltr" {rc_style.format(w="normal")}> {escape(b)}</span></p>' for a, b in lines) + "</body>")
        colour = COLOURS.get(f.get("severity"), (1, 1, 0))
        d = DictionaryObject({
            NameObject("/Type"): NameObject("/Annot"), NameObject("/Subtype"): NameObject(subtype),
            NameObject("/Rect"): ArrayObject([FloatObject(x) for x in rect]),
            NameObject("/Contents"): TextStringObject(plain), NameObject("/RC"): TextStringObject(rich),
            NameObject("/T"): TextStringObject(author), NameObject("/Subj"): TextStringObject("Comment"),
            NameObject("/NM"): TextStringObject(str(uuid.uuid4())),
            NameObject("/M"): TextStringObject(now), NameObject("/CreationDate"): TextStringObject(now),
            NameObject("/C"): ArrayObject([FloatObject(c) for c in colour]),
            NameObject("/CA"): FloatObject(1), NameObject("/F"): NumberObject(4),
        })
        if quads:
            d[NameObject("/QuadPoints")] = ArrayObject([FloatObject(x) for x in quads])
        else:
            d[NameObject("/Name")] = NameObject("/Comment")
            d[NameObject("/Open")] = BooleanObject(False)
        d[NameObject("/AP")] = DictionaryObject({NameObject("/N"): appearance(rect, colour, quads)})
        parent = writer.add_annotation(page_number=page_no - 1, annotation=d)
        pw = float(writer.pages[page_no - 1].mediabox.width)
        top = max(rect[3], 200)
        pop = Popup(rect=(pw - 200, top - 120, pw, top), parent=parent, open=False)
        pop[NameObject("/F")] = NumberObject(28)  # print, no zoom, no rotate: as Acrobat writes pop-ups
        writer.add_annotation(page_number=page_no - 1, annotation=pop)

    for f in review.get("findings", []):
        q = f.get("quote") or ""
        if not q or q.startswith("("):
            continue
        prefer = pages_in(f.get("where"))
        for ex in excerpts(q):
            want = tokens(ex)
            hit = None
            # a list label ("e.", "b.", "21.6") is often laid out apart from its text: retry without it
            tries = [want] + [want[k:] for k in (1, 2) if len(want) > k + 3 and all(len(x) <= 3 for x in want[:k])]
            for w in tries:
                for p in prefer + [p for p in words if p not in prefer]:
                    if p in words and (span := find_span(words[p][1], w)):
                        hit = (p, span); break
                if hit: break
            if not hit:
                blank = [p for p in prefer if p in words and len(words[p][1]) < 40]  # image page: no text to anchor on
                if blank:
                    p = blank[0]
                    k = notes.get(p, 0); notes[p] = k + 1
                    h = words[p][0]
                    add(p, "/Text", [6, h - 60 - 22 * k, 24, h - 42 - 22 * k], f)
                    placed += 1
                else:
                    missed.append(f"{f.get('clause')} ({f.get('where')}): {ex[:70]!r}")
                continue
            p, (i, j) = hit
            h, ws = words[p]
            quads, xs, ys = [], [], []
            by_line = {}
            for w in ws[i:j + 1]:
                by_line.setdefault(w[5], []).append(w)
            for ln in by_line.values():
                x0, x1 = min(w[1] for w in ln), max(w[3] for w in ln)
                top, bot = h - min(w[2] for w in ln), h - max(w[4] for w in ln)
                quads += [x0, top, x1, top, x0, bot, x1, bot]
                xs += [x0, x1]; ys += [top, bot]
            add(p, "/Highlight", [min(xs), min(ys), max(xs), max(ys)], f, quads)
            placed += 1
    with open(out, "wb") as fh:
        writer.write(fh)
    return placed, missed


# ---------------------------------------------------------------- DOCX
def docx_annotate(src, review, out, author):
    import copy
    from docx import Document
    doc = Document(src)
    paras = list(doc.paragraphs)
    for t in doc.tables:
        for row in t.rows:
            for c in row.cells:
                paras += c.paragraphs
    missed, placed, new_ids = [], 0, []
    initials = "".join(w[0] for w in author.split()[:2]).upper() or "CR"

    def split_run(run, at):
        """Split run at character offset at; return the new right-hand run."""
        text = run.text
        new = copy.deepcopy(run._r)
        run._r.addnext(new)
        run.text = text[:at]
        from docx.text.run import Run
        right = Run(new, run._parent)
        right.text = text[at:]
        return right

    from docx.oxml.ns import qn
    from docx.text.run import Run

    def visible(p):
        """Every run the reader sees, in order: direct runs and runs inside tracked insertions or hyperlinks, but
        not tracked deletions. Returns [(Run, direct)] where direct runs can be split and anchored on."""
        direct = {id(r._r) for r in p.runs}
        out = []
        for r in p._p.iter(qn("w:r")):
            if any(a.tag == qn("w:del") for a in r.iterancestors()):
                continue
            out.append((Run(r, p), id(r) in direct))
        return out

    def runs_for(p, start, end):
        """Direct runs covering [start, end) of the visible text, split at the edges. Runs inside a tracked
        insertion cannot carry a comment boundary, so the range is anchored on the direct runs around them."""
        pos, out = 0, []
        for r, direct in visible(p):
            a, b = pos, pos + len(r.text)
            pos = b
            if b <= start or a >= end or not r.text or not direct:
                continue
            if a < start:
                r = split_run(r, start - a); a = start
            if b > end:
                split_run(r, end - a)
            out.append(r)
        return out

    def quotes(s):  # one character for one, so offsets into the paragraph text stay valid
        return s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')

    for f in review.get("findings", []):
        q = f.get("quote") or ""
        if not q or q.startswith("("):
            continue
        for ex in excerpts(q):
            target = None
            rx = re.compile(r"\s+".join(re.escape(w) for w in quotes(ex).split()))
            for p in paras:
                m = rx.search(quotes("".join(r.text for r, _ in visible(p)))) if p.runs else None
                if m:
                    target = runs_for(p, m.start(), m.end()); break
            if not target:
                wt = tokens(ex)
                for p in paras:
                    pt = tokens("".join(r.text for r, _ in visible(p)))
                    if wt and any(pt[i:i + len(wt)] == wt for i in range(len(pt) - len(wt) + 1)) and p.runs:
                        target = list(p.runs); break
            if not target:
                missed.append(f"{f.get('clause')} ({f.get('where')}): {ex[:70]!r}")
                continue
            c = doc.add_comment(target, text="", author=author, initials=initials)
            new_ids.append(c.comment_id)
            cp = c.paragraphs[0]
            for k, (label, body) in enumerate(comment_lines(f)):
                if k: cp = c.add_paragraph()
                cp.add_run(label + " ").bold = True
                cp.add_run(body)
            placed += 1
    doc.save(out)
    register_comments(out, author, new_ids)
    return placed, missed


W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W, "w14": "http://schemas.microsoft.com/office/word/2010/wordml",
      "w15": "http://schemas.microsoft.com/office/word/2012/wordml",
      "w16cid": "http://schemas.microsoft.com/office/word/2016/wordml/cid",
      "w16cex": "http://schemas.microsoft.com/office/word/2018/wordml/cex"}
PEOPLE_REL = "http://schemas.microsoft.com/office/2011/relationships/people"
PEOPLE_CT = "application/vnd.openxmlformats-officedocument.wordprocessingml.people+xml"


def register_comments(path, author, ids):
    """Make the new comments full modern Word comments owned by `author`.

    Word decides who may edit a modern comment from the author identity in word/people.xml. The author is recorded
    there as a local identity (providerId "None", userId = the name), which is what Word uses when the user name is
    set under File > Options > General with "Always use these values regardless of sign in to Office" ticked. When
    the file already keeps the modern-comment parts (commentsExtended, commentsIds, commentsExtensible), each new
    comment is added to them too, as Word does for comments typed in Word."""
    import random
    import zipfile
    from lxml import etree
    q = lambda p, n: f"{{{NS[p]}}}{n}"  # noqa: E731
    with zipfile.ZipFile(path) as z:
        parts = {n: z.read(n) for n in z.namelist()}
    used = set(re.findall(rb'paraId="([0-9A-Fa-f]{8})"', b"".join(parts.values())))
    used |= set(re.findall(rb'durableId="([0-9A-Fa-f]{8})"', b"".join(parts.values())))

    def fresh():
        while True:
            v = f"{random.randint(1, 0x7FFFFFFE):08X}"
            if v.encode() not in used:
                used.add(v.encode()); return v
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    comments = etree.fromstring(parts["word/comments.xml"])
    pairs = []
    for c in comments.findall(q("w", "comment")):
        if int(c.get(q("w", "id"))) in ids:
            last = c.findall(q("w", "p"))[-1]
            pid, did = fresh(), fresh()
            last.set(q("w14", "paraId"), pid); last.set(q("w14", "textId"), "77777777")
            pairs.append((pid, did))
    parts["word/comments.xml"] = etree.tostring(comments, xml_declaration=True, encoding="UTF-8", standalone=True)

    def append(name, make):
        if name in parts:
            root = etree.fromstring(parts[name])
            for pid, did in pairs:
                root.append(make(pid, did))
            parts[name] = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)

    def ext(pid, did):
        e = etree.Element(q("w15", "commentEx")); e.set(q("w15", "paraId"), pid); e.set(q("w15", "done"), "0"); return e

    def cid(pid, did):
        e = etree.Element(q("w16cid", "commentId")); e.set(q("w16cid", "paraId"), pid); e.set(q("w16cid", "durableId"), did); return e

    def cex(pid, did):
        e = etree.Element(q("w16cex", "commentExtensible")); e.set(q("w16cex", "durableId"), did); e.set(q("w16cex", "dateUtc"), now); return e
    append("word/commentsExtended.xml", ext)
    append("word/commentsIds.xml", cid)
    append("word/commentsExtensible.xml", cex)

    if "word/people.xml" in parts:
        people = etree.fromstring(parts["word/people.xml"])
    else:
        people = etree.Element(q("w15", "people"), nsmap={"w15": NS["w15"], "w": W})
        rels = parts["word/_rels/document.xml.rels"].decode()
        rid = max([int(x) for x in re.findall(r'Id="rId(\d+)"', rels)] + [0]) + 1
        rels = rels.replace("</Relationships>", f'<Relationship Id="rId{rid}" Type="{PEOPLE_REL}" Target="people.xml"/></Relationships>')
        parts["word/_rels/document.xml.rels"] = rels.encode()
        ct = parts["[Content_Types].xml"].decode()
        if "/word/people.xml" not in ct:
            ct = ct.replace("</Types>", f'<Override PartName="/word/people.xml" ContentType="{PEOPLE_CT}"/></Types>')
        parts["[Content_Types].xml"] = ct.encode()
    if not any(pe.get(q("w15", "author")) == author for pe in people.findall(q("w15", "person"))):
        pe = etree.SubElement(people, q("w15", "person")); pe.set(q("w15", "author"), author)
        pi = etree.SubElement(pe, q("w15", "presenceInfo")); pi.set(q("w15", "providerId"), "None"); pi.set(q("w15", "userId"), author)
    parts["word/people.xml"] = etree.tostring(people, xml_declaration=True, encoding="UTF-8", standalone=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for n, data in parts.items():
            z.writestr(n, data)


def main(argv):
    author = "Contract review"
    if "--author" in argv:
        i = argv.index("--author"); author = argv[i + 1]; argv = argv[:i] + argv[i + 2:]
    src, rev, out = argv[:3]
    review = json.load(open(rev))
    ext = Path(src).suffix.lower()
    if ext == ".pdf":
        placed, missed = pdf_annotate(src, review, out, author)
    elif ext == ".docx":
        placed, missed = docx_annotate(src, review, out, author)
    else:
        sys.exit(f"annotate_contract.py: {ext} files are not supported; only PDF and DOCX")
    for m in missed:
        print("NOT PLACED", m)
    print(f"wrote {out}: {placed} comments, {len(missed)} quotes not placed")


if __name__ == "__main__":
    main(sys.argv[1:])
