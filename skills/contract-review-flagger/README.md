# Contract Review Flagger

## What it does

The Contract Review Flagger reads a contract and checks it against Start2 Asia's own contract standards. It returns one Excel workbook that shows:

- which of Start2's standard protections are in the contract, which are weak, and which are missing;
- clauses the client has added that Start2 would normally push back on;
- practical problems with the document itself, such as blanks, wrong dates, mismatched names or missing annexes;
- documents the contract relies on but that were not attached;
- for each issue, a few short points on what is wrong, the first thing Start2 should do, and Start2's standard wording to propose.

Each issue is rated Critical, High, Medium or Low, so the most important items are at the top.

It is a screen against Start2's own standards, not legal advice. Every Critical and High item, and every client-added clause, is confirmed by a person, and every contract still goes through the sign-off chain.

### When to use it

| Situation | What it helps with |
|---|---|
| A client sends their own contract or terms | Spot clauses that go against Start2's position before you agree to anything. |
| Start2's template comes back with changes | See exactly where it now differs from the standard. |
| Before signing | Catch blanks, wrong dates, wrong entity names and missing annexes, which are hard to fix after signature. |
| A government or funder contract | Flag audit, clawback, payment and termination terms typical of public bodies, and list the general conditions they refer to. |

It works on English contracts where Start2 delivers a service or programme. The contract can be a PDF (including scanned pages) or a Word file.

## How a review works

