#!/usr/bin/env python3
"""Design and muster the stability study from the eCoA record.

    python3 build_stability_study.py <ecoa_text_dir> <out_xlsx>

<ecoa_text_dir> holds the text of every eCOA_INGEST certificate (one <file name>.txt each, as dumped from RAGflow);
points.tsv (build_stability_data.py) holds the verified results of the Drive eCoA index. Nothing is read from a scan.

Two arms:
  A. CHAMBER arm - the sample sets Pureley Plant put in its stability chambers (QCSOP 018) and sent to CNP and IPH. The
     certificates name them: "стабилност месец N, 25C/60% RH" or "40C/75% RH". Their time points are the protocol's.
  B. REAL-TIME arm - every other batch with two or more external testing dates. The time points are the dates the batch
     was actually tested (release, retest, later retests); they are irregular. Age is counted from the packaging date.
A change of laboratory between two points is a change of method and equipment: it is not read as stability. Trends are
computed only inside a run of consecutive points from one laboratory."""
import csv
import glob
import os
import re
import statistics
import sys
from collections import defaultdict
from datetime import date, timedelta

from openpyxl import Workbook
from openpyxl.chart import ScatterChart, Reference, Series
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

HERE = os.path.dirname(os.path.abspath(__file__))
TODAY = date(2026, 12, 2)
D = r"(\d{2})\.(\d{2})\.(\d{4})"
LIMITS = {"Total THC": "per grade window (CoQ section 01)", "Total CBD": "≤ 1.0 %", "Total CBN": "≤ 1.0 %", "Loss on drying": "≤ 12.0 %",
          "TAMC": "≤ 1×10⁵ CFU/g", "TYMC": "≤ 1×10⁴ CFU/g"}
NGP_RELEASE = {"P050202": dict(cu="GP062501", code="NGP/QCG/SOP-024 F3", date=date(2025, 11, 28),
                               vals={"Total THC": "24.89", "Total CBD": "0.17", "Loss on drying": "8.19"})}   # CLAUDE.md §5 ruling 6: read from the page
LIMIT_NUM = {"Total CBD": 1.0, "Total CBN": 1.0, "Loss on drying": 12.0, "TAMC": 1e5, "TYMC": 1e4}


def pdate(s):
    m = re.fullmatch(D, str(s).strip()) if s else None
    return date(int(m[3]), int(m[2]), int(m[1])) if m else None


def first_date(pat, t):
    m = re.search(pat + r"\D{0,12}" + D, t)
    return date(int(m[4]), int(m[3]), int(m[2])) if m else None


def months(a, b):
    return round((b - a).days / 30.4375, 1)


def load_texts(d):
    out = {}
    for f in glob.glob(os.path.join(d, "*.txt")):
        out[os.path.basename(f)[:-4].replace("_(", " (")] = open(f, encoding="utf8").read()
    return out


def test_date(lab, text, issued):
    """The date the sample was tested, as the certificate prints it; else the best stand-in, named."""
    t = text or ""
    if lab == "CNP":
        d = first_date(r"(Дата на завршено испитување:)", t)
        return (d, "testing finished") if d else (issued, "issue date (testing date not printed)")
    if lab == "FHM":
        d = first_date(r"(Датум на анализа)", t)
        return (d, "date of analysis") if d else (issued, "issue date (analysis date not in the parsed text)")
    if lab == "IJZ":
        d = first_date(r"(Датум на завршување на тестирањата:)", t)
        return (d, "testing finished") if d else (issued, "issue date")
    if lab == "IJZ-MB":
        d = first_date(r"(Дата на прием:)", t)
        return (d, "date received (testing date not printed)") if d else (issued, "issue date")
    return issued, "issue date"


def chamber_tag(text):
    m = re.search(r"[Сс]табилност\s+месец\s+(\d+)\s*,\s*(\d+)\s*°?\s*C\s*/\s*(\d+)\s*%", text or "")
    return (int(m[1]), "%s °C / %s %% RH" % (m[2], m[3])) if m else None


LOOK = str.maketrans("АВЕКМНОРСТХУ", "ABEKMHOPCTXY")


