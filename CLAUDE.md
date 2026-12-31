# Purely Plant certificate desk — standing rules

## 1. The approved scans are the source, and the index is how you read them

The Head of QC's ruling of 25.09.2026:

> *"the latest and current scans of the certificates of quality … with their correct document codes,
> their correct data issuing, their superseded document codes, and the internal certificates of
> analysis that are referenced inside each of the certificates of quality — so everything you do in
> the future regarding anything else you will build it upon the information and data contained into
> this folder."*

**The folder:** `https://drive.google.com/drive/folders/1vXy-8drEqBJjBpaadW-E8hGnnb7Q4BmU`
— 46 scanned certificates of quality, one per batch, named by lot code.

It is the authority for: the **current** certificate code, its **issue date**, the **superseded**
code it replaces, the **internal certificate cited**, and the **parameters credited** to that
internal certificate. Where the register disagrees with a scan, **the scan wins** and the register
is corrected — not the other way round. Where no scan speaks to a lot, the register may supply the
value, and the run must **name it as register-sourced** rather than pass it off as scanned.

## 2. Never OCR those scans again — read the index

They are **scanned image PDFs**. Reading one costs vision tokens, and reading all 46 costs them 46
times over. They have been read, and the reading is committed:

| file | what it holds |
| --- | --- |
| `deliverables/qc_gap_analysis/tracker/SCAN_INDEX_2026-09-25.tsv` | **the index — read this** |
| `…/tracker/SCAN_INDEX_2026-09-25.xlsx` | the same, as a spreadsheet |
| `…/tracker/DRIVE_SCAN_MANIFEST_2026-09-25.tsv` | each batch → its Drive file id, so a row traces to its scan |
| [the same index as a live Google Sheet](https://docs.google.com/spreadsheets/d/1PqQ_59JGwXqqWDWFrCBGFpyHW-I8uaTa7jui7U60PfM/edit) | in the scan folder itself, readable without the repository |

`tracker/build_scan_index.py` rebuilds the index from the committed sources and `tracker/scan_index_xlsx.py`
renders the spreadsheet. Neither opens a scan.

**The rule:** read the index. Do not open the scans to answer a question the index already answers,
and do not re-derive the index from the scans because it looks stale — check it first.

A scan may be re-read only to settle a **specific, named** disagreement, one document at a time, and
whatever the read establishes is **written back into the index in the same change**, so the next
session inherits it. Never a sweep of all 46.

If a field is genuinely absent from the index, add it by listing the batches that need it and reading
only those.

The index is not the only committed reading: **every value a sent T1/T2 page prints is in the register**
(`coq_artifact_data.json`, held to the sent state by `FROZEN_T1_T2_2026-09-26.json`). Read the register row before
opening a scan for a field the index lacks (22.10.2026: two scans were re-read for mycotoxins the register already held).

**The signed Tranche 3 scans (scanned 16.10.2026) are a second set, not in the index above.** Drive folder
`T3 SCANN BUNDLE` (`1Qj46MLgh3I2yS_9tfbb-d6K-Dvab8stX`), manifest `_T3_SCAN_BUNDLE_MANIFEST.xlsx`: 24 retest bundles
(CoQ + iCoA + eCoAs, `…_SCAN.pdf`) cut from the raw scans `2026101615xxxx.pdf` in `scann/t3 scan`, plus the signed iCoAs of
`20260924183229.pdf`, `20260924183321.pdf` and `20261009180750.pdf`. **Not scanned:** the retest CoQs -145, -148, -150, -151, -161
(their iCoAs -145, -097, -094, -151 are, `20261009180750.pdf` pp. 7, 10, 12, 13; pp. 10, 12, 13 also as single pages
`20261009180750-10/-12/-13.pdf` in `T3 SCANN BUNDLE/COQ+iCOA`, which holds the signed CoQ and iCoA files per lot), iCoA-144 and -101, and every Tranche 3 initial
(P060332 has only -068). Check this folder before saying a Tranche 3 certificate has no scan.

**Approved versions are never rebuilt with new content** (Head of QC, 22.10.2026, #229: *"The last and approved versions if
you are building them should be exactly the same with exactly the same content parameters cited"*). Tranches 1/2 are held by
`check_frozen_records.py`; the signed Tranche 3 retest CoQs field by field by `tracker/check_signed_t3.py` (23 since
27.10.2026: -163 changed by #234 and is to be signed again)
(`SIGNED_T3_2026-10-16.json`, CI). A change to an unsigned certificate that would alter a signed one — a supersedes line,
a carried value — is refused; a new result on a signed certificate's lot goes on a new CoQ, never into the signed one.

## 3. The certificate package in Drive

`https://drive.google.com/drive/folders/1Ju37BR51Q0XTbYOfOZyGB4aE8YoF1LRu`

| | |
| --- | --- |
| `iCOA_FIN/` | the current internal certificates — `iCOA_T1`, `iCOA_T2`, `iCOA_T3` |
| `OLD_ICOA/` | the superseded set |
| `_sig/` | the signature assets — take signatures from here, do not rebuild them from certificate files |
| `_generator/`, `index.html` | the generator and its index |

**What can and cannot be written to Drive:** `create_file` uploads binary content as base64, so the
cost is ~1.35 tokens per byte. An index or any small text file is fine. A ~616 KB certificate HTML
(~205k tokens) or a multi-MB merged PDF (~600k+) is not — deliver those through the app instead of
claiming Drive is impossible. `update_file` changes **metadata only**; it can move a file between
folders without re-uploading it, which is how a superseded document goes to `OLD_ICOA`.

## 4. Two rules that hold across both certificate fleets

- **Dating.** One test date in section 01 and that same date on every analysis — *except* on a
  certificate that has loss on drying tested. Loss on drying is a 24-hour run, so its window opens
  the day before and **closes on the issue date the customer's certificate of quality cites**, never
  on the register's examination date.
- **Attribution.** No approved scan credits microbiology, mycotoxins, heavy metals or pesticides to
  an in-house internal certificate. Where a register row claims more than its scan, the scan governs.

## 5. No silent blank on a certificate

**Tranches 1 and 2 are not touched.** Head of QC, 26.09.2026: *"Don't touch T1 and T2 — they are
already issued and sent to the customer."* For every T1 and T2 lot the release testing was **CNP**
(potency) and **IPH** (mycotoxins) and the retest testing **Farmahem**, whether or not the release
certificate is in our files. The 26.09 apply scripts refuse a T1 or T2 record (`A.FROZEN`); 28 older
ones (`apply_icoa_citations.py`, `apply_lab_attribution.py` …) do not, so
`tracker/check_frozen_records.py` holds every T1/T2 record and page against the restored state
(`FROZEN_T1_T2_2026-09-26.json`) and CI fails on any change. The audit runs on Tranche 3. On 26.09
their records were restored to the state of `f161da1` after the desk had changed them twice.

**The latest ruling governs.** Head of QC, 26.09.2026: *"how many rulings can I give you since the
10th of September and you're still invoking some old rule."* Decide a case by the newest ruling that
covers it. Do not reach back to an older one (the 10.09 "first value of a parameter", say) to
override it, and do not extend a ruling to a tranche it was not given for.

**Every lot is issued, for sale or not.** Head of QC, 27.09.2026: a lot absent from the sale list
(`VERSA_UVOZ-IZVOZ_KONOPLJA3.xlsx` on Drive, the list to Versa) *"is not meant for sale. But that does
not mean that you should not issue any certificate or not include it into the issuance list. You
should. And it should be issued chronologically, regardless if it's in a tranche or not."* The
tranche moves are already recorded — `tracker/TRANCHE_ASSIGNMENT_2026-09-18.md`,
`tranche_assignment_2026-09-18.csv` (P060332 moved T1 → T3; CLE072501, OPM092501, SJ092501,
JD042601, FB042601, CC042601 out of the tranches) — read them before asking. Not on the sale list:
BSS1024_01/2 (P050142), CC012601/1 (P060332).
JD032601 (P060472) is a production lot and gets a CoQ (Head of QC, 22.10.2026). Its CNP potency certificate `ППК26139`
(19.08.2026) was filed on 03.12.2026, and `CoQ-PP_26-173` was built on 07.12.2026 (`tracker/apply_jd032601_coq173_2026-12-07.py`):
JD-I (21.17 %), dated 26.08.2026, with IPH `477/0929/26` and `4374/2026`. CNP tested 1, 2, 7 and 8, so it has no iCoA
(ruling 6), like -083. `iCoA-PP_26-173` stays unused.

**Tranche 3: where Farmahem is the only testing on record, it is the release testing** (Head of QC,
26.09.2026 — *"I'm not sure about all of the T3 initial release CoQs"*). Applied by
`tracker/apply_first_testing_ruling_2026-09-26.py`, decided per lot by
`audit_empty_results.release_family`:

- **Cannabinoids** (Identification C with them): no CNP result on record and only Farmahem's → *"the
  Farmahem testing is the initial release testing and there will be no reissuance for those CoQ"* —
  the Farmahem values print on the initial. A CNP result on record → Farmahem is the retest, and the
  initial takes the CNP certificate's own value where it reports one.
- **Mycotoxins**: IPH total aflatoxins on record → the Farmahem panel is the retest (initial: IPH
  total, B1/OTA `n/t`). Only the Farmahem panel on record → *"the testing in Farmahem for mycotoxins
  is part of initial release testing"*: all three print on the initial.
- **No reissuance**: the retest drafts of such lots are withdrawn — `-087`, `-138`
  (`withdrawn` in the register; nothing built; numbers left free). `-152` was withdrawn too until
  27.09.2026, when GRC102501/1's release testing of February 2026 was found filed under the parent
  code "GRC102501" (`intake_GRC102501_2026-09-27/`): it is reinstated as the lot's retest. Look for a
  lot's release certificates under its parent code and its sister sub-lot's Drive folder before
  concluding the campaign was its first testing. **The same, outside the tranches** (Head of QC,
  27.09.2026, "same as Tranche 3"): JD042601 (P060492), CC042601 and FB042601 have only Farmahem
  220-30/31/32-К and -М/26 on record, so that is their release testing — initials `-084`, `-166`,
  `-167` print it (dated 18.09.2026) and `-125`, `-171`, `-172` are withdrawn
  (`OUTSIDE_SAME_AS_T3` in the script). **Except** where a parameter was
  tested again well after the first: *"the second certificate for microbiology is going to enter the
  CoQ, and if the initial testing was way before, then it is definitely a retest and the reissuing
  of the CoQ"* — `-160` (P060342: IPH 539/1070/26 of 31.08 after 362/0692/26 of 01.06) is kept, and
  carries the Farmahem cannabinoids `227-8-К/26` as its retest result (since 22.10.2026 `-073` prints CNP `ППК26093`). Since 08.10.2026 IPH `3160/2026` of 01.06.2026
  (SCR012601*) is on file. It is the lot's release testing for total aflatoxins, metals and pesticides, so
  `-073` prints it, with B1/OTA n/t, and `-160`'s Farmahem 227-8-М is its retest panel (ruling 3)
  (`intake_IPH_2026-10-08/`).
- **Dates**: on or after the last result the initial cites (ruling 1 below), at the desk's usual
  seven days (`audit_empty_results.initial_issue`), never after the lot's own retest.

**Every CoQ from 22.10.2026 on follows `deliverables/qc_gap_analysis/workflow/COQ_VERSION_WORKFLOW.md`** (Head of QC, #230):
version 1 = the complete testing before packaging; a later accredited test of any specification parameter makes a new CoQ
version (new code, supersedes the last), never a change to an approved one. Approved CoQs stay as sent or signed.
"Initial" and "retest" are labels only (#231): every CoQ is a release CoQ of its batch, and a batch sent for additional
testing gets a new CoQ dated when issued. A batch with one testing campaign has one CoQ — P060332 (`-068`; `-087` withdrawn):
IPH-MB 361/0691/26 (01.06.2026) and Farmahem 197-6-К/М/26 (07./10.08.2026) are all it has.
A version 1 keeps `n/t` for what its first testing campaign did not cover (B1/OTA where IPH tested the total only; -068's
metals and pesticides printed since 02.11.2026 from IPH 3161/2026 and loss on drying from CNP ППК26092, LoD only, #236), and CoQs keep the issue dates the register holds, not the signing date (Head of QC, 28.10.2026, #235).

**How a CoQ is compiled** (Head of QC, 22.10.2026, #226): by standard practice — one result per specification
parameter, taken from the valid external certificate for that issue, *"even if a parameter is tested for multiple
times only one result can be taken"*. The 20.09 *"Not tested … is allowed during the initial testing"* (#119) applied
only to those cases and is no rule. A Tranche 1/2 CoQ asked for is the sent scan (its values are the frozen register
row); a Tranche 3 one is its signed per-batch scan bundle (§2). Nothing to ask about either.

Head of QC, 26.09.2026: *"they're missing values for many of the parameters and there must not be
a case like that."* A result cell printed `[ — ]` for weeks without anyone saying why.

- **Before any certificate build, run `python3 deliverables/qc_gap_analysis/tracker/audit_empty_results.py
  --tranche T3 --strict`**. CI runs it for Tranche 3. It exits 1
  on a **WIRED-MISS** (a same-lot certificate on or before the CoQ reports the parameter, unprinted), a
  **FIRST-TESTING** cell (the lot's first testing sits only on the retest), a **RETEST-ON-INITIAL**
  value, a **BARE** cell (a status the renderer cannot turn into `n/t` or `[pending]` — it must contain
  "not tested" or "awaiting"), or a draft retest whose *supersedes* date its initial no longer carries.
  It reads the CNP release certificates in the RAGflow page-text cache as well as the corpus: on
  26.09 four T3 initials printed a retest CBN while their own CNP certificate reported it (ППК25118,
  ППК25257, ППК25368, ППК26031). The company's in-house records (lab `PURELYPLANT`, no code) are not
  certificates: ruling of 17.09 (R3), `n/t`.
- **The rulings of 26.09.2026**, applied by `tracker/apply_empty_results_ruling_2026-09-26.py` and `tracker/apply_t3_source_rulings_2026-09-26.py`:
  1. **A later result is printed and the certificate re-dated** (Tranche 3) — *only* where that
     later result is the lot's release testing (above); a retest value never goes on an initial. The
     source is the same lot's retest record. A draft retest's *supersedes* line moves with the date.
  2. **Never another lot's certificate — sub-lots included.** *"They are separate lots."* `BSS1024`
     is not `BSS1024_01/2`; `GRC102501/2` is not `GRC102501/1`. A record that holds its P number where
     the cultivation batch belongs takes the cultivation batch from the owner's workbook
     (`batch_dates_2026-09-10.csv`): P060332 is `CC012601/1`, also written `CC012601_01` (the same batch; Head of QC, 30.10.2026) (`-068`, `-087`), not `CC012603` (P060372).
  3. **Mycotoxins are the same case in every tranche.** Where IPH tested total aflatoxins at release,
     the **initial** prints the IPH total and B1/OTA `n/t`, and the **retest** prints all three from
     **Farmahem** (`197-М`, `220-М`, `227-М`) — every T1, T2 and T3 retest has the full Farmahem panel.
     In Tranche 3, where only the Farmahem panel is on record, it is the release testing and prints on
     the initial. B1 is never derived from a total.
  4. **What no certificate covers prints `n/t`** and goes on `tracker/LAB_REQUESTS_<tranche>_*.tsv`.
     A bare `[ — ]` on a result is a defect. Release results that disagree print `[pending]` until
     the Head of QC chooses — a later value must never paper over them. A **retest** must not print a value its
     initial holds pending, nor read a full-panel result around a missing page: on 28.09.2026
     `-162`'s pesticides printed "ND — all 26 residues" from IPH `1065/2026` while page 3 (three of the
     residues and the pesticide conformity statement) is missing and its initial `-052` held them
     pending — then `[pending]` on both, and since 08.10.2026 printed from the complete scan. And a retest's mycotoxins are the **Farmahem retest panel**,
     not "carried from the initial" (23 rows had the value from Farmahem but a stale carried status).
     `tracker/check_carry_provenance.py` (CI) fails on either.
  5. **Heavy metals come from IPH**, on the initial and the retest CoQ alike (the retest carries the
     initial's). Where IPH has no certificate for the lot, the cell is `n/t` and IPH is asked.
  6. **Identification A, identification B and foreign matter cite the internal certificate**, unless a
     CNP (`ППК`) certificate for the same lot tests them explicitly — then the CNP certificate is the
     source (FB012603 `ППК26112`, FB012603V `ППК26110`, SCR022601 `ППК26116`). `coq_check.js` OI-27
     accepts exactly that case. The CNP certificate texts in the RAGflow cache are read as well as the
     corpus (ППК26116 is only there). **An internal certificate covers exactly what its own CoQ
     credits to it**, as in the approved scans: 1, 2, 7, plus 8 only where loss on drying was done
     in-house (`-026`, like HPA1024/OPM1024); where CNP tested 1, 2, 7 and 8 there is **no** internal
     certificate (`-075`, `-079`, `-080`, like the scans' `-092`, `-123`), and none for their retests either: `-144`,
     `-143`, `-161` carry 1, 2, 7, 8 with the initial's CNP certificate (09.10.2026,
     `tracker/apply_cnp_retest_no_icoa_2026-10-09.py`). Outside the tranches the same holds for `-081`, `-082`, `-083`, `-168`, `-169`, `-170`
     (ППК26127/28/15/17/18/19; 16.10.2026, `tracker/apply_nontranche_review_2026-10-16.py`), which also holds `-081`'s foreign
     matter `[pending]` (ППК26127 fails it: seeds, OI-16) and `-082`'s metals and pesticides `[pending]` (IPH 3925/2026 lacks
     page 3, OI-59). Read the master's open items (OI-16, OI-59, OI-64) before re-deriving any of this. Loss on drying in Tranche 3
     is CNP's or Farmahem's (`-ГС`), in-house only for `-026`, and untested for `-021`, `-050`. P060202's retest `-153` prints Farmahem's reanalysis `100-1-ГС/26` (7.6 %, 09.04.2026), its
     initial `-056` the release `051-5-ГС/26` (8.4 %) (Head of QC, 14.10.2026). Since 16.10.2026 P050202 (`-026`, `-149`) prints
     `ППК25312` (6.21 %) and P060342 (`-073`, `-160`) `ППК26093` (6.61 %), both filed 14.10.2026 (`tracker/apply_cnp_lod_p050202_p060342_2026-10-16.py`). **The earlier
     CoQ cites CNP's cannabinoids, the reissue the later retest** (Head of QC, 22.10.2026, #228;
     `tracker/apply_cnp_initial_cannabinoids_2026-10-22.py`): `-026` prints `ППК25312` (22.89 / 0.05 / 0.03 %), `-073` `ППК26093`
     (16.99 / 0.05 / < LOQ %, now SCR-II; still dated 18.09.2026, the date the signed -160 supersedes); `-149` and `-160` print Farmahem `227-18-К`, `227-8-К` as their retest. `T3_CoQ_Latest_*.pdf` is each lot's current certificate: the retest, or the initial where
     there is no reissue. *"Where needed for the parameters that are not covered by other outsource
     laboratory an iCOA will be issued containing those parameters tested"* (Head of QC, 26.09.2026).
     **Identification C is never one of them.** It is discharged by the certificate that tested the
     cannabinoids and cites the same certificate as the Total THC row — the owner's ruling of
     02.09.2026 (`README.md`, "Identification C"), which has not changed; on 26.09 the desk put it on
     `-026`'s iCoA as in-house and was corrected. `-026` (P050202): New Garden Pharma's analysis test report `NGP/QCG/SOP-024 F3` of
     28.11.2025 (Total THC 24.89 %, CBD 0.17 %, LoD 8.19 %) is an external laboratory's, not in-house; since 22.10.2026 it
     is on no CoQ — CNP `ППК25312` (13.10.2025) is the earlier release testing and Farmahem `227-18-К/26` the retest (#228). Its loss on drying stays on the iCoA, as
     the approved scan of `-107` credits the sister NGP lot's. CNP's `ППК26036/37/57/58` for P050202
     are **stability time points**, never release results. Head of QC, 26.09.2026: New Garden Pharma
     is cited for **nothing else**. The certificates it obtained from external laboratories (IPH
     `1155/2056/25`, `1157/2058/25`, `5661/2025`, Farmahem `276-31-М/25`, State Phytosanitary
     `10802_2845/2`) were obtained in our name and are cited under the laboratory that issued them.
     What NGP tested itself stands only on an **initial** release CoQ; a reissue is always tested by
     an accredited external laboratory.
  7. **Specification, product code and grade** come from the newest potency grades
     (`potency_grades_2026-09-15.csv`, corrected to `Potency_specifications_25.pdf` of 17.09.2026) via
     `apply_potency_grades.py`: the grade is the window the printed Total THC falls in. A result in no
     window is reported for a new grade, never forced into the nearest one. **The latest potency
     builder is deployed on KVM4** — `https://specs.srv1231216.hstgr.cloud` (`potency-spec-service`;
     read `GET /api/specs`, `/api/specs/<ABBR>`); check it, and only it, for a strain's current grades,
     then carry a new one into `potency_grades_2026-09-15.csv`. WED-II (22.00 ± 1.40, 20.60–23.39 %)
     came from there on 26.09.2026 and grades `-046`. GRC-IV (7.00 ± 0.70, 6.30–7.69 %) was set by the
     Head of QC on 27.09.2026 for `-050` (7.05 %), which no grade covered (GRC since 07.10.2026: below).
     The builder page also embeds the results it rests on (`const DATA`). The audit
     `tracker/audit_potency_kvm4_2026-10-07.py` (`--fetch` refreshes `KVM4_POTENCY_SNAPSHOT_*.json`) checks
     two things against the builder: every CoQ's grade, window, specification code and product code, and every
     THC result on file, wherever it came from. Since the GRC write below (07.10.2026, 09:10 UTC), every
     Tranche 3 and out-of-tranche CoQ agrees with the builder.
     **No empty potency range** (Head of QC, 07.10.2026, on GRC): *"check all results of that strain in total
     from all batches and distribute them in suitable number of potency ranges. And of course, no empty potency
     ranges."* The builder's own generator (`searchLadder`) puts GRC's four results (7.05, 7.50, 9.80, 11.53)
     into three ranges:
     - 7.00 ± 0.70 (GRC-IV);
     - 10.00 ± 1.00 (GRC-II);
     - 12.00 ± 1.00 (GRC-I).

     GRC-III (8.00 ± 0.80) holds nothing and left the table. `-152` (7.50 %) and its iCoA-PP_26-095 are
     GRC-IV, `GRC_THC7 : CBD1`. **Since 08.10.2026 GRC-IV is 8.00 ± 0.80 (7.20–8.79 %), `GRC_THC8 : CBD1`**
     (Head of QC: *"grade 7.00% into 8.00% +-0.8%"*; confirmed with QA the same day against a 7.00 ± 0.70 option, which is not used; KVM4 holds 8, 10, 12;
     `tracker/apply_grc_grade_8_2026-10-08.py`). `-050` and `-152` and their iCoAs cite it; `-050`'s 7.05 % prints
     below the window, by his choice (*"both on 8.00 ± 0.80"*; the potency audit's `RULED_OUTSIDE`). The builder's draft 14 % holds nothing and is not adopted. At the Head of QC's word
     (*"You write it to KVM4"*, 07.10.2026) the desk saved these three ranges to GRC on the builder
     (`PUT /api/specs/GRC`, then `POST …/finish`), with 7.05 entered as a result. The builder's data lacked it.
     The state before the write is `tracker/KVM4_GRC_BEFORE_WRITE_2026-10-07.json`. Write to the builder only
     on his word, as here. Every finished strain's ranges each hold at least one result. The specification
     sheets follow the same table (`specs/build_qcsp_imb.py`, 58 sheets). GRC-IV and WED-II have sheets, and
     GRC-III's sheet is deleted (*"Delete it"*).
     **The Versa sale list is no source for THC** (Head of QC, 07.10.2026: it may not carry the retest values).
     Each CoQ prints its own laboratory certificate. The retest CoQ, each lot's current certificate, prints the
     retest potency, and an initial its own release result (*"Nothing, keep as is"*).
  8. **A certificate whose scan is incomplete** prints `[pending]` for what the missing page holds.
     Obtain the page; do not read around it. IPH `1065/2026` (SJ102501) was the case: pages 1, 2 and 4 of
     4, with page 3 carrying its metals, total aflatoxins and three pesticides. The complete scan arrived
     on 08.10.2026, and `-052`/`-162` print it (`intake_IPH_2026-10-08/`, two reads, no disagreement).

- **Why `[ — ]` persisted**: `coq_build.js` tested the empty value before the status, and an
  untested determination has an empty value, so the "not tested" status never reached the page.
  The status is read first now; keep it that way.
- Search the register row's own `also` field first — it holds results the desk found and did not
  print — then the same lot's retest record, then every intake's two-read file, then RAGflow
  `eCOA_INGEST` (`71b9c168…`, the complete re-ingestion of the eCoA database, 482 documents, 11.10.2026) by P lot and
  batch, and `PP_COQs` (the 46 approved scans). `eCOA_DB` (283) is the retired set — not proof of anything (#227). **The eCoA corpus alone is not proof of "untested"**: it lacks many
  UKIM `ППК` certificates and the `227-М` series, and holds some with a blank batch.
- Known fact, so it is not rediscovered: IPH contaminant certificates (AflaTest) report **total
  aflatoxins only**.

## 6. Nothing on a certificate that the Head of QC has not put there

Head of QC, 27.09.2026, on the footer line "MK GMP Certified Facility": *"hell no. from where did
MK GMP Certified Facility came from"*. The desk wrote it on 21.09.2026 into the empty bottom-right
footer slot of the CoQ base page and into the iCoA footer, because a **design-system README**
(the Variation F / Claude Design package, "locked business rules: Header/footer say MK GMP
Certified Facility") said so — four days after the Head of QC had struck "MK GMP Certified" from
the laboratory line (17.09.2026).

- **A design system, template, style guide, skill or another agent's notes decides colour, type
  and layout only.** It never decides what a certificate says: no claim, statement, wording,
  signatory, laboratory, value or date comes from it. Text on a certificate comes from a ruling of
  the Head of QC or from the source document it cites.
- **No certification, accreditation or GMP statement about Purely Plant** appears on any
  certificate unless the Head of QC rules it in, in words. None is ruled in. The external
  laboratories' own lines (ISO/IEC 17025, LT-005, LT-083) are statements about them, copied from
  their certificates.
- **An empty slot in the Head of QC's template is left empty.** It is not a gap to fill.
- **Each laboratory's line in section 03 is that laboratory's own**, read from its certificates (Head
  of QC, 07.10.2026, "check the real addresses of the labs"): Farmahem *Laboratory for the Environment*
  (Лабораторија за животна средина), LT-017, Shar Planina 20, Skopje; State Phytosanitary Laboratory
  LT-036; UKIM FF Mother Teresa 47; IPH 50 Divizija 6. Until then section 03 printed Farmahem as
  "Laboratory for Instrumental Analysis · LT-020 · Kisela Voda" and the Phytosanitary laboratory as
  LT-034 — the desk's lines of 21.09.2026, from no certificate. `coq_build.js` `LABS`; `LABS_SENT` keeps
  the lines the issued Tranche 1/2 pages carry, unchanged. Head of QC, 07.10.2026: *"Correct T1 and T2
  also but they stay as sent to the outside party"*. The 90 Tranche 1/2 pages that carry an old line
  have a corrected copy, `DELIVER_2026-10-07_T1_T2_LabLines_Corrected/`
  (`tracker/build_t1_t2_lab_lines_corrected_2026-10-07.py`), in which only the laboratory lines change.
  The pages as sent, the register and `check_frozen_records.py` are untouched. Whether the customer is
  asked to replace the certificates is his decision.
- Before adopting any rule from a document that is not a ruling, check it against the rulings —
  the newest governs — and ask when they differ.
- `tracker/check_certificate_claims.py` fails the build and CI on such a claim in any page a build
  can still change. Tranches 1 and 2 of the 18.09 grouping are issued and keep the line as sent
  (`design_handoff/toolchain/build_v40.js` `FROZEN_LOT`); every other certificate is built without it —
  including the six lots that left the tranches on 18.09, none of whose certificates was ever issued.

**Lots outside every tranche** are delivered by `tracker/build_nontranche_bundle_2026-09-27.py`
(`DELIVER_2026-09-27_NoTranche/`). Four of them held internal-certificate numbers that sent T1/T2 pages
carry; with the Head of QC's approval (27.09.2026) the 25.09 rule moved them to the first free numbers
(`tracker/apply_nontranche_icoa_moves_2026-09-27.py`): CLE072501 → `iCoA-PP_26-103`, OPM092501 → `-108`,
SJ092501 → `-119`, JD042601 → `-120` (its retest since withdrawn). On 28.09.2026 the same rule, held
against the **approved scans** as well (`tracker/apply_scan_icoa_moves_2026-09-28.py`), moved the unissued
T3 initial `-023` (P050172) from `iCoA-PP_26-023` — which the sent scan of `-107` cites for P050192 — to
`-127`, the last free number. `tracker/check_icoa_references.py` (CI) holds every delivered CoQ's iCoA
citation against the iCoA page: code, issue date, lot, specification, test date, the sections for the rows
credited, date order, and no number a scan gives another lot.

## 7. What the Head of QC has had to say more than once

The full record — 236 corrections, 07.09.2026–30.10.2026, each quoted — is
`deliverables/qc_gap_analysis/tracker/DESK_CORRECTIONS.md`, and the same is in Open Brain
(`open_brain`, `thoughts`, `metadata.source = claude-code-desk`). Where two of these meet, the newer
ruling governs (§5). The most repeated, in order:

1. **It is on file.** Never report a result, certificate or eCoA as missing, not found or "not
   available" before searching the eCoA database folder and its Excel indexes, the latest master
   workbook, every intake's two-read file, the parent code and the sister sub-lot's Drive folder, and
   RAGflow `eCOA_INGEST` (said 15 times).
2. **Apply the rulings already given.** Read them here first; do not reopen, forget or reach back past
   them (13 times).
3. **Carry every change into every deliverable** and every sheet of the latest master; a version
   number proves nothing, only a check against every ruling does (11 times).
4. **Potency grades come only from the Head of QC** — the KVM4 potency builder (§5 ruling 7), never an
   older table, never "a missing specification" (11 times).
5. **iCoAs.** One per CoQ, and a retest CoQ cites only its own retest iCoA — except where an outside
   laboratory (CNP) tested everything an iCoA would hold: then there is none, on the initial and its retest (`-075`/`-144`, `-079`/`-143`, `-080`/`-161`;
   26.09.2026, §5 ruling 6) (10 times).
6. **Be short and do not waste tokens**: no re-OCR, no page images in Word, no long reports (10 times).
7. **The deliverable asked for comes first** — the merged PDF when a merged PDF is asked for (9 times).
8. **Templates are fixed.** Change only the values: never parameter names, acceptance criteria,
   columns or layout. The design system governs layout only (§6) (8 times).
9. **No missing values on a certificate** (§5) (7 times).
10. **Mycotoxins** (§5 ruling 3) (7 times).

Standing rules the corrections produced (message numbers are in the record):

- **The templates and the fonts** (Head of QC, 27.09.2026: *"The font is all wrong."*). The CoQ page is
  his `FIN_SP-COA-COQ/templates/coq/Certificate_of_Quality_CoQ.html` with the adjustments he asked for on
  16–17.09 (`design_handoff/base/`); the iCoA is his own format of 24.09 (`iCoA-PP_26-050 … Retest_1`,
  and `-110 … LOD` where loss on drying is in-house). Both are set in **Montserrat, Roboto Mono and
  Orbitron**, plus **Roboto Condensed** for the document codes of the CoQ's section 03 (28.09.2026). The CoQ page loads them from Google, which the printer blocks, so every CoQ print inlines
  them first (`print_v40.py`; `house_css` in the bundle scripts). Orbitron has no Cyrillic and no "№",
  so on the iCoA the Macedonian words of its Orbitron labels fell to Liberation Sans until the review of
  27.09.2026; the bundles now put Montserrat behind Orbitron (`house_stack`), as the CoQ sets its
  Macedonian. A letter, digit or "№" in Liberation or DejaVu on **either** certificate is a defect and
  the bundle refuses it (`assert_house_fonts`); only symbols the house faces lack (≤ ☒ ☐ ∑ Δ) fall back.
  Check a printed page's fonts with `pdffonts` before sending it.
- **An iCoA states what its CoQ states.** Same product code, same specification reference — the
  register's, `…_v.01`. Until 27.09.2026 every T3 iCoA printed `…_v.03` (a rewrite copied from the 24.09
  owner-format builder) under a CoQ printing `…_v.01`; `check_pair` in the bundle now refuses that. The
  issued T1/T2 iCoAs of 24.09 print `_v.03` and are not touched.
- **Dates on every certificate not yet issued** come from the owner's workbook
  (`tracker/apply_batch_dates_2026-09-27.py`: exact batch or P lot, recorded star aliases, empty fields
  only; an initial iCoA with no test date takes the packaging date; an empty P lot takes the
  workbook's `p_batch` — 29 T3 and out-of-tranche certificates printed their cultivation batch as the
  production batch until 27.09.2026). A date field the register cannot
  fill prints "—" **and** is listed in `REGISTER_GAPS.tsv` — the CoQ's own header fields (manufacture,
  packaging, product code, specification) as well as the iCoA's.
- **One A4 page.** Nothing crosses the margins or runs into header or footer; look at the rendered page
  after every layout change. Section 03 of the CoQ (Head of QC, 28.09.2026), on every certificate not yet issued
  (`build_v40.js`, `labref-grid`): each laboratory on **two rows, inline** — English name and
  accreditation; Macedonian name, LT code and address; **"UKIM FF"**, not the full name; **fixed column
  widths** (codes 190 px, parameters 84 px), the same on every certificate; laboratories left-aligned,
  document codes **centred** in their column, parameter numbers **right-aligned** on the page margin, and
  three or more consecutive parameter numbers written as a **range** ("2–4", not "2, 3, 4"); **each certificate's
  parameter numbers on that certificate's own line, together, right-aligned on the page margin** (Head of QC,
  07.10.2026: *"1,2,7 inline with the eCOA … 3-6, 8 inline with the eCOA code and date"*; `coq_build.js`
  `section03Certs`) — header and numbers ending on the margin, which the print checks (`layout_probe`);
  document codes in **Roboto Condensed** (the narrow face he asked for, inlined at print like the house
  faces); document codes and parameter numbers **always on a two-row grid filled column by column** —
  one item in row 1; two, one per row; a third back in row 1, and so on. The bundles refuse a CoQ whose
  laboratory entry runs to a third row or whose page passes 1123 px (`layout_probe`).
- **Numbering.** Simple and chronological, no empty code rows; a code on a sent scan never moves;
  Tranche 3 takes the first free numbers. The order check (`tracker/issuance_order_check.py` →
  `tracker/ISSUANCE_ORDER_CHECK_2026-09-27.tsv`; 167 live numbers, 11 out of date order) is with the
  Head of QC — renumber nothing without him. CI fails when the list no longer matches the register.
- **One source for every code.** The register (`coq_artifact_data.json`), which the 46 approved scans
  confirm, numbers the CoQ and its iCoA. `icoa_register.py` takes its codes from it (`register_codes`)
  since 27.09.2026 — before that it kept the 10.09 issue-order numbering, disagreed with 156 of 167
  live lots, and the master workbook and CI's workbook check, built on it, agreed with each other and
  not with the certificates.
- **The master is v57** (`tracker/sync_master_v57.py`): v56's register sheets rewritten from the
  register as values, in number order, withdrawn numbers marked; References, both Compilations, Result
  Supersession and Potency Grades rebuilt by their own builders. `verify_workbook.py` accepts an
  out-of-order CoQ number only if the order list names it, and no longer holds the iCoA series to date
  order (the 25.09 first-free-number rule and the sent scans make it not chronological). Any change to
  the register is carried into the master by rerunning the sync — the builder `build_tracker_v8.py`
  cannot reproduce v56 (its build command was never recorded).
- **"Superseded" is a newer version of the same thing, never an input a script reads.** The 25.09
  deletion took `CoQ_Analysis_Master_v3.xlsx` (the owner's original tracker, read by
  `tracker_data.load_owner`, which `coq_references.py` needs), `v6` (the master builder's base) and
  `v20_owner` (the workbook the Head of QC sent on 10.09.2026); all three were restored on 27.09.2026.
  Before deleting a file, grep the scripts for its name.
- **Specifications are all v.01**; a strain's grade numerals are sequential by creation and say nothing
  about higher or lower potency.
- **Dates.** Packaging and manufacturing dates come from the master workbook (`batch_dates_2026-09-10.csv`);
  where a batch has several packaging dates, the first. The label is "manufacturing date"; no harvest
  date on an iCoA; a sampling or CNP certificate date is not a packaging date. An initial iCoA is tested
  on the packaging date, a retest iCoA on the retest sampling date, one date on every analysis (§4).
- **Retest CoQ** = the retested parameters plus every other parameter carried from the initial with its
  original citation; no "not tested" on a retest CoQ.
- **The microbiology panel prints as the lot's own certificate reports it** (Head of QC, 07.10.2026):
  *"you must include all parameters tested and present in the eCOA unless explicitly told"*. Where the
  certificate was ordered against the manufacturer's specification it also reports *P. aeruginosa* and
  *S. aureus*; #9.6 and #9.7 then print from it (`tracker/apply_micro_panel_ruling_2026-10-07.py`, 32
  Tranche 3 CoQs). A certificate that does not report them adds no row. *"You will not use analysis
  results from one batch to fill in for another batch and strain"*: `548/1079/26` (OI-37) stayed out until 08.10.2026, when the Head of QC filed it as P060192's (*"the
  P060192 has full MB panel"*; its "Серија" prints P060192) and was -163's retest microbiology, 9.1–9.7
  (`tracker/apply_mb_548_P060192_2026-10-08.py`), until 27.10.2026: for this batch only, -163 cites the release
  microbiology `130/0227/26`, as -055 does, 9.1–9.5, no 9.6/9.7 (Head of QC, #234; `tracker/apply_sj112501_micro_130_2026-10-27.py`). The
  two rows fit one A4 page through `build_v40.js` `PANEL_FIT_LAYER`, written only on those pages.
- **E. coli in Macedonian is 'Ешерихија коли'** (the Head of QC's base; the design skeleton's 'Ешерихиџа' is
  corrected on every certificate not yet issued, 08.10.2026). 9.6/9.7 print their Latin names only, as his
  specification does.
- **Wording.** ND is a *not detected* result; a parameter not tested is `n/t`, never ND. One Macedonian
  "Conforms" (Одговара); Macedonian "метод", not "метода". Phenotype "Hybrid, Indica/Sativa dominant"
  when the split is unknown, "Hybrid, Indica 80, Sativa 20" when known — the same everywhere.
- **Phenotype, Tranche 3** (Head of QC, 07.10.2026):
  - *"wherever it says indica or sativa as only selected option … mark it as hybrid"*, with its leaning or its
    percentages where known, *"also correct in the iCoAs"*.
  - `tracker/apply_t3_phenotype_ruling_2026-10-07.py`: the 13 Tranche 3 records that ticked Indica alone
    (every GG, BSS and OPM lot) are Hybrid, Indica dominant. Every scan and specification for these strains says
    Indica, and none gives a split.
  - A Tranche 3 hybrid with a known leaning and no split prints "HYBRID · INDICA DOMINANT" on the CoQ
    (`coq_build.js` section 01, `rec.t3`) and the iCoA (`build_t3_bundle.leaning_of`). A known split prints as
    before, e.g. INDICA60 : SATIVA40.
  - **Everywhere** (Head of QC, 07.10.2026, later: *"check if everywhere there is Hybrid : Indica Dom. … on the CoQ
    and iCoA and the corresponding specification"*): the lots outside the tranches follow the same rule (three ticked
    Indica alone: -040, -082, -129), and the leaning prints on every certificate not yet issued (`build_v40.js`
    `t3: !FROZEN_LOT`). `tracker/check_pill_rows.py` (CI) holds CoQ = iCoA = specification for all 75. Tranches 1/2
    are unchanged.
- **Phenotype on the specifications** (Head of QC, 08.10.2026): every OPM grade Hybrid · INDICA DOMINANT; KC-I,
  HPA-I/II/III, BG-I/II and BSS-III Hybrid, no leaning (`specs/build_qcsp_imb.py` `PHENOTYPE_RULING`). The CoQs and
  iCoAs of those grades follow: Tranche 3 first; the issued Tranche 1/2 pages get corrected copies, the pages as
  sent untouched (as with the laboratory lines of 07.10.2026).
- **Pills and heading bars: the CoQ's, on every document** (Head of QC, 07.10.2026: *"make all pills … the same as
  they are on the COQs with that design and formatting"*; *"the heading bars in all documents need to be the same
  visuals and same effects in full"*). `tracker/house_kit.py`: `selrow()` writes the CoQ's pill row from the register
  (its words, the leaning or split, the Macedonian only on Machine), and the kit (`design_handoff/toolchain/
  house_kit_2026-10-07.css`, `--generate` from the CoQ's computed style, `--check`) draws the pills and the heading
  bars as the CoQ draws them — the bar is the 01.10.2026 bevel — on every iCoA (`build_t3_bundle.icoa_page`) and
  specification (`build_qcsp_imb.py`) not yet issued. Change the look on the CoQ, then regenerate the kit. The Tranche 1/2 corrected copies of 08.10.2026 carry it too: on each iCoA the pill row is its corrected CoQ's, held at the sent row height (`build_t1_t2_phenotype_corrected_2026-10-08.py`).
  Later that day the kit took three more parts, read off the same CoQ: the iCoA's *Result vs Specification* chips as
  the CoQ's section 04 (DISP); the signature block (SIGN); and **text of the same role in the CoQ's face, size,
  weight, spacing, case and colour** (TYPE: *"use the same fonts for the same class of text … in all depths on all
  documents"*): header, section 01 labels and values, table head, number, parameter, method, criterion, result,
  notes, footer. Text the CoQ has no counterpart for keeps its own.
- **Checkbox in the pills** (Head of QC, 08.10.2026: *"the check box is miserable and not aligned middle"*): the
  ☒/☐ is set in DejaVu Sans, centred in its pill, on every certificate and sheet not yet issued (`build_v40.js`
  `CHECKBOX_LAYER`, carried by the house kit). Tranches 1/2 as sent.
- **Signature block: the QC Manager on the right** (Head of QC, 07.10.2026, *"mandatory"*), on every CoQ, iCoA and
  specification not yet issued; on the left the QA Manager (*Reviewed by*) on the CoQ and the specification, the QC
  Analyst on the iCoA. The block is set as on the CoQ (`house_kit` SIGN). `build_v40.js` swaps the CoQ's boxes
  (`!FROZEN_LOT`; Tranches 1/2 as sent), `build_qcsp_imb.py` the specification's; the iCoA base had it already.
  `tracker/check_signature_side.py` (CI) holds the order and the kit on every page.
- **Specifications in QA's Word look** (Head of QC, 07.10.2026, approved on the KC-I sample: *"the header and footer
  and horizontal separators are all okay and also the table backgrounds"*): `build_qcsp_imb.py` `WORD_LAYER`, the
  default on all 58 sheets, its section bars deepened (*"a little bit more visible … some contrast"*).
- **Processing field** (Machine/Hand): restored on the CoQ and the iCoA by the Head of QC on 30.09.2026 (the
  approved scans carry it), superseding its removal of 18.09. On 07.10.2026: *"include the processing pill into
  the iCoA as in the CoQs and format it suitably"*. The iCoA row had run past the right margin and cut off the
  Hand chip. Both iCoA bases now carry `__owner-selrow-fit`, the CoQ's chip scale, and on every iCoA not yet
  issued the row ends level with the values below.
- **Removed, and not to come back:** the bottom commentary sentence on iCoAs; the bottom-right document
  code on specifications; "MK GMP Certified" anywhere (§6).
- **In-house laboratory citation:** "Purely Plant QC Department · In-house | Пјурли Плант — Сектор за
  КК · In-house · Kojlija 1043, Petrovec-Skopje, MK".
- **Supersedes line** directly beneath the current CoQ code and issue date, very small and greyed.
- **Look.** No grey; zebra rows kept; heading bars run edge to edge; table rows fade to white by the
  page margins, with no hard lines in a gradient; graphics flattened for print. **Widen the fades**
  (Head of QC, 28.09.2026): every coloured band and rule is solid only across the centre and eases
  to absolute white well before the left/right margins — a centre plateau ramping to white at each
  margin, not solid across the width with a short edge ramp (which read as a hard stop of colour into
  white). `build_v40.js` `WIDE_FADE_LAYER` (CoQ) and the iCoA base templates' `__owner-wide-fade`
  block carry it; the plateau lives in one place so it is tuned once. It governs the reprints only —
  the CoQ layer is gated `!FROZEN_LOT`, so the issued Tranche 1/2 pages `check_frozen_records.py`
  holds are untouched — and the full-bleed heading bars and footer are left edge to edge.
- **Print-safe PDFs** (Head of QC, 07.10.2026: *"The printer is printing white pages when printing the
  specifications"*). Transparency in a PDF (soft masks, transparency groups, alpha, blend modes) is what a
  printer short of memory drops as a white page. The specification sheet carried 58 page-sized soft-masked images
  per page, so `specs/print_qcsp_imb.py` prints each sheet in two passes over one layout — an opaque 300 dpi
  background under its vector text — and refuses a sheet with transparency left (`transparency()`). The iCoA
  carries none. The CoQ and the iCoA carry their fades as soft masks and groups (about eight of each per page); on 09.10.2026 every
  second page of a merged set printed blank, so every merged certificate PDF is made print-safe on the PDF itself by
  `tracker/print_safe_pdf.py` (opaque 300 dpi background under the page's own vector text; refused if the text or the
  look changes). Run it on any certificate PDF before it goes out to be printed.
- **Signatures: none, signed in person** (Head of QC, 07.10.2026: *"remove the signatures … we will sign them in
  person now"*). Every CoQ, iCoA and specification not yet issued goes out with empty signature lines.
  `build_t3_bundle.unsigned` strips the analyst's (Christina Cekic) and the QC Manager's hands from the iCoA
  base and refuses a page that keeps one; `build_v40.js` builds the CoQ unsigned (no `PP_SIGNATURES`); the
  specification sheets carry none. The issued Tranche 1/2 pages are as sent. Before 07.10.2026: hands from
  `_sig/` only, rotated, a signed and an unsigned set.
- **Bundles.** Each page of an attached external certificate carries a ~1.5 cm stamp with the CoQ code
  and date and the Head of QC's signature only, laid over the page without shrinking it, upright.
- **Word** files are exact, editable copies of the page — never page images, never a re-layout:
  `design_handoff/toolchain/pdf_to_docx_exact.py` from the delivered PDF (samples of 07.10.2026 in
  `DELIVER_2026-10-07_Word_Samples/`). It needs the house variable fonts in `PP_FONT_SRC` (from github.com/google/fonts)
  and refuses without them. No certificate prints a Type 3 font (`assert_house_fonts` refuses it): the iCoA prints in
  the CoQ's static house faces in place of its base's variable ones (`build_t3_bundle.print_copies`), and every
  italic weight the pages set is in `print_coq_pdfs.FAMILIES`.
- **Heading bars, CoQ and iCoA** (Head of QC, 07.10.2026: *"way too intensive in color … more white … without
  having to increase the color intensity"*): near-white with its shading, held by a top and a deeper foot hairline
  (`build_v40.js` `SEC_LABEL_BEVEL_LAYER`, unissued only; the iCoA through the house kit).
- **Acceptance criteria come from the specification** (#232): read every criterion from the lot's own QCSP 001 sheet
  (`specs/QCSP_001_ImB/`, the code on its CoQ) and name the sheet; pharmacopoeial knowledge is a cross-check only, said to be one.
  Microbiology (#233): the approved QCSP001_v02 (RAGflow DB3) states Ph. Eur. 5.1.8 cat. C with maxima — TAMC ≤ 10⁵, max 500 000;
  TYMC ≤ 10⁴, max 50 000 CFU/g. Both print on every CoQ and sheet not yet issued; TYMC is judged against 50 000, not 5.1.4's 2 × 10ⁿ.
- **Nothing invented.** No category, statement or reason that no ruling or document supports (there
  is no "12-month reissue"; only a retest reissues a CoQ).
- **Working.** Fix a defect instead of listing it; nothing from memory, check every value; explain a
  proposed correction plainly and briefly; clickable download links, one per package; delete
  superseded versions when told.

**Open with the Head of QC (27.09.2026):** *"I need the -087, -138 and -152. In too."* — `-152` is
reinstated; `-087` and `-138` are still withdrawn under the 26.09 no-reissuance ruling. Ask; do not
decide. From the review of 27.09.2026, also his to decide: the issued Tranche 2 record of `-123` cites
`iCoA-PP_26-123` although its approved scan cites no iCoA (the number is `-109`'s); the issued T1/T2
iCoAs of 24.09 print `…_v.03`; the CoQ footer's "QCSOP 012 v.03" (his template) against our empty slot;
`-021`'s manufacture date (the workbook says "not given"); packaging dates for CC042601, FB042601 and
the three P160 lots; the 11 numbers out of date order. From 07.10.2026: whether the corrected Tranche 1/2
copies replace the certificates the customer holds, and whether that copy also drops the "MK GMP Certified
Facility" footer line the sent pages carry (§6).

## 8. Git

Work on the branch the task names; never push to another without being asked. `git gc` in this
container must be given headroom first — it writes the new pack **before** deleting the loose
objects, and on a full disk it exits 0 having reclaimed nothing and leaves
`.git/objects/pack/tmp_pack_*` behind, which must then be deleted by hand. `git reflog expire
--expire=now --all && git prune --expire=now` frees space without writing a pack, so it goes first.

## 9. Rendering PDFs

Head of QC, 09.10.2026: rendering must not depend on the device (phone, laptop with or without
Word, cloud session). Render every DOCX with `pp-document-suite/scripts/pp_render.py`
(`python3 pp_render.py in.docx out.pdf`): it uses the shared Gotenberg service on KVM4 when
`GOTENBERG_URL` is set and local LibreOffice (field-updating macro, `assets/lo_profile`) otherwise;
both fill an SOP's table of contents. Never a bare `soffice --convert-to pdf` — it leaves the TOC
empty. Server setup: `server/runbooks/docengine_knowledge_and_render.md` §2 in **`3p4e/DOC_ENGINE`**.

Head of QC, 10.10.2026: the renderer is **LibreOffice with the real house fonts** (`pp-render`, Gotenberg 8.37.0 +
`/opt/fonts/pp` on KVM4; `server/render/` in `3p4e/DOC_ENGINE`). Chosen over OnlyOffice by a side-by-side test against Word-made PDFs
(Aspose was not tested: licence cost): with Calibri, Arial Narrow and the rest installed, LibreOffice matched Word on the label sheet and
the SOPs; OnlyOffice did not. Fidelity comes from the fonts, so a renderer without them is not acceptable: a
missing font is fixed by adding it to `/opt/fonts/pp` and rebuilding `pp-render`, never by accepting a substitute.
The Microsoft fonts are licensed — they live on the server only, never in a repository.

## 10. The DocEngine lives in `3p4e/DOC_ENGINE`

Since 29.10.2026 the document engine is its own repository, **`3p4e/DOC_ENGINE`**: the engine service
(`apps/wwf-docengine`), PP Doc Wiz (`apps/ppdocwiz`), the renderer (`server/render`), their runbooks and their CI.
KVM4 builds `pp-docengine` and `ppdocwiz` from it. Its `CLAUDE.md` carries the engine rules that stood here (the
engine is a contained R&D environment, not the QMS; XXX numbers; potency grades from the KVM4 builder only;
house-document checks; canvas and stop). Change the engine there, not here.

`pp-document-suite/` stays in this repository as well, because the report builders under `deliverables/`,
`reports/` and `ingestion/` and the Letta container (`server/runbooks/engine_sync.md`) import it from here.
**`DOC_ENGINE` is its source**: a change to the suite is made there first and copied here in the same day.

## 11. Stability studies

Head of QC, 02–03.12.2026 (record: `deliverables/stability_retrospective_2026-12/README.md`; Open Brain
`cc796320-ffc9-45af-a2ef-56bbcb02dfd3`):

- **Three sources only.** Stability analysis data come from the eCoA database (Drive `eCoA_DATABASE`), the SS eCoA
  database (Drive `SS_eCoA_DATABASE`, ten certificates: CNP ППК26032–37, 26057–60) and CoQ Analysis Master v57.
  Not SSR 1's printed values, not the register JSON. What the three sources do not hold is listed, never filled in.
- **Verify against the scans; do not assume.** `verify_against_scans.py` holds every v57 value against an OCR read of
  the certificate's own scan; what OCR does not find is read on the page image. The eCoA folder is link-shared:
  `ingestion/ecoa_runner/fetch_ecoa_corpus.py` downloads all 482 files and checks each SHA-256. Run tesseract with
  `OMP_THREAD_LIMIT=1`.
- **Time points are his design choice.** *"I can design a study with T0 and T24 if I want to and if the results are
  within specification at T24 then the study is a success."* The ICH testing frequency is a recommendation; never
  report it as a failed requirement.
- **World regulations, not ICH alone.** For cannabis flower the governing text is the EMA herbal quality guideline
  (EMA/HMPC/CHMP/CVMP/201116/2005 Rev. 3, §8): content results must comply with the **release acceptance criterion**
  (the lot's potency grade window), accelerated and intermediate testing may be omitted when "below 25 °C" is
  labelled, frequency may be reduced with historical batch data. "± 10 % of T0" (QCSOP 018 §6.10) is in no regulation
  read; whether to change the SOP is his decision.
- **The documents in `deliverables/stability_retrospective_2026-12/` are not the final SSR** (Head of QC, 04.12.2026): the final
  stability study report is produced in another session. Treat that folder as working material and as the record of the
  scan verification; do not issue or cite its three documents as the SSR, and do not rebuild them as if they were.
- **A lot already in a stability study is not reused in a new one.** Grape Pie P050022, P050072, P050202 belong to
  SSR 1. Outside them only Jokerz 31 P060202 has three time points; 68 lots have two.
- Known corrections to v57 found on the scans, not yet carried into the master: eight IPH certificates of 20.01.2026
  print receipt year 2025 for 2026; IPH 548/1079/26 is P060192's (v57: P050192); P050042 has microbiology values cited
  to IPH 2156/2025, which reports none; CNP ППК25312 and IPH 131/0228/26 are in the database and not in v57. SSR 1
  rev. 09 prints CBN 0.19 % where ППК26037 prints 1.09 %.

## 12. The CoX Quality Desk page

The page `https://claude.ai/artifact/76muFtcLfSXMmWPS5wAp6F` (public; slug `316538d6-5a6e-4fba-8d4f-661385d33654`) is a reading
view of the register, built by `deliverables/qc_gap_analysis/live_instrument/desk/build_desk.py` into
`qc_quality_desk_live.html`. It holds no figure of its own: approved scan first, register second.

- **Any change to the register, the scan index, the signed set or the specifications:** rerun the builder, commit the page and
  republish it. CI (`build_desk.py --check`) fails while the committed page is behind the record.
- **Before republishing** read the live page first and run `--overlay-from <live.html>`: the desk log on the page is the only
  copy of what was entered there. Entries wait there until they are checked and entered in the register; then set `done`.
- The page issues no numbers and generates no certificates. The page of 31.08.2026 did both, on superseded numbering and
  templates; its sources (`live_instrument/script.js`, `body.html`) stay only for the scripts that read them.
- `tracker/COQ_SCAN_RESULTS_2026-12-31.tsv`: what ten approved scans print where the register differs, read 31.12.2026 (one
  read each). The builder stops on a new difference between scan and register. IPH 3662/2026 and 1060/2026, read the same
  day, confirm the register: CoQ-PP_26-124 and -120 print heavy metals in the wrong rows. The decision on the two sent
  certificates, and on -097 (OPM1024's panel, `COQ_DISTRIBUTED_AUDIT_2026-09-24.md` section 3) and -128, is the Head of QC's.
