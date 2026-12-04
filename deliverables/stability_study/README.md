# Stability study of all produced batches (proposal, 02.12.2026)

`PP_Stability_Study_2026-12-02.xlsx` — sheets: Protocol, Summary, Batch_design, Chamber_arm (with chart), Time_points,
Trends_within_lab, Lab_steps, Data.

Rebuild: `python3 build_stability_data.py <eCoA_DATABASE_INDEX.xlsx> .` then
`python3 build_stability_study.py <dir with the text of every eCOA_INGEST certificate> PP_Stability_Study_2026-12-02.xlsx`.
Nothing is read from a scan. Time points are the dates the external certificates give (irregular); a change of laboratory
is a step, never a trend. This is a proposal for QA approval: no shelf life is assigned, and the adopted screening
thresholds are in the Protocol sheet.
