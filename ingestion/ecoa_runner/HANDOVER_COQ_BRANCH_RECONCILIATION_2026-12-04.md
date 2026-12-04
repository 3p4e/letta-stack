# `claude/thc-test-results-batches-rgqy5q`: a branch built against a repository that no longer exists

**Status:** read-only investigation, 2026-12-04. `git status --porcelain` empty; nothing was modified.
**Purpose:** this document is the durable record of the divergence and of the findings worth keeping. The knowledge store this was meant to go into is offline, so this file is the only record. Read it before deciding anything about the branch.

> **How this document was produced.** Ten branch artifacts were each assessed against
> `origin/main`, then handed to a second, independent agent instructed to refute the
> first verdict. Three verdicts changed under that refutation pass (`master_spec.tsv`
> CONFLICTING→SUPERSEDED, `recapture_codes.py` SUPERSEDED→PARTIALLY SUPERSEDED,
> `fill_dates_from_filename.py` PARTIALLY SUPERSEDED→ADDITIVE). Four load-bearing
> claims were then re-verified by hand against `origin/main`: the unrelated histories,
> the live `build_coq.py` date filter, the 39-of-283 undated records, and the
> "one number, one document, forever" adjudication in `ISSUE_COQ_CONVENTIONS.md`.
> Claims not so marked carry the confidence of a single verified agent pass.
>
> **This document was meant for the Open Brain knowledge store, which is offline in
> this session.** The repository is the fallback, and this file is the only record.

---

## 1. What happened

The branch and `origin/main` are not two versions of one history. They are two histories.

```
$ git merge-base HEAD origin/main
$ echo $?
1                                  # empty output, non-zero exit: no common ancestor

$ git log -1 --format='%H %ad %s' --date=short HEAD
17e5b7bd5810c6a0098c9324170dce88dde2163a 2026-09-01  Re-read pass complete: 42 missing certificate codes down to 4

$ git log -1 --format='%H %ad %s' --date=short origin/main
482bcda3eecf12a1cadd355a8c136c54e9a6ce69 2026-12-04  Stability study, certificate lists and RAGflow ingestion work (#87)
```

`main` was rebuilt at some point after 2026-09-01 and has advanced three months. The branch is a 105-commit root-to-tip history of its own, whose tip is 2026-09-01. There is no ancestor to diff against, no three-way merge, and no way to tell `git` which side of a conflict is newer. Any merge needs `--allow-unrelated-histories`, and under that flag every file the branch carries that `main` also carries is a conflict decided by hand, with the branch's 2026-08-31 copy arguing its case as loudly as `main`'s 2026-12-04 copy.

### The two document-code formats

This is not a cosmetic divergence. It is the controlled document identifier of a GMP release certificate.

| | branch (`HEAD`) | `origin/main` |
|---|---|---|
| CoQ code form | `CoQ-PP-{YYYY}-{NNNN}` | `CoQ-PP_26-{NNN}` |
| distinct CoQ codes | **92** — `CoQ-PP-2025-0001…0032` (32) and `CoQ-PP-2026-0001…0060` (60) | **172 allocated**, **167 rendered** — `CoQ-PP_26-001 … -170`, with 087/125/138 unused inside the range and 171/172 above it |
| occurrences of the *other* format | `CoQ-PP_26` appears in **0** files | `CoQ-PP-{YYYY}-{NNNN}` appears in exactly **1** tracked filename |
| iCoA codes | `iCoA-PP-{YYYY}-{NNNN}`, 92 distinct; plus an earlier `QCiCoA NNN/VV` series, 91 distinct in `icoa_register.tsv` | `iCoA-PP_26-{NNN}`, 172 rendered, 211 allocated in the register |
| allocation basis | computed from test-certificate dates, sequence restarting each year | ordinal position in the issue register; the `26` is a hard-coded literal, never derived from a date |

Counts reproduced:

```
$ git ls-tree -r origin/main --name-only | grep -oE 'CoQ-PP_[0-9]{2}-[0-9]{3}' | sort -u | wc -l
167
$ git ls-tree -r origin/main --name-only | grep -oE 'CoQ-PP-[0-9]{4}-[0-9]{4}' | sort -u
CoQ-PP-2026-0005
$ git grep -l "CoQ-PP_26" HEAD | wc -l
0
$ git show HEAD:ingestion/ecoa_runner/coq_issuance.tsv | grep -oE 'CoQ-PP-[0-9]{4}-[0-9]{4}' | sort -u | wc -l
92
```

`main`'s register (`deliverables/qc_gap_analysis/coq_artifact_data.json`) holds 172 records, 172 distinct `regcode` values, 5 carrying a `withdrawn` field (`CoQ-PP_26-087`, `-125`, `-138`, `-171`, `-172` — exactly the five with no rendered document), `issued: true` on 61, and a four-digit `n` on the same 61. So `main` did **not** abandon `CoQ-PP-{YYYY}-{NNNN}`; it kept it as the owner's issuance-record number, assigned at issue and never computed. The branch's whole premise — commit `01a85f6`, "Adopt the house document code CoQ-PP-YYYY-NNNN" — is that the four-digit code is the *document* code and is computed in advance in date order. Those two readings of the same namespace cannot both be true, and `main`'s is the one printed on 167 rendered certificates and read back off 46 approved, signed scans.

