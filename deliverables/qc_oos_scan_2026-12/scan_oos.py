#!/usr/bin/env python3
"""OOS scan: every analysis result on record held against the product specification (QCSP 001, in use since 06.06.2026).

Sources
  * eCoA database index on Drive (_eCoA_DATABASE_INDEX.xlsx): INDEX (lot, laboratory, certificate, date of issue) and
    METADATA_RESULTS (every reported result).
  * The certificate register (letta-stack deliverables/qc_gap_analysis/coq_artifact_data.json): each CoQ's rows
    (result, certificate, date) — they add results the index lacks — and each lot's potency grade window.
Criteria (QCSP 001 sheets; microbiology maxima per QCSP001_v02, #233): THC within the lot's grade window; total CBD and
CBN ≤ 1.0 %; loss on drying ≤ 12.0 %; TAMC ≤ 500 000 CFU/g; TYMC ≤ 50 000 CFU/g; bile-tolerant gram-negative bacteria
≤ 10⁴ CFU/g; E. coli absent/1 g; Salmonella absent/25 g; total aflatoxins ≤ 4, B1 ≤ 2, OTA ≤ 20 µg/kg; Pb ≤ 0.5,
Cd ≤ 0.3, As ≤ 0.2, Hg ≤ 0.1 mg/kg; pesticides ≤ LOQ; identification and foreign matter conform.
Cut-off (QC Department Manager, 10.12.2026): a result tested before 06.06.2026, when the SOP and specifications were
approved and put in use, is not OOS even where it falls outside today's limits. The certificate's date of issue is the
date used; a result issued on or after 06.06.2026 counts.
"""
import collections, csv, datetime as D, json, re, sys
import openpyxl

INDEX, REG, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
CUT = D.datetime(2026, 6, 6)
SUP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")


def dt(v):
    if isinstance(v, D.datetime):
        return v
    m = re.search(r"(\d{2})\.(\d{2})\.(\d{4})", str(v or ""))
    return D.datetime(int(m[3]), int(m[2]), int(m[1])) if m else None


def num(s):
    """Upper value a printed result stands for, or None. '< 10' -> 10 (bound), '10³–10⁴' / '< 10⁴ and > 10³' -> 10⁴."""
    t = str(s or "").replace(" ", " ").replace(",", ".").translate(SUP)
    if re.search(r"(?i)\b(nd|n\.d\.|absent|odsut|отсут|conform|одговара|blq|loq)\b", t) and not re.search(r"\d", t.split("—")[0]):
        return None
    vals = []
    for m in re.finditer(r"(\d+(?:\.\d+)?)\s*[x×]\s*10\s*\^?\s*(-?\d+)|10\s*\^?\s*(-?\d+)(?![\d.])|(\d+(?:\.\d+)?)", t):
        if m.group(1):
            vals.append(float(m.group(1)) * 10 ** int(m.group(2)))
        elif m.group(3) and t[max(0, m.start() - 1)] in " <>–-" or (m.group(3) and m.start() == 0):
            vals.append(10 ** int(m.group(3)))
        elif m.group(4):
            vals.append(float(m.group(4)))
    return max(vals) if vals else None


def family(p):
    p = p.lower()
    if re.search(r"(?i)content of|thca|\bthc\b(?!.*total)", p) and "total" not in p and "assay" not in p:
        return None
    for k, f in (("thc", "THC"), ("cbd", "CBD"), ("cbn", "CBN"), ("loss on", "LOD"), ("tamc", "TAMC"),
                 ("aerobic", "TAMC"), ("tymc", "TYMC"), ("yeast", "TYMC"), ("bile", "BTGN"), ("gram", "BTGN"),
                 ("coli", "ECOLI"), ("salmonella", "SALM"), ("aeruginosa", "PSAE"), ("aureus", "SAUR"),
                 ("b₁", "B1"), ("b1", "B1"), ("ochratox", "OTA"), ("aflatox", "AFLA"), ("lead", "PB"), ("олово", "PB"),
                 ("cadm", "CD"), ("кадм", "CD"), ("arsen", "AS"), ("арсен", "AS"), ("mercur", "HG"), ("жива", "HG"),
                 ("pestic", "PEST"), ("foreign", "FM"), ("identif", "ID")):
        if k in p:
            return f
    return None