def cnp_values(text):
    v = {}
    for ln in (text or "").splitlines():
        if not ln.startswith("|"):
            continue
        c = [x.strip() for x in ln.strip("|").split("|")]
        if len(c) < 3:
            continue
        n, r = re.sub(r"[\\*]", "", c[0]).strip(), re.sub(r"\s*%|\*|\\", "", c[2]).strip()
        for pre, key in (("Губиток", "Loss on drying"), ("Содржина на CBDA", "CBDA"), ("Содржина на CBD", "CBD"), ("Содржина на CBN", "CBN"),
                         ("Содржина на Δ9-THCA", "Δ9-THCA"), ("Содржина на Δ9-THC", "Δ9-THC"), ("Вкупно CBD", "Total CBD"), ("Вкупно Δ9-THC", "Total THC")):
            if n.startswith(pre):
                v[key] = r
                break
    return v


def micro_values(text):
    v = {}
    for ln in (text or "").splitlines():
        if not ln.startswith("|"):
            continue
        c = [x.strip().strip("*") for x in ln.strip("|").split("|")]
        if len(c) < 3:
            continue
        lab = c[0].translate(LOOK)
        k = "TAMC" if "TAMC" in lab else "TYMC" if "TYMC" in lab else "Bile-tolerant gram-neg." if "жолчка" in c[0] else "E. coli" if "coli" in lab else "Salmonella" if "Salmonella" in lab else None
        if k:
            v[k] = c[2]
    return v


def num(x):
    try:
        return float(str(x).replace(",", "."))
    except (TypeError, ValueError):
        return None