The single four-digit filename on `main`, `deliverables/Final_Docs_PDF/Certificate of Quality - CoQ-PP-2026-0005 (standalone).pdf`, is the cautionary case: that number has been claimed by three different lots across three deliverables, and `ISSUE_COQ_CONVENTIONS.md` has already adjudicated it once — "The plan governs… must not be issued. One number, one document, forever."

### File-level overlap

```
absent on main   ingestion/ecoa_runner/coq_issuance.py
absent on main   ingestion/ecoa_runner/icoa_register.py
absent on main   ingestion/ecoa_runner/common/master_spec.py
absent on main   ingestion/ecoa_runner/common/master_spec.tsv
absent on main   ingestion/ecoa_runner/master_check.py
absent on main   ingestion/ecoa_runner/fill_dates_from_filename.py
absent on main   ingestion/ecoa_runner/recapture_codes.py
absent on main   coq_issuance_schedule.html
ON MAIN          ingestion/ecoa_runner/build_coq.py      (diverged in BOTH directions)
ON MAIN          ingestion/ecoa_runner/checkup.py        (diverged in BOTH directions)
```

The last two matter most. `checkup.py` is 240 lines on `main` and 255 on the branch; sections 1–6 are identical, and then **`main` adds section 6a (12 assertions on `derive_totals`) that the branch does not have, while the branch adds section 9 (11 document-code assertions) that `main` does not have.** Neither file is a superset. Taking the branch's copy deletes `main`'s work. The same is true of `build_coq.py`.

---

## 2. What the branch delivered

Eight commits, 31.08–01.09.2026, on top of a completed 253-document extraction corpus.

| # | commit | date | what it added |
|---|---|---|---|
| 1 | `a80e2eb` | 31.08 | **In-house iCoA issuance register for Identification A/B/C and Foreign Matter.** `icoa_register.py` (+140), `icoa_register.tsv` (+93). Walks 92 CoQs in chronological order and states, per CoQ, which of specification rows 1, 2, 3 and 7 it lacks — distinguishing MISSING (no covering certificate) from NOT TESTED (a covering certificate omits the row) from HELD (a reading disagreement, which is review work and never retesting). One iCoA per CoQ, numbered `QCiCoA NNN/VV` to follow the CoQ it serves, on the reasoning that the four tests are performed together on one retained sample. |
| 2 | `276407e` | 31.08 | **Load the potency master spec and reconcile it against the corpus.** `common/master_spec.py` (+84), `common/master_spec.tsv` (+49), `master_check.py` (+141), `build_coq.py` (+27). Supplies what no certificate carries: the governing specification code per batch, product type and class, the per-batch Total THC acceptance range, the cultivation↔PP batch identity, harvest and packaging dates. Fills CoQ Section 01, which was empty, and row 4's acceptance criterion, which was a placeholder. `master_check.py` reconciles the two independent records in four passes (identity, strain, THC vs range, campaign spread). |
| 3 | `c38e1fa` | 31.08 | **CoQ issuance schedule in five waves, with a cell per specification row.** `coq_issuance.py` (+332), `coq_issuance.tsv` (+1933 = 92 CoQ × 21 rows + header). Orders the work rather than the testing history: retired QCCoA 001 / 001 v.02 replacements, then remaining first issues, then Tranche 1, Tranche 2 and un-tranched retest reissues. Splits every gap by *who can close it* — an in-house iCoA cannot carry Salmonella, aflatoxins, heavy metals or a pesticide panel, so rows 1, 2, 7 and 8 route to the iCoA register and everything else to an outsourced re-analysis register. Row 3 listed conditionally, pending confirmation that the HPLC identity method is qualified. |
| 4 | `f467bcd` | 31.08 | **Publish the schedule as a filterable register page.** `coq_issuance_schedule.html` (+384, later 111 KB with inline data). All 92 CoQs, 1,932 checkboxes, six states (outsourced-accredited / in-house / partial / held / not-tested / missing), sticky filter bar. |
| 5 | `01a85f6` | 31.08 | **Adopt the house document code `CoQ-PP-YYYY-NNNN`.** Codes allocated strictly in date order across the register, sequence restarting each year. States the design claim explicitly: *"the code is a property of the DOCUMENT, not of the batch — a 2026 reissue cannot carry a 2025 number"*, so a retest takes its own code and names what it supersedes. `--issue-as-of` re-dates the wave-1/2 backlog to the day it is signed, which moves those codes into the current year. Adds nine checks to `checkup.py`: format, no duplicates, gapless per-year sequence, codes never running backwards in date, year matching the issue year, release certificates superseding nothing, every reissue naming what it supersedes, iCoA codes existing exactly where needed, and no gap routed to an iCoA for a method Purely Plant cannot run. |
| 6 | `0be16f4` | 31.08 | **Stop reporting results as missing when the database holds them.** Defects 1 and 2 below. Sourced rows 897 → 1150 of 1932. Adds the regression guard. |
| 7 | `8f116df` | 31.08 | **Recover every missing certificate date, and queue the missing codes for re-read.** Defect 3 below. `fill_dates_from_filename.py` (+108), `recapture_codes.py` (+204), `recaptured_codes.json` (+83). |
| 8 | `17e5b7b` | 01.09 | **Re-read pass complete: 42 missing certificate codes down to 4.** All 42 documents re-read from page 1 with two independent models: 19 agreed outright, 12 settled by the homoglyph rule, 7 by the digits rule, 4 left as findings. |

### The three defects — these outlive the code

#### Defect 1 — the point-in-time filter lost evidence, and called the loss "missing"

