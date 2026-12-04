#!/usr/bin/env python3
"""Render a contract review into the standard review workbook.

Usage:
  build_review_workbook.py <standards.json> <review.json> <out.xlsx>
  build_review_workbook.py <standards.json> --template <out.xlsx>

review.json (all keys optional):
  summary:  contract, file, contract_type (Service|Funding|Vendor|Other),
            paper, standards_version, our_entity, our_role (Provider|Buyer|Other), role_basis, counterparty,
            defined_terms ({"Start2": "the Contractor", "Company": "Canada"}: the contract's names for the parties),
            explain_terms (always on unless false, set only on request: add "Terms used" lines for unexplained legal terms)
  facts:    [{fact, value, where}]
  findings: [{severity, severity_reason: [steps], type, clause, where, quote, issue: [points], action, subjective,
              action_required, money, suggested_language}]
            (Issue and Action are shown as bullet points; severity_reason fills the hidden Severity computation column)
  coverage: {CLAUSE_ID: {verdict, where, note, document}}   (document: for Not supplied, the name used as that finding's clause)
  checks:   {"1": {result, location, evidence, correct: [clauses to correct], covered_by}, ...}   (keys are Execution Check numbers)
  documents_not_supplied: [{document, search, references: [{where, quote}], part_of_contract, governs, effect, action}]
Quotes may mark the words a finding turns on with **bold**; they are rendered bold in Excel.
Suggested language is the finding's own suggested_language, else the Start2 standard language of a standard clause
(Missing, Partial or Deviant findings) with the standard's defined terms swapped for the contract's.
Unless summary.explain_terms is false, any legal term or Start2 clause code left unexplained in Issue, Action, a note,
evidence or a document row gets a "Terms used" line with its plain meaning (references/plain_terms.json).
Counts and the to-confirm line are formulas over the Findings sheet, so edits in Excel flow through.
"""
import json
import sys
from pathlib import Path

import openpyxl
from openpyxl.cell.rich_text import CellRichText, TextBlock
from openpyxl.cell.text import InlineFont
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

sys.path.insert(0, str(Path(__file__).parent))
from suggest_language import render  # noqa: E402
from plain_language import annotate, load as load_terms  # noqa: E402

SEV = ["Critical", "High", "Medium", "Low"]
MONEY_IDS = {"FEE", "SETOFF", "LATEPAY", "COSTREC", "LOL", "INDEM"}  # money clauses: at least High (rubric section 8)
TYPES = ["Missing", "Partial", "Deviant", "Client: Reject", "Client: Escalate", "Client: Conditional",
         "Client: Accept", "Unclassified clause", "Commercial", "Execution", "Not supplied", "Other"]
VERDICTS = ["Conforming", "Partial", "Deviant", "Missing", "Not supplied", "N/A"]
RESULTS = ["Pass", "Fail", "N/A", "Cannot verify"]
PAPER = ["Start2 template, unmodified", "Start2 template, modified", "Client or third-party paper"]
SIGNOFF_BASE = "1. Director of People and Operations; 2. Regional Director of Innovation and Product Strategy"
SIGNOFF_TWO = SIGNOFF_BASE + ". No CEO approval: the Start2 template is unmodified."
SIGNOFF_CEO = SIGNOFF_BASE + "; 3. CEO, as terms differ from the Start2 template."
CHECK_LABEL_OVERRIDE = {11: "Cross-references in the contract point to clauses and annexes that exist and are correctly numbered.",
                        12: "Currency, fee figures, tax terms, governing law and arbitration body fit this deal and this Start2 entity, "
                            "with no wording left over from another contract, country or period (for example VAT where GST applies)."}

HFILL = PatternFill("solid", fgColor="FF1F3864"); HFONT = Font(name="Arial", size=10, bold=True, color="FFFFFFFF")
SFILL = PatternFill("solid", fgColor="FFD9E1F2"); BFONT = Font(name="Arial", size=10); BOLD = Font(name="Arial", size=10, bold=True)
thin = Side(style="thin", color="FFBFBFBF"); BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
COLORS = {"Critical": "FFF4B6B6", "High": "FFF9D6A5", "Medium": "FFFFF2B3", "Low": "FFDCEBF7"}
MAXROW = 300
DOCS = "Documents not supplied"
PLAIN, STRONG = InlineFont(rFont="Arial", sz=10), InlineFont(rFont="Arial", sz=10, b=True)


