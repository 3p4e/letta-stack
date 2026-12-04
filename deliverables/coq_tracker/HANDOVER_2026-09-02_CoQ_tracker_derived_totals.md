# Handover — CoQ compiler derived totals and tracker rebuild (02.09.2026)

Author: Blagoj Nikolov, Head of QC (session with Claude Code). Repos: letta-stack PR #17; ACME_SOP PR #17 (BRAD suite, merged 06.10.2026).

## 1. Trigger
The "CoQ Parameter Tracker v7" sheet (CoQ_Analysis_Master_v7.xlsx, Drive) showed CNP certificates
(ППК25050, ППК25051, ППК25052, ППК26067, ППК26068) as "no result on file" for #6 Total CBN while
Farmahem certificates carried a value. The Head of QC ruled: an accredited eCoA with a document code
can never be rendered as silent; find and remove the cause, and prevent recurrence.

## 2. Root-cause audit (all 291 "no result on file" cells vs ecoa.sqlite)
| cells | column | cause |
|---|---|---|
| 44 | #6 Total CBN | CNP prints "Содржина на CBN" but no CBNA and no "Вкупно CBN"; compile_coq looked up key total_cbn only |
| 96 | #3–#8 | certificate matched by printed code TEXT (Cyrillic/Latin, "/26" vs "-26", 42 certs with cert_code NULL) → looked absent |
| 29 | #4,#5,#8,#12 | value IS confirmed in the database; the Index text export said "no result on the desk" |
| 11 | #12 | per-compound pesticide panel; the Apps Script expected one value |
| ~72 | #2 Ident. B | credited to CNP; no such row on the page → a CREDIT question |
| ~10 | #8 LoD | credited to the Farmahem "K" cert; LoD is on the separate "ГС/LoD" cert |

## 3. Fixes
- build_coq.derive_totals(): rows 4–6 per certificate, only where no total is printed:
  free+acid numeric → computed (working shown); free only → free-form figure, noted "acid form not
  reported by the laboratory"; N.D. never assumed zero; printed total always wins; held component holds
  the row. Effect: certificates supplying Total CBN 40 → 102; 37/75 batches row 6 MISSING → sourced.
  checkup.py §6a adds 8 guards (89 passed / 0 failed).
- build_tracker_workbook.py replaces the Apps Script. Matches by FILENAME, values from the database,
  renders value / ᴰ derived / held for review / not on this certificate / not ingested / — MISSING —.
  Never "no result on file". Credit Audit sheet lists every credited-but-absent pair (189 rows).
- CoQ_Analysis_Master_v8.xlsx = v7 + "CoQ Parameter Tracker v8" + "Credit Audit".
- Credit Audit also published as Google Sheet "CoQ_Tracker_v8_Credit_Audit" (Drive, same folder as v7).

## 4. Open rulings for the Head of QC (not code)
1. 56 CNP certificates credited for #2 Identification B with no such row on the page — confirm credit or extraction.
2. Farmahem "051-x-LoD" credited for #3–#6 and "K" certs for #8 — the pair looks swapped on the Index.
3. 17 Index files have no confirmed read in the database — re-ingest (ППК25118, ППК25257, ППК25368,
   ППК26031, ППК26116; IJZ pairs for J31122501, MB0824_04, OPM052501, PM072501).
4. BSS052501, GP062501 CBN held (reads disagreed). SJ112501 has no cannabinoid certificate.
   ППК26068 has no issue date in its record (filename says 11.05.2026).
5. QTA with CNP: require CBNA reporting or record that CBNA is not determined — the QP must not learn
   from a footnote that "Total CBN" on a CoQ is CBN alone.

## 5. Principle carried into QCSOP 025 (BRAD)
A certificate row is mapped to a specification row by a person who verifies the page (Annex A02,
100 % second-person check). Automation must fail loudly on an unmapped row and never render it as a
laboratory silence. ALCOA+ (PIC/S PI 041-1 §9): original, accurate, complete.