`compile_coq(db, batch, as_of=...)` compiles a certificate as it stood on a date. Its filter was:

```python
rows = [r for r in rows if r[5] and r[5] <= as_of]
```

`r[5]` is the certificate's issue date. An undated row fails `r[5] and …` and is dropped. The stated reasoning was that an undated row cannot be proven to predate the cut. The commit message states the error precisely:

> That reasoning was wrong in one direction only: such a row cannot be proven to POSTDATE it either, so excluding it was not conservative, it lost evidence.

**Blast radius as recorded:** 17 certificates carried no date, and **79 specification rows were reported MISSING while the laboratory's result sat in the table** — OPM1024_01's entire microbiology panel, from IJZ certificate `407/0745/25`, among them.

**The fix:** admit undated certificates at every version and flag every row they supply `date_not_captured`. Undated rows sort first, so a dated retest still wins where one exists — which is also the carry-forward a reissue needs. The flag blocks signature on **one field, the date of issue**, instead of asserting the test was never done.

**This defect is live on `main` today.** `origin/main:ingestion/ecoa_runner/build_coq.py:255` still reads `rows = [r for r in rows if r[5] and r[5] <= as_of]`, and `main`'s current corpus is worse than the branch's was: **39 of 283 records carry no `date_of_issue`.** The filter is reachable — `coq_register.py` calls `compile_coq(..., as_of=r['date'])` for readiness. `main` is aware of undated certificates (`coq_register.py` counts them and excludes them from campaign clustering) but never fixed this filter.

#### Defect 2 — a total cannabinoid cannot be inferred from the free form alone

A total is `free + acid × decarboxylation factor` (0.877 for THC and CBD, 0.876 for CBN). Three cases, and only one of them yields a number:

- both components printed, no total → **derive** it, and say so on the row;
- the acid form printed as not quantified → the free value is a **lower bound**, not the total;
- **only the free form reported → the total cannot be inferred at all.** An unreported acid is not a zero one.

Before the fix, the third case read MISSING. It is properly **PARTIAL**, carrying the value the laboratory did give, and routed to **RESTATE** — ask the laboratory to restate the total — rather than to a retest. That distinction is the whole point: a restatement costs an email, a retest costs a campaign. **51 Total CBN rows read MISSING and were not.**

Verified against the branch corpus: of the certificates touching the CBN family, **34 report `cbn_free` with neither `cbna` nor a printed total**, 15 print the total outright, and **zero print both components**. So in this corpus a Total CBN is either printed or it is a lower bound — it can never be computed. That is why CBN was the row that broke.

**`main` has this, and `main`'s version is better.** `origin/main:ingestion/ecoa_runner/build_coq.py:132` `derive_totals()` carries the same `TOTALS` factors, names three derivation kinds (`computed`, `free-form-only`, `acid-not-quantified`), writes the arithmetic into the row for ALCOA+, keys components **by document** so a CBDA from one laboratory can never be paired with a CBD from another, and withholds the conformity conclusion when a lower bound sits within `LOWER_BOUND_MARGIN = 0.8` of its criterion. `checkup.py` section 6a asserts all of it in 12 checks. The branch's `_derive()` has no per-document grouping (it takes `free[-1]`, `acid[-1]` from a batch-wide dict) and its computed rows set `exceeds_criterion=None`, so they render without the conformity flag. **Nothing to carry here except the named RESTATE routing state.**

#### Defect 3 — the controlled filename is a reliable transcription of the date and a human rendering of the code

The corpus filename is a controlled string: `<batch>_<code>, <dd.mm.yyyy>_<lab>.pdf`. It was treated as one witness and turned out to be two different witnesses.

**Dates: perfect.** Reproduced on both corpora.

| corpus | records | extracted date present | filename agrees | disagrees | undated | filename supplies a date |
|---|---|---|---|---|---|---|
| branch (`HEAD`) | 253 | 219 | **219** | **0** | 34 | 34 |
| `origin/main` (today) | 283 | 244 | **244** | **0** | 39 | 39 |

So the 17 missing certificate dates were taken from the filename rather than re-read at cost, and the script refuses to write anything if that agreement is ever less than perfect. Zero certificates and zero result rows were left without a date.

**Codes: not usable.** On the same string the code is demonstrably a rendering, not a transcription:

- it writes `051-1-LoD-26` where the certificate prints Cyrillic **`051-1-ГС/26`** (ГС = губиток при сушење, loss on drying);
- it appends ` MK` / ` EN` to distinguish two language variants of one certificate;
- it gives an **NGP form number** in place of a certificate number (`P050202_NGP-QCG-SOP-024 F3` — the page prints `NGP/QCG/SOP-024-Ver02 F3-Ver.02`);
- the page prints Cyrillic `197-1-М/26` where the filename wrote Latin `M`.

A code is quoted verbatim on a released document, so `recapture_codes.py` re-reads it from page 1 — one page, one question, two independent models, resumable, writing only where both agree. Outcome over 42 documents: **19 agreed outright; 12 differed only by Latin/Cyrillic homoglyphs** (`197-14-K/26` vs `197-14-К/26` — the suffix abbreviates a Macedonian word, so Cyrillic taken); **7 differed in digits** and were settled by the filename's digits as a third witness (`ППК25155` vs `НПК23158`, `1226/2192/25` vs `1226/292/25`, `10/0013/26` vs `10/0031/26`); **4 remain**, each a finding rather than a gap.