def rich(text):
    """Render **bold** markers as bold runs; plain strings pass through."""
    if not isinstance(text, str) or "**" not in text:
        return text
    return CellRichText([TextBlock(STRONG if i % 2 else PLAIN, part) for i, part in enumerate(text.split("**")) if part])


def bullets(v):
    """A point-form field as bullet lines; a plain string becomes one bullet."""
    pts = [str(x).strip() for x in v] if isinstance(v, list) else [v.strip()] if isinstance(v, str) else []
    pts = [x for x in pts if x]
    return "\n".join(x if x.startswith("•") else f"• {x}" for x in pts) or None


def steps(v):
    """Severity computation steps, numbered."""
    pts = [str(x).strip() for x in v] if isinstance(v, list) else [v.strip()] if isinstance(v, str) else []
    return "\n".join(f"{k}. {x}" for k, x in enumerate([x for x in pts if x], 1)) or None


def suggestion(f, by, terms):
    if f.get("suggested_language"):
        return f["suggested_language"]
    if f.get("type") not in ("Missing", "Partial", "Deviant"):
        return None
    text = render(by, f.get("clause"), terms)
    if not text:
        return None
    head = f"Start2 standard clause {f['clause']} ({by[f['clause']]['draft_heading']}), worded for this contract:"
    return f"{head}\n{text}"


def coverage_severity(i, document=None, money=False):
    """Coverage Severity: the highest severity among Findings for this clause (by ID and, for Not supplied, also by
    the document name), else the base rule (Missing, Deviant, Not supplied = base; Partial = one lower, floor Low;
    money clauses at least High)."""
    count = lambda key, s: f'COUNTIFS(Findings!$E$2:$E${MAXROW},{key},Findings!$B$2:$B${MAXROW},"{s}")'  # noqa: E731
    if document:  # a Not supplied clause counts its own findings and the finding for the document not supplied
        lit = '"' + str(document)[:250].replace('"', '""') + '"'
        hit = lambda s: f'{count(f"A{i}", s)}+IF(D{i}="Not supplied",{count(lit, s)},0)>0'  # noqa: E731
    else:
        hit = lambda s: f'{count(f"A{i}", s)}>0'  # noqa: E731
    base = (f'IF(D{i}="Partial",INDEX({{"Low","Low","Medium","High"}},MATCH(C{i},{{"Low","Medium","High","Critical"}},0)),C{i})')
    if money:
        base = f'IF(OR({base}="Low",{base}="Medium"),"High",{base})'

    found = f'IF(OR(D{i}="Conforming",D{i}="N/A",C{i}="n/a"),"-",{base})'
    for s in reversed(SEV):  # Low innermost, Critical checked first; a finding wins even if the verdict says Conforming
        found = f'IF({hit(s)},"{s}",{found})'
    return f'=IF(D{i}="","",{found})'


def cell(ws, r, c, v=None, font=BFONT, fill=None, wrap=True):
    x = ws.cell(r, c, v)
    x.font = font; x.border = BORDER
    x.alignment = Alignment(wrap_text=wrap, vertical="top")
    if fill: x.fill = fill
    return x


def header(ws, heads, widths):
    for j, (h, w) in enumerate(zip(heads, widths), 1):
        c = cell(ws, 1, j, h, HFONT, HFILL); c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.freeze_panes = "A2"


def colour(ws, rng):
    for k, col in COLORS.items():
        ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=[f'"{k}"'], fill=PatternFill("solid", bgColor=col, fgColor=col)))


def dropdown(ws, rng, items):
    dv = DataValidation(type="list", formula1='"' + ",".join(items) + '"', allow_blank=True)
    ws.add_data_validation(dv); dv.add(rng)