def main(text_dir, out_xlsx):
    texts = load_texts(text_dir)
    pts = list(csv.DictReader(open(os.path.join(HERE, "points.tsv"), encoding="utf8"), delimiter="\t"))
    for p in pts:
        y, m, d = p["issued"].split("-")
        p["issued_d"] = date(int(y), int(m), int(d))
        y, m, d = p["t0"].split("-")
        p["t0_d"] = date(int(y), int(m), int(d))
        txt = texts.get(p["file"], "")
        p["tested"], p["date_basis"] = test_date(p["lab"], txt, p["issued_d"])
        p["age"] = months(p["t0_d"], p["tested"])
        p["chamber"] = chamber_tag(txt)

    # ---- ARM A: chamber samples (read from the certificates themselves)
    chamber = []
    for name, txt in texts.items():
        tag = chamber_tag(txt)
        if not tag:
            continue
        lab = re.search(r"_(CNP|IJZ-MB|IJZ|FHM)_", name).group(1)
        issued = pdate(re.search(D, name.split(")_", 1)[1]).group(0))
        code = name.split(")_", 1)[1].split("_", 1)[1].rsplit("_", 1)[0]
        td, basis = test_date(lab, txt, issued)
        vals = cnp_values(txt) if lab == "CNP" else micro_values(txt)
        chamber.append(dict(batch=name.split(" ")[0], cu=re.search(r"\(([^)]+)\)", name).group(1), lab=lab, code=code, issued=issued, tested=td,
                            basis=basis, month=tag[0], cond=tag[1], vals=vals, file=name))
    batches_chamber = sorted({c["batch"] for c in chamber})

    # ---- release / retest points of every batch (arm B data, and T0 of the chamber batches)
    bybatch = defaultdict(list)
    for p in pts:
        if p["chamber"] is None:
            bybatch[p["batch"]].append(p)
    for b in batches_chamber:                       # month 0 of the chamber arm = the batch's first testing on file
        lst = sorted((p for p in bybatch[b] if p["parameter"] in ("Total THC", "Total CBD", "Total CBN", "Loss on drying")), key=lambda p: p["tested"])
        first_chamber = min(c["tested"] for c in chamber if c["batch"] == b)
        if b in NGP_RELEASE:                        # release testing by New Garden Pharma, not in the Drive index
            n = NGP_RELEASE[b]
            chamber.append(dict(batch=b, cu=n["cu"], lab="NGP", code=n["code"], issued=n["date"], tested=n["date"], basis="report date (as recorded by the desk)",
                                month=0, cond="as packaged (release testing)", vals=n["vals"], file=""))
        elif lst and lst[0]["tested"] < first_chamber:
            g = [p for p in lst if (p["tested"], p["lab"], p["doc_code"]) == (lst[0]["tested"], lst[0]["lab"], lst[0]["doc_code"])]
            vals = {{"Total THC": "Total THC", "Total CBD": "Total CBD", "Total CBN": "CBN", "Loss on drying": "Loss on drying"}[p["parameter"]]: p["raw"] for p in g}
            chamber.append(dict(batch=b, cu=lst[0]["cultivation_batch"], lab=lst[0]["lab"], code=lst[0]["doc_code"], issued=lst[0]["issued_d"], tested=lst[0]["tested"],
                                basis=lst[0]["date_basis"], month=0, cond="as packaged (release testing)", vals=vals, file=""))
    series = defaultdict(list)  # (batch, parameter) -> points sorted by test date
    for b, lst in bybatch.items():
        for p in lst:
            if p["quantitative"] == "1" and p["number"] != "":
                series[(b, p["parameter"])].append(p)
    for k in series:
        series[k].sort(key=lambda p: p["tested"])

    # ---- trends: only inside a run of one laboratory
    trends = []
    for (b, par), lst in sorted(series.items()):
        runs, cur = [], [lst[0]]
        for p in lst[1:]:
            if p["lab"] == cur[-1]["lab"]:
                cur.append(p)
            else:
                runs.append(cur)
                cur = [p]
        runs.append(cur)
        for r in runs:
            ds = sorted({p["tested"] for p in r})
            if len(ds) < 2:
                continue
            a, z = r[0], r[-1]
            av, zv = float(a["number"]), float(z["number"])
            span = max((z["tested"] - a["tested"]).days / 30.4375, 0.01)
            trends.append(dict(batch=b, parameter=par, lab=a["lab"], n=len(ds), first=a["tested"], last=z["tested"], age_first=a["age"], age_last=z["age"],
                               v0=av, v1=zv, delta=round(zv - av, 3), per_month=round((zv - av) / span, 4), span=round(span, 1)))
    # lab changes: a step, not a trend
    steps = []
    for (b, par), lst in sorted(series.items()):
        for p, q in zip(lst, lst[1:]):
            if p["lab"] != q["lab"] and p["tested"] != q["tested"]:
                steps.append(dict(batch=b, parameter=par, from_lab=p["lab"], to_lab=q["lab"], d0=p["tested"], d1=q["tested"],
                                  v0=float(p["number"]), v1=float(q["number"]), delta=round(float(q["number"]) - float(p["number"]), 3)))

    # ---- batch design
    design = []
    all_batches = sorted(bybatch)
    for b in all_batches:
        lst = bybatch[b]
        dates = sorted({p["tested"] for p in lst})
        labs = []
        for p in sorted(lst, key=lambda p: p["tested"]):
            if not labs or labs[-1] != p["lab"]:
                labs.append(p["lab"])
        t0 = lst[0]["t0_d"]
        last = dates[-1]
        arm = "A chamber + B real-time" if b in batches_chamber else ("B real-time" if len(dates) >= 2 else "single point - not evaluable")
        tr = [t for t in trends if t["batch"] == b]
        thc = [t for t in tr if t["parameter"] == "Total THC"]
        flag = []
        for t in tr:
            if t["parameter"] == "Total THC" and t["delta"] <= -2.0:
                flag.append("THC down %.2f %% (%s)" % (-t["delta"], t["lab"]))
            if t["parameter"] == "Total CBN" and t["delta"] >= 0.2:
                flag.append("CBN up %.2f %% (%s)" % (t["delta"], t["lab"]))
            if t["parameter"] in LIMIT_NUM and t["v1"] >= 0.9 * LIMIT_NUM[t["parameter"]]:
                flag.append("%s at %.0f %% of limit" % (t["parameter"], 100 * t["v1"] / LIMIT_NUM[t["parameter"]]))
        for c in chamber:
            if c["batch"] == b and c["month"] and "75" in c["cond"] and num(c["vals"].get("CBN")) and num(c["vals"].get("CBN")) > 1.0:
                flag.append("40 °C/75 %% RH month %d: CBN %s %% > 1.0 limit" % (c["month"], c["vals"]["CBN"]))
        interval = 3 if flag else 6
        nxt = last + timedelta(days=round(interval * 30.4375))
        status = "overdue" if nxt < TODAY else "due within 3 months" if nxt < TODAY + timedelta(days=92) else "scheduled"
        design.append(dict(batch=b, cu=lst[0]["cultivation_batch"], t0=t0, t0src=lst[0]["t0_source"], arm=arm, points=len(dates), first=dates[0], last=last,
                           span=months(dates[0], last), age_last=months(t0, last), labs=" → ".join(labs), flags="; ".join(flag) or "none",
                           interval=interval, next=nxt, status=status))

    # ---- summary statistics (within-laboratory changes only)
    summ = []
    for par in ("Total THC", "Total CBD", "Total CBN", "Loss on drying", "TAMC", "TYMC"):
        t = [x for x in trends if x["parameter"] == par]
        if par in ("TAMC", "TYMC"):
            vals = [x["delta"] for x in t]
            summ.append((par, len(t), len({x["batch"] for x in t}), "", statistics.median(vals) if vals else "", min(vals) if vals else "", max(vals) if vals else ""))
        else:
            vals = [x["per_month"] for x in t]
            summ.append((par, len(t), len({x["batch"] for x in t}), "%/month", round(statistics.median(vals), 3) if vals else "",
                         min(vals) if vals else "", max(vals) if vals else ""))

    grp = defaultdict(list)
    for x in steps:
        grp[(x["from_lab"], x["to_lab"], x["parameter"])].append(x["delta"])
    for (a, b2, par), vals in sorted(grp.items()):
        if len(vals) >= 3:
            summ.append(("Laboratory step %s → %s, %s" % (a, b2, par), len(vals), len(vals), "difference, not stability", round(statistics.median(vals), 3), min(vals), max(vals)))
    write_workbook(out_xlsx, chamber, batches_chamber, bybatch, design, trends, steps, summ, pts)
    print("chamber certificates:", len(chamber), "batches:", batches_chamber)
    print("batches:", len(all_batches), "evaluable (>=2 dates):", sum(1 for d in design if d["points"] >= 2))
    print("within-lab trends:", len(trends), "lab-change steps:", len(steps))
    for s in summ:
        print(s)
    print("status:", {k: sum(1 for d in design if d["status"] == k) for k in ("overdue", "due within 3 months", "scheduled")})


