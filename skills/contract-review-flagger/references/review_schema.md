# review.json

The file Claude writes after reading a contract. `build_review_workbook.py` turns it into the review workbook, and
`validate_review.py` checks it first. Every value is a string unless stated.

```json
{
  "summary": {
    "contract": "Name or title of the contract",
    "file": "source file name",
    "contract_type": "Service | Funding | Vendor | Other",
    "paper": "Start2 template, unmodified | Start2 template, modified | Client or third-party paper",
    "standards_version": "optional; defaults to the standards file name",
    "our_entity": "Start2 entity as named in the contract",
    "our_role": "Provider | Buyer | Other",
    "role_basis": "one sentence; say 'assumed' when guessed",
    "counterparty": "the other party",
    "defined_terms": {"Start2": "the Contractor", "Company": "Canada"},
    "explain_terms": true,
    "consider_comments": false
  },
  "facts": [ {"fact": "Total fee", "value": "USD 100,000 excl. tax = 60,000 + 40,000", "where": "5.1 (p. 3)"} ],
  "findings": [
    {"severity": "Critical | High | Medium | Low",
     "severity_reason": ["Rubric 4a: 50/50 split → High", "Money term: floor High → High", "Result: High"],
     "type": "Missing | Partial | Deviant | Client: Reject | Client: Escalate | Client: Conditional | Client: Accept | Unclassified clause | Commercial | Execution | Not supplied | Other",
     "clause": "standard clause ID (LOL), playbook row name, 'Check 3', or the document name for Not supplied",
     "where": "13.1 (p. 10) | Not in contract",
     "quote": "verbatim full sentence or sub-clause, the critical words in **bold**; excerpts joined by '...'; '(clause absent)' when nothing exists",
     "issue": ["two to four simple points (one or two for Low), each at most 25 words, written so a 10 to 15 year old could follow: Start2 gets no money when the contract is signed.", "..."],
     "action": "one point, Start2's first step only, at most 15 words: Ask client for 50% payment on signing.",
     "subjective": true,
     "action_required": false,
     "money": true,
     "suggested_language": "optional: wording to propose; omit for standard clauses to use the Start2 standard"}
  ],
  "coverage": { "LOL": {"verdict": "Conforming | Partial | Deviant | Missing | Not supplied | N/A", "where": "", "note": "a plain sentence",
                        "document": "Not supplied only: the document name, exactly as the clause of its Not supplied finding"} },
  "client_screen": { "Exclusivity": "No match", "Insurance requirement (minimum cover, evidence, or additional-insured status)": "Insurance requirement (minimum cover, evidence, or additional-insured status)" },
  "checks":   { "4": {"result": "Pass | Fail | N/A | Cannot verify", "location": "clauses, pages or annexes checked", "evidence": "what was seen, with pages",
                    "covered_by": "optional: the clause of the finding that already records this problem (one problem, one finding)",
                    "correct": ["App. A 3.5 (p. 3): replace 'Start2 Group' with START2 GROUP PTE LTD", "..."]} },
  "documents_not_supplied": [
    {"document": "SACC 2035 (2022-12-01) General Conditions - Higher Complexity - Services",
     "search": ["2035 (2022-12-01)", "General Conditions"],
     "references": [
       {"where": "Art. 5 (p. 4)", "quote": "**2035 (2022-12-01), General Conditions** - Higher Complexity - Services, apply to and form part of the Contract."},
       {"where": "App. A 21.6 (p. 7)", "quote": "... interest will be paid in accordance with section 17 of **2035 (2022-12-01), General Conditions** – Higher Complexity – Services."}
     ],
     "part_of_contract": true,
     "governs": "what the contract says or shows it covers, never a guess at its content",
     "effect": "which findings and coverage rows could not be completed",
     "action": "how to obtain it and what to check once it is in hand"}
  ]
}
```

