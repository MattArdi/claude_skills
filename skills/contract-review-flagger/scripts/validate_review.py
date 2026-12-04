#!/usr/bin/env python3
"""Validate review.json before it is rendered: schema, severity sanity and quote verification.

Usage: validate_review.py <standards.json> <review.json> [document.json]

Errors (exit 1): bad enumerations, unknown clause IDs, missing required fields, quotes not found in a text document.
Warnings: severity differs from the rule (including the one-level raise for subjective wording and the clause-specific
severities for FEE, LOL and COSTREC in rubric section 4a, which need severity_reason to name the row, and the High floor
for money findings), a missing severity_reason or one whose 'Result:' step differs from the severity, a Missing, Partial or
Deviant finding on a clause whose coverage verdict is Conforming or N/A, a non-conforming
verdict without a finding, a failed check without a finding, quotes that cannot be verified because the document is
scanned (verify the cited page by eye), quotes cut off mid-sentence or with nothing in **bold**, an Issue that is not a list
of two to four simple points, an Action that is more than one short first step, command text left in Action, documents not
supplied without a finding, legal terms or clause codes left unexplained (plain_language.py, unless summary.explain_terms is false),
an Issue that states or justifies the severity or verdict, a no-action finding not lowered one level,
document references that miss a paragraph where the document is named, a Not supplied coverage verdict without a
matching document finding, a failed check with neither an Execution finding nor covered_by, other-language text without
check 5 'Cannot verify' and a Critical Check 5 finding, comments without summary.consider_comments, a check without a
location, a short coverage note, a playbook row with no client_screen decision, and an Issue figure (days, months, %)
missing from its quote.
Quotes starting with "(" are placeholders such as "(clause absent)" and are not verified. **bold** markers are
ignored when quotes are matched against the document.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from subjective import find as find_subjective  # noqa: E402
from plain_language import load as load_terms, scan as scan_terms  # noqa: E402
from find_references import matches as find_mentions  # noqa: E402
from run_checks import other_language  # noqa: E402

SEV = ["Low", "Medium", "High", "Critical"]
TYPES = {"Missing", "Partial", "Deviant", "Client: Reject", "Client: Escalate", "Client: Conditional", "Client: Accept",
         "Unclassified clause", "Commercial", "Execution", "Not supplied", "Other"}
VERDICTS = {"Conforming", "Partial", "Deviant", "Missing", "Not supplied", "N/A"}
RESULTS = {"Pass", "Fail", "N/A", "Cannot verify"}
ROLE = {"Provider", "Buyer", "Other"}
CTYPE = {"Service", "Funding", "Vendor", "Other"}
REQ_SUMMARY = ["contract", "file", "contract_type", "paper", "our_entity", "our_role", "role_basis", "counterparty"]
# point form (rubric section 9): Issue is 2 to 4 simple points (1 or 2 for Low and no-action findings), each up to
# 25 words; Action is one point of up to 15 words (Start2's first step)
MAX_POINTS = 4
MIN_POINTS = 2
ISSUE_WORDS = 25
ACTION_WORDS = 15
FALLBACK = re.compile(r"\b(?:if (?:the \w+ |they |it |\w+ )?(?:declines?|refuses?|rejects?|resists?|says? no|disagrees?)|fallback|otherwise|failing that)\b", re.I)
# Money findings are at least High (rubric section 8): these clause IDs, Commercial findings, these playbook rows, and any
# finding with "money": true.
MONEY_IDS = {"FEE", "SETOFF", "LATEPAY", "COSTREC", "LOL", "INDEM"}
MONEY_TYPES = {"Commercial"}
MONEY_ROWS = {"Clawback / refund on underperformance", "Most-favoured-client / benchmarking pricing",
              "Unlimited liability, or liability tied to client's total spend across all engagements",
              "Payment terms beyond 30 days, or tied to client's own downstream funding",
              "Payment suspension or clawback based on an alleged misstatement",
              "Revenue contingent on a minimum threshold (e.g. minimum confirmed participants or bookings)",
              "Liquidated damages or a fixed penalty per breach"}
RATING = re.compile(r"\b(?:rated|rates? (?:this|it)|base severity|raised one level|lowered one level|severity of"
                    r"|gives (?:Low|Medium|High|Critical)\b|is (?:Low|Medium|High|Critical)\b|at (?:Low|Medium|High|Critical)\.?$"
                    r"|at (?:Low|Medium|High|Critical)[.;]|this is (?:Partial|Deviant|Conforming)\b)", re.I | re.M)
# Severities allowed besides the base rule. RULE_ALT: section 8 rules (anti-bribery raised for a government counterparty).
# ALT_4A: clause-specific rows in rubric section 4a; severity_reason must name the row ("4a").
RULE_ALT = {("ABC", "Missing"): ("Medium",)}
ALT_4A = {("FEE", "Deviant"): ("Low", "Medium", "High"), ("FEE", "Partial"): ("Medium",), ("LOL", "Deviant"): ("Low", "High"),
          ("SCOPE", "Partial"): ("High",),
          ("COSTREC", "Deviant"): ("Medium", "Critical")}
# Excerpts in a quote are joined by an ellipsis with a space on each side (or at the start or end of the quote).
# Ellipses inside a fill-in such as "[....]" or "………," are contract text, not separators.
SEP = re.compile(r"(?:^|\s)(?:\.\.\.|…)(?=\s|$)")


def excerpts(q):
    return [s for s in SEP.split(q) if s.strip()]


# Figures with units in an Issue sentence about the contract (not about the Start2 standard) should appear in the quote.
FIGURE = re.compile(r"\b(\d+(?:[.,]\d+)?)(?:\s*-\s*|\s+)(working days?|business days?|calendar days?|days?|weeks?|months?|years?|hours?|per ?cent)\b|\b(\d+(?:\.\d+)?)\s?%", re.I)
NUM_WORDS = {"7": "seven", "10": "ten", "14": "fourteen", "15": "fifteen", "30": "thirty", "60": "sixty", "90": "ninety"}


def missing_figures(issue, quote):
    """Figures the Issue states about the contract that the quote does not contain (digits or words)."""
    qn = quote.lower()
    out = []
    for sent in re.split(r"(?<=[.;])\s+", issue):
        if re.search(r"\bstandard\b|\bStart2\b[\w\s-]{0,20}\b(?:asks|position|rules?|playbook)\b", sent, re.I):
            continue  # a sentence about Start2's own standard or rules, not the contract
        for m in FIGURE.finditer(sent):
            if re.search(r"\b(?:about|around|roughly|some|nearly|almost)\s+$", sent[:m.start()], re.I):
                continue  # an approximate figure worked out in the review, not contract text
            n = m.group(1) or m.group(3)
            if n and n not in qn and NUM_WORDS.get(n, "#") not in qn:
                out.append(m.group(0))
    return sorted(set(out))


QUOTE_END = re.compile(r"""(?:[.;!?)"'”’]|\.\.\.|…)\s*$""")


