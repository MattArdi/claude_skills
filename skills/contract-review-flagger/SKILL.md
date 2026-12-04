---
name: contract-review-flagger
description: Review a contract against the Start2 Asia contract standards and return an Excel review workbook. Reads a contract (text PDF, scanned PDF, DOCX), finds every standard clause that is missing, partial or deviant, screens client-inserted and other non-standard clauses against the Start2 playbook, runs the execution checks (blanks, dates, annexes, numbering, arithmetic), and rates each finding Critical, High, Medium or Low. Use whenever someone at Start2 Group asks to review, check, vet, screen or flag risks in a contract, agreement, MoU or service contract, asks what is missing from a contract, whether a client clause is acceptable, or uploads a contract and wants a risk list, even if they do not name this skill. English contracts only. Provider-side contracts only: if Start2 is the buyer, the skill reports "Not assessed" and lists only role-neutral findings. Do not use it to draft a contract, to build a tender tracker (tender-prep-xlsx), or for legal advice.
---

# Contract Review Flagger

Reads one contract and produces one workbook: Read Me, Summary, Findings, Coverage, Checks, Documents not supplied. Claude does the judgement (mapping clauses, mapping the standard's terms to the contract's own for Suggested language, screening client clauses, writing findings). Scripts do everything that must be exact (reading files, finding blanks and date errors, checking quotes, building the workbook).

Scope today: English contracts where Start2 delivers a service or programme (service, funding or collaboration agreements). Before reviewing, it sends one intake message to confirm the Start2 entity and role, ask for documents the contract names but that were not supplied and, when the file has comments, ask whether to consider them. It does not stop again after that. Every contract is treated as not yet signed: findings are requests to make before signing. Legal terms are always explained in plain words unless the user asks otherwise. Findings are short points: the Issue in two to four simple points a 10 to 15 year old could follow, the Action as Start2's first step only. Money findings are at least High.

## Files

| Path | What it is |
|---|---|
| `README.md` | User guide: what the tool does, when to use it, how a review runs, how issues are rated, and what each sheet and column shows. No technical detail. Update it when a sheet, column or rating rule changes. |
| `references/Start2_Asia_Contract_Standards_UP_02_Nov_v7.xlsx` | The standards workbook. Source of truth. Never edit `standards.json` by hand. |
| `references/standards.json` | Generated from the workbook by `scripts/parse_standards.py`: content version, 34 clauses with required content, standard language, base severity; client-inserted playbook; 12 execution checks. |
| `references/rubric.md` | How to judge: role guess, verdicts, the fixed positions on payment split, higher cap and cancellation (section 4a), client-clause screen, severity table, writing rules. Read it before step 4. |
| `references/review_schema.md` | The `review.json` format. |
| `references/plain_terms.json` | Legal terms with plain explanations, for the plain-language pass. Add terms as reviews meet them. |
| `references/start2_entities.json` | Start2's acceptable contracting entities (Singapore, Japan, India, South Korea, China, plus the trading name Start2 Asia) with aliases in local scripts and registration numbers. Used for the role guess and the right-entity check. No bank details. |
| `references/base_agreement_assembled.md` | The base English agreement, assembled from the standards (for "template unmodified" checks). |
| `templates/Contract_Review_Template.xlsx` | Blank review workbook with a Read Me that explains every sheet and column. |
| `scripts/ingest.py` | Contract file to `document.json`; renders image-only pages. |
| `scripts/segment.py` | `document.json` to a clause tree. |
| `scripts/run_checks.py` | Candidates: blanks, dates, duplicate numbers, annexes, outside documents named, subjective wording, percentages. |
| `scripts/find_references.py` | Every place a document is named, with clause, page and sentence (for Documents not supplied). |
| `scripts/plain_language.py` | Lists legal terms and clause codes left unexplained in review.json. |
| `scripts/subjective.py` | Patterns for subjective standards ("acceptable to Canada", "sole discretion"); used by run_checks and validate_review. |
| `scripts/intake.py` | Drafts the one intake message: entity and role, documents not supplied, and comments when the file has any. |
| `scripts/match_entities.py` | Finds listed Start2 entities in the text (any case or script) and flags other Start2 names. |
| `scripts/validate_review.py` | Schema, severity and quote checks on `review.json`. |
| `scripts/build_review_workbook.py` | `review.json` to the review workbook; fills Suggested language from the standards and renders **bold** in quotes. |
| `scripts/annotate_contract.py` | Copy of the contract (PDF or DOCX) with one comment per flagged quote: severity letter, first Issue point, Action. |
| `scripts/suggest_language.py` | Start2 standard language for clause IDs, with the contract's party names (`--terms`). |
| `scripts/parse_standards.py`, `assemble_agreement.py` | Rebuild `standards.json` and the assembled agreement after the workbook changes. |