def readme(ws):
    rows = [
        ("S", "What this workbook is"),
        ("One contract per workbook", "Produced by the contract review skill from the contract text and the Start2 standards workbook, then checked by a person. Counts and the to-confirm line update when you edit the Findings sheet."),
        ("S", "How to use it"),
        ("1. Summary", "Read the role, the counts and the number of findings to confirm. Check the role guess first: if it is wrong, nothing else applies."),
        ("2. Findings", "Work down the list. It is sorted Critical to Low. Fix, negotiate or accept each item, and change Severity or Type if you disagree. Every Critical, High and client-clause finding must be confirmed by a person."),
        ("3. Coverage", "Use it to see which standard clauses are present, partial, deviant or missing. It is a view; issues are listed in Findings."),
        ("4. Checks", "The 12 execution checks. A failed check also appears in Findings, once: if the same problem is already a finding, the check points to it. Text in another language is never translated or reviewed; check 5 then reads Cannot verify and a Critical finding asks a fluent reviewer to confirm both versions match."),
        ("5. Documents not supplied", "Every outside document the contract names (general conditions, bids, policies, codes, links) that was not supplied with it. Terms in these documents were not reviewed. Obtain them and re-run the review."),
        ("S", "Severity"),
        ("Critical", "Do not sign as it stands. Reject threshold met, hard stop, wrong entity, no liability cap."),
        ("High", "Fix, or have the sign-off chain knowingly accept it, before signing. Material cash, liability, IP, data, forum or scope exposure."),
        ("Money terms", "Every finding on a money term is at least High: fee and payment terms, set-off, late payment, cost recovery on cancellation, liability caps, indemnities, penalties, clawbacks and other commercial money points."),
        ("Medium", "Should be fixed. Negotiable. Raises dispute risk but not direct cash loss."),
        ("Low", "Housekeeping, optional clauses, accepted client clauses."),
        ("No action needed", "A finding that needs nothing from Start2 beyond noting it is lowered one severity level. Its Action starts 'No action needed' and says why."),
        ("Subjective wording", "A finding whose quoted text lets the counterparty alone judge Start2's work, payment or people (for example 'acceptable to Canada', 'to the satisfaction of', 'in its sole discretion') is raised one severity level. The judging words are in bold in the Quote."),
        ("S", "Sheet: Summary (Item / Value / Where)"),
        ("Contract", "Name or title of the contract being reviewed."),
        ("Source file", "File name of the contract that was reviewed."),
        ("Contract type", "Service, Funding, Vendor or Other. Funding agreements (grants, claims, audits) read the fee and cost clauses differently."),
        ("Whose paper", "Start2 template unmodified, Start2 template modified, or client or third-party paper. Sets the review lead time (3 business days for the unmodified template, otherwise 5) and the sign-off chain. Filling the deal-specific blanks leaves the template unmodified; any change to clause wording makes it modified."),
        ("Comments in the file", "Whether reviewer comments in the contract file were considered, as answered at intake. Blank when the file has none."),
        ("Standards version", "Version of the standards workbook the contract was checked against."),
        ("Our entity", "The Start2 entity in this contract. Guessed from the entity list and the text when not obvious."),
        ("Our role", "Provider, Buyer or Other. The standards cover provider-side contracts only. If the role is not Provider, standards coverage is not applied and the To confirm line says so."),
        ("Role basis", "One sentence on why that role was chosen. Always filled when the role was guessed."),
        ("Counterparty", "The other party."),
        ("Critical / High / Medium / Low", "Formulas: number of Findings at each severity."),
        ("To confirm", "Formula: the number of Critical and High findings plus every client-clause finding at Medium or Low. These are logged for a person to confirm; nothing else is recommended."),
        ("Documents not supplied", "Formula: the number of rows on the Documents not supplied sheet."),
        ("Review lead time", "Formula from Whose paper."),
        ("Sign-off chain", "Formula from Whose paper. Every contract goes to the Director of People and Operations, then the Regional Director of Innovation and Product Strategy; the CEO also approves any contract that is not an unmodified Start2 template."),
        ("Key facts (Fact / Value / Where)", "Facts used in the review: parties, dates, amounts, law, forum, language, annexes, with arithmetic checks. Where gives the contract reference and page."),
        ("S", "Sheet: Findings (one row per issue)"),
        ("#", "Running number."),
        ("Severity", "Critical, High, Medium or Low (drop-down)."),
        ("Severity computation", "Hidden column next to Severity (unhide column C to read it). The steps from the starting rule to the severity: the rule that applies (for example a missing clause's base severity, or a payment split, higher cap or cancellation rule), any adjustment (subjective wording up one level, no action needed down one level, money terms at least High) and the result."),
        ("Type", "Missing, Partial or Deviant (a standard clause); Client: Reject, Escalate, Conditional or Accept (a client-added clause matched to the playbook); Unclassified clause (not in the standard or playbook, generic screen); Commercial (fee, dates, arithmetic); Execution (a failed check); Not supplied (a document that forms part of the contract was not supplied, so its terms were not reviewed); Other."),
        ("Clause", "Standard clause ID (for example LOL), the playbook row name, or Check n."),
        ("Where", "Contract clause number and page, for example 13.1 (p. 10). 'Not in contract' for an absent clause."),
        ("Quote", "Verbatim text from the contract: the full sentence or sub-clause, with the words the finding turns on in bold. '...' marks text left out between excerpts. Scanned contracts are transcribed from page images, so check the page before relying on a quote."),
        ("Issue", "Two to four simple points (one or two for Low items), in everyday words: what the contract says or leaves out, what that could mean for Start2, and how Start2's standard contract is different."),
        ("Action", "One short point: the first thing Start2 should do."),
        ("Suggested language", "Wording to propose to the counterparty. For a standard clause, the Start2 standard language with its terms (parties, fee, service and so on) replaced by the contract's own, chosen by judgement, so read it before sending; otherwise wording written for this finding."),
        ("S", "Sheet: Coverage (one row per standard clause)"),
        ("ID", "Stable clause key from the standards workbook."),
        ("Clause", "Clause name."),
        ("Base severity", "Starting severity if the clause is missing or deviant, before the clause-specific rules and adjustments shown on Findings. Used for Severity only when the clause has no finding. n/a for internal rules."),
        ("Verdict", "Conforming, Partial, Deviant, Missing, Not supplied (the contract says the topic is governed by a document that was not supplied), or N/A (drop-down)."),
        ("Where", "Contract clause number and page where the clause was found."),
        ("Severity", "Formula. The highest severity among this clause's rows on the Findings sheet (for Not supplied, the row for the document not supplied), so it changes when you edit Findings. With no matching finding: Conforming or N/A = '-'; Missing, Deviant or Not supplied = Base severity; Partial = one level lower (floor Low); money clauses (FEE, SETOFF, LATEPAY, COSTREC, LOL, INDEM) at least High."),
        ("Note", "One line on what is present or absent. Details are in Findings."),
        ("S", "Sheet: Checks (one row per execution check)"),
        ("#", "Number of the check in the standards workbook."),
        ("Check", "What is verified before a draft leaves Start2 and again before signature."),
        ("Result", "Pass, Fail, N/A or Cannot verify (drop-down)."),
        ("Location", "The clauses, pages or annexes checked, so the result can be cited to the counterparty."),
        ("Evidence", "What was seen, with page references. When the problem is already a finding, it names that finding instead of repeating it."),
        ("Clauses to correct", "For a failed check, each contract clause or page that needs correcting and what to change, numbered."),
        ("S", "Sheet: Documents not supplied (one row per document)"),
        ("Document", "The document as the contract names it, with version or date if given."),
        ("Referenced at", "Every contract clause and page where the document is named, numbered."),
        ("Quotes", "The contract text at each of those places, numbered to match, with the document's name in bold."),
        ("Part of contract", "Yes when the contract says the document applies to or forms part of the contract. Those also appear in Findings as type Not supplied."),
        ("Governs", "What the contract says or shows the document covers. Never a guess at its content."),
        ("Effect on this review", "Which findings and coverage rows could not be completed without it."),
        ("Action", "How to obtain it and what to check once it is in hand."),
        ("Terms used", "Unless the requester asked to switch plain-language explanations off, a legal term or a Start2 clause code (for example WARR) used without explanation gets a 'Terms used' line at the end of the cell giving its plain meaning."),
        ("S", "Rules"),
        ("Counts", "Counts and the to-confirm line use the Findings sheet only. Coverage severity is a view and is not counted."),
        ("Role and intake", "Before the review, the skill sends one intake message asking the requester to confirm the Start2 entity and role, send any documents the contract names but that were not supplied, and, if the file has comments, say whether to consider them. It does not stop again after that. Legal terms are always explained in plain words unless the requester asks otherwise. Every contract is treated as not yet signed, so actions are requests to make before signing."),
        ("One problem, one finding", "A problem caught by more than one rule (a standard clause and a client-clause rule, or a clause and a failed check) is listed once, at the highest severity any of those rules gives; the Severity computation column names the other rules."),
        ("Not legal advice", "A screen against Start2 standards. Decisions follow the sign-off chain."),
    ]
    header(ws, ["Item", "Description"], [34, 120]); ws.freeze_panes = None
    r = 2
    for a, b in rows:
        if a == "S":
            for j in (1, 2): cell(ws, r, j, b if j == 1 else None, BOLD, SFILL)
            ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
        else:
            cell(ws, r, 1, a, BOLD); cell(ws, r, 2, b)
        r += 1