> **Do not port the digits rule.** `main` investigated exactly that basis and ruled it inadmissible for this field. `intake_sweep_2026-09-21/README.md`: *"Its crops… had filled `cert_code`, `batch_canonical` and `date_of_issue` from the file name. A file name is not a page."* The failure is open as **OI-64**. The branch's own docstring concedes the premise and then uses the string as a casting vote anyway. The date half of this finding is sound; the code half is sound as a *warning* and unsound as a *rule*.

---

## 3. Findings that remain true regardless of which pipeline wins

These are laboratory and data facts. They do not care which numbering scheme survives.

### 3.1 Seven batches assayed HIGHER on retest, three of them by more than 2 pp

Recomputed from `HEAD:ingestion/ecoa_runner/records_corpus.json` (Total THC, reads agreeing, first issue date vs last):

| batch | first | THC | latest | THC | change |
|---|---|---|---|---|---|
| *(blank `batch_canonical`)* | 2026-03-04 | 9.20 | 2026-05-11 | 24.51 | **+15.31** |
| **BG1024** | 2025-02-26 (CNP) | 21.80 | 2026-08-07 (Farmahem) | 26.14 | **+4.34** |
| **BSS1024** | 2025-02-26 (CNP) | 21.03 | 2026-08-07 (Farmahem) | 25.01 | **+3.98** |
| **HPA1024** | 2025-04-23 | 14.97 | 2026-08-07 | 17.31 | **+2.34** |
| GG1024_01 | 2025-04-17 | 17.22 | 2026-08-07 | 18.67 | +1.45 |
| P050072 | 2026-03-05 | 24.62 | 2026-05-11 | 25.98 | +1.36 |
| P050022 | 2026-03-05 | 21.31 | 2026-08-07 | 22.61 | +1.30 |
| J31112501 | 2026-03-04 | 25.27 | 2026-04-09 | 20.21 | −5.06 |
| HPA1024_01 | 2025-06-24 | 22.43 | 2026-08-07 | 21.61 | −0.82 |
| GP0824_02 | 2025-05-22 | 23.79 | 2025-07-10 | 23.19 | −0.60 |
| OPM1024 | 2025-04-23 | 19.96 | 2026-08-07 | 20.03 | +0.07 |

11 batches assayed twice; 7 came back higher by more than 0.5 pp. The branch's inference was: *"THC degradation cannot explain this: cannabinoids decay with age, they do not accumulate in a packed batch. Each is a laboratory-to-laboratory disagreement, not a shelf-life effect."*

**The data stands; take the inference with care, and `main`'s framing is better.** `main`'s `deliverables/potency_study/build_potency_dataset.py:445-454` holds a `repeats` list with two annotated counter-cases: J31122501 at **+2.00 pp from same-day duplicate certificates — "pure sampling spread"**, and J31112501 at **−5.06 pp over one month — "sampling heterogeneity, not degradation"**. The mature rule is in `deliverables/stability_study/` (02.12.2026): *"a change of laboratory is a step, never a trend"*, with `Trends_within_lab` and `Lab_steps` as separate sheets. So the mechanism is sampling spread plus a laboratory step, not a bilateral disagreement per se.

**But `main`'s inventory does not contain these cases.** Its `repeats` list holds four batches — J31102501, OPM122501, J31112501, J31122501 — and **none of BG1024, BSS1024, HPA1024, GG1024_01, P050072 or P050022.** The six largest paired movements on record are absent from the only place `main` tracks paired assays. That is the carry-forward.

The `+15.31` row is itself a defect: that record's `batch_canonical` is blank, so two unrelated lots are being compared as one.

### 3.2 WC082501: the master says Wedding Crusher, every certificate says Wedding Crasher

`HEAD:ingestion/ecoa_runner/common/master_spec.tsv` row 10 records `Wedding Crusher` for WC082501 / P060012. All six WC certificates in the corpus print `Wedding Crasher` or `WEDDING CRASHER`; **zero print Crusher.**

**Closed on `main`, and closed in the master's favour** — which is the opposite of what the branch assumed. `origin/main:deliverables/qc_gap_analysis/tracker/strains.py` makes `Wedding Crusher` canonical with `Wedding Crasher` an alias, ruled by the Head of QC on 18.09.2026 from the department's own `Purely_Plant_Finished_Specifications_2026-09-16.pdf` ("yes align the 38 names"), noting that the certificate register printed `Wedding Crasher` and that this is distinct from Wedding Cake. The module's docstring states the governing principle: *"Two of the company's own documents disagree, and picking a winner is a person's decision, not a function's."*

Worth noting that both spellings are still live on `main`: 67 tracked files contain `Wedding Crasher`, including issued SPC PDFs (`ImB_SPC/BASE_SPCs/WC_Wedding_Crasher_Grade_I.pdf`), while the potency study carries `Wedding Crusher`.

The same class of defect is larger than one batch. **Cap Junky appears on 29 certificates under six spellings** — `CAP JUNKY` (3), `Cap Junkie` (8), `Cap Junky` (5), `CUP JUNKIE` (4), `Cup Junkie` (3), `Cup Junky` (6) — while the master records only `Cap Junky`. `main` ruled that one on 07.09.2026 (`identity_decisions.tsv`), applied at display time, with the certificates keeping what they print.

### 3.3 Three Purely Plant Reports of Analysis print no document code at all

