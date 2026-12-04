# Review rubric

How Claude judges a contract. Read once per review. The standards live in `standards.json` (built from the standards workbook). The severity rules in section 8 are approved.

## 0. Principles
- Evidence first. Every finding carries a verbatim quote and a page. No quote, no finding. For an absent clause write `(clause absent)` and `Not in contract`.
- The quote holds every fact the Issue relies on. If the Issue mentions a time limit, an amount, a condition or a step (for example a 15-working-day plan and a 30-day termination right), the quote shows the contract words for each, joined as excerpts if they sit in different sentences. `validate_review.py` warns when a figure in the Issue is missing from the quote.
- Quotes give the fullest context. Quote the whole sentence, sub-clause or list the finding rests on, never a fragment cut off mid-sentence or ending at "that:" or "by:" before the list it introduces. Where the relevant words sit in a long clause, join the excerpts with `...` (each excerpt still verbatim and complete in itself). Aim for under about 1,200 characters per quote.
- Bold the critical words. Wrap the words the finding turns on in `**double asterisks**` (rendered bold in the workbook), for example `perform the Work in accordance with **standards of quality acceptable to Canada**`. Bold only what the Issue discusses, usually one to three phrases.
- Never describe what an unsupplied document contains. Write "not supplied, so not reviewed", not "may provide", "typically includes" or "usually covers" (section 1, Documents not supplied).
- Never mark a clause Conforming without reading the clause text against `required_content` and `standard_language`.
- English only. A translated contract is reviewed as written; say that the original was not seen.
- Never translate. When the contract also holds text in another language (a bilingual agreement, a mirror column, a translated annex), review the English text only and do not read, translate or compare the other text. Execution check 5 is `Cannot verify` and the review adds one Execution finding, clause `Check 5`, at Critical: the other-language text was not reviewed, and a fluent reviewer must confirm before signing that both versions match on at least fee, term dates and liability. `run_checks.py` flags such text (check 5, kind `other_language_text`). The language-precedence standard (`LANG`) is still judged from the English text.
- This is a screen against Start2's own standard. It is not legal advice. Do not send contract text to any external service.
- Ask once, at the start. Everything the review needs from the user (entity and role, documents not supplied, and whether to consider comments when the file has any) goes in one intake message before the review begins (section 1a). After the answer, do not stop to ask again: guess where needed and record the guess.

## 1. Context to establish first
**Signature status.** Every contract is treated as not yet signed, even when it carries signatures or dates. Do not ask about it at intake. Every Action asks for changes before signing.
**Paper.** Start2 template unmodified (compare to `base_agreement_assembled.md`), Start2 template modified, or client or third-party paper. Filling the deal-specific blanks (entity, fee, dates, scope, Appendix) leaves the template unmodified; any change to clause wording, including the 50/50 payment fallback, makes it modified. A new contract on anyone else's paper is the 5-business-day case. Paper also sets the sign-off chain: the CEO approves every contract that is not an unmodified Start2 template.
**Contract type.** Service (Start2 sells a service for a fee), Funding (a funder pays a programme through ceilings, claims and audits), Vendor (Start2 buys), Other. For a Funding contract read `FEE` as the funding terms and `COSTREC` as reimbursement and refund terms; set-off, audit, clawback and claim documents matter more.
**Documents not supplied.** List every outside document the contract names that was not supplied with it: general or supplementary conditions, standard clause sets (for example SACC 2035), the bid or proposal, statements of work, policies, codes of conduct, manuals, guidelines, websites and links, other agreements, and annexes or schedules cited but not attached. `run_checks.py` lists candidates (kind `referenced_document`); read the whole contract for more. Leave out statutes and regulations unless the contract makes a named code or policy a contract term, and always leave out institutional arbitration rules (for example LCIA, SIAC, ICC, UNCITRAL or HKIAC rules), even when incorporated by reference. When unsure, list it.
- Ask for them in the intake message (section 1a). Ingest and review any the user supplies as part of the contract; record the rest.
- Find every place each document is named: run `scripts/find_references.py W/document.json "<name>" "<other names>" --json` with every name the contract uses for it (for example "2035 (2022-12-01)", "General Conditions", "SACC"). Check each hit, correct its clause number, and keep every one that refers to the document, including the cover page and the priority-of-documents list.
- Record each in `documents_not_supplied`: document name and version, `search` (the names used to find it), `references` (every place it is named, each with `where` and a verbatim `quote` with the name in **bold**), `part_of_contract` (true when the contract says it applies to or forms part of the contract), what the contract says it governs, which findings and coverage rows it leaves open, and the action.
- Each document with `part_of_contract` true, or that imposes obligations on Start2, also becomes a finding of type `Not supplied` with the document name as the clause (section 8 for severity).
- A standard clause whose topic the contract hands to an unsupplied document (for example "interest will be paid in accordance with section 17 of 2035") gets coverage verdict `Not supplied`, a note naming the document, and `document` set to the same name used as the clause of that document's `Not supplied` finding, so the Coverage severity follows that finding.