LIMIT = {"CBD": 1.0, "CBN": 1.0, "LOD": 12.0, "TAMC": 500000, "TYMC": 50000, "BTGN": 10 ** 4, "AFLA": 4, "B1": 2,
         "OTA": 20, "PB": 0.5, "CD": 0.3, "AS": 0.2, "HG": 0.1}
CRIT = {"CBD": "≤ 1.0 %", "CBN": "≤ 1.0 %", "LOD": "≤ 12.0 %", "TAMC": "≤ 10⁵ (max 500 000) CFU/g",
        "TYMC": "≤ 10⁴ (max 50 000) CFU/g", "BTGN": "≤ 10⁴ CFU/g", "AFLA": "≤ 4 µg/kg", "B1": "≤ 2 µg/kg",
        "OTA": "≤ 20 µg/kg", "PB": "≤ 0.5 mg/kg", "CD": "≤ 0.3 mg/kg", "AS": "≤ 0.2 mg/kg", "HG": "≤ 0.1 mg/kg",
        "ECOLI": "absent / 1 g", "SALM": "absent / 25 g", "PSAE": "absent / 1 g", "SAUR": "absent / 1 g",
        "PEST": "≤ LOQ", "FM": "conforms", "ID": "conforms"}


def verdict(fam, res, window):
    r = str(res or "")
    if fam in ("ECOLI", "SALM", "PSAE", "SAUR"):
        return ("OOS", "detected") if re.search(r"(?i)detect|present|присут|најден", r) and not re.search(r"(?i)not detect", r) else ("in spec", "")
    if fam in ("FM", "ID"):
        return ("OOS", "does not conform") if re.search(r"(?i)не одговара|not conform|does not", r) else ("in spec", "")
    if fam == "PEST":
        return ("OOS", "residue above LOQ") if re.search(r"(?i)detect|> ?0[.,]01", r) and not re.search(r"(?i)not detect|< ?0", r) else ("in spec", "")
    if fam == "THC":
        x = num(r)
        if x is None or not window:
            return ("no criterion" if not window else "unreadable", "")
        lo, hi = window
        return ("OOS", "below window %.2f–%.2f" % window) if x < lo else (("OOS", "above window %.2f–%.2f" % window) if x > hi else ("in spec", ""))
    if fam in LIMIT:
        if re.search(r"^\s*<", r) and fam not in ("BTGN",):
            return ("in spec", "")
        x = num(r)
        if x is None:
            return ("in spec", "") if re.search(r"(?i)nd|blq|loq|absent|не е детект", r) else ("unreadable", "")
        if fam == "BTGN" and re.search(r"^\s*<", r):     # '< 10⁴ and > 10³' is within ≤ 10⁴
            return ("in spec", "")
        return ("OOS", "> limit") if x > LIMIT[fam] else ("in spec", "")
    return ("not assessed", "")


# ------------------------------------------------------------------ the register: lot windows and CoQ rows
norm = lambda s: re.sub(r"[^0-9A-Z]", "", str(s).upper().replace("ППК", "PPK").replace("К", "K").replace("М", "M"))
reg = json.load(open(REG, encoding="utf-8"))
window, cert_window, row_results = {}, {}, []
for c in reg["coqs"]:
    if c.get("withdrawn"):
        continue
    lot = c.get("pp") or c.get("cb")
    r4 = next((r for r in c["rows"] if r["no"] == "4"), {})
    m = re.search(r"(\d+[.,]\d+)\s*[–-]\s*(\d+[.,]\d+)\s*%", r4.get("crit", ""))
    if m:
        w = (float(m[1].replace(",", ".")), float(m[2].replace(",", ".")))
        for k in filter(None, (c.get("pp"), c.get("cb"))):
            window.setdefault(k, (w, c.get("spec"), c.get("regcode")))
        if r4.get("doc"):   # the window of the CoQ that cites this potency certificate (ruling 7: graded on its own result)
            cert_window[norm(r4["doc"])] = (w, c.get("spec"), c.get("regcode"))
    for r in c["rows"]:
        doc = str(r.get("doc") or "")
        if doc in ("", "—") or doc.startswith("iCoA") or not r.get("dd"):
            continue
        row_results.append(dict(p_lot=c.get("pp") or "", batch=c.get("cb") or "", cert=doc, date=r["dd"],
                                lab=r.get("lab", ""), param=r["no"], res=r.get("res", ""), src="register " + c["regcode"]))

