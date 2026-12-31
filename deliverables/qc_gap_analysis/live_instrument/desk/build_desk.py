#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the CoX Quality Desk page from the record.

    python3 deliverables/qc_gap_analysis/live_instrument/desk/build_desk.py                  # build
    python3 .../build_desk.py --check                                                        # CI: is the page current?
    python3 .../build_desk.py --overlay-from live.html                                       # keep the live desk log

Every number, date and result on the page is derived here from the committed record; the page holds no
figure of its own. Order of authority (CLAUDE.md section 1): the approved scan, then the register.

  coq_artifact_data.json                    the register: codes, dates, results
  tracker/SCAN_INDEX_2026-09-25.tsv         the 46 approved scans
  tracker/COQ_SCAN_RESULTS_2026-12-31.tsv   what ten of those scans print where the register differs
  tracker/SIGNED_T3_2026-10-16.json         the signed Tranche 3 certificates
  tranche_assignment_2026-09-18.csv         tranche per lot
  tracker/ISSUANCE_ORDER_CHECK_*.tsv        numbers out of date order (newest)
  ../qc_oos_scan_2026-12/OOS_SCAN_all...    the certificate list of the eCoA database index
  specs/QCSP_001_ImB/INDEX.json             the specification sheets

The page carries the fingerprint of these files. --check rebuilds and compares, so the page cannot
fall behind the register without CI saying so. Certificates are not generated here: they come from the
controlled builders and are signed on paper.
"""
import argparse
import base64
import csv
import glob
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAP = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(GAP, "qc_quality_desk_live.html")
OOS = os.path.join(os.path.dirname(GAP), "qc_oos_scan_2026-12", "OOS_SCAN_all_results_2026-12-10.tsv")
p = lambda *a: os.path.join(GAP, *a)

# -163 was signed again after ruling #234 (scan 20261028131459; CoQ issuing register of 09.11.2026)
RESIGNED = {"CoQ-PP_26-163": "28.10.2026"}
# spellings under which the tranche file files a lot the register names otherwise
ALIAS = {"CJ0525012": "CJ052501_02", "BSS102401": "BSS1024_01_1", "GRC1025011": "GRC102501",
         "GRC1025012": "GRC102501", "JD01260301": "JD012603", "JD01260302": "JD012603",
         "JD01260302V": "JD012603"}
# maximum acceptable counts: Head of QC, 22.10.2026 (#233), QCSP001_v02, Ph. Eur. 5.1.8 category C
MAXCOUNT = {"9.1": 500000, "9.2": 50000}
LIMIT = {"5": 1.0, "6": 1.0, "8": 12.0, "9.1": 5e5, "9.2": 5e4, "9.3": 1e4, "10.1": 2, "10.2": 4,
         "10.3": 20, "11.1": .5, "11.2": .3, "11.3": .2, "11.4": .1}
# the grade window the Head of QC ruled -050 is printed against although its result lies below it
RULED_OUTSIDE = {"CoQ-PP_26-050"}
LABS = [("IPH", ("IPH", "IJZ")), ("Farmahem", ("FARMAHEM", "FHM")), ("CNP", ("UKIM", "CNP")),
        ("Phytosanitary", ("STATE PHYTO", "DFL")), ("Purely Plant", ("PURELY", "PP"))]
OOS_PARAM = {"THC": "Total THC", "CBD": "Total CBD", "CBN": "Total CBN", "LOD": "Loss on drying",
             "TAMC": "TAMC", "TYMC": "TYMC", "BTGN": "Bile-tolerant GNB", "SALM": "Salmonella",
             "ECOLI": "E. coli", "AFLA": "Aflatoxins Σ", "B1": "Aflatoxin B1", "OTA": "Ochratoxin A",
             "PB": "Lead", "CD": "Cadmium", "AS": "Arsenic", "HG": "Mercury", "PEST": "Pesticides"}

SUP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
CYR = str.maketrans("КМГСПАВЕНОРТХ", "KMGSPABEHOPTX")


def squash(s):
    return re.sub(r"[^A-Z0-9]", "", (s or "").upper())


def certkey(s):
    return re.sub(r"[^A-Z0-9]", "", (s or "").upper().translate(CYR))


def number(s):
    s = (s or "").replace(",", ".").strip()
    m = re.match(r"(\d+(?:\.\d+)?)\s*[×x]\s*10([⁰¹²³⁴⁵⁶⁷⁸⁹]+)", s)
    if m:
        return float(m[1]) * 10 ** int(m[2].translate(SUP))
    m = re.match(r"(\d+(?:\.\d+)?)(?:e(\d+))?", s)
    return float(m[1]) * 10 ** int(m[2] or 0) if m else None


def pretty(s):
    """1.6e4 as the scan index writes it -> 1.6 × 10⁴"""
    m = re.fullmatch(r"(\d+(?:\.\d+)?)e(\d+)", s)
    return "%s × 10%s" % (m[1], m[2].translate(str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹"))) if m else s


def labname(s):
    u = (s or "").upper()
    for name, starts in LABS:
        if any(u.startswith(x) for x in starts):
            return name
    return s or ""


def daykey(d):
    m = re.fullmatch(r"(\d\d)\.(\d\d)\.(\d{4})", d or "")
    return m[3] + m[2] + m[1] if m else ""


def tsv(path, delim="\t"):
    with open(path, encoding="utf-8") as fh:
        return list(csv.DictReader(fh, delimiter=delim))


def inputs():
    order = sorted(glob.glob(p("tracker", "ISSUANCE_ORDER_CHECK_*.tsv")))[-1]
    return [p("coq_artifact_data.json"), p("tracker", "SCAN_INDEX_2026-09-25.tsv"),
            p("tracker", "COQ_SCAN_RESULTS_2026-12-31.tsv"), p("tracker", "SIGNED_T3_2026-10-16.json"),
            p("tranche_assignment_2026-09-18.csv"), order, OOS, p("specs", "QCSP_001_ImB", "INDEX.json")]


def row_state(r, crit, code):
    """Status and verdict of one determination, in words a reader outside the desk understands."""
    st, res = r["st"], r["res"]
    if not res or res == "—" or "awaiting" in st:
        if st.startswith("upon request"):
            return "optional", "reported only where the laboratory was asked for it"
        if "awaiting" in st:
            why = ("page 3 of the laboratory certificate is missing" if "complete scan" in st
                   else "the laboratory reports it as not conforming; the decision on the batch is with the Head of QC")
            return "pending", why
        return "nt", "no certificate for this lot reports it in this issue"
    if r["no"] == "4":
        w = [float(x.replace(",", ".")) for x in re.findall(r"\d+[.,]\d+", crit)[:2]]
        v = number(res)
        if len(w) == 2 and v is not None and not w[0] <= v <= w[1]:
            return ("ruled", "outside the printed window; printed so by ruling of the Head of QC, 08.10.2026") \
                if code in RULED_OUTSIDE else ("over", "outside the grade window")
        return "ok", ""
    v = number(res)
    if r["no"] in LIMIT and v is not None and v > LIMIT[r["no"]]:
        return "over", "over the limit"
    if r["no"] in MAXCOUNT and v is not None and v > MAXCOUNT[r["no"]] / 5:
        return "ok", "above the nominal criterion, within the maximum acceptable count"
    return "ok", ""


def build_data():
    src = inputs()
    N = json.load(open(src[0], encoding="utf-8"))
    scan = {r["coq_code"]: r for r in tsv(src[1])}
    reread = {(r["coq_code"], r["no"]): r for r in tsv(src[2])}
    signed = set(json.load(open(src[3], encoding="utf-8")))
    tr = {}
    for r in tsv(src[4], ","):
        tr[squash(r["batch"])] = r["tranche"]
        if r["p_lot"]:
            tr[r["p_lot"]] = r["tranche"]
    order = {"CoQ-PP_26" + r["number"]: r for r in tsv(src[5])}

    certs = {}

    plot = {}                                      # every spelling of a lot -> its production batch
    for c in N["coqs"]:
        plot[squash(c["cb"])] = c.get("pp") or c["cb"]

    def cert(code, date, lab, lot, params, url="", strain=""):
        code = re.sub(r"^PP CoA #\d+ / ", "", code)  # filed under the in-house form's number (OI-51)
        lot = "" if lot == "—" else plot.get(squash(lot), lot)
        k = certkey(code)
        if not k or k == certkey("iCoA") or code.startswith("iCoA"):
            return
        c = certs.setdefault(k, {"code": code, "date": "", "lab": "", "lots": [], "par": [], "url": "",
                                 "strain": "", "coq": []})
        if "/" in code and "/" not in c["code"]:
            c["code"] = code
        c["date"] = c["date"] or date or ""
        c["lab"] = c["lab"] or labname(lab)
        c["url"] = c["url"] or url or ""
        c["strain"] = c["strain"] or strain or ""
        if lot and squash(lot) not in [squash(x) for x in c["lots"]]:
            c["lots"].append(lot)
        for x in params:
            if x and x not in c["par"]:
                c["par"].append(x)
        return c

    dets = [{k: d[k] for k in ("no", "group", "en", "mk", "method", "crit")} for d in N["dets"]]
    for d in dets:
        if d["no"] in MAXCOUNT:
            d["crit"] += " (max %s CFU/g)" % format(MAXCOUNT[d["no"]], ",").replace(",", " ")
    name = {d["no"]: d["en"] for d in dets}

    coqs, icoas = [], []
    for c in N["coqs"]:
        code, s = c["regcode"], scan.get(c["regcode"])
        lotkey = c.get("pp") or c["cb"]
        t = tr.get(c.get("pp")) or tr.get(squash(c["cb"])) or tr.get(squash(ALIAS.get(squash(c["cb"]), ""))) or ""
        if c.get("withdrawn"):
            state = "withdrawn"
        elif s or t in ("1", "2"):
            state = "issued"
        elif code in signed or code in RESIGNED:
            state = "signed"
        else:
            state = "open"
        sup = c.get("supersedes") or {}
        sup = {"code": s["supersedes"], "date": s["supersedes_issued"]} if s else \
              {"code": sup.get("code", ""), "date": sup.get("date", "")}
        rows = []
        cnp8 = next((r for r in c["rows"] if r["no"] == "8"), {})
        for r in c["rows"]:
            r = dict(r)
            origin = ""
            crit = r["crit"]
            if s:
                key = {"4": "total_thc_pct", "8": "loss_on_drying_pct", "9.1": "TAMC", "9.2": "TYMC",
                       "11.1": "Pb", "11.2": "Cd", "11.3": "As", "11.4": "Hg"}.get(r["no"])
                over = reread.get((code, r["no"]))
                if over:
                    r.update(res=over["result"], doc=over["certificate"], dd=over["certificate_date"], st="covered",
                             lab="" if over["certificate"] == "—" else
                             ("Purely Plant" if over["certificate"].startswith("iCoA") else
                              "CNP" if over["certificate"].startswith("ППК") else "IPH"))
                    origin = "scan"
                elif key and s[key] and number(s[key]) != number(r["res"]) and number(s[key]) is not None:
                    sys.exit("%s #%s: the scan prints %s, the register holds %s - settle it on the scan and "
                             "add the row to COQ_SCAN_RESULTS" % (code, r["no"], s[key], r["res"]))
                # an approved scan that cites no internal certificate credits 1, 2 and 7 to CNP
                if s["icoa_cited"] in ("", "—") and r["no"] in ("1", "2", "7"):
                    r.update(doc=cnp8["doc"], dd=cnp8["dd"], lab=cnp8["lab"])
            st, why = row_state(r, crit, code)
            if code == "CoQ-PP_26-128" and r["no"] in ("9.1", "9.2", "9.3", "9.4", "9.5"):
                why = "citation to be corrected: 2156/2025 reports no microbiology"
            if origin and r["doc"] == "—":
                why = "as printed; the certificate names no source for it and the laboratory page reads differently"
            out = {"no": r["no"], "res": re.sub(r"\s*\|\s*", " · ", r["res"]) if st not in ("nt", "optional") else "",
                   "doc": "" if r["doc"] == "—" else r["doc"], "dd": r["dd"], "lab": labname(r["lab"]), "st": st}
            if r["no"] == "4":
                out["crit"] = re.sub(r"\s{2,}", " ", crit) if "–" in crit and "%" in crit else ""
            if why:
                out["why"] = why
            rows.append(out)
            if out["doc"] and st != "nt":
                k = cert(out["doc"], out["dd"], r["lab"], lotkey, [name[r["no"]]], strain=c["strain"])
                if k is not None and code not in k["coq"] and state != "withdrawn":
                    k["coq"].append(code)
        icoa = s["icoa_cited"] if s else c.get("icoa_code", "")
        cited = [x for x in sorted({r["doc"] for r in rows if r["doc"].startswith("iCoA")})]
        if not cited:
            icoa = ""
        icoa = "" if icoa in ("—", "(assigned on issue)") else icoa
        rec = {"code": code, "v": 2 if sup["code"] else 1, "state": state, "signed": RESIGNED.get(code) or
               ("16.10.2026" if code in signed else ""), "tr": t, "issue": (s or {}).get("issued") or c["issue"],
               "lot": c.get("pp") or "", "cb": c["cb"], "strain": c["strain"], "grade": c.get("grade") or "",
               "pcode": c.get("pcode") or "", "spec": c.get("spec") or c.get("issued_spec") or "",
               "sup": sup if sup["code"] else None, "icoa": icoa, "scan": bool(s), "md": c.get("md") or "",
               "pk": c.get("pk") or "", "ooo": code in order and state != "withdrawn", "rows": rows}
        coqs.append(rec)
        if icoa and state != "withdrawn":
            one = icoa.split(" + ")[0]              # a second code is a lot's earlier certificate, listed there
            own = [r["no"] for r in rows if r["doc"] == one]
            icoas.append({"code": one, "coq": code, "state": state,
                          "issue": ((s or {}).get("icoa_cited_issued") or c.get("icoa_issue") or "").split(" + ")[0],
                          "tested": c.get("icoa_tested") or "", "lot": rec["lot"],
                          "cb": c["cb"], "strain": c["strain"], "scope": own})
    coqs.sort(key=lambda c: c["code"])
    icoas.sort(key=lambda c: c["code"])

    # the certificate list: what the certificates of quality cite, the receipt register, the database index
    for e in N["ecoa"]:
        if labname(e["lab"]) == "Purely Plant":
            continue
        cert(e["code"], e["date"], e["lab"], e.get("pn") or e["batch"], [], e.get("pdf", ""), e.get("strain", ""))
    for r in tsv(OOS):
        if r["source"].startswith("eCoA index") and r["laboratory"] in ("FHM", "IJZ", "IJZ-MB", "CNP", "DFL"):
            cert(r["certificate"], r["date"], r["laboratory"], r["p_lot"] or r["batch"],
                 [OOS_PARAM.get(r["parameter"], r["parameter"])])
    # one name per parameter, whichever list it came from
    same = {"Assay — Total Δ⁹-THC*": "Total THC", "Assay — Total Δ⁹-THC": "Total THC",
            "Assay — Total CBD": "Total CBD", "Loss on Drying": "Loss on drying",
            "Aflatoxin B₁": "Aflatoxin B1", "Aflatoxins ∑": "Aflatoxins Σ",
            "Bile-tolerant gram-neg.": "Bile-tolerant GNB", "Escherichia coli": "E. coli",
            "Lead (Pb)": "Lead", "Cadmium (Cd)": "Cadmium", "Arsenic (As)": "Arsenic", "Mercury (Hg)": "Mercury",
            "Pesticide Residues": "Pesticides", "ID": "Identification C", "FM": "Foreign matter",
            "Foreign Matter": "Foreign matter", "Identification C · HPLC/HPTLC": "Identification C",
            "Identification A, Appearance · Macroscopic": "Identification A",
            "Identification B · Microscopic": "Identification B",
            "PSAE": "Pseudomonas aeruginosa", "SAUR": "Staphylococcus aureus"}
    for c in certs.values():
        c["par"] = list(dict.fromkeys(same.get(x, x) for x in c["par"]))
        c["coq"].sort()
    ecoa = sorted(certs.values(), key=lambda c: (daykey(c["date"]), c["code"]), reverse=True)

    sheets = [{k: s[k] for k in ("code", "strain", "grade", "nominal", "tolerance", "window", "product_code",
                                 "phenotype", "dominance", "lots")}
              for s in json.load(open(src[7], encoding="utf-8"))["sheets"]]
    sheets.sort(key=lambda s: (s["strain"], -s["nominal"]))

    fp = hashlib.sha256()
    for f in src:
        fp.update(hashlib.sha256(open(f, "rb").read()).digest())
    last = max((daykey(c["issue"]) for c in coqs), default="")
    return {"fp": fp.hexdigest()[:12], "last_issue": "%s.%s.%s" % (last[6:], last[4:6], last[:4]),
            "in_use": "06.06.2026", "dets": dets, "coqs": coqs, "icoas": icoas, "ecoa": ecoa, "sheets": sheets,
            "order": [{"code": k, "date": v["issue"], "after": v["chronologically_after"],
                       "before": v["chronologically_before"]} for k, v in order.items()]}


def assemble(data, overlay, as_of):
    rd = lambda *a: open(os.path.join(HERE, *a), encoding="utf-8").read()
    data = dict(data, as_of=as_of)
    head = rd("..", "head.html").replace("<title>CoX Quality Desk</title>",
                                         "<title>CoX Quality Desk</title>\n" + rd("meta.html").strip(), 1)
    head += "\n<style>\n" + rd("desk.css") + "</style>"
    js = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    tags = ('<script id="qc-data" type="application/json">@@DATA@@</script>\n'
            '<script id="qc-shell" type="text/plain">@@SHELL@@</script>\n'
            '<script id="qc-overlay" type="application/json">@@OVERLAY@@</script>\n'
            "<script>\n" + rd("desk.js") + "\n</script>")
    shell = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
             '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
             + head + "\n</head>\n<body>\n" + rd("body.html") + "\n" + tags + "\n</body>\n</html>\n")
    for tok in ("@@DATA@@", "@@SHELL@@", "@@OVERLAY@@"):
        assert shell.count(tok) == 1, tok
    b64 = base64.b64encode(shell.encode("utf-8")).decode("ascii")
    return shell.replace("@@DATA@@", js(data)).replace("@@OVERLAY@@", js(overlay)).replace("@@SHELL@@", b64)


def embedded(html, tag):
    return json.loads(re.search(r'<script id="%s"[^>]*>(.*?)</script>' % tag, html, re.S)[1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--overlay-from", metavar="LIVE.html")
    ap.add_argument("--as-of", help="dd.mm.yyyy; default: today")
    a = ap.parse_args()
    ovp = os.path.join(HERE, "overlay.json")
    data = build_data()
    if a.check:
        if not os.path.exists(OUT):
            sys.exit("the desk page has not been built")
        page = open(OUT, encoding="utf-8").read()
        want = assemble(data, json.load(open(ovp, encoding="utf-8")), embedded(page, "qc-data")["as_of"])
        if page != want:
            sys.exit("the desk page is behind the record: run live_instrument/desk/build_desk.py, commit the "
                     "page and republish it")
        print("the desk page is current (record %s, %d certificates of quality)" % (data["fp"], len(data["coqs"])))
        return
    if a.overlay_from:
        ov = embedded(open(a.overlay_from, encoding="utf-8").read(), "qc-overlay")
        old = json.load(open(ovp, encoding="utf-8"))
        assert ov["log"][:len(old["log"])] == old["log"], "the live log does not continue the committed one"
        json.dump(ov, open(ovp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    import datetime
    as_of = a.as_of or datetime.date.today().strftime("%d.%m.%Y")
    html = assemble(data, json.load(open(ovp, encoding="utf-8")), as_of)
    open(OUT, "w", encoding="utf-8").write(html)
    import collections
    print("%s: %d KiB, record %s" % (os.path.relpath(OUT, GAP), len(html.encode()) // 1024, data["fp"]))
    print(collections.Counter(c["state"] for c in data["coqs"]), "iCoA", len(data["icoas"]), "eCoA", len(data["ecoa"]))
    print(collections.Counter(r["st"] for c in data["coqs"] for r in c["rows"]))


if __name__ == "__main__":
    main()