def build(standards, review, out):
    review = review or {}
    S = dict(review.get("summary", {}))
    if review and not S.get("standards_version"):
        S["standards_version"] = standards.get("source", "").replace(".xlsx", "") + (f" (content {standards['version']})" if standards.get("version") else "")
    wb = openpyxl.Workbook()
    ws = wb.active; ws.title = "Read Me"; readme(ws)

    # ---- Summary
    ws = wb.create_sheet("Summary"); header(ws, ["Item", "Value", "Where"], [34, 90, 30]); ws.freeze_panes = None
    r = 2; pos = {}
    def section(t):
        nonlocal r
        for j in (1, 2, 3): cell(ws, r, j, t if j == 1 else None, BOLD, SFILL)
        r += 1
    def row(label, key, value=None):
        nonlocal r
        cell(ws, r, 1, label, BOLD); cell(ws, r, 2, value); cell(ws, r, 3)
        pos[key] = r; r += 1
    section("Contract")
    cc = S.get("consider_comments")
    S["comments"] = None if cc is None else ("Considered as the commenters' proposed positions, not contract text" if cc
                                             else "Ignored at the requester's instruction")
    for label, key in (("Contract", "contract"), ("Source file", "file"), ("Contract type", "contract_type"),
                       ("Whose paper", "paper"), ("Comments in the file", "comments"),
                       ("Standards version", "standards_version")):
        row(label, key, S.get(key))
    section("Our side")
    for label, key in (("Our entity", "our_entity"), ("Our role", "our_role"), ("Role basis", "role_basis"), ("Counterparty", "counterparty")):
        row(label, key, S.get(key))
    dropdown(ws, f"B{pos['contract_type']}", ["Service", "Funding", "Vendor", "Other"])
    dropdown(ws, f"B{pos['paper']}", PAPER); dropdown(ws, f"B{pos['our_role']}", ["Provider", "Buyer", "Other"])
    section("Result")
    for k in SEV: row(k, k, f'=COUNTIF(Findings!$B$2:$B${MAXROW},"{k}")')
    ro, c, h = (f"B{pos[x]}" for x in ("our_role", "Critical", "High"))
    row("To confirm", "confirm",
        f'=IF({ro}="","",IF({ro}<>"Provider","Not assessed: the standards cover provider-side contracts only",'
        f'({c}+{h}+SUMPRODUCT((LEFT(Findings!$D$2:$D${MAXROW},7)="Client:")*((Findings!$B$2:$B${MAXROW}="Medium")+(Findings!$B$2:$B${MAXROW}="Low"))))'
        f'&" findings to confirm (Critical, High and client clauses)"))')
    row("Documents not supplied", "docs", f"=COUNTA('{DOCS}'!$B$2:$B${MAXROW})")
    pp = f"B{pos['paper']}"
    row("Review lead time", "lead", f'=IF({pp}="","",IF({pp}="Start2 template, unmodified","3 business days","5 business days"))')
    row("Sign-off chain", "chain", f'=IF({pp}="","",IF({pp}="{PAPER[0]}","{SIGNOFF_TWO}","{SIGNOFF_CEO}"))')
    for k in SEV: ws.cell(pos[k], 2).alignment = Alignment(horizontal="left", vertical="top")
    colour(ws, f"A{pos['Critical']}:A{pos['Low']}")
    # colour the label cells directly (static) for readability
    for k in SEV: ws.cell(pos[k], 1).fill = PatternFill("solid", fgColor=COLORS[k])
    section("Key facts")
    for f in review.get("facts", []):
        cell(ws, r, 1, f.get("fact"), BOLD); cell(ws, r, 2, f.get("value")); cell(ws, r, 3, f.get("where")); r += 1

    # ---- Findings
    ws = wb.create_sheet("Findings")
    header(ws, ["#", "Severity", "Severity computation", "Type", "Clause", "Where", "Quote", "Issue", "Action", "Suggested language"],
           [5, 11, 55, 18, 18, 22, 60, 55, 40, 60])
    ws.column_dimensions["C"].hidden = True
    order = {k: i for i, k in enumerate(SEV)}
    by = {c["id"]: c for c in standards["clauses"]}
    terms = S.get("defined_terms") or None
    glossary, codes = load_terms(standards)

    explain = S.get("explain_terms") is not False

    def plain(t):
        return annotate(t, glossary, codes) if t and explain else t
    fl = sorted(review.get("findings", []), key=lambda f: order.get(f["severity"], 9))
    for i, f in enumerate(fl, 1):
        reason = (f.get("severity_reason") or []) if isinstance(f.get("severity_reason"), list) else [f.get("severity_reason")]
        reason = [x for x in reason if x] + ([f["severity_note"]] if f.get("severity_note") else [])  # older files
        vals = [i, f["severity"], steps(reason), f["type"], f["clause"], f.get("where"), rich(f.get("quote")),
                plain(bullets(f.get("issue"))), plain(bullets(f.get("action"))), suggestion(f, by, terms)]
        for j, v in enumerate(vals, 1):
            cell(ws, i + 1, j, v)
    dropdown(ws, f"B2:B{MAXROW}", SEV); dropdown(ws, f"D2:D{MAXROW}", TYPES)
    colour(ws, f"B2:B{MAXROW}"); ws.auto_filter.ref = f"A1:J{max(len(fl), 1) + 1}"

    # ---- Coverage
    ws = wb.create_sheet("Coverage")
    header(ws, ["ID", "Clause", "Base severity", "Verdict", "Where", "Severity", "Note"], [14, 36, 12, 14, 26, 12, 70])
    cov = review.get("coverage", {})
    clauses = [x for x in standards["clauses"]]
    for i, x in enumerate(clauses, 2):
        v = cov.get(x["id"], {})
        cell(ws, i, 1, x["id"], BOLD); cell(ws, i, 2, x["clause"]); cell(ws, i, 3, x["base_severity"]); cell(ws, i, 4, v.get("verdict"))
        cell(ws, i, 5, v.get("where")); cell(ws, i, 7, plain(v.get("note")) if review else None)
        cell(ws, i, 6, coverage_severity(i, v.get("document"), x["id"] in MONEY_IDS))
    n = len(clauses) + 1
    dropdown(ws, f"C2:C{n}", SEV + ["n/a"]); dropdown(ws, f"D2:D{n}", VERDICTS)
    colour(ws, f"C2:C{n}"); colour(ws, f"F2:F{n}"); ws.auto_filter.ref = f"A1:G{n}"

    # ---- Checks
    ws = wb.create_sheet("Checks"); header(ws, ["#", "Check", "Result", "Location", "Evidence", "Clauses to correct"], [5, 60, 14, 28, 65, 65])
    res = review.get("checks", {})
    for i, ck in enumerate(standards["execution_checks"], 2):
        v = res.get(str(ck["id"]), {})
        label = CHECK_LABEL_OVERRIDE.get(ck["id"], ck["check"])
        fix = "\n".join(f"{k}. {x}" for k, x in enumerate(v.get("correct") or [], 1)) or None
        ev = plain(v.get("evidence")) if review else None
        if v.get("covered_by"):
            ev = f"{ev or ''}\nRecorded on the Findings sheet under {v['covered_by']}.".strip()
        cell(ws, i, 1, ck["id"]); cell(ws, i, 2, label); cell(ws, i, 3, v.get("result")); cell(ws, i, 4, v.get("location"))
        cell(ws, i, 5, ev); cell(ws, i, 6, fix)
    dropdown(ws, f"C2:C{len(standards['execution_checks']) + 1}", RESULTS)

    # ---- Documents not supplied
    ws = wb.create_sheet(DOCS)
    header(ws, ["#", "Document", "Referenced at", "Quotes", "Part of contract", "Governs", "Effect on this review", "Action"],
           [5, 34, 26, 80, 11, 45, 55, 50])
    docs = review.get("documents_not_supplied", [])
    for i, d in enumerate(docs, 1):
        refs = d.get("references", [])
        where = "\n".join(f"{n}. {x['where']}" for n, x in enumerate(refs, 1))
        quotes = "\n\n".join(f"{n}. {x['where']}: {x['quote']}" for n, x in enumerate(refs, 1))
        vals = [i, d.get("document"), where, rich(quotes), "Yes" if d.get("part_of_contract") else "No",
                plain(d.get("governs")), plain(d.get("effect")), plain(d.get("action"))]
        for j, v in enumerate(vals, 1):
            cell(ws, i + 1, j, v)
    dropdown(ws, f"E2:E{MAXROW}", ["Yes", "No"]); ws.auto_filter.ref = f"A1:H{max(len(docs), 1) + 1}"
    wb.save(out)


if __name__ == "__main__":
    std = json.load(open(sys.argv[1]))
    if sys.argv[2] == "--template":
        build(std, None, sys.argv[3])
    else:
        build(std, json.load(open(sys.argv[2])), sys.argv[3])
    print("wrote", sys.argv[-1])