```
GG1024_NO-DOC-CODE  (Report of Analysis), 23.04.2025_PP.pdf
HPA1024_NO-DOC-CODE (Report of Analysis), 23.04.2025_PP.pdf
OPM1024_NO-DOC-CODE (Report of Analysis), 23.04.2025_PP.pdf
```

Both models read no number because the document prints none. This is the structural reason 113 in-house result rows cite no code on their CoQ, and it is what the numbered iCoA scheme exists to fix.

All three are still in `main`'s corpus with `cert_code: null`. **`main` has closed the consequence rather than the cause:** `deliverables/qc_gap_analysis/cell_resolution.py::uncitable()` returns true for `NO-DOC-CODE`, `—` and empty, and such a cell is not printable — cited to EudraLex Vol. 4 Ch. 4 §4.9. The three documents remain uncitable; the rule is that the result they hold cannot appear on a certificate until a numbered iCoA carries it.

### 3.4 Ten retired QCCoA batches with no covering certificate — the finding is real but mis-stated

The branch reports ten of the 37 retired QCCoA 001 / 001 v.02 batches as having no certificate in the corpus at all:

```
P050012, P050032, P050102, P050122, P050132, P050172, P050202, P050272, P050292, P060052
```

**Every one of the ten has certificates.** Each carries 3 to 8 documents in the corpus, filed under the P-lot in the filename. What is missing is the **join**:

| batch | documents | `batch_canonical` on them | row in `master_spec.tsv`? |
|---|---|---|---|
| P050012 | 3 | `GG1024_02` | no |
| P050032 | 3 | `None` | no |
| P050102 | 4 | `GP0824_01` | no |
| P050122 | 3 | `BSS1024_01` | no |
| P050132 | 3 | `None` | no |
| P050172 | 3 | `CJ052501_2` ("Cup Junkie") | no |
| P050272 | 3 | `None` | no |
| P050292 | 3 | `GP072501_1` | no |
| P060052 | 3 | `AB092501` | no |
| P050202 | 8 | `GP062501` / `P050202` / `None` — three identities | no |

`unaccounted()` builds its covered set from `batch_canonical` plus `master_spec.spec_for()`'s three identity fields. The certificates name the **cultivation batch**; the retired QCCoA list names the **P-lot**; and the master, which is the only thing that joins the two, has no row for any of these lots. So the report is an artifact of a missing join.

**The real finding is better than the stated one:** the potency master covers 48 lots out of roughly 80, so about 32 lots have no cultivation↔P-lot join and no grade at all. That is exactly `main`'s open item **OI-03** ("32 lots have no grade, so no specification code can be composed; the grade source covers only 48 of 80 lots"). Three of the ten (P050032, P050132, P050272) have `batch_canonical: None` on *every* record — a plain extraction gap, not an identity question. P050202's eight certificates split across three identities is a third, separate defect.

---

## 4. Verdict per artifact

Verdicts after an adversarial verification pass. "Conflicting" means merging it would put two mutually exclusive answers about a controlled GMP document into one tree; "superseded" means `main` already has it, equal or better; "additive" means `main` has no counterpart.

