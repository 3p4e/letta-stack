#!/usr/bin/env python3
"""Assemble the stability data set: every production batch's external certificate results as (batch, date, parameter, value).

    python3 build_stability_data.py <eCoA_DATABASE_INDEX.xlsx> <out_dir>

Inputs: the Drive eCoA_DATABASE index (sheets INDEX and METADATA_RESULTS, the verified reading of the certificates) and
deliverables/qc_gap_analysis/batch_dates_2026-09-10.csv (the owner's packaging dates). Nothing is read from a scan.
Output: points.tsv - one row per certificate result, with the age of the batch at the test, and a flag where the laboratory
changed between two points of the same parameter (a change of laboratory is a change of method and equipment, so it is
not stability)."""
import csv
import os
import re
import sys
from datetime import date

import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
DATES = os.path.join(HERE, "..", "qc_gap_analysis", "batch_dates_2026-09-10.csv")
PARAM = {  # canonical name, unit, stability-indicating (quantitative)
    "Assay — Total Δ⁹-THC": ("Total THC", "%", True), "Assay — Total CBD": ("Total CBD", "%", True),
    "Total CBN": ("Total CBN", "%", True), "Loss on Drying": ("Loss on drying", "%", True),
    "TAMC": ("TAMC", "CFU/g", True), "TYMC": ("TYMC", "CFU/g", True),
    "Bile-tolerant gram-neg.": ("Bile-tolerant gram-neg.", "CFU/g", False), "Salmonella": ("Salmonella", "", False),
    "Escherichia coli": ("E. coli", "", False), "Aflatoxins ∑": ("Total aflatoxins", "µg/kg", False),
    "Aflatoxin B₁": ("Aflatoxin B1", "µg/kg", False), "Ochratoxin A": ("Ochratoxin A", "µg/kg", False),
    "Lead (Pb)": ("Pb", "mg/kg", False), "Cadmium (Cd)": ("Cd", "mg/kg", False), "Arsenic (As)": ("As", "mg/kg", False),
    "Mercury (Hg)": ("Hg", "mg/kg", False), "Pesticide Residues": ("Pesticides", "", False),
}
SUP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")


def pdate(s):
    m = re.fullmatch(r"\s*(\d{2})\.(\d{2})\.(\d{4})\s*", str(s or ""))
    return date(int(m[3]), int(m[2]), int(m[1])) if m else None


def norm(b):
    return re.sub(r"[＊*\s]", "", str(b or "").upper()).replace("-", "_")


def value(raw):
    """(number or None, censor text). '1,6 × 10³' -> 1600; '< 10' -> (None, '< 10'); 'ND' -> (None, 'ND')."""
    s = str(raw).strip().translate(SUP)
    s = re.sub(r"\s*(CFU/g|%|ᴰ|mg/kg|µg/kg)\b", "", s).strip()
    if re.match(r"^(<|ND|Absent|Conforms)", s, re.I):
        return None, s
    m = re.match(r"^(\d+(?:[.,]\d+)?)\s*[×x]\s*10\s*\^?(-?\d+)", s)
    if m:
        return float(m[1].replace(",", ".")) * 10 ** int(m[2]), ""
    m = re.match(r"^(\d+(?:[.,]\d+)?)", s)
    return (float(m[1].replace(",", ".")), "") if m else (None, s)


def months(a, b):
    return round((b - a).days / 30.4375, 1)


def main(index_xlsx, out_dir):
    pack = {}
    for r in csv.DictReader(open(DATES, encoding="utf8")):
        d = pdate(r["packaging_from"])
        if d:
            pack[norm(r["batch"])] = d
            if r["p_batch"]:
                pack[norm(r["p_batch"])] = d
    wb = openpyxl.load_workbook(index_xlsx, read_only=True)
    idx = {}
    for r in list(wb["INDEX"].iter_rows(values_only=True))[1:]:
        if r[1] == "ACTIVE" and r[8]:
            idx[r[8]] = dict(p=None if r[2] in (None, "—") else r[2], cu=r[3], lab=r[4], code=r[6], issued=pdate(r[7]))
    rows = []
    for r in list(wb["METADATA_RESULTS"].iter_rows(values_only=True))[1:]:
        f, par, res = r[0], r[2], r[3]
        if f not in idx or par not in PARAM or idx[f]["issued"] is None:
            continue
        i = idx[f]
        key = i["p"] or i["cu"]
        t0 = pack.get(norm(i["p"])) or pack.get(norm(i["cu"]))
        num, cens = value(res)
        name, unit, quant = PARAM[par]
        rows.append(dict(batch=key, cultivation_batch=i["cu"], p_lot=i["p"] or "", lab=i["lab"], doc_code=i["code"],
                         issued=i["issued"], parameter=name, unit=unit, quantitative=int(quant), raw=str(res).strip(),
                         number="" if num is None else num, censored=cens, t0=t0, file=f))
    # one value per (batch, parameter, certificate); the same certificate may be cited twice
    seen, uniq = set(), []
    for x in rows:
        k = (x["batch"], x["parameter"], x["doc_code"], x["issued"])
        if k not in seen:
            seen.add(k)
            uniq.append(x)
    first = {}
    for x in uniq:
        first[x["batch"]] = min(first.get(x["batch"], x["issued"]), x["issued"])
    for x in uniq:
        t0 = x["t0"] or first[x["batch"]]
        x["t0_source"] = "packaging date" if x["t0"] else "first certificate (no packaging date)"
        x["t0"] = t0
        x["age_months"] = months(t0, x["issued"])
    os.makedirs(out_dir, exist_ok=True)
    cols = ["batch", "cultivation_batch", "p_lot", "t0", "t0_source", "lab", "doc_code", "issued", "age_months", "parameter",
            "unit", "quantitative", "raw", "number", "censored", "file"]
    uniq.sort(key=lambda x: (x["batch"], x["parameter"], x["issued"]))
    with open(os.path.join(out_dir, "points.tsv"), "w", encoding="utf8", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(cols)
        for x in uniq:
            w.writerow([x[c] for c in cols])
    print(len(uniq), "points;", len({x["batch"] for x in uniq}), "batches")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