NO2FAM = {"3": "ID", "4": "THC", "5": "CBD", "6": "CBN", "7": "FM", "8": "LOD", "9.1": "TAMC", "9.2": "TYMC",
          "9.3": "BTGN", "9.4": "SALM", "9.5": "ECOLI", "9.6": "PSAE", "9.7": "SAUR", "10.1": "B1", "10.2": "AFLA",
          "10.3": "OTA", "11.1": "PB", "11.2": "CD", "11.3": "AS", "11.4": "HG", "12": "PEST"}

# ------------------------------------------------------------------ the eCoA index
wb = openpyxl.load_workbook(INDEX, read_only=True)
ix = list(wb["INDEX"].iter_rows(values_only=True))
h = ix[0]
I = {r[h.index("Filename")]: r for r in ix[1:] if r and r[0] is not None}
rows = []
for f, code, p, res, *_ in list(wb["METADATA_RESULTS"].iter_rows(values_only=True))[1:]:
    x = I.get(f)
    if not x:
        continue
    rows.append(dict(p_lot=str(x[h.index("P Batch")] or ""), batch=str(x[h.index("CU Batch")] or ""),
                     cert=str(x[h.index("eCoA doc. code")] or code), date=x[h.index("Date of issuing")],
                     lab=str(x[h.index("Lab")] or ""), param=p, fam=family(p), res=str(res), src="eCoA index " + f))
for r in row_results:
    r["fam"] = NO2FAM.get(r["param"])
    rows.append(r)

seen, out = set(), []
for r in rows:
    if not r["fam"] or r["fam"] not in CRIT and r["fam"] != "THC":
        continue
    d = dt(r["date"])
    key = (norm(r["cert"]), r["fam"], norm(r["p_lot"] or r["batch"]))
    if key in seen:
        continue
    seen.add(key)
    w = cert_window.get(norm(r["cert"])) or window.get(r["p_lot"]) or window.get(r["batch"]) or (None, None, None)
    v, why = verdict(r["fam"], r["res"], w[0])
    after = bool(d and d >= CUT)
    status = v
    if v == "OOS" and not after:
        status = "outside today's limit — tested before 06.06.2026, not OOS"
    out.append(dict(status=status, why=why, p_lot=r["p_lot"], batch=r["batch"], parameter=r["fam"], result=r["res"],
                    criterion=("%.2f – %.2f %% (%s)" % (w[0][0], w[0][1], w[1]) if r["fam"] == "THC" and w[0] else CRIT.get(r["fam"], "—")),
                    certificate=r["cert"], laboratory=r["lab"], date=d.strftime("%d.%m.%Y") if d else str(r["date"] or "—"),
                    source=r["src"]))

out.sort(key=lambda o: (o["status"] != "OOS", o["status"], o["p_lot"], o["date"]))
with open(OUT, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0]), delimiter="\t")
    w.writeheader()
    w.writerows(out)
print("results assessed:", len(out), collections.Counter(o["status"] for o in out))
for o in out:
    if o["status"] == "OOS" or o["status"].startswith("outside") or o["status"] in ("unreadable", "no criterion"):
        print(" | ".join([o["status"][:28], o["p_lot"], o["batch"], o["parameter"], o["result"][:40], o["criterion"][:40], o["certificate"], o["date"], o["why"]]))