**Page types.** Body, annex, template form (blank claim or bank forms: note them, do not review them as clauses), FAQ or guidance pages (treat as part of the contract). An annex page that holds only a file icon or a title means the annex is not included.

## 1a. Intake: one message, then wait
After ingest, run `scripts/intake.py W/document.json`. It drafts one message with two questions, and a third when the file has comments. The message holds the numbered questions and nothing else: no introduction, no first-read summary, no observations or findings, no notes (for example about image pages or other-language text) and no closing line. Put each guess inside its question in a few words, fill the bracketed prompts and delete the brackets:
1. **Entity and role.** The Start2 names found and the party Start2 appears to be. Add your role guess (section 2) so the user confirms or corrects it in the same reply.
2. **Documents not supplied.** The outside documents the contract names. Remove ones that are attached or are only statutes, add any the patterns missed, and ask which the user can send.
3. **Comments** (only when the file has comments). Whether to consider them. Record `summary.consider_comments` (true or false). True: read `document.json` `comments` as the commenters' proposed positions, mention them in the Issue or Action of the matching findings, never quote them as contract text and never let them change a verdict. False: ignore them entirely.

Send it as one message and wait. Record the answers: `summary.consider_comments`, `role_basis` ("confirmed by the user"), and the supplied or missing documents. If the user does not answer a question, use your guess and say so in `role_basis` or the hand-over.

Plain-language explanations are always on: set `summary.explain_terms` to true without asking. Set it to false only when the user asks for it (for example "no plain-language explanations" in the request or the intake reply).

## 2. Role
Run `scripts/match_entities.py`. The entities in `references/start2_entities.json` are ours: Start2 Group Pte. Ltd. (Singapore), Start2 Group K.K. (Japan), Start2 Group India Private Limited (India), Start2 Group Korea Ltd. (South Korea), Deruchuang Consulting Management (Shanghai) Co., Ltd. (China), and the trading name Start2 Asia.
1. **KNOWN** (a listed entity named, by its name or an alias, in any case or script): that party is ours.
2. **FLAG** (any other name containing "Start2", including "Start2" or "Start2 Group" on their own when no listed entity is named): ask in the intake message (section 1a) which name was found and where, and whether it is a Start2 entity of ours and in what role.
3. **Right entity for the deal** (`PARTIES`): the contracting entity should be the listed entity of the country where the service is delivered or the client is based, with its name exactly as listed. A different listed entity (for example the Japan entity on a Singapore programme), or a registration number that differs from the one listed, is a Deviant `PARTIES` finding at its base severity (Critical). The list holds no bank details: check 7 compares bank details with the named entity by eye.
4. Nothing found: guess. Signals: who performs the service and who pays; names that resemble Start2; who the standards' provider protections would protect (mentors, methodology, programme delivery).
5. Role is Provider (we deliver), Buyer (we pay a vendor) or Other (neither). Write `our_entity`, `our_role` and a one-sentence `role_basis` containing "assumed" when guessed.
6. Provider: run the full review. Buyer or Other: do not apply the standards. Set every coverage verdict to N/A with note "Not assessed: not provider-side", report only role-neutral findings (checks, commercial arithmetic, internal contradictions, blank or missing content), and let the Summary "To confirm" line read "Not assessed".