`issue` is a list of simple points and `action` a single short point (rubric section 9); the workbook shows both as
bullets. `severity_reason` is a list of steps from the starting rule to the result (rubric section 8), ending
"Result: <severity>"; it fills the hidden Severity computation column. `money` (boolean) marks a money finding that the
default list (FEE, SETOFF, LATEPAY, COSTREC, LOL, INDEM, Commercial findings, the money playbook rows) does not catch.
`explain_terms` is true unless the user asked for no plain-language explanations; it is not asked at intake.
`subjective` (boolean) is true when the quote holds wording that lets the counterparty alone judge Start2's work,
payment or people (rubric section 5a); omit it otherwise. `action_required` (boolean) is false only when the finding
needs nothing beyond noting it (rubric section 8); omit it otherwise. `part_of_contract` is a boolean. `references`
lists every place the document is named; `search` holds the names used to find them (`find_references.py`). `document` on a coverage entry is used only with `Not supplied`. `consider_comments` is set only when the file has comments (intake question 3). `defined_terms` is a judgement map of the standard's terms to the contract's own. `defined_terms`,
`suggested_language` and `documents_not_supplied` are optional.

Rules enforced by `validate_review.py`:
- Every summary field except `standards_version` and `defined_terms` is filled.
- Provider role: `coverage` has all 34 clause IDs. Other roles: coverage may be all `N/A`.
- `checks` has results for 1 to 12.
- Quotes are found in the text of a text PDF or DOCX (`**` markers are ignored). Quotes of a scanned contract cannot be machine-checked.
- Action text that names a script is an error.
- A Missing, Partial or Deviant finding whose severity differs from the rule gives a warning. The rule includes the one-level raise when `subjective` is true, the one-level reduction when `action_required` is false, and the High floor for money clauses. Keep a difference only with an "Override: <why>" step in `severity_reason`.
- A finding without `severity_reason`, or whose last step is not "Result: <its severity>", gives a warning. So does a money finding below High.
- An action that asks for nothing ("Record.", "None.") without `action_required: false`, or `action_required: false` without an action starting "No action needed", gives a warning.
- Unless `explain_terms` is false, a legal term or Start2 clause code left unexplained (`plain_language.py`) gives a warning and the workbook adds a "Terms used" line for it. When false, neither happens.
- An Issue that states or justifies the severity or verdict ("rated High", "raised one level", "rates this Partial") gives a warning.
- Document references: every quote must be found in the document (error), and a paragraph matching `search` that no reference covers gives a warning.
- A quote with subjective wording but no `subjective` flag, a quote with no bold part and a quote that ends mid-sentence each give a warning. So does an issue that is not a list, has more than 4 points, a point over 25 words, or only 1 point on a Critical, High or Medium finding, and an action over 15 words, with more than one step, or with a fallback ("if they decline").
- A check with result Pass, Fail or Cannot verify and no `location` gives a warning. So does a coverage note under 12 words (Missing, Partial, Deviant, Not supplied) or 6 words (otherwise), a playbook row with no `client_screen` decision, and a figure with a unit (days, months, %) stated in the Issue but absent from its quote, outside sentences about the Start2 standard. A `client_screen` value that is neither "No match" nor a finding's clause is an error.
- A failed check with no `correct` list gives a warning; `correct` must be a list of strings. A `covered_by` that names no finding's clause is an error.
- Text in another language without check 5 `Cannot verify` and a Critical `Check 5` finding gives a warning; so do comments without `consider_comments`.
- Excerpts in a quote are separated by an ellipsis with a space on each side; an ellipsis inside a fill-in such as `[....]` is contract text.
- A Missing, Partial or Deviant coverage verdict without a finding gives a warning. So does a failed check with neither an Execution finding nor `covered_by`, and a document with `part_of_contract` true without a `Not supplied` finding.
- A severity allowed only by a rubric section 4a row gives a warning unless `severity_reason` names the row ("Rubric 4a: ...").
- A Missing, Partial or Deviant finding on a clause whose coverage verdict is Conforming or N/A gives a warning.
- A `Not supplied` coverage verdict with an empty `documents_not_supplied` list is an error. A `Not supplied` verdict without `document`, or whose `document` matches no `Not supplied` finding, gives a warning.
- The Coverage sheet shows, for each clause, the highest severity among its findings (by clause ID, or by `document` for Not supplied), so coverage and findings agree. A clause with a finding shows that severity even if its verdict was left Conforming.