| path | verdict | why | salvage |
|---|---|---|---|
| `ingestion/ecoa_runner/coq_issuance.py` | **CONFLICTING** | A code-minting program. `r['code'] = 'CoQ-PP-%s-%04d'` and `r['icoa_code'] = 'iCoA-PP-%s-%04d'` allocate into the live four-digit namespace `main` holds 61 issued documents in, on a different basis (issue date vs packaging date) and with a different meaning for the year. `main`'s series is not computable at all — P060052 and P060062 share a packaging date yet only one holds a four-digit number — so any date sort must mis-assign. `--issue-as-of` makes the code depend on a CLI flag, against "one number, one document, forever". `IN_HOUSE_CAPABLE` includes row 8 (loss on drying) against `main`'s 1/2/7; `IN_HOUSE_CONDITIONAL` reopens Identification C, closed 02.09.2026. Cannot even import on `main` (`master_spec` is branch-only). | The PARTIAL→RESTATE state ("not a missing test — a missing restatement"). The two-register split (in-house vs commissioned outsourced re-analysis) is a framing note; `main` already has it. |
| `ingestion/ecoa_runner/icoa_register.py` | **CONFLICTING** | Mints `QCiCoA NNN/VV` (91 codes in its committed TSV), pinned to `coq_register.py`'s *reconstructed* campaign numbering. `main`'s `CLAUDE.md` has a heading "One source for every code" and records what a second iCoA authority already cost: 156 of 167 live lots disagreeing with their own certificates. `SCAN_INDEX_2026-09-25.md` finds the cited internal certificate agrees with the register on **0 of 46** approved scans and disagrees on 46, across nine offsets from +2 to +35 — "there is no arithmetic repair at all". Its premise includes an in-house Identification C: row 3 reads MISSING on 74 of 92 rows, i.e. ~74 certificates certifying a test never performed. | One policy sentence: "A row marked HELD is a reading disagreement — settle it in the confirmation queue; it is not retested." Already operationally true on `main`. |
| `ingestion/ecoa_runner/common/master_spec.py` | **CONFLICTING** | `thc_criterion(batch)` prints a Total THC acceptance range onto a certificate from the 31.08.2026 master. `main` overrode that authority on 15.09.2026 and the two disagree on 23–27 of 48 lots on the specification document code and 25–28 on the printed window. Also structurally wrong: `spec_for()` keys on the lot alone and returns one row, but `main`'s certificate identity is (lot × round) — 42 of 89 lots carry two issued certificates with *different* grades. Installs a second batch-identity normaliser (`_norm`, 3 lines) beside `ingestion/common/batch_id.py`, and a hardcoded `TYPOS` dict where `main` requires a named ruling. | Nothing as code. The dual-key lookup shape (resolve a lot by either identity) is useful only if repointed at `main`'s current data. |
| `ingestion/ecoa_runner/common/master_spec.tsv` | **SUPERSEDED** | A cell-exact regeneration of `main`'s own generator: all 48 rows × 16 columns reproduce from `origin/main:qc/potency/build_spec.py` alone (768 cells, 0 differences), and `main` also holds the generated workbook. So it is not a rival authority — it *is* `main`'s 31.08.2026 potency master, dumped to TSV, and `main` is strictly ahead of it, reconciling the same disagreement per lot via `issued_spec` / `spec` / `spec_status` / `conflict` on all 172 records. | Nothing. Do not merge the data file — it would be a third copy. |
| `ingestion/ecoa_runner/master_check.py` | **CONFLICTING** | A thin driver over the stale master that judges results against it, and whose own docstring draws the conclusion "the batch was released outside its own class". Under `main`'s 15.09.2026 ruling a result in no window means "new specification required" — a specification action, never a release defect. An out-of-specification claim against a signed certificate is the most expensive false positive available here. Its check D states a conclusion `main` has disproved, and its date-keyed aggregation (`max()` over same-date rows, emit only `if first != last`) structurally conceals the same-day duplicate pair that falsifies it. Would import and run on `main`, so the wrong answers arrive formatted as a QC reconciliation. | The posture only: two independent records, report where they disagree and in which direction, resolve nothing. `main` already practises it. Checks A and B are on `main` twice over. |
| `ingestion/ecoa_runner/fill_dates_from_filename.py` | **ADDITIVE** | Nothing on `main` reports or fills a missing certificate issue date. `build_table.py:139` has no fallback; `confirm_queue.py` section B covers `cert_code IS NULL` only; `coq_register.py` counts undated certificates and deliberately refuses to fill them. No file on `main` reads a date out of a filename at all. Its gate passes on `main` today: 244 agree, 0 disagree. | `filename_date()`, `audit()` and the dry-run report, verbatim, as a read-only section in `confirm_queue.py`. The refusal gate (stop writing if agreement is ever less than perfect). **Not** the `--apply` path: it writes into `ecoa.sqlite`, which `build_table.py:130` deletes and rebuilds, so the values vanish silently, carry no provenance, and have no `RULED_BY`. |
| `ingestion/ecoa_runner/recapture_codes.py` | **PARTIALLY SUPERSEDED** | The two-model gate is `main`'s own `extract_ecoa_records.py::reconcile()` — the gate that *produces* these nulls; the null enumeration is `confirm_queue.py` section B; the homoglyph rule is `document_codes.py::_FHM_LATIN`, page-derived rather than "prefer Cyrillic", slot-scoped so it cannot touch a digit, and extended to the `ГС` pair the branch misses; the no-code reporting is `cell_resolution.py::uncitable()`, which makes the cell unprintable rather than merely logging it. `main` independently resolved all 42 codes, including the one the branch left open (`310/0554/26`, now printed on `CoQ-PP_26-066`), and the branch's rejected alternative `31/00554/26` appears nowhere on `main`. What is genuinely absent from `main` is a *recovery* path — 59 of 283 records still carry a null `cert_code`. | The resume cache's refusal to memoise failures. The docstring paragraph on why a code must not come from the filename. **Not** the digits rule (see OI-64), **not** `--apply` without a `RULED_BY`. |
| `ingestion/ecoa_runner/build_coq.py` *(modified)* | **CONFLICTING** | Three of four changes are harmful. It imports `master_spec` and overwrites row 4's criterion and Section 01's specification code with the superseded 31.08 values. It **replaces** `main`'s 90-line `derive_totals()` with a 20-line `_derive()` that loses per-document component keying, the three derivation kinds, the lower-bound rule and the conformity flag. It is also the data spine `coq_issuance.py` compiles before minting codes. | Exactly one change: the undated-row admission at line 255 plus the `date_not_captured` flag. Cherry-pick by hand. |
| `ingestion/ecoa_runner/checkup.py` *(modified)* | **CONFLICTING** | Taking it deletes `main`'s section 6a (12 assertions on `derive_totals`). Section 9 is the conformance suite for the format `main` did not adopt, and three of its assertions would fail against `main`'s register in ways whose only remedy is forbidden: "each year runs 0001 upward with no gap" against 5 withdrawn codes, "the year in the code is the issue year" against a hard-coded literal, "codes never run backwards in date" against 11 live out-of-order numbers that `issuance_order_check.py` deliberately only *reports*, pending the Head of QC. Pressure to make a red build green is pressure to renumber issued certificates. | Two assertions, rewritten against `main`'s `compile_coq` cells: **"no row is called absent while the database holds it"** and **"rows from an undated certificate are flagged, not hidden"**. |
| `coq_issuance_schedule.html` | **CONFLICTING** | A 92-row published register at the repository root asserting a different code for the same lot in 57–58 of 61 overlapping four-digit codes, plus 31 four-digit codes `main`'s convention forbids computing in advance. `CoQ-PP-2026-0005` resolves to three different lots across this page, `main`'s governing plan, and the superseded `qc_register` deliverable. Prints "retest 1 / retest 2" beside a CoQ code and a `v.01/v.02/v.03` document version, both expressly ruled out ("A CoQ is never labelled 'retest'"). Its 613-missing / 111-not-tested picture would read as a live coverage crisis in determinations closed on 21.09.2026 and now guarded by assertion A11. | The page design and the six-state checkbox legend, as a layout reference only. The per-cell RESTATE / ruling routing, as an open-items view. No data, no codes. |