## 3. Facts to extract (Summary, Key facts)
Parties and addresses, signing date, term and end date, fee or funding amounts with currency and tax treatment, payment schedule, percentages and their arithmetic (use `run_checks.py` info), governing law and forum, language, list of annexes present or absent. Give the clause and page for each.

## 4. Coverage (provider role)
For each clause in `standards.json` (34 rows, Must Have first):
1. Find every contract clause that deals with the topic. One standard clause may map to several contract clauses and the reverse.
2. Break `required_content` into its elements and check each one. Use `standard_language` and `mutuality` to see what a conforming clause looks like and who it binds.
3. Verdict: **Conforming** all elements present and balanced as in the standard; **Partial** present but an element is missing; **Deviant** present but it contradicts the standard (one-sided against Start2, a different number, a different mechanism); **Missing** no such clause; **Not supplied** the contract hands the topic to a document that was not supplied, so it could not be checked; **N/A** the standard does not apply (for example `LANG` in a monolingual contract, `NOCOST` always).
4. Fill `where` (clause number and page) and a `note`: one or two plain sentences saying what the contract says or lacks and why it matters, never shorthand such as "no carve-out" or "open-ended extras" (at least 12 words for Missing, Partial, Deviant or Not supplied, 6 otherwise).
5. Missing, Partial and Deviant verdicts each get a Finding (type = the verdict, clause = the ID).
6. Good to Have and Nice to Have clauses: Missing is Low. For `ABC` raise to Medium when the counterparty is government-linked or state-owned and say so in the issue.

## 4a. Payment split, higher cap, cancellation terms and open-ended scope
These clauses have fixed positions. Apply them on top of section 4. The severities below replace `base_severity` for the cases listed; every other deviation in these clauses keeps the section 8 rule. Where a contract matches more than one row in a table, the most severe row applies; name the other rows in `severity_reason`. When the severity comes from a row below rather than the section 8 rule, name the row in `severity_reason` (for example "Rubric 4a: 50/50 split → High"). `FEE`, `LOL` and `COSTREC` are money clauses, so no row here is below High (section 8, money floor).

**Payment split (`FEE`).** Standard: 50% on signing, 30% midway through the Service on delivery of named deliverables, 20% on Completion, each due within 7 days of Start2's invoice. The signing instalment is non-refundable on Commencement.

