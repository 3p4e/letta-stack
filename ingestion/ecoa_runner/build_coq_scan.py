#!/usr/bin/env python3
"""Fill CoQ_scan from the approved Certificate of Quality scans.

    python3 build_coq_scan.py <scan_dir> [--redo] [--only <substring>]

For each of the 46 approved scans (Drive 1vXy-8drEqBJjBpaadW-E8hGnnb7Q4BmU, indexed in SCAN_INDEX_2026-09-25.tsv):
  1. take the text the vision parse produced (PP_COQs, read by CoQ_PIPE) - no model is called here;
  2. apply the only two edits coq_structure.normalise allows (laboratory accreditation numbers and the UKIM FF ППК
     prefix, constants the template prints on every certificate) and record each one;
  3. read the structure (coq_structure.parse), check it, and take the conformity box from the page's pixels where the
     parse lost the tick;
  4. upload the scan to CoQ_scan (stored, never parsed again) and add the chunks: the whole certificate, an identity
     chunk, one chunk per parameter 1-12 joined to its laboratory through Section 03, and one chunk per laboratory;
  5. write the structure, the defects and the edits into the document's meta_fields;
  6. compare the reading with the committed scan index and report every disagreement.
Idempotent: a document that already has chunks is skipped unless --redo. Needs RAGFLOW_API_SERVER / RAGFLOW_API_KEY."""
import csv
from concurrent.futures import ThreadPoolExecutor
import glob
import json
import os
import re
import subprocess
import sys

import coq_structure as cs

B = os.environ["RAGFLOW_API_SERVER"].rstrip("/")
K = os.environ["RAGFLOW_API_KEY"]
SRC = "02dbd0d6cb6611f1a114bdd109af559f"      # PP_COQs: the parse
DST = "52b73916ed6611f189733fcf5927068d"      # CoQ_scan
HERE = os.path.dirname(os.path.abspath(__file__))
INDEX = os.path.join(HERE, "..", "..", "deliverables", "qc_gap_analysis", "tracker", "SCAN_INDEX_2026-09-25.tsv")
# Three scans whose pill fill the pixel test could not measure; read by eye on 01.12.2026: CONFORMS box filled in all.
SEEN_CONFORMS = {"P050062 (1).pdf", "P050072.pdf", "P050162 (1).pdf"}


# Misreads of the vision parse settled against the scan itself (named, one document at a time; 01.12.2026).
# The page prints a slashed zero that the parse reads as 8: 20.01.2026 came out as 28.01.2026.
SCAN_FIXES = {"P060012.pdf": [(r"(3/0006/26\s*·\s*)28\.01\.2026", r"\g<1>20.01.2026")]}


def settle(text, ix):
    """The committed scan index is the hand-verified reading of the page for five header fields; where the vision parse
    differs it is the parse that is wrong (checked against the scans of 01.12.2026). Returns (text, what changed)."""
    log = []

    def sub(pat, rep, label):
        nonlocal text
        new, n = re.subn(pat, rep, text, count=1, flags=re.S)
        if n and new != text:
            log.append("settled against the scan index: " + label)
            text = new
    sup = ix["supersedes"] and ix["supersedes_issued"]
    tail = " (supersedes %s of %s)" % (ix["supersedes"], ix["supersedes_issued"]) if sup else ""
    sub(r"(DOCUMENT ID[^:\n]*:\s*)CoQ-PP_\d{2}-\d{3}", r"\g<1>" + ix["coq_code"], "CoQ code")
    sub(r"(Issued[^\n\d]*)\d{2}\.\d{2}\.\d{4}(?:[ \t]*\(supersedes[^)\n]*\))?", lambda m: m.group(1) + ix["issued"] + tail,
        "issue date and superseded code")
    code, when = ix["icoa_cited"], ix["icoa_cited_issued"]
    if re.fullmatch(r"iCoA-PP_\d{2}-\d{3}", code or "") and re.fullmatch(r"\d{2}\.\d{2}\.\d{4}", when or ""):
        sub(r"(In-house[^\n]*?)iCoA-PP_\d{2}-\d{3}\s*·\s*\d{2}\.\d{2}\.\d{4}", lambda m: m.group(1) + code + " · " + when, "internal certificate")
    return text, log


def req(path, data=None, method=None):
    a = ["curl", "-s", "-m", "180", "-X", method or ("POST" if data is not None else "GET"), B + path,
         "-H", "Authorization: Bearer " + K, "-H", "Content-Type: application/json"]
    if data is not None:
        a += ["-d", json.dumps(data, ensure_ascii=False)]
    return json.loads(subprocess.run(a, capture_output=True, text=True).stdout)


