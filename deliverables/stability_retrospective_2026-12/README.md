# Retrospective stability evaluation of all lots (02.12.2026)

> **Status (Head of QC, 04.12.2026): NOT the final version of the SSR deliverable.** The final stability study report is
> being produced in another session. The three documents in this folder (`Stability_Study_Report_2026-12-02`,
> `Stability_Study_Design_2026-12-02`, `Three_Point_Stability_Study_2026-12-03`) are working material: do not issue,
> sign or cite them as the SSR. What stays valid for whoever writes the final report: the scan verification
> (`VERIFICATION_2026-12-02.tsv`), the corrections to v57 and SSR 1 it found, the data set, and the regulation texts read.


`build_dataset.py` → `dataset_long.json/.tsv` (register → one table; no scan re-read)
`analyse.py` → `results.json`, `figures/` (needs scipy, statsmodels, matplotlib)
`build_docs.py` → the design and the report (.docx), every figure from `results.json`

PDF: render with `pp-document-suite/scripts/pp_render.py`. On 02.12.2026 the cloud session had
`GOTENBERG_URL` but no `GOTENBERG_USERNAME/_PASSWORD` (HTTP 401), and local LibreOffice lacks the
house fonts, so no PDF was issued (CLAUDE.md §9).

Revision of 02.12.2026 (ICH alignment): both documents checked against the Step 4 texts of ICH Q1A(R2),
Q1B, Q1D and Q1E. Significant change is the ICH 5 %; Part B runs in the commercial 400 g bag with all
three conditions on all nine lots, photostability and a stability commitment; Part A is supporting data;
the report carries an ICH conformity table and caps the shelf life per Q1E §2.4.2.

Revision of 02.12.2026 (sources): by instruction of the Head of QC the data come only from CoQ Analysis
Master v57, the eCoA database and the SS eCoA database. The register JSON and the SSR 1 values are no
longer read. The SS eCoA database holds chamber certificates to 6 months for all three lots (9 for two),
so the proposed shelf life is 6 months until the later certificates are filed there.

Revision of 02.12.2026 (verification): all 492 scans of the two databases were downloaded (SHA-256 checked),
read by OCR and compared with v57 (`verify_against_scans.py`, `VERIFICATION_2026-12-02.tsv`); the chamber
certificates, the residual values and the highest microbiology retests were read on the page image.
Corrections: receipt-year misprint on eight IPH certificates; 548/1079/26 belongs to P060192; five
microbiology values of P050042 are not on the certificate v57 cites. Time points are a design choice
(Head of QC): success is judged at the end point.

Revision of 03.12.2026 (world regulations): reviewed against the published texts of the EMA herbal quality
guideline (Rev. 3, section 8), the EMA guideline for existing active substances, WHO TRS 1010 Annex 10,
ICH Q1A(R2)/Q1B/Q1D/Q1E, 21 CFR 211.137/211.166 and Canada SOR/2018-144 s. 123.02. The content criterion
is now the release acceptance criterion (the lot's potency grade window), as EMA section 8.2 requires.

`build_three_point.py` → `Three_Point_Stability_Study_2026-12-03.docx`: the four lots with three separate testing
time points (Grape Pie P050022, P050072, P050202, which are the SSR 1 lots, and Jokerz 31 P060202).
Correction of 03.12.2026: by instruction of the Head of QC the three Grape Pie lots (already in SSR 1) are excluded;
the three-point study is on Jokerz 31 P060202 alone, the only other lot with three time points.

04.12.2026: PDFs of the three documents rendered with `pp_render.py` through the kvm4-runner route (#84), house
fonts embedded (Calibri, Arial Narrow, Times New Roman). Open Brain: work record `c5ff0b3a-fe80-4b3f-85cd-0808c2854815`,
rulings `cc796320-ffc9-45af-a2ef-56bbcb02dfd3`. A second, independent piece of stability work from another session is
in `deliverables/stability_study/` (a proposal workbook built from the certificate texts, no shelf life assigned); the
two were not reconciled.