def norm(s):
    s = s.lower().replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"[^a-z0-9]+", "", s)


def adjust(sev, subjective=False, action_required=True, money=False):
    if subjective: sev = SEV[min(len(SEV) - 1, SEV.index(sev) + 1)]
    if not action_required: sev = SEV[max(0, SEV.index(sev) - 1)]
    if money and SEV.index(sev) < SEV.index("High"): sev = "High"  # money floor, applied last
    return sev


def expected(base, verdict, subjective=False, action_required=True, money=False):
    if base == "n/a" or verdict in ("Conforming", "N/A"): return None
    sev = base if verdict in ("Missing", "Deviant") else SEV[max(0, SEV.index(base) - 1)]
    return adjust(sev, subjective, action_required, money)


def allowed(cid, base, verdict, subjective=False, action_required=True):
    """(rule severities, section 4a severities): the base rule plus section 8 exceptions, and the clause-specific rows."""
    money = cid in MONEY_IDS
    exp = expected(base, verdict, subjective, action_required, money)
    if exp is None: return None, []
    rule = [exp] + [adjust(s, subjective, action_required, money) for s in RULE_ALT.get((cid, verdict), ())]
    four_a = [a for a in (adjust(s, subjective, action_required, money) for s in ALT_4A.get((cid, verdict), ())) if a not in rule]
    return list(dict.fromkeys(rule)), list(dict.fromkeys(four_a))


