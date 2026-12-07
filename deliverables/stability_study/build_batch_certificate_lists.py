#!/usr/bin/env python3
"""List every external certificate of analysis on file for chosen batches, with ALL parameter results and the gap in days
between the first test and the retest of each parameter group.

    python3 build_batch_certificate_lists.py <ecoa_text_dir> <out_xlsx> P050212 P050222 ...

WHY THIS EXISTS
  The Head of QC asked (02.12.2026) for "all ever tested external certificates of analysis" for six batches, "the time
  difference in days between the corresponding parameter tested", then "all parameter results ... and certificate doc.
  Codes", and on 04.12.2026 the same for CLE072501 (P050282) and MB0824_05 (P050112). Those answers were first made with
  inline scripts; this file is the same logic made repeatable so the next batch list costs one command.

INPUTS (nothing is read from a scanned certificate; no vision tokens are spent)
  points.tsv        one row per certificate result, from build_stability_data.py (the Drive eCoA_DATABASE index:
                    sheets INDEX and METADATA_RESULTS = the verified reading of the certificates). 17 parameters only:
                    total THC/CBD/CBN, loss on drying, TAMC, TYMC, bile-tolerant Gram-negatives, E. coli, Salmonella,
                    total aflatoxins, B1, ochratoxin A, Pb, Cd, As, Hg, and ONE summary line for pesticides.
  <ecoa_text_dir>   the text of every eCOA_INGEST certificate (one .txt per PDF, named
                    <P lot>_(<cultivation batch>)_<LAB>_<doc code>_<issue date>.pdf.txt). Used ONLY to read the date each
                    certificate prints for the testing, via build_stability_study.test_date().

TEST DATE (what 'tested' means in the output)
  CNP     "Дата на завршено испитување" (testing finished). If absent the issue date is used and the row says so
          (PPK25367 of P050252 prints none).
  FHM     "Датум на анализа" (date of analysis).
  IJZ     "Датум на завршување на тестирањата" (testing finished).
  IJZ-MB  "Дата на прием" = date the sample was RECEIVED; the microbiology certificate prints no testing date.
  The microbiology day-gaps are therefore received-to-received, not tested-to-tested.

GAP RULES (which two certificates are 'corresponding')
  Potency  : CNP release certificate (PPK...)      -> Farmahem '-K-' retest     (THC / CBD / CBN)
  Aflatoxin: IPH chemistry certificate (NNNN-YYYY) -> Farmahem '-M-' retest     (total aflatoxins only; B1 and OTA
             first appear on the retest, so there is no first test to compare - CLAUDE.md s5 ruling 3)
  Micro    : IPH-MB first certificate               -> IPH-MB retest certificate
  Loss on drying, Pb/Cd/As/Hg and pesticides were tested once, so they have no gap.
  A change of laboratory is a change of method and equipment (CLAUDE.md / stability protocol): the potency and
  aflatoxin gaps are intervals between TWO DIFFERENT METHODS, not a stability interval. The sheet says so in a column.

OUTPUT  sheet 'All results' (batch, cultivation batch, lab, doc code, test date, issued, parameter, result, unit, basis of
        the test date) and sheet 'Test gaps' (batch, group, first test, retest, days, same laboratory? yes/no).
"""
import csv
import glob
import os
import re
import sys
from datetime import date

from openpyxl import Workbook

import build_stability_study as bss   # test_date(): the per-laboratory rule above

HERE = os.path.dirname(os.path.abspath(__file__))


def dmy(d):
    """date or already-formatted string -> dd.mm.yyyy"""
    return d if isinstance(d, str) else d.strftime("%d.%m.%Y")


def parse(dmy_s):
    d, m, y = (int(x) for x in dmy_s.split("."))
    return date(y, m, d)


def norm_code(c):
    """Fold Cyrillic look-alikes so a certificate code in the index matches the one in a file name."""
    return re.sub(r"[^0-9A-Za-z]", "", c.replace("К", "K").replace("М", "M").replace("ППК", "PPK")).lower()