| What the contract says | Verdict | Severity |
|---|---|---|
| 50/30/20, with the 30% tied to deliverables named and described in the payment clause, or in an Appendix the payment clause refers to | No finding on the split | - |
| More than 50% on signing (for example 60/40, 70/30, 100% upfront) | No finding on the split | - |
| 50% on signing with a different remainder (50/50, 50/25/25, 50/40/10) | Deviant | High (money floor). The Action: confirm with the deal owner the split is intended; the CEO must approve it |
| Less than 50% on signing (40/60, 30/70, 40/40/20, 100% on Completion) | Deviant | High |
| A middle tranche not tied to named and described deliverables (tied to a date, to "midway", or left blank) | Deviant | High |
| A middle tranche tied to deliverables in an Appendix that was not supplied | Not supplied | section 8 |
| A tranche with no due date (the standard is 7 days from Start2's invoice) | Partial | High (section 8 rule) |
| A due date longer than 7 days from invoice (beyond 30 days is also the client-clause reject row) | Deviant | Critical (section 8 rule) |
| Signing instalment non-refundable from signing | No finding | - |
| Contract silent on whether the signing instalment is refundable | Partial | High (money floor) |
| Signing instalment refundable, in full or in part, after Commencement | Deviant | High (money floor) |

Commencement and Completion need only a defined event; a blank one is a failed check 1. For a Funding contract do not apply the split: check only that every payment has a defined trigger, and record an undefined trigger as `Commercial` (High).

**Higher cap (`LOL`).** Standard: 2x the total Service Fee paid or payable, binding both parties, for breaches of confidentiality, data protection and IP. 2x is the only accepted figure.

| What the contract says | Verdict | Severity |
|---|---|---|
| 2x for all three breach types, binding both parties | No finding on the higher cap | - |
| No higher cap: these breaches fall under the general cap | Partial | High (section 8 rule) |
| A different multiple, higher or lower | Deviant | High |
| A higher cap that covers only some of the three breach types, or binds one party only | Deviant | High |
| A fixed amount equal to 2x the Service Fee | Deviant | High (money floor; the amount does not follow a change in the fee) |
| A fixed amount not equal to 2x the Service Fee | Deviant | High |
| No liability cap at all, or unlimited liability | Missing, or the client-clause hard stop | Critical |

Below 2x leaves Start2 under-protected when the counterparty breaches; above 2x raises Start2's own exposure. Say which in the Issue.

**Cancellation (`COSTREC`).** Standard: cost recovery or roll-forward, or both, for every cancellation or termination. Roll-forward means Start2 keeps the fee paid and credits it to a rescheduled programme. It must be agreed in the contract itself, and the contract must say what happens to the credited money if the rescheduled programme does not take place.

| What the contract says | Verdict | Severity |
|---|---|---|
| Cost recovery for every cancellation or termination, with no roll-forward, or with a roll-forward that is agreed in the contract, has a time limit and says what happens to the credited money | No finding | - |
| Such a roll-forward without cost recovery, where the scope shows no third-party cost and delivery depends mainly on Start2 | No finding; say so in the coverage note | - |
| Such a roll-forward without cost recovery, where the scope shows third-party costs (venue, mentors, travel, subcontractors) | Deviant | High (money floor) |
| Roll-forward left to the parties to agree after cancellation ("may agree to reschedule and credit the fee"), with or without cost recovery | Deviant | Critical |
| Roll-forward that does not say what happens to the credited money if the rescheduled programme does not take place, with or without cost recovery | Deviant | Critical |
| Roll-forward with no time limit for the rescheduled programme | Partial | High (money floor) |
| Cost recovery or roll-forward for force majeure only, not other cancellation or termination | Partial | High (money floor) |
| Neither | Missing | High (section 8 rule) |

A clause that only lets the parties discuss postponing or rescheduling the programme, without saying what happens to the fee, is not a roll-forward: the Start2 force majeure standard (FM) does this, and it is judged under `FM`.

**Open-ended scope (`SCOPE`).** In a fixed or firm-price contract, scope that is "including but not limited to" a list, that requires further unlisted elements, or that runs past the end of the term is Partial at High (not the usual Medium); name the rule in `severity_reason`.

## 5. Client clauses and anything outside the standard
Every contract clause not mapped in step 4 is a candidate. Compare it with the playbook rows in `standards.json` (`client_inserted_clauses`): exclusivity, clawback or refund on underperformance, most-favoured pricing, unlimited liability, IP assignment, governing law switch, payment terms beyond 30 days, confidentiality carve-outs for affiliates, insurance, audit rights, payment suspension on allegation, minimum-threshold revenue, grant flow-down audit rights, liquidated damages.
- Within Start2's position: type `Client: Accept`, Low.
- Position met with conditions to confirm: `Client: Conditional`, Medium.
- Playbook says escalate or the grant flow-down row applies: `Client: Escalate`, High.
- Reject threshold met: `Client: Reject`, Critical. "Hard stop" rows are always Critical.
- Not in the playbook: apply the generic screen below and use `Unclassified clause`. Default Medium, Low if benign, High for a client right to suspend or stop the work at any time without time or cost relief.
- Decide every playbook row, matched or not, in `client_screen` (`{"<row>": "No match"}` or the clause of the finding that records it), so a clause within Start2's position (for example insurance at the contractor's discretion) is not dropped. `validate_review.py` warns on rows with no decision.
Generic screen: one-way termination or cancellation rights, open-ended scope (section 4a), suspension or stop-work rights, per-breach penalties, uncapped indemnity, price control, unfunded obligations, outcome-linked payment, payment conditions with no deadline, data or audit access, exclusivity, non-compete.