---

## 5. Recommendation

**Abandon the branch. Do not merge it, not with `--allow-unrelated-histories`, not file by file. Tag it, keep it readable, and port four small changes to `main` by hand.**

The argument, in order of weight:

1. **A merge cannot be correct, only chosen.** With no merge base there is no three-way resolution: every file present on both sides is a manual decision, and the two files that *are* present on both sides have diverged **in both directions**. Taking the branch's `checkup.py` deletes 12 live assertions. Taking the branch's `build_coq.py` deletes `derive_totals()`. There is no flag that prevents that; only a reviewer who has read both files, twice, for every file.

2. **The branch's core deliverable is a second numbering authority over documents that are already issued and signed.** 167 CoQ documents are rendered under `CoQ-PP_26-NNN`; 46 approved, signed scans are the declared source of truth (`CLAUDE.md` §1: *"Where the register disagrees with a scan, the scan wins"*); and `main` has already paid once for a second iCoA numbering source — 156 of 167 live lots disagreeing with their own certificates while the master workbook and CI's check agreed with each other. Merging `coq_issuance.py`, `icoa_register.py` or the HTML page reintroduces that failure in a worse form, because this time the competing codes come with a rendered register page and a header reading "in the order they are to be issued". This is a GMP data-integrity question, not a code-quality one.