def main(text_dir, out_xlsx, batches):
    pts = list(csv.DictReader(open(os.path.join(HERE, "points.tsv"), encoding="utf8"), delimiter="\t"))
    # 1) test date of every certificate of the chosen batches, read from the certificate text
    tested, certs = {}, {b: [] for b in batches}
    for b in batches:
        for f in sorted(glob.glob(os.path.join(text_dir, b + "_*"))):
            n = os.path.basename(f)[:-8]                                  # strip '.pdf.txt'
            m = re.match(r"(.+?)_(CNP|FHM|IJZ-MB|IJZ)_(.+)_(\d{2}\.\d{2}\.\d{4})$", n)
            if not m:
                continue
            _, lab, code, issued = m.groups()
            d, basis = bss.test_date(lab, open(f, encoding="utf8").read(), issued)
            tested[(b, norm_code(code), issued)] = (dmy(d), basis)
            certs[b].append((lab, code, dmy(d), issued))
    # 2) every result of those batches, joined to its certificate's test date
    iss = lambda s: s[8:] + "." + s[5:7] + "." + s[:4]                      # 2026-09-11 -> 11.09.2026
    rows = []
    for x in pts:
        if x["batch"] in batches:
            d, basis = tested.get((x["batch"], norm_code(x["doc_code"]), iss(x["issued"])), ("?", "certificate text not found"))
            rows.append([x["batch"], x["cultivation_batch"], x["lab"], x["doc_code"], d, iss(x["issued"]),
                         x["parameter"], x["raw"], x["unit"], basis])
    rows.sort(key=lambda r: (r[0], parse(r[4]) if r[4] != "?" else date.min, r[3]))
    # 3) gaps between corresponding tests
    gaps = [["batch", "parameter group", "first test (lab, code)", "first date", "retest (lab, code)", "retest date", "days", "same laboratory?"]]
    for b in batches:
        c = certs[b]
        pick = lambda lab, pred: sorted((x for x in c if x[0] == lab and pred(x[1])), key=lambda x: parse(x[2]))
        cnp, ijz = pick("CNP", lambda s: True), pick("IJZ", lambda s: True)
        fk, fm = pick("FHM", lambda s: "-K-" in s.upper().replace("К", "K")), pick("FHM", lambda s: "-M-" in s.upper().replace("М", "M"))
        mb = pick("IJZ-MB", lambda s: True)
        for name, a, z in (("Total THC / CBD / CBN", cnp[:1], fk[-1:]), ("Total aflatoxins", ijz[:1], fm[-1:]),
                           ("Microbiology panel (date received)", mb[:1], mb[-1:] if len(mb) > 1 else [])):
            if a and z:
                gaps.append([b, name, f"{a[0][0]} {a[0][1]}", a[0][2], f"{z[0][0]} {z[0][1]}", z[0][2],
                             (parse(z[0][2]) - parse(a[0][2])).days, "yes" if a[0][0] == z[0][0] else "NO - method change"])
            else:
                gaps.append([b, name, f"{a[0][0]} {a[0][1]}" if a else "-", a[0][2] if a else "-", "no retest on file", "", "", ""])
    wb = Workbook()
    ws = wb.active
    ws.title = "All results"
    ws.append(["batch", "cultivation batch", "lab", "doc code", "test date", "issued", "parameter", "result", "unit", "test-date basis"])
    for r in rows:
        ws.append(r)
    for col, w in zip("ABCDEFGHIJ", (10, 16, 9, 16, 11, 11, 24, 22, 8, 40)):
        ws.column_dimensions[col].width = w
    g = wb.create_sheet("Test gaps")
    for r in gaps:
        g.append(r)
    wb.save(out_xlsx)
    print(len(rows), "results;", sum(len(v) for v in certs.values()), "certificates;", len(gaps) - 1, "gap rows ->", out_xlsx)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