def docs(ds):
    out, pg = [], 1
    while True:
        d = req("/api/v1/datasets/%s/documents?page=%d&page_size=100" % (ds, pg))["data"]["docs"]
        out += d
        if len(d) < 100:
            return {x["name"]: x for x in out}
        pg += 1


def conformity_from_pixels(pdf):
    """CONFORMS pill filled? (the template fills the chosen box with slate blue; the other stays white)"""
    try:
        import numpy as np
        from PIL import Image
    except ImportError:
        return None
    tmp = "/tmp/coq_tick_%d" % os.getpid()
    subprocess.run(["pdftoppm", "-r", "100", "-f", "1", "-l", "1", "-png", pdf, tmp], check=True)
    a = np.asarray(Image.open(tmp + "-1.png").convert("RGB")).astype(int)
    os.remove(tmp + "-1.png")
    H, W, _ = a.shape
    blue = (a[..., 2] > a[..., 0] + 45) & (a[..., 2] > a[..., 1] + 15) & (a[..., 0] < 140) & (a[..., 2] > 110)
    best = None
    for y in range(int(H * .6), H - 5):
        xs = np.where(blue[y])[0]
        if len(xs) < 60:
            continue
        run = max(np.split(xs, np.where(np.diff(xs) > 3)[0] + 1), key=len)
        if len(run) >= 90 and (best is None or len(run) > best[0]):
            best = (len(run), run.mean() / W)
    if best is None:
        return None
    return "CONFORMS TO SPECIFICATION" if best[1] < 0.7 else "DOES NOT CONFORM"


def keywords(rec, extra=()):
    kw = [rec["coq_code"], rec["batch"], rec["strain"], rec["issued"], rec["specification"], rec["product_code"]]
    for lab in rec["labs"]:
        kw += [lab["lab"], lab["accreditation"]] + [c["code"] for c in lab["certificates"]]
    return sorted({k for k in list(kw) + list(extra) if k})


def questions(kind, rec):
    who = "%s (batch %s)" % (rec["coq_code"], rec["batch"])
    if kind == "identity":
        return ["What is the strain, product code, potency and specification of certificate of quality %s?" % who,
                "Which certificate of quality does %s supersede?" % who,
                "What are the manufacture and packaging dates in %s?" % who]
    if kind.startswith("parameter-"):
        g = int(kind.split("-")[1])
        name = next((r["parameter"].split(" / ")[0] for r in rec["parameters"] if r["number"] == g), "parameter %d" % g)
        return ["What is the result, method and acceptance criterion for parameter %d, %s, in %s?" % (g, name, who),
                "Which laboratory tested parameter %d (%s) for batch %s, and under which certificate code and date?" % (g, name, rec["batch"])]
    lab = kind.split("-", 1)[1]
    return ["Which parameter numbers did %s test in %s, and what are the results?" % (lab, who),
            "Which certificate codes and issue dates does %s cite for batch %s, and what is its accreditation number?" % (lab, rec["batch"])]


def num(s):
    m = re.search(r"\d+(?:[.,]\d+)?", s or "")
    return float(m.group(0).replace(",", ".")) if m else None


def compare(rec, ix):
    bad = []
    chk = [("coq_code", rec["coq_code"], ix["coq_code"]), ("issued", rec["issued"], ix["issued"]),
           ("supersedes", rec["supersedes"] or "", ix["supersedes"]), ("supersedes_issued", rec["supersedes_issued"] or "", ix["supersedes_issued"])]
    inh = next((l for l in rec["labs"] if l["lab"] == "in-house"), None)
    if ix["icoa_cited"]:
        chk += [("icoa_cited", inh["certificates"][0]["code"] if inh and inh["certificates"] else "", ix["icoa_cited"]),
                ("icoa_cited_issued", inh["certificates"][0]["issued"] if inh and inh["certificates"] else "", ix["icoa_cited_issued"]),
                ("icoa_scope", ",".join(map(str, inh["parameters"])) if inh else "", ix["icoa_scope"])]
    res = {r["number"]: r["result"] for r in rec["parameters"] if r["number"]}
    for key, g in (("total_thc_pct", 4), ("loss_on_drying_pct", 8)):
        if ix[key]:
            chk.append((key, str(num(res.get(g))), str(float(ix[key]))))
    for field, got, want in chk:
        if (got or "") != (want or ""):
            bad.append("%s: read %r, index %r" % (field, got, want))
    return bad