## 5a. Subjective standards
A subjective standard lets the counterparty alone judge Start2's work, payment or people: "acceptable to Canada", "to the satisfaction of the Client", "in its sole discretion", "as determined by the Company", "suitable to", "in acceptable form or condition". Such wording can be used to withhold acceptance, and so payment, without an objective test Start2 can point to.
- `run_checks.py` lists candidates (check `S`, kind `subjective_standard`); `scripts/subjective.py` holds the patterns. Confirm each and look for others in the text.
- Every finding whose quoted text holds such wording sets `"subjective": true` and is raised one severity level above the section 8 rule (Low to Medium, Medium to High, High to Critical; Critical stays Critical). Bold the subjective words in the quote. The Issue does not mention the raise.
- Subjective wording that no other finding covers gets its own finding: type `Deviant` under the standard clause it bears on (`WARR` for quality, `FEE` for payment conditions, `SCOPE` for deliverables), otherwise `Unclassified clause`, raised one level from its usual severity.
- Where subjective acceptance controls payment, say how much of the fee depends on it.

## 6. Execution checks (1 to 12)
Run `scripts/run_checks.py` and judge each candidate. It covers blanks and placeholders (1), duplicate or undefined clause numbers (2), date errors (3), annex presence and outside documents (9), translation (5) and tracked changes (8), plus subjective standards (S, section 5a). You must still judge 4, 6, 7, 10, 11, 12 yourself and confirm or dismiss every candidate (labels that introduce a list and end in a colon are false positives).
Result per check: Pass, Fail, N/A, Cannot verify, with a `location` (the clauses, pages or annexes checked) so the result can be cited. Check 5 with other-language text follows section 0. Check 12 covers leftovers from any other contract, country or period, on Start2 or client paper: tax names from another country (VAT where GST applies), obsolete wording (pandemic measures), and currency, law or entity names that do not fit this deal. Each Fail also becomes a Finding with type `Execution` and clause `Check n` (unless the same problem is already a finding: set `covered_by` instead, section 8), and lists in `correct` every contract clause or page that needs correcting, each with what to change, for example "App. A 3.5 (p. 3): replace 'Start2 Group' with START2 GROUP PTE LTD and put a telephone number in the Telephone field".

## 7. Commercial pass
Fee, currency, tax, payment trigger and due date, term dates, balance amounts, ceilings against annex totals. Check that the invoicing instructions fit the payment schedule: invoice frequency against milestones, the form an invoice must take, and what starts the payment period; a mismatch that lets the client treat an invoice as not acceptable is a contradiction (High). Findings of type `Commercial`. `run_checks.py` lists arithmetic candidates as check `C` (kind `percent_does_not_reconcile`); confirm or dismiss each.

## 8. Severity
| Source | Severity |
|---|---|
| Missing or Deviant Must Have clause | the clause's `base_severity` |
| Payment split, higher cap and cancellation cases listed in section 4a | as set in section 4a |
| Partial Must Have clause | one level lower, floor Low |
| Good or Nice clause missing | Low (`ABC` Medium for government-linked counterparty) |
| Client clause: Reject threshold met or hard stop | Critical |
| Client clause: escalate-always row or grant flow-down | High |
| Client clause accepted with conditions to confirm | Medium |
| Client clause within position | Low |
| Unclassified clause (section 5 generic screen) | Medium; Low if benign |
| Execution: blank essential field | High |
| Execution: annex missing or wrong in a payment or scope clause | High |
| Execution: date or cross-reference mismatch | Medium |
| Execution: numbering, typo, naming | Low |
| Commercial: contradiction or undefined money term | High; unusual but explained Medium |
| Not supplied: document that forms part of the contract | High |
| Not supplied: document that imposes obligations on Start2 but is not stated to form part of the contract | Medium |
| Execution: other-language text not reviewed (check 5, section 0) | Critical |
| Any finding whose quote holds subjective wording (section 5a) | one level above its rule, Critical at most |
| Any finding that needs no action (below) | one level below its rule, after any subjective raise, Low at least |
| Any money finding (below) | at least High, applied last |
`validate_review.py` warns when a Missing, Partial or Deviant severity differs from the rule, including the adjustments, and when a money finding is below High.

