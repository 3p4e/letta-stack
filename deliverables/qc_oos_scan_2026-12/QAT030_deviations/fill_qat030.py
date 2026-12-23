#!/usr/bin/env python3
"""Fill QAT 030 (deviation report) once per deviation of the QC Annual Report 2026 (CoA_TRACK
docs/qc/reports/annual/ops_2026.py, 14 items; closure state from OPEN_ISSUES_2026.md of 09.12.2026).
Only values on record are written; application number, dates, signatures and the QA rows are left for people."""
import copy, json, sys
import docx
from docx.shared import Pt

TEMPLATE, OUT = sys.argv[1], sys.argv[2]
REPORTER = "Благој Николов, Менаџер на Сектор Контрола на Квалитет / Blagoj Nikolov, QC Department Manager"
DEPT = "Сектор Контрола на Квалитет / Quality Control"

D = json.load(open(sys.argv[3], encoding="utf-8"))


def put(cell, text, skip_labels=1):
    """Write text into the first empty paragraph after the label paragraph(s); keep the label run's font."""
    paras = cell.paragraphs
    label = next((r for p in paras for r in p.runs if r.text.strip()), None)
    target = next((p for p in paras[skip_labels:] if not p.text.strip()), None)
    if target is None:
        target = cell.add_paragraph()
    for r in list(target.runs):
        r._element.getparent().remove(r._element)
    for i, line in enumerate(text.split("\n")):
        run = target.add_run(line)
        if label is not None:
            run.font.name = label.font.name
            run.font.size = label.font.size or Pt(10)
        run.bold = False
        if i < len(text.split("\n")) - 1:
            run.add_break()


for x in D:
    n = x["n"]
    d = docx.Document(TEMPLATE)
    t = d.tables[0]
    cell = lambda r, c: t.rows[r].cells[c]
    put(cell(1, 0), x["subject"], 2)
    put(cell(2, 0), x["batch"])
    lab = cell(2, 3)
    lab.add_paragraph()
    put(lab, x["code"])
    put(cell(3, 0), x["description"])
    if x.get("classification"):
        put(cell(4, 0), x["classification"], 2)
    if x.get("risk"):
        put(cell(5, 0), x["risk"])
    put(cell(6, 0), x["action"], 2)
    put(cell(7, 0), x["documents"])
    put(cell(8, 0), REPORTER)
    put(cell(8, 2), DEPT)
    put(cell(12, 0), x["note"])
    path = "%s/QAT030_DEV_%02d_%s.docx" % (OUT, n, x["slug"])
    d.save(path)
    print(path)