Needs `poppler-utils` (`pdftotext`, `pdftoppm`, `pdfinfo`) and Python `openpyxl`; `annotate_contract.py` also needs `pypdf` (PDF) or `python-docx` 1.2 or later (DOCX).

## Workflow

Work in a scratch directory `W` (for example `/tmp/review-<contract>/`). `S` is this skill directory.

### 1. Ingest
```
python3 S/scripts/ingest.py <contract> W
```
- Text PDF or DOCX: `W/document.json` is ready. DOCX tracked changes are counted; deleted text is excluded. DOCX comments and PDF annotation comments are extracted for intake question 3.
- Scanned PDF, or pages whose only text is a repeated header or footer over an image (for example an e-signature ID over a scanned annex): the script lists the pages needing vision and writes them as images to `W/pages/`. Read them with the Read tool (20 pages per call), write `W/transcript.json` as `{"1": "page text", ...}`, keep paragraph breaks as blank lines, and re-run with `--transcript W/transcript.json`. Quotes from a transcript cannot be machine-verified: record the page for every quote.
- If a file is neither PDF, DOCX nor text, say so and stop.

### 2. Intake: one message, then wait
```
python3 S/scripts/intake.py W/document.json
```
Skim the contract, then edit the draft (rubric section 1a): put the role guess inside its question, prune the document list and add documents the patterns missed. Send only the numbered questions (entity and role, documents not supplied and, when the file has comments, whether to consider them): no introduction, no first-read summary or observations, no notes, no closing line. Wait for the reply; this is the only time the review stops for the user.

### 2b. Context and role
Read the contract. Establish paper, contract type and page types as in `references/rubric.md` section 1. Record the confirmed entity and role in `role_basis`. A Buyer or Other role means no standards coverage (rubric section 2, step 6). Ingest any documents the user sent and review them as part of the contract; record the rest in `documents_not_supplied`, with every place each is named (`python3 S/scripts/find_references.py W/document.json "<name>" ... --json`).

### 3. Segment and extract
```
python3 S/scripts/segment.py W/document.json W/clauses.json
python3 S/scripts/run_checks.py W/document.json W/candidates.json
```
Check the clause tree by eye and fix mistakes (the segmenter is best effort). Extract the key facts. Confirm or dismiss each candidate in `candidates.json`, including `referenced_document` (outside documents), `subjective_standard` (wording that raises severity one level, rubric section 5a) and `other_language_text` (never translated or reviewed; check 5 Cannot verify plus a Critical finding, rubric section 0).

### 4. Review (provider role)
Follow `references/rubric.md` sections 4 to 9: coverage verdicts for all 34 clauses, the fixed positions on payment split, higher cap and cancellation (section 4a), client and non-standard clause screen, subjective standards, the 12 execution checks, the commercial pass, and the writing standard for quotes, Issue and Action. Use `references/standards.json` for required content, standard language, mutuality, cap position and the playbook. Parallel subagents may handle clause groups, but one agent writes the final `review.json`.