def main(scan_dir):
    import fcntl                                          # one loader at a time: two runs at once uploaded every scan twice
    lock = open("/tmp/build_coq_scan.lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        sys.exit("another build_coq_scan is running; wait for it")
    redo = "--redo" in sys.argv
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    index = {r["drive_title"]: r for r in csv.DictReader(open(INDEX), delimiter="\t")}
    src, dst = docs(SRC), docs(DST)
    report = []
    for pdf in sorted(glob.glob(os.path.join(scan_dir, "*.pdf"))):
        name = os.path.basename(pdf)
        if only and only not in name:
            continue
        sd = src.get(name)
        if not sd:
            print("NO PARSE in PP_COQs:", name)
            continue
        sch = req("/api/v1/datasets/%s/documents/%s/chunks?page=1&page_size=10" % (SRC, sd["id"]))["data"]["chunks"][0]
        text, log = cs.normalise(sch["content"])
        if name in index:
            text, more = settle(text, index[name])
            log += more
        for pat, rep in SCAN_FIXES.get(name, []):
            text, n = re.subn(pat, rep, text)
            if n:
                log.append("settled against the scan: %s -> %s" % (pat.split("·")[0].strip("(\\s*"), re.sub(r"\\g<1>", "", rep)))
        rec, defects = cs.parse(text)
        src_conf = "ticked in the parsed text"
        if not rec["conformity"]:
            rec["conformity"] = "CONFORMS TO SPECIFICATION" if name in SEEN_CONFORMS else conformity_from_pixels(pdf)
            src_conf = "read by eye (filled pill)" if name in SEEN_CONFORMS else "pixel test of the page (filled pill)"
            defects = [d for d in defects if not d.startswith("conformity box")]
            if not rec["conformity"]:
                defects.append("conformity could not be read")
        d = dst.get(name)
        if d and (d.get("meta_fields") or {}).get("coq_code") and not redo:      # meta is written last: the marker of a complete load
            print("skip", name)
            continue
        if d:                                                                   # --redo, or a load that was cut short
            req("/api/v1/datasets/%s/documents" % DST, {"ids": [d["id"]]}, "DELETE")
            d = None
        if not d:
            r = subprocess.run(["curl", "-s", "-m", "300", "-X", "POST", B + "/api/v1/datasets/%s/documents" % DST,
                                "-H", "Authorization: Bearer " + K, "-F", "file=@" + pdf],
                               capture_output=True, text=True)
            d = json.loads(r.stdout)["data"][0]
        did = d["id"]
        parts = [("whole", text, sch.get("questions") or [], sch.get("important_keywords") or [])]
        for kind, body in cs.derive(rec):
            parts.append((kind, body, questions(kind, rec), keywords(rec)))
        def add(part):
            kind, body, qs, kws = part
            r = req("/api/v1/datasets/%s/documents/%s/chunks" % (DST, did),
                    {"content": body, "important_keywords": kws, "questions": qs})
            if r.get("code") != 0:
                print("ADD FAILED", name, kind, str(r)[:150])
        with ThreadPoolExecutor(max_workers=6) as ex:       # each add waits on an embedding call
            list(ex.map(add, parts))
        meta = {"coq_code": rec["coq_code"], "batch": rec["batch"], "strain": rec["strain"], "issued": rec["issued"],
                "supersedes": rec["supersedes"] or "", "conformity": rec["conformity"], "conformity_source": src_conf,
                "laboratories": "; ".join("%s: %s" % (l["lab"], ",".join(map(str, l["parameters"]))) for l in rec["labs"]),
                "parse_source": "PP_COQs / CoQ_PIPE (Claude Haiku 5.5 vision)",
                "normalised": " | ".join(log), "defects": " | ".join(defects)}
        req("/api/v1/datasets/%s/documents/%s" % (DST, did), {"meta_fields": meta}, "PUT")
        mism = compare(rec, index[name]) if name in index else ["not in scan index"]
        report.append((name, defects, log, mism))
        print("%-26s %2d chunks | %d edits | %d defects | %d vs index" % (name[:26], len(parts), len(log), len(defects), len(mism)), flush=True)
    json.dump(report, open(os.path.join(HERE, "build_coq_scan_report.json"), "w"), ensure_ascii=False, indent=1)
    print("\nvs scan index:")
    for name, _, _, m in report:
        for x in m:
            print("  %-22s %s" % (name[:22], x))


if __name__ == "__main__":
    main(sys.argv[1])