1. **You share the contract.** Upload it and ask for a review.
2. **You answer two quick questions (three if the file has comments).** Before starting, the tool sends one message asking:
   - which Start2 company is signing, and in what role (Start2's own companies are recognised automatically: Start2 Group Pte. Ltd. in Singapore, Start2 Group K.K. in Japan, Start2 Group India Private Limited, Start2 Group Korea Ltd. and Deruchuang Consulting Management (Shanghai) Co., Ltd. in China; any other Start2 name is checked with you);
   - whether you can send any documents the contract mentions but that are not attached (for example general conditions or the original proposal);
   - if the file has reviewer comments, whether they should be considered (as proposals, never as contract text) or ignored.

   After your reply it does not stop to ask anything else.
3. **The tool reads the whole contract.** It compares every clause with Start2's standards, checks clauses the client may have added against Start2's playbook, runs 12 document checks, and goes over the money terms.
4. **It checks its own work.** Every quote is matched word for word against the contract, and the ratings are checked against the rating rules.
5. **You receive the workbook and an annotated copy of the contract,** with a short summary of the most important points.

Every contract is treated as not yet signed, so every action is a change to ask for before signing. Legal terms are always explained in plain words; say so in your request if you do not want that.

## How issues are rated

| Rating | What it means |
|---|---|
| **Critical** | Do not sign as it stands. For example: no limit on Start2's liability, the wrong Start2 company, payment that depends entirely on the client's judgement, or a client clause Start2 never accepts. |
| **High** | Fix it, or have the sign-off chain knowingly accept it, before signing. Real exposure on money, liability, intellectual property, data, disputes or scope. |
| **Medium** | Should be fixed and is usually negotiable. Raises the risk of a dispute rather than a direct loss. |
| **Low** | Housekeeping, optional clauses, or client clauses that are already within Start2's position. |

The starting point is how important the topic is: each Start2 standard clause has its own rating if it is missing or contradicted, and is rated one step lower if it is only partly covered. Two adjustments follow:

- **Up one step** when the clause lets the client alone judge Start2's work or payment, for example "acceptable to the client", "to the client's satisfaction" or "in its sole discretion". Those words are shown in bold in the quote.
- **Down one step** when Start2 has nothing to do about it, for example a standard government term that cannot be changed and has no effect on delivery. The action then starts "No action needed".
- **Money terms are at least High.** Any issue on the fee, payment split, due dates, refunds, deductions from payments, late payment, cost recovery on cancellation, liability caps, indemnities, penalties or clawbacks is rated High, or Critical where a rule already says Critical.

A missing anti-bribery clause is Low, or Medium when the client is government-linked or state-owned.

A problem caught by more than one rule, for example a clause that breaks both a Start2 standard and a client-clause rule, or a missing signature block that also fails a document check, is listed once at the most serious rating any rule gives.

Three Start2 positions have their own ratings. Where a contract matches more than one rule, the most serious rating applies, and the Severity computation column names the rule used. All three are money terms, so nothing here is below High:

| Topic | Start2 position | How a different term is rated |
|---|---|---|
| Payment split | 50% on signing, 30% midway on delivery of named and described deliverables, 20% on completion, each due within 7 days of Start2's invoice. The signing payment cannot be refunded once the programme starts. | 50/50 or another split with 50% on signing: High, and the CEO must approve it. Less than 50% on signing, a middle payment not tied to named deliverables, or a payment with no due date: High. A due date longer than 7 days: Critical. Signing payment refundable after the programme starts, or the contract silent on it: High. More paid upfront is not flagged. For funding agreements the split is not checked, only that every payment has a clear trigger. |
| Higher liability cap | Twice the total fee, binding both sides, for breaches of confidentiality, data protection and intellectual property. | Any other multiple, or a cap that covers only some of these breaches or one side only: High. No higher cap at all: High. A fixed amount instead of a multiple: High. |
| Cancellation | For every cancellation or termination, Start2 recovers the third-party costs it has committed (cost recovery), or keeps the fee paid and credits it to a rescheduled programme (roll-forward), or both. A roll-forward must be agreed in the contract, have a time limit, and say what happens to the money if the rescheduled programme never runs. Start2's standard wording has cost recovery only. | Neither: High. Roll-forward alone where the programme has third-party costs such as venues, mentors or travel: High. Roll-forward with no time limit, or cover for force majeure only: High. Roll-forward left to be agreed after cancellation, or one that does not say what happens to the money: Critical, even when cost recovery is also there. |

## What is in the workbook

### Read Me
A guide to the workbook: what each sheet and column means, and the rating scale.

### Summary

| Item | What it shows |
|---|---|
| Contract, Source file | The contract reviewed. |
| Contract type | Service, Funding, Vendor or Other. |
| Whose paper | Start2's template unchanged, Start2's template changed, or the client's own paper. Filling in the deal details (names, fee, dates, scope) does not count as a change; changing any clause wording does. |
| Comments in the file | Whether reviewer comments in the contract file were considered or ignored, as answered at the start. Blank if there were none. |
| Standards version | Which version of Start2's standards was used: the file name and the content version from its version history. |
| Our entity, Our role, Role basis, Counterparty | Which Start2 company is signing, its role, how that was confirmed, and the other party. |
| Critical, High, Medium, Low | The number of issues at each rating. These update automatically if you change a rating on the Findings sheet. |
| To confirm | How many issues need a person to confirm them: every Critical and High issue, and every client-added clause. |
| Documents not supplied | How many outside documents are missing. |
| Review lead time | The recommended review time before signature: 3 business days for Start2's unchanged template, 5 otherwise. |
| Sign-off chain | Director of People and Operations, then Regional Director of Innovation and Product Strategy, for every contract. The CEO also approves any contract that is not Start2's unchanged template. Worked out from Whose paper. |
| Key facts | Parties, dates, amounts, payment schedule, governing law, language and annexes, each with where it is in the contract. |

### Findings
One row per issue, most serious first.

| Column | What it shows |
|---|---|
| # | Row number. |
| Severity | Critical, High, Medium or Low. |
| Severity computation | Hidden column (unhide column C to read it). The steps behind the rating: the rule it starts from, any step up or down, the money-term rule, and the result. |
| Type | What kind of issue it is: a Start2 standard clause that is missing, partly covered or contradicted; a client-added clause (with Start2's position: accept, accept with conditions, escalate or reject); another unusual clause; a money issue; a document check that failed; or a missing document. |
| Clause | The Start2 standard clause, client clause or check concerned. |
| Where | The clause number and page in the contract. |
| Quote | The exact words from the contract, with the key words in bold. |
| Issue | Two to four simple points (one or two for minor items), written so that someone aged 10 to 15 could follow them: what the contract says, what could happen to Start2, and how Start2's standard contract is different. For example: "Start2 gets no money when the contract is signed. The first payment comes only after the first stage is finished." |
| Action | One short point: the first thing Start2 should do. For example: "Ask client for 50% payment on signing." |
| Suggested language | For a Start2 standard clause, Start2's standard wording with its terms (party names, fee, service and so on) replaced by the contract's own. Which terms to replace is a judgement made by the AI, so read the wording before sending it. For other issues, wording written for that issue where a change is asked. Blank otherwise. |


### Coverage
One row for each of Start2's 34 standard clauses, so you can see at a glance what the contract covers.

| Column | What it shows |
|---|---|
| ID, Clause | The Start2 standard clause. |
| Base severity | The starting rating if the clause is missing or contradicted, before the adjustments and special rules described above (including the money-term rule). Used for Severity only when the clause has no issue on the Findings sheet. |
| Verdict | Conforming (meets the standard), Partial (something is missing), Deviant (contradicts the standard), Missing, Not supplied (the contract leaves this topic to a document that was not attached), or N/A. |
| Where | Where the clause is in the contract. |
| Severity | The most serious rating among this clause's issues on the Findings sheet (for Not supplied, the issue for the missing document), so the two sheets always agree. It updates if you change a rating on Findings. A clause with no issue shows "-" if it conforms, otherwise the rating worked out from the verdict and base severity. |
| Note | A short description of what is there or missing. Details are on the Findings sheet. |

### Checks
The 12 document checks Start2 runs before a draft leaves the company and again before signature.

| Column | What it shows |
|---|---|
| #, Check | The check, for example "every placeholder is filled" or "the company name is the same everywhere". |
| Result | Pass, Fail, N/A or Cannot verify. |
| Location | The clauses, pages or annexes checked, ready to cite if the point is raised with the client. |
| Evidence | What was found, with page numbers. If the problem is already listed on the Findings sheet, the check points to that issue instead of listing it twice. |
| Clauses to correct | For a failed check, a numbered list of the clauses or pages to correct and what to change. |

### Documents not supplied
Every outside document the contract relies on that was not attached, such as general conditions, the original proposal, policies or websites. Public arbitration rules (LCIA, SIAC and similar) are not listed.

| Column | What it shows |
|---|---|
| Document | The document, as the contract names it. |
| Referenced at | Every place in the contract that mentions it. |
| Quotes | The contract text at each of those places. |
| Part of contract | Yes if the contract says the document forms part of it. Those, and documents that place obligations on Start2, also appear on the Findings sheet. |
| Governs | What the contract says the document covers. |
| Effect on this review | Which issues could not be fully checked without it. |
| Action | How to get it and what to check once you have it. |

## Annotated contract

A copy of the contract (PDF or Word, same format as the original) with every quoted passage from the Findings sheet marked as a comment, so the issues can be read in place:

> **Severity:** C
> **Issue:**
> • Start2 gets no money when the contract is signed. The first payment comes only after the first stage is finished.
> • Most of the money, SGD 50,685 of SGD 59,405, is paid only after the whole programme is over.
> • Canada then has 30 days to pay, so Start2 pays mentors and venues for months before being paid.
> • Start2's standard contract asks for half the money at signing, paid within 7 days.
> **Action:** Ask Canada for 50% payment on signing, due within 7 days.

- Severity is C, H, M or L. The Issue lists the same points as the Findings sheet.
- In a PDF, each passage is highlighted in its rating's colour (red Critical, orange High, yellow Medium, blue Low). Pages that are only a picture, such as scanned annexes, get a note in the left margin instead.
- A PDF that was signed electronically keeps its original signed content; viewers may show that comments were added after signing.
- The comments show the name "Contract review" unless another name is asked for. Each PDF comment is built the way Adobe Acrobat builds its own (a pop-up note, a unique ID, dates and a drawn highlight), so it can be opened, edited, replied to or deleted in Acrobat or Acrobat Reader. Browser viewers such as Chrome's cannot edit comments at all. Whether Word lets someone else edit a comment depends on the Word version: copy the text into a new comment to make it your own.

## Good to know

- **Scanned pages**, including pages that are an image under a repeated header such as an e-signature ID, are read from the page images. Quotes from those pages should be checked against the original before you rely on them.
- **Bilingual contracts:** only the English text is reviewed. The other language is never translated, and the Checks sheet flags this as Critical so a fluent reviewer confirms both versions match before signing.
- **Missing documents** cannot be reviewed. If a contract relies on general conditions that were not attached, the related issues stay open until those conditions are read.
- **Only English contracts** where Start2 is the service provider are reviewed against the standards. If Start2 is the buyer, the workbook shows "Not assessed" and lists only general issues such as blanks and wrong dates.
- **You can edit the workbook.** Change a rating on the Findings sheet and the Summary counts and Coverage severities update automatically. Changing a verdict on the Coverage sheet does not change the counts.
- **Contracts stay private.** They are not sent to any outside service.