**Money findings are at least High.** A money finding is any finding on: the standard clauses `FEE` (fee, payment split, due dates, refundability), `SETOFF`, `LATEPAY`, `COSTREC`, `LOL` (liability caps) and `INDEM` (indemnities); every `Commercial` finding; the playbook rows on clawback or refund, most-favoured pricing, unlimited liability, payment terms beyond 30 days, payment suspension or clawback, revenue contingent on a minimum threshold, and liquidated damages; and any other finding whose problem is what Start2 is paid, when, or what it may have to pay or refund (set `"money": true` on it, for example an Unclassified clause on withholding payment, a Not supplied document that sets payment terms, or an Execution finding on a fee figure). A money finding rated Low or Medium by the other rules becomes High; Critical stays Critical. Insurance and audit rows are not money findings.

**One problem, one finding, at the highest level.** When the same problem is caught by more than one rule, record it once, at the highest severity any of those rules gives, and name the other rules in `severity_reason`. Typical cases: a standard clause that also matches a client-clause playbook row (for example an IP clause that assigns Start2 materials, where the playbook reject threshold gives Critical); a missing clause that also fails an execution check (no signature block and check 6); a document not supplied that also fails check 9. A failed check whose problem is already a finding sets `covered_by` to that finding's clause instead of a separate Execution finding; the Checks sheet then points to it.

**Order of the rules.** First take the highest severity any applicable rule gives (one problem, one finding), then raise one level for subjective wording, then lower one level if no action is needed, then lift a money finding to High if it is below.

**`severity_reason`** (every finding) records that computation as short steps, one per line, ending with the result. It fills the hidden Severity computation column next to Severity. Steps, as they apply:
1. The starting rule and its level: "Missing Must Have clause LOL: base severity → Critical", "Rubric 4a: 50/50 split → High", "Client: Reject threshold met → Critical", "Execution: blank essential field → High".
2. Other rules that also matched (one problem, one finding): "Also client row Unlimited liability (Critical); highest kept".
3. Adjustments: "Subjective wording ('to Canada's satisfaction'): +1 → Critical", "No action needed: −1 → Low", "Money term: floor High → High".
4. "Override: <why>" only when the severity departs from every rule above.
5. "Result: <severity>". It must match the Severity column.

**No action needed.** Set `"action_required": false` when Start2 has nothing to do about the finding: no negotiation, no internal check, no change to how the work is delivered, only noting it. Typical cases: a client clause within Start2's position, a standard government term that cannot be changed and has no practical effect on delivery or payment, a slip with no consequence. The Action then starts "No action needed:" and says why in a few words (for example "No action needed: Start2 has no office in Canada."). Lower the severity one level. If any step remains, even a check, the finding needs action and keeps its severity. Critical and High findings that remain after the reduction still go to a person to confirm.

## 9. Writing findings
Findings are read by colleagues who may not be lawyers and who want the point at a glance. Write the Issue so that a 10 to 15 year old could follow it: simple everyday words, short sentences, and enough detail to see why it matters. The Action stays one short step. No flowery language, no padding, no repetition of the quote.

**`issue`** is a list of points: two to four for Critical, High and Medium findings, one or two for Low and no-action findings. Each point:
- holds one idea in one or two short sentences, never more than 25 words;
- uses words a 12-year-old knows. No legal terms, no Latin, no clause codes, no abbreviations a child would not know ("SOW" becomes "the work plan"). Say what the words mean instead: "Canada can take money it says it is owed out of what it pays Start2", not "set-off";
- uses real numbers from the contract (amounts, days, dates) so the reader sees the size of the problem.
Cover, in this order where they apply:
1. What the contract says or leaves out, plainly: "Start2 gets nothing when the contract is signed. The first money comes after the first stage."
2. What that could mean for Start2 in real life: "Start2 would pay mentors and venues for months before Canada pays anything."
3. How Start2's standard contract is different: "Start2's standard contract asks for half the money at signing, paid within 7 days."
Put the most important point first. The points also appear, one per line, in the comment on the quote in the annotated contract. Do not state or justify the severity, the verdict (Partial, Deviant) or the type: the Severity, Severity computation and Type columns show them. No recommendations: they belong in the Action.