### 5. Write and validate
Write `W/review.json` (format in `references/review_schema.md`). Write every Issue as two to four simple points (one or two for Low), in words a 10 to 15 year old could follow, and every Action as one short point, Start2's first step only (rubric section 9). Give every finding a `severity_reason`: the steps from the starting rule to the result, including the High floor for money findings (rubric section 8). For each failed check, list the clauses to correct. Set `"action_required": false` and lower the severity one level for findings that need nothing beyond noting (rubric section 8). Unless the user asked for no plain-language explanations (`explain_terms` false), run the plain-language pass and explain every term it lists (rubric section 9):
```
python3 S/scripts/plain_language.py S/references/standards.json W/review.json
python3 S/scripts/validate_review.py S/references/standards.json W/review.json W/document.json
```
Fix every ERROR. Read every WARN: name the rubric section 4a row or an "Override:" in `severity_reason` for a severity that differs from the rule, lift money findings to High, add missing findings, complete cut-off quotes, bold the critical words, flag subjective wording, cut long Issue points and Actions, and for scanned contracts check the quoted pages by eye.

### 6. Build and deliver
```
python3 S/scripts/build_review_workbook.py S/references/standards.json W/review.json W/<contract>_review.xlsx
python3 S/scripts/annotate_contract.py <contract> W/review.json W/<contract>_annotated.<pdf|docx> [--author "<name>"]
```
The annotated copy puts every flagged quote in the contract as a comment, formatted with bold labels:
**Severity:** C, H, M or L / **Issue:** the first Issue point / **Action:** the Action. In a PDF each quoted passage is highlighted in its severity colour with the comment on it; on a page with no text layer, a note in the left margin carries it. A signed PDF is updated incrementally, so the original signed bytes are kept. The comment author defaults to "Contract review"; use `--author` when the user asks for a name. In Word the comments are full modern comments recorded under that name as a local identity; tell the user that Microsoft 365 Word lets them edit the comments once File > Options > General has that exact user name with "Always use these values regardless of sign in to Office" ticked. Text in tracked insertions is matched too; existing comments in the file are kept. Fix every quote the script reports as not placed (usually a quote that differs from the page text), or say so in the hand-over.

Hand over the workbook and the annotated copy with a short message: role guess and basis, counts by severity, the number of findings to confirm (Critical, High and client clauses), the three to five items that matter most, the documents not supplied, and anything uncertain (scanned pages, role guess, items needing a person). Counts and the to-confirm line are formulas in the workbook; state them as the workbook will show them.

## Rules
- No quote, no finding. Quote full sentences and bold the critical words. Scanned quotes are transcriptions: say so.
- Never guess at the content of a document that was not supplied.
- Never put script names or commands in the workbook.
- Never translate. Text in another language is not reviewed; check 5 records it as Critical.
- One problem, one finding, at the highest severity any rule gives (rubric section 8). A failed check already recorded as a finding points to it with `covered_by`.
- Mapping the standard's terms to the contract's own (`defined_terms`) is a judgement call: read the Suggested language before handing over.
- The skill is exempt from the standards' Review Method reviewer output: no tracked-changes copy, cover note or proceed / escalate recommendation. The review workbook replaces it.
- Explain legal terms and clause codes in plain words where they are used, unless the user asks not to.
- The Issue is a few simple points a 10 to 15 year old could follow: what the contract says, what could happen to Start2, and how Start2's standard differs. The Action is Start2's first step only.
- Money findings (fee, payment, set-off, late payment, cost recovery, liability caps, indemnities, penalties) are at least High.
- Do not mark a clause Conforming without reading it.
- Do not apply provider standards to a buyer-side contract.
- Never invent contract text, page numbers or clause numbers.
- Every Critical, High and client-clause finding is confirmed by a person before action. Sign-off: the Director of People and Operations and the Regional Director of Innovation and Product Strategy approve every contract; the CEO also approves any contract that differs from the Start2 template. The Summary works this out from Whose paper.
- Contracts hold personal and bank data. Keep them local. No external services.
- After the standards workbook changes, run `parse_standards.py` and `assemble_agreement.py`, then rebuild the blank template.