def points(v):
    """A point-form field as a list of strings (a plain string is one point)."""
    if isinstance(v, list): return [str(x).strip() for x in v if str(x).strip()]
    return [v.strip()] if isinstance(v, str) and v.strip() else []


def is_money(f):
    return bool(f.get("money")) or f.get("clause") in MONEY_IDS or f.get("type") in MONEY_TYPES or f.get("clause") in MONEY_ROWS


def main(std_path, rev_path, doc_path=None):
    std = json.load(open(std_path)); rev = json.load(open(rev_path))
    base = {c["id"]: c["base_severity"] for c in std["clauses"]}
    errors, warns = [], []
    S = rev.get("summary", {})
    for k in REQ_SUMMARY:
        if not S.get(k): errors.append(f"summary.{k} is empty")
    if S.get("our_role") and S["our_role"] not in ROLE: errors.append(f"summary.our_role {S['our_role']!r}")
    if S.get("contract_type") and S["contract_type"] not in CTYPE: errors.append(f"summary.contract_type {S['contract_type']!r}")

    corpus, scanned = "", True
    fname = ""
    if doc_path:
        doc = json.load(open(doc_path)); fname = doc["file"]
        texts = [p["text"] for p in doc["pages"] if p["source"] in ("text", "vision")]
        corpus = norm(" ".join(texts) + " " + fname); scanned = not texts
        if any(p["source"] == "vision" for p in doc["pages"]):
            warns.append("document text is a vision transcript: quotes match the transcript, not the original image. Check cited pages.")
    para_ends = [norm(p["text"]) for p in doc["paragraphs"]] if doc_path else []
    cov = rev.get("coverage", {})
    unverified = 0
    for i, f in enumerate(rev.get("findings", []), 1):
        tag = f"finding {i} ({f.get('clause')})"
        for k in ("severity", "type", "clause", "where", "quote", "issue", "action"):
            if not f.get(k): errors.append(f"{tag}: {k} is empty")
        if f.get("severity") not in SEV: errors.append(f"{tag}: severity {f.get('severity')!r}")
        if f.get("type") not in TYPES: errors.append(f"{tag}: type {f.get('type')!r}")
        q = f.get("quote") or ""
        ipts, apts, rpts = points(f.get("issue")), points(f.get("action")), points(f.get("severity_reason"))
        issue_txt, action_txt = ". ".join(ipts), " ".join(apts)
        if q and not q.startswith("(") and ipts:
            gone = missing_figures(issue_txt, q.replace("**", ""))
            if gone:
                warns.append(f"{tag}: the issue relies on {gone} but the quote does not contain it; quote the text the issue relies on")
        if RATING.search(issue_txt):
            warns.append(f"{tag}: issue states or justifies the rating ({RATING.search(issue_txt).group(0)!r}); the Severity and Type"
                         " columns show it, so leave it out (the reasoning goes in severity_reason)")
        no_action = f.get("action_required") is False
        if not isinstance(f.get("issue"), list):
            warns.append(f"{tag}: issue is not a list; write it as two to four simple points (rubric section 9)")
        if len(ipts) > MAX_POINTS:
            warns.append(f"{tag}: issue has {len(ipts)} points; keep the {MAX_POINTS} that matter most, one idea per point")
        if ipts and len(ipts) < MIN_POINTS and not no_action and f.get("severity") != "Low":
            warns.append(f"{tag}: issue has 1 point; add what it means for Start2 in practice, in simple words (rubric section 9)")
        for j, pt in enumerate(ipts, 1):
            if len(pt.split()) > ISSUE_WORDS:
                warns.append(f"{tag}: issue point {j} has {len(pt.split())} words; cut it to {ISSUE_WORDS} or fewer, simple words")
        if len(apts) > 1 or len(re.findall(r"[.;!?](?:\s|$)", action_txt.rstrip(".;!? "))) > 0:
            warns.append(f"{tag}: action has more than one step; give only Start2's first step, as one short point")
        if len(action_txt.split()) > ACTION_WORDS:
            warns.append(f"{tag}: action has {len(action_txt.split())} words; cut it to {ACTION_WORDS} or fewer")
        if FALLBACK.search(action_txt) and not no_action:
            warns.append(f"{tag}: action gives a fallback ({FALLBACK.search(action_txt).group(0)!r}); give only Start2's first step")
        if no_action and not action_txt.startswith("No action needed"):
            warns.append(f"{tag}: action_required is false; start the action with 'No action needed' and say why")
        if not no_action and re.match(r"\s*(?:No action\b|None\.|Record\.)", action_txt):
            warns.append(f"{tag}: action asks for nothing; set \"action_required\": false and lower severity one level")
        reason_txt = " ".join(rpts + points(f.get("severity_note")))
        if not rpts:
            warns.append(f"{tag}: no severity_reason; list the steps from the starting rule to the severity, ending 'Result: <severity>'")
        elif not re.match(r"Result:\s*" + re.escape(str(f.get("severity"))) + r"\b", rpts[-1]):
            warns.append(f"{tag}: severity_reason must end with 'Result: {f.get('severity')}' (it ends {rpts[-1][:40]!r})")
        if is_money(f) and f.get("severity") in ("Low", "Medium"):
            warns.append(f"{tag}: money finding at {f['severity']}; money findings are at least High (rubric section 8)")
        if re.search(r"suggest_language|scripts/|\.py\b", action_txt):
            errors.append(f"{tag}: action contains command text; the Suggested language column is filled automatically")
        if q and not q.startswith("("):
            if "**" not in q:
                warns.append(f"{tag}: quote has no **bold** part; bold the words the issue turns on")
            parts = excerpts(q.replace("**", ""))
            last = norm(parts[-1]) if parts else ""
            ends_source = bool(last) and any(t.endswith(last) for t in para_ends)  # a list item or table row that ends without a stop
            if not QUOTE_END.search(q.replace("**", "")) and not ends_source:
                warns.append(f"{tag}: quote ends mid-sentence ({q.replace('**', '')[-30:]!r}); quote the full sentence or sub-clause")
            hits = find_subjective(q)
            if hits and not f.get("subjective"):
                warns.append(f"{tag}: quote has subjective wording {hits}; set \"subjective\": true and raise severity one level")
            if not doc_path or scanned:
                unverified += 1
            else:
                for seg in excerpts(q):
                    if len(norm(seg)) >= 15 and norm(seg) not in corpus:
                        errors.append(f"{tag}: quote not found in document: {seg[:70]!r}")
        if f.get("type") in ("Missing", "Partial", "Deviant") and f.get("clause") in base:
            ok, four_a = allowed(f["clause"], base[f["clause"]], f["type"], bool(f.get("subjective")), f.get("action_required") is not False)
            exp = " or ".join(ok) if ok else None
            cv = cov.get(f["clause"], {}).get("verdict")
            if cv in ("Conforming", "N/A"):
                warns.append(f"{tag}: coverage verdict for {f['clause']} is {cv} but this finding is {f['type']}; set the coverage verdict to match")
            if f["severity"] in four_a and "4a" not in reason_txt:
                warns.append(f"{tag}: severity {f['severity']} comes from a rubric section 4a row; name the row in severity_reason (\"Rubric 4a: ...\")")
            elif ok and f["severity"] not in ok + four_a and not re.search(r"\bOverride:", reason_txt):
                adj = [x for x, on in (("raised one level for subjective wording", f.get("subjective")),
                                       ("lowered one level as no action is needed", f.get("action_required") is False),
                                       ("money floor High", f["clause"] in MONEY_IDS)) if on]
                warns.append(f"{tag}: severity {f['severity']} differs from rule {exp} (base {base[f['clause']]}"
                             f"{'; ' + ', '.join(adj) if adj else ''}); keep only with an 'Override: <why>' step in severity_reason")
        elif f.get("type") in ("Missing", "Partial", "Deviant") and f.get("clause") not in base:
            errors.append(f"{tag}: unknown clause ID {f.get('clause')!r}")
    if unverified:
        warns.append(f"{unverified} quotes could not be machine-verified (scanned or no document.json given). Check each cited page by eye.")

    S_role = S.get("our_role")
    for cid, v in cov.items():
        if cid not in base: errors.append(f"coverage: unknown clause ID {cid!r}")
        if v.get("verdict") not in VERDICTS: errors.append(f"coverage {cid}: verdict {v.get('verdict')!r}")
        words = len((v.get("note") or "").split())
        need = 12 if v.get("verdict") in ("Missing", "Partial", "Deviant", "Not supplied") else 6
        if S_role == "Provider" and base.get(cid) != "n/a" and words < need:
            warns.append(f"coverage {cid}: note has {words} words; say in a plain sentence what the contract says or lacks and why it matters")
    if S_role == "Provider":
        screen = rev.get("client_screen") or {}
        rows = [r["clause"] for r in std["client_inserted_clauses"]]
        clauses = {f.get("clause") for f in rev.get("findings", [])}
        undecided = [r for r in rows if r not in screen]
        if undecided:
            warns.append(f"client_screen: no decision for {len(undecided)} playbook row(s): {undecided[:3]}{' ...' if len(undecided) > 3 else ''} "
                         "(record 'No match' or the finding's clause)")
        for r, d in screen.items():
            if r not in rows: errors.append(f"client_screen: {r!r} is not a playbook row")
            elif d != "No match" and d not in clauses: errors.append(f"client_screen {r!r}: {d!r} names no finding's clause")
    if S_role == "Provider":
        missing = [c for c in base if c not in cov]
        if missing: errors.append(f"coverage: no verdict for {missing}")
        have = {(f.get("clause")) for f in rev.get("findings", [])}
        for cid, v in cov.items():
            if v.get("verdict") in ("Missing", "Partial", "Deviant") and cid not in have and base.get(cid) != "n/a":
                warns.append(f"coverage {cid} is {v['verdict']} but there is no finding for it")
    docs = rev.get("documents_not_supplied", [])
    noted = {f.get("clause") for f in rev.get("findings", []) if f.get("type") == "Not supplied"}
    paras = doc["paragraphs"] if doc_path else []
    pnorm = {p["id"]: norm(p["text"]) for p in paras}
    for i, d in enumerate(docs, 1):
        for k in ("document", "references", "governs", "effect", "action"):
            if not d.get(k): errors.append(f"document {i}: {k} is empty")
        covered = set()
        for j, ref in enumerate(d.get("references", []), 1):
            if not ref.get("where") or not ref.get("quote"):
                errors.append(f"document {i} reference {j}: where and quote are both required"); continue
            segs = [norm(x) for x in excerpts(ref["quote"]) if len(norm(x)) >= 15]
            if doc_path and not scanned:
                for sg in segs:
                    if sg not in corpus: errors.append(f"document {i} reference {j}: quote not found in document: {sg[:60]!r}")
            # each reference accounts for one paragraph: the first not yet claimed that holds all of its quote
            hit = next((p["id"] for p in paras if p["id"] not in covered and segs and all(sg in pnorm[p["id"]] for sg in segs)), None)
            if hit: covered.add(hit)
        if d.get("search") and paras:
            missed = [p for p, _, _ in find_mentions(doc, d["search"]) if p["id"] not in covered]
            if missed:
                warns.append(f"document {i} ({d.get('document')}): named in {len(missed)} more place(s) not in references: "
                             + ", ".join(f"p.{p['page']} {p['id']}" for p in missed) + " (run find_references.py)")
        elif not d.get("search"):
            warns.append(f"document {i}: no search terms; add \"search\" so every reference can be checked")
        if d.get("part_of_contract") and d.get("document") not in noted:
            warns.append(f"document {i} ({d.get('document')}) forms part of the contract but has no 'Not supplied' finding")
    for cid, v in cov.items():
        if v.get("verdict") == "Not supplied" and not docs:
            errors.append(f"coverage {cid} is Not supplied but documents_not_supplied is empty")
        elif v.get("verdict") == "Not supplied" and not v.get("document"):
            warns.append(f"coverage {cid} is Not supplied without \"document\"; name the document so Coverage severity follows its finding")
        elif v.get("verdict") == "Not supplied" and v["document"] not in noted:
            warns.append(f"coverage {cid}: document {v['document']!r} matches no Not supplied finding's clause")
    checks = rev.get("checks", {})
    for n, v in checks.items():
        if v.get("result") not in RESULTS: errors.append(f"check {n}: result {v.get('result')!r}")
    for n in range(1, len(std["execution_checks"]) + 1):
        if str(n) not in checks: errors.append(f"checks: no result for check {n}")
    for n, v in checks.items():
        fix = v.get("correct")
        if fix is not None and not (isinstance(fix, list) and all(isinstance(x, str) and x for x in fix)):
            errors.append(f"check {n}: correct must be a list of clause descriptions")
        if v.get("result") == "Fail" and not fix:
            warns.append(f"check {n} failed but lists no clauses to correct")
        if v.get("result") in ("Pass", "Fail", "Cannot verify") and not v.get("location"):
            warns.append(f"check {n}: no location; give the clause, page or annex checked so it can be cited")
    has_exec = {f.get("clause") for f in rev.get("findings", []) if f.get("type") == "Execution"}
    all_clauses = {f.get("clause") for f in rev.get("findings", [])}
    for n, v in checks.items():
        if v.get("covered_by"):
            if v["covered_by"] not in all_clauses:
                errors.append(f"check {n}: covered_by {v['covered_by']!r} names no finding's clause")
        elif v.get("result") == "Fail" and f"Check {n}" not in has_exec:
            warns.append(f"check {n} failed but no Execution finding has clause 'Check {n}' and no covered_by names the finding that records it")
    if doc_path and other_language(doc):
        if checks.get("5", {}).get("result") != "Cannot verify":
            warns.append("the contract has text in another language: check 5 is 'Cannot verify' (that text is never translated or reviewed)")
        if not any(f.get("clause") == "Check 5" and f.get("severity") == "Critical" for f in rev.get("findings", [])):
            warns.append("the contract has text in another language: add a Critical Execution finding, clause 'Check 5', saying it was not reviewed")
    if doc_path and doc.get("comments") and S.get("consider_comments") is None:
        warns.append("the file has comments: set summary.consider_comments from the intake answer")
    terms, codes = load_terms(std)
    for where, field, hits in (scan_terms(rev, terms, codes) if S.get("explain_terms") is not False else []):
        warns.append(f"{where} {field}: explain " + ", ".join(a for a, _ in hits)
                     + " in plain words (otherwise the workbook adds a 'Terms used' line)")
    for w in warns: print("WARN ", w)
    for e in errors: print("ERROR", e)
    print(f"{len(rev.get('findings', []))} findings, {len(errors)} errors, {len(warns)} warnings")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main(*sys.argv[1:4])
