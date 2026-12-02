# Retrospective stability evaluation of all lots (02.12.2026)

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