3. **Most of it would not run, and that is not reassuring — it is worse.** `coq_issuance.py` cannot import on `main` (`master_spec` is branch-only, and the branch's `build_coq.py` imports it too, so the failure is over-determined). `ecoa.sqlite` is gitignored and absent from both trees. So the realistic hazard is not a bad run; it is a reviewer in six months treating a merged, authoritative-looking issuance schedule as the numbering source and reconciling the register to it.

4. **Everything of durable value is small.** Three findings (§2) and two assertions, plus a dataset of six paired assays. None of it needs the branch's tree. All of it fits in a handful of patches against `main`, where it will actually run against `main`'s 283-record corpus rather than the branch's 253-record one.

5. **The branch is still worth keeping, read-only.** `recaptured_codes.json` is the only record of how 42 certificate codes were first recovered, document by document, with both model readings and the adjudication basis preserved. `coq_issuance.tsv` is the only place the 1,932-cell gap picture of 31.08.2026 exists. Tag the tip (`git tag archive/thc-test-results-batches-rgqy5q 17e5b7b`), note the tag in this document's location, and leave the branch unmerged.

What *not* to do: do not "merge the useful parts" as a branch merge with a selective checkout. The two formats share a namespace, and a partial merge that brings `master_spec.tsv` or `checkup.py` along with the date fix re-opens the specification and numbering questions for the sake of a four-line change.

---

## 6. If the branch is abandoned, what must be carried forward

In priority order. Items 1–3 are defects live on `main` today.

### 1. Fix the point-in-time filter — `main` still loses evidence and calls it missing

`/home/user/letta-stack/ingestion/ecoa_runner/build_coq.py:255`

```python
# now:
rows = [r for r in rows if r[5] and r[5] <= as_of]
# should be:
rows = [r for r in rows if not r[5] or r[5] <= as_of]
```

and set `date_not_captured = not latest[5] or None` on the entry built around lines 304–312, and on the `_pesticides` entry for symmetry. Keep the branch's rationale in the comment: an undated row can no more be proven to postdate the cut than to predate it, so excluding it is not conservative. Undated rows sort first, so a dated retest still wins and the reissue carry-forward is preserved. Blocking signature on one field is right; reporting the test as never done is not.

**Scale on `main`:** 39 of 283 corpus records carry no `date_of_issue`. The filter is reached via `coq_register.readiness()` → `compile_coq(..., as_of=r['date'])`.

### 2. Add the two assertions `main` lacks

To `/home/user/letta-stack/ingestion/ecoa_runner/checkup.py`, as a new section written against `CQ.compile_coq()` output (keep `main`'s `SPEC`→`_key` mapping; `_num` and the 6-tuple `SPEC` both still resolve):

- **"no row is called absent while the database holds it"** — walk every cell reported MISSING or NOT TESTED and fail if the database holds a value for it. `main`'s `coq_check.js` A11(c) catches this only *after* a document has been rendered to HTML; nothing catches it in the compiler.
- **"rows from an undated certificate are flagged, not hidden"** — assert the flag is populated rather than silently absent. Cheap, and format-agnostic.

### 3. Report missing dates instead of silently carrying them

Add a section to `/home/user/letta-stack/ingestion/ecoa_runner/confirm_queue.py` beside section B (which covers `cert_code IS NULL` only):

> **C. CERTIFICATES WITH NO DATE OF ISSUE** — a CoQ cites every result by code *and* date.

List the 39 records with the filename's date shown **as a candidate for the reviewer, not as a value**. Port `filename_date()` and `audit()` from `fill_dates_from_filename.py` verbatim; keep the refusal gate (write nothing if agreement is ever less than perfect). The gate's evidence, reproduced on `main`'s corpus today: **244 of 244 checkable records agree, 0 disagree, and the filename supplies a date for all 39 undated records.**

If those 39 dates are actually to be *filled*, route them through `apply_decisions.py`'s worksheet — `DECISION` = the date, `BASIS` = "filename transcription, agrees with the page on 244/244 checkable records", `RULED_BY` = a named person — so the value lands in `records_corpus.json` with a `resolution` object and survives the `build_table.py` rebuild. Do **not** port the branch's `--apply`: it writes to `ecoa.sqlite`, which is deleted and rebuilt on every run, with the provenance line going to stdout and nowhere else.

### 4. Carry the six paired assays into `main`'s repeat inventory

`main`'s `deliverables/potency_study/build_potency_dataset.py` `repeats` list holds four batches and none of these six:

```
BG1024     21.80 (CNP, 26.02.2025)  ->  26.14 (Farmahem, 07.08.2026)   +4.34 pp
BSS1024    21.03 (CNP, 26.02.2025)  ->  25.01 (Farmahem, 07.08.2026)   +3.98 pp
HPA1024    14.97 (23.04.2025)       ->  17.31 (07.08.2026)             +2.34 pp
GG1024_01  17.22 (17.04.2025)       ->  18.67 (07.08.2026)             +1.45 pp
P050072    24.62 (05.03.2026)       ->  25.98 (11.05.2026)             +1.36 pp
P050022    21.31 (05.03.2026)       ->  22.61 (07.08.2026)             +1.30 pp
```

Land them in `repeats`, or as rows in the stability study's `Lab_steps` sheet, each annotated under `main`'s own rule — *"a change of laboratory is a step, never a trend"*. **Carry the data, not the branch's conclusion:** `main`'s J31122501 (+2.00 pp, same-day duplicate certificates) and J31112501 (−5.06 pp over one month) already show that sampling spread alone produces movements of this size, so "degradation cannot explain it, therefore the laboratories disagree" is one hypothesis, not a finding. Also fix the blank-identity record that produces the spurious +15.31 pp pair.

### 5. Record the identity/coverage hole as evidence under OI-03

The potency master covers 48 of roughly 80 lots, so the cultivation↔P-lot join does not exist for the rest. The concrete evidence is §3.4's table: all ten "unaccounted" retired QCCoA batches have certificates, filed under the P-lot, carrying the cultivation batch (or nothing) as `batch_canonical`, and none has a master row. Three sub-findings worth separate notes:

- **P050032, P050132, P050272** — `batch_canonical` is `None` on *every* one of their records. That is an extraction gap, not an identity question.
- **P050202** — eight certificates across three identities (`GP062501`, `P050202`, `None`).
- **P050172** — its certificates print "Cup Junkie", one of the six Cap Junky spellings; `main`'s ruling of 07.09.2026 covers the display, the raw records still disagree.

### 6. Name the RESTATE state

One status constant beside `ST_AWAIT_K` / `ST_AWAIT_M` in `deliverables/qc_gap_analysis/build_coq_schedule.py`, for the distinction the branch articulated and `main` has not named:

> Not a missing test — a missing restatement. The laboratory holds the data; it reported the wrong form of it.

`main`'s `derive_totals()` already produces exactly the rows that need it (`kind: 'free-form-only'` and `'acid-not-quantified'`). What is absent is the routing state that says *ask the laboratory to restate the total* rather than *commission a retest*. Evidence of scale: 34 certificates in `main`'s corpus report `cbn_free` with neither CBNA nor a printed total, and **zero** certificates in the corpus print both CBN components, so this path can never be resolved by derivation.

### 7. Keep the filename-code warning as a comment, not a rule

Wherever a filename parser lives on `main` (`repair_register_pdf_links.py`, `classify_ecoa.py`), record why the code must not be taken from the string: it writes `051-1-LoD-26` where the page prints `051-1-ГС/26`, appends ` MK`/` EN` to one certificate's two language variants, and gives an NGP form number in place of a certificate number. `main` reached the same conclusion from the other direction (`intake_sweep_2026-09-21/README.md`, "A file name is not a page"; `TRACKER_TRUTH_CHECK_2026-09-01.md` §C; OI-64). The date half of this finding is admissible; the code half is a warning only.

### 8. Keep the 42-document re-read as an archive, port nothing from it

`main` independently resolved all 42 codes and its values stand, including `310/0554/26`, the one the branch left for a person. `ingestion/ecoa_runner/recaptured_codes.json` is nevertheless the only document-by-document record of both model readings and the adjudication basis for that recovery. Keep it reachable from the archive tag.

---

### Explicitly do not carry forward

Every code-allocating line (`CoQ-PP-%s-%04d`, `iCoA-PP-%s-%04d`, `QCiCoA %03d/%02d`, the `seq`/`iseq` counters); `--issue-as-of`; the `v.01/v.02/v.03` document version field and the "retest N" card label; the 92-certificate universe and its 613-missing / 111-not-tested tally; `IN_HOUSE_CAPABLE`'s inclusion of row 8 (loss on drying); `IN_HOUSE_CONDITIONAL`'s reopening of row 3 (Identification C, closed 02.09.2026 at tested 81 / not tested 0); the one-iCoA-per-CoQ-version model; the hardcoded 37-batch QCCoA lists; `master_spec.tsv`'s `grade` / `class` / `spec_code` / `nominal` / `tolerance` / `range_*` columns and `thc_criterion()`; `_norm()` and `TYPOS`; the DIGITS adjudication rule; and `_derive()` in place of `derive_totals()`.