**`action`** is one point: the first thing Start2 should do, nothing after it. Start with a verb, about 10 words, never more than 15: "Ask client for 50% payment on signing.", "Ask client to cap liability at 2x the fee.", "Confirm with deal owner the 50/50 split is intended.", "Escalate to the CEO before signing.". No fallback, no "if they decline", no list of steps, no who-approves explanation. When the Suggested language column will be filled, "Propose the wording in Suggested language." is enough. Never put command text or script names in the Action. A no-action finding: "No action needed: <why, in a few words>."

**Plain language** (always on; skip only when `summary.explain_terms` is false because the user asked). Avoid legal terms altogether in the Issue; say what happens instead. If one is unavoidable, explain it in a few words in brackets straight after it: "an indemnity (a promise to pay for the other side's losses)". The Action may name a term the reader needs to ask for, with the same short explanation. Refer to Start2 standard clauses by what they do ("Start2's standard contract"), never by code. Before validating, run `scripts/plain_language.py S/references/standards.json W/review.json`; it lists every term and code from `references/plain_terms.json` left unexplained in Issue, Action, coverage notes, check evidence and document rows. Rewrite each one. The workbook adds a "Terms used" line to any cell still holding an unexplained term, but that is a safety net. Add new terms to `plain_terms.json` when a review uses one it does not list.

The Suggested language column is filled automatically from the standard for standard clauses; for client, unclassified and commercial findings where a change is asked, write `suggested_language` in the finding.

**`summary.defined_terms`** (judgement, not a script check) maps the standard's terms to the contract's own: party names and any other term the contract names differently, such as the fee, the service, the programme or the participants (for example `{"Start2": "the Contractor", "Company": "Canada", "Service Fee": "remuneration"}`). Use your best judgement on which terms to map; read the Suggested language afterwards and adjust the map if it does not read naturally. This is a Claude judgement step: the scripts only apply the map.

Examples:
- Payment split, client paper.
  - Issue: ["Start2 gets no money when the contract is signed. The first payment comes only after the first stage is finished.", "Most of the money, SGD 50,685 of SGD 59,405, comes after the whole programme is over.", "Canada then has 30 days to pay, so Start2 pays mentors and venues for months before being paid.", "Start2's standard contract asks for half the money at signing, paid within 7 days."]
  - Action: "Ask Canada for 50% payment on signing, due within 7 days."
- Delay clause, government contract.
  - Issue: ["If something outside Start2's control causes a delay, Start2 must tell Canada at once and send a plan within 15 working days.", "If the delay lasts 30 days, only Canada can end the contract, and Start2 gets nothing back for money already spent.", "Start2's standard contract treats both sides the same and pays back costs already spent."]
  - Action: "Ask Canada to pay work done and committed costs on termination."
- Non-solicitation missing, no action.
  - Issue: ["Nothing stops the startups or Canada from hiring Start2's mentors directly after the programme."]
  - Action: "No action needed: Canada is unlikely to hire our mentors."
- Not like this: "Excusable Delay protects Contractor only; 30-day termination right, no cost claims." (legal shorthand a young reader cannot follow) or a long paragraph that repeats the clause.

Other rules:
- Order does not matter; the workbook sorts by severity.
- Confirm Critical, High and client-clause findings with a person (the workbook says so in Read Me).
- For scanned contracts add a point to the Issue when a reading is uncertain: "Scanned page; check wording by eye."

## 10. What to log
Critical and High findings, and every client-clause finding, are logged for a person to confirm. The workbook counts them on the Summary. The skill gives no other recommendation. It is exempt from the reviewer output on the standards' Review Method sheet (tracked-changes copy, cover note and a proceed or escalate recommendation): the review workbook replaces it. The Summary shows the sign-off chain worked out from Whose paper: the Director of People and Operations and the Regional Director of Innovation and Product Strategy for every contract, and the CEO as well for anything other than an unmodified Start2 template.