def sheet(wb, title, header, rows, widths=None):
    ws = wb.create_sheet(title)
    ws.append(header)
    for r in rows:
        ws.append(r)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="2B547E")
        c.alignment = Alignment(wrap_text=True, vertical="center")
    ws.freeze_panes = "A2"
    for i, h in enumerate(header, 1):
        ws.column_dimensions[get_column_letter(i)].width = (widths or {}).get(h, max(12, min(40, len(str(h)) + 4)))
    return ws


def write_workbook(path, chamber, batches_chamber, bybatch, design, trends, steps, summ, pts):
    wb = Workbook()
    wb.remove(wb.active)
    ws = wb.create_sheet("Protocol")
    text = [
        ("Purely Plant — stability study of all produced batches, built from the external certificates of analysis", True),
        ("Status: PROPOSAL for QA approval. Built 02.12.2026 from the eCoA record; no new testing is implied until QA approves the plan.", False),
        ("", False),
        ("1. Objective", True),
        ("Show how potency, degradation markers, moisture and microbial load of each produced batch change with age, using every external "
         "certificate on file as a time point, and decide when each batch should next be tested.", False),
        ("2. Two arms", True),
        ("A. Chamber arm: the sample sets placed in the stability chambers under QCSOP 018 and tested by CNP and IPH. Their certificates name the "
         "month and the condition (25 °C / 60 % RH or 40 °C / 75 % RH). Time points are the protocol's own: months 3, 6, 9, 12.", False),
        ("B. Real-time arm: every other batch with two or more external testing dates. Time points are NOT conventional: they are the dates the "
         "batch was actually tested (release, retest, later retests). Age is counted from the packaging date (batch_dates_2026-09-10.csv); where "
         "the workbook has none, from the first certificate.", False),
        ("3. Parameters", True),
        ("Stability-indicating (trended): total THC, total CBD, total CBN, loss on drying, TAMC, TYMC. Reported where tested, not trended: "
         "Salmonella, E. coli, bile-tolerant gram-negatives, aflatoxins, ochratoxin A, heavy metals, pesticides (a result of ND or below the limit "
         "at every point shows no change). CNP's chamber certificates also give CBDA, CBD, CBN, Δ9-THC and Δ9-THCA, which show the conversion "
         "of the acids into THC and the rise of CBN.", False),
        ("4. Time zero, time points and method changes", True),
        ("T0 = packaging date. A time point = the date the sample was tested as the certificate prints it (CNP: testing finished; Farmahem: date "
         "of analysis; IPH chemistry: testing finished; IPH microbiology: date received, as no testing date is printed); where the certificate "
         "prints none, its issue date, and the Data sheet says so. A change of laboratory between two points is a change of method and "
         "equipment: it is listed on Lab_steps and never read as stability. Trends use only a run of consecutive points from one laboratory.", False),
        ("5. Acceptance criteria (from the CoQ)", True),
        ("Total CBD ≤ 1.0 %; total CBN ≤ 1.0 %; loss on drying ≤ 12.0 %; TAMC ≤ 1×10⁵ CFU/g; TYMC ≤ 1×10⁴ CFU/g; Salmonella and E. coli absent; "
         "total THC inside the grade window the CoQ prints.", False),
        ("6. Evaluation rule (adopted, for QA to confirm)", True),
        ("A batch is flagged when, inside one laboratory, total THC falls by 2.0 % points or more, total CBN rises by 0.2 % points or more, or any "
         "parameter reaches 90 % of its limit. This is a screening threshold, not a shelf-life claim; no shelf life is assigned here.", False),
        ("7. Next time point (adaptive, not fixed)", True),
        ("Next test = last test + 6 months; + 3 months for a flagged batch. Status on 02.12.2026: overdue / due within 3 months / scheduled "
         "(sheet Batch_design). The interval is a proposal and can be set per batch.", False),
        ("8. What is not in the record", True),
        ("The chamber protocol itself (sample plan, pull dates) is not among the documents read here. Storage conditions of the real-time arm "
         "are not recorded on the certificates; the batches were held as packaged (triplex ALU bag) and the facility's conditions should be added "
         "by QA. Certificates give no testing date for IPH microbiology.", False)]
    for t, b in text:
        ws.append([t])
        if b:
            ws.cell(ws.max_row, 1).font = Font(bold=True, size=12 if t.startswith("Purely") else 11)
        ws.cell(ws.max_row, 1).alignment = Alignment(wrap_text=True, vertical="top")
    ws.column_dimensions["A"].width = 130

    sheet(wb, "Summary", ["Parameter", "Within-lab runs", "Batches", "Unit", "Median change per month (or total change)", "Smallest", "Largest"],
          [list(s) for s in summ], {"Median change per month (or total change)": 22})

    sheet(wb, "Batch_design", ["Batch (P lot or cultivation)", "Cultivation batch", "T0 (packaging)", "T0 source", "Arm", "Testing dates (n)", "First test",
                               "Last test", "Span (months)", "Age at last test (months)", "Laboratories in order", "Flags", "Next interval (months)",
                               "Next test (proposed)", "Status 02.12.2026"],
          [[d["batch"], d["cu"], d["t0"], d["t0src"], d["arm"], d["points"], d["first"], d["last"], d["span"], d["age_last"], d["labs"], d["flags"],
            d["interval"], d["next"], d["status"]] for d in design],
          {"Laboratories in order": 28, "Flags": 40, "Arm": 24, "T0 source": 30})

    rows = []
    for c in sorted(chamber, key=lambda c: (c["batch"], c["month"], c["cond"], c["lab"])):
        v = c["vals"]
        rows.append([c["batch"], c["cu"], c["month"], c["cond"], c["lab"], c["code"], c["tested"], c["basis"], c["issued"],
                     v.get("Loss on drying", ""), v.get("CBDA", ""), v.get("CBD", ""), v.get("CBN", ""), v.get("Δ9-THC", ""), v.get("Δ9-THCA", ""),
                     v.get("Total CBD", ""), v.get("Total THC", ""), v.get("TAMC", ""), v.get("TYMC", ""), v.get("Bile-tolerant gram-neg.", ""),
                     v.get("E. coli", ""), v.get("Salmonella", "")])
    wsC = sheet(wb, "Chamber_arm", ["Batch", "Cultivation batch", "Month", "Condition", "Lab", "Certificate", "Tested", "Date basis", "Issued", "LOD %",
                                    "CBDA %", "CBD %", "CBN %", "Δ9-THC %", "Δ9-THCA %", "Total CBD %", "Total THC %", "TAMC", "TYMC", "Bile-tolerant", "E. coli",
                                    "Salmonella"], rows, {"Date basis": 26})
    # chart: total THC vs month by batch/condition (CNP rows)
    ch = ScatterChart()
    ch.title = "Chamber arm: total THC (%) by stability month"
    ch.x_axis.title = "Stability month"
    ch.y_axis.title = "Total THC %"
    ch.style = 13
    idx = defaultdict(list)
    for i, r in enumerate(rows, 2):
        if r[16] != "" and num(r[16]) is not None:
            idx[(r[0], r[3])].append(i)
    for (b, cond), rws in sorted(idx.items()):
        # helper block to the right so each series is contiguous
        base = wsC.max_column + 1
        start = wsC.max_row + 3
        pass
    # contiguous helper table
    hr = wsC.max_row + 3
    wsC.cell(hr, 1, "Chart data (month, total THC %)")
    col = 1
    for (b, cond), rws in sorted(idx.items()):
        wsC.cell(hr + 1, col, "%s %s" % (b, cond))
        r0 = hr + 2
        for j, i in enumerate(sorted(rws, key=lambda i: wsC.cell(i, 3).value)):
            wsC.cell(r0 + j, col, wsC.cell(i, 3).value)
            wsC.cell(r0 + j, col + 1, num(wsC.cell(i, 17).value))
        xs = Reference(wsC, min_col=col, min_row=r0, max_row=r0 + len(rws) - 1)
        ys = Reference(wsC, min_col=col + 1, min_row=r0, max_row=r0 + len(rws) - 1)
        s = Series(ys, xs, title="%s %s" % (b, cond))
        s.marker.symbol = "circle"
        ch.series.append(s)
        col += 3
    ch.height, ch.width = 9, 18
    wsC.add_chart(ch, "X3")

    sheet(wb, "Time_points", ["Batch", "Test date", "Age (months)", "Laboratory", "Certificate", "Date basis", "Parameters (result)"],
          tp_rows(bybatch), {"Parameters (result)": 90, "Date basis": 34})
    sheet(wb, "Trends_within_lab", ["Batch", "Parameter", "Laboratory", "Points", "First test", "Last test", "Age first (mo)", "Age last (mo)", "First value",
                                    "Last value", "Change", "Change per month", "Span (mo)"],
          [[t["batch"], t["parameter"], t["lab"], t["n"], t["first"], t["last"], t["age_first"], t["age_last"], t["v0"], t["v1"], t["delta"], t["per_month"], t["span"]]
           for t in trends])
    sheet(wb, "Lab_steps", ["Batch", "Parameter", "From lab", "To lab", "Date 1", "Date 2", "Value 1", "Value 2", "Difference (not stability)"],
          [[s["batch"], s["parameter"], s["from_lab"], s["to_lab"], s["d0"], s["d1"], s["v0"], s["v1"], s["delta"]] for s in steps])
    cols = ["batch", "cultivation_batch", "t0", "lab", "doc_code", "issued", "tested", "date_basis", "age", "parameter", "unit", "raw", "number", "censored"]
    sheet(wb, "Data", ["Batch", "Cultivation batch", "T0", "Lab", "Certificate", "Issued", "Tested", "Date basis", "Age (mo)", "Parameter", "Unit", "As reported",
                       "Number", "Censored"],
          [[p["batch"], p["cultivation_batch"], p["t0_d"], p["lab"], p["doc_code"], p["issued_d"], p["tested"], p["date_basis"], p["age"], p["parameter"],
            p["unit"], p["raw"], p["number"], p["censored"]] for p in sorted(pts, key=lambda p: (p["batch"], p["tested"], p["parameter"])) if p["chamber"] is None],
          {"Date basis": 34})
    wb.save(path)


def tp_rows(bybatch):
    out = []
    for b, lst in sorted(bybatch.items()):
        groups = defaultdict(list)
        for p in lst:
            groups[(p["tested"], p["lab"], p["doc_code"])].append(p)
        for (td, lab, code), g in sorted(groups.items()):
            g0 = g[0]
            out.append([b, td, g0["age"], lab, code, g0["date_basis"], "; ".join("%s %s" % (p["parameter"], p["raw"]) for p in g if p["quantitative"] == "1")])
    return out


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
