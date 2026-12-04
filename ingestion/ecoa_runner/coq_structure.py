#!/usr/bin/env python3
"""Read the structure of a Purely Plant Certificate of Quality from its parsed text, check it, and derive the
structure-aware chunks CoQ_scan indexes next to the whole-certificate chunk.

    python3 coq_structure.py <parsed.md> [...]        # one JSON line per certificate: record + defects

The CoQ is the Head of QC's fixed template (design_handoff/base/), four numbered sections:
  01 CULTIVAR, BATCH & PRODUCT IDENTIFICATION   - title line "<BATCH> | <STRAIN> <THC> %", then 12 labelled fields
  02 CONSOLIDATED ANALYTICAL RESULTS            - № | PARAMETER | METHOD | ACC. CRITERIA | RESULT; parameters 1-12,
                                                   sub-rows (blank №) under 9 micro, 10 mycotoxins, 11 metals
  03 LABORATORY & CERTIFICATE CROSS-REFERENCE   - LABORATORY | COA DOC. CODE, ISSUED | PARAM. №: which laboratory
                                                   tested which parameter numbers, on which certificate(s)
  04 QC CONFORMITY STATEMENT                    - batch, conforms / does not, two signatories with dates
Section 03 is a PARTITION of 1-12: every parameter number belongs to exactly one laboratory row. A parse that breaks
that invariant has dropped or misread something, so it is the first check. Nothing here reads a scan or calls a model:
it is a deterministic reading of text already parsed, and it never rewrites a value - a defect is reported, not fixed."""
import json
import re
import sys

DATE = re.compile(r"\d{2}\.\d{2}\.\d{4}")
# laboratory -> (canonical accreditation printed on the certificate, certificate-code pattern)
LABS = {
    "in-house": (None, r"iCoA-PP_\d{2}-\d{3}"),
    "UKIM FF": ("LT-083", r"ППК\d{5}"),
    "IPH": ("LT-005", r"\d{1,4}/\d{3,4}/\d{2}|\d{1,5}/\d{4}"),
    "Farmahem": ("LT-020", r"\d{3}-\d{1,2}-(?:K|M|К|М|ГС)/\d{2}"),
    "State Phytosanitary": (None, r".+"),   # appears once (P050192); its accreditation number is not a template constant
}
FIELDS = [  # (record key, English label as printed)
    ("product_code", "PRODUCT CODE"), ("potency", "POTENCY"), ("specification", "SPECIFICATION REFERENCE"),
    ("production_batch", "PRODUCTION BATCH"), ("manufacture_date", "MANUFACTURE DATE"),
    ("packaging_date", "PACKAGING DATE"), ("manufacturer", "MANUFACTURER"), ("contact_packaging", "CONTACT PACKAGING"),
    ("dosage_form", "DOSAGE FORM"), ("phenotype", "PHENOTYPE"), ("chemotype", "CHEMOTYPE"), ("processing", "PROCESSING"),
]
CYR = "абвгдѓежзѕијклљмнњопрстќуфхцчџшАБВГДЃЕЖЗЅИЈКЛЉМНЊОПРСТЌУФХЦЧЏШ"
SUBROWS = {9: 5, 10: 3, 11: 4}   # parameter number -> sub-rows the template prints under it




def normalise(text):
    """The only edits ever made to parsed text, both to constants the template prints identically on every
    certificate: a laboratory's accreditation number (IPH LT-005, UKIM FF LT-083, Farmahem LT-020) and the ППК prefix
    of a UKIM FF certificate code. Each edit is returned so it can be recorded; values are never touched."""
    log, out = [], []
    in3 = False
    for ln in text.splitlines():
        if re.match(r"^[#*\s]*0[1-4]\s+[A-Z]", ln):
            in3 = bool(re.match(r"^[#*\s]*03\s", ln))
        if in3 and ln.strip().startswith("|") and not re.match(r"^\|[\s\-|]+$", ln.strip()):
            k = lab_key(ln.split("|")[1] if ln.count("|") > 1 else ln)
            canon = LABS.get(k, (None, None))[0] if k else None
            if canon:
                def fix(m, canon=canon, k=k):
                    got = m.group(0).replace("Т", "T")
                    if got != canon:
                        log.append("%s accreditation %s -> %s" % (k, got, canon))
                    return canon
                ln = re.sub(r"L[TТ]-\d{3}", fix, ln)
            if k == "UKIM FF":
                def fixc(m):
                    if m.group(0) != "ППК":
                        log.append("UKIM FF code prefix %s -> ППК" % m.group(0))
                    return "ППК"
                ln = re.sub(r"(?<![\wА-Яа-я])[ПΠ][ЛРОПΠН][КK](?=\d{5})", fixc, ln)
        if re.search(r"(?<![\w])[1lI]CoA-PP_", ln):
            log.append("in-house certificate prefix read as %s -> iCoA" % re.search(r"[1lI]CoA-PP_", ln).group(0)[0])
            ln = re.sub(r"(?<![\w])[1lI]CoA-PP_", "iCoA-PP_", ln)
        out.append(ln)
    return "\n".join(out), log


def lab_key(text):
    t = text.lower()
    if "purely plant" in t:
        return "in-house"
    if "ukim" in t or "уким" in t:
        return "UKIM FF"
    if "iph" in t or "јзу" in t or "jzu" in t or "public health" in t:
        return "IPH"
    if "farmahem" in t or "фармахем" in t:
        return "Farmahem"
    if "phytosanitary" in t or "фитосанитарна" in t:
        return "State Phytosanitary"
    return None


def cells(line):
    line = line.strip()
    line = line[1:] if line.startswith("|") else line
    line = line[:-1] if line.endswith("|") and not line.endswith("\\|") else line
    return [c.strip() for c in re.split(r"(?<!\\)\|", line)]


def sections(text):
    parts, cur, buf = {}, None, []
    for ln in text.splitlines():
        m = re.match(r"^\W*0([1-4])\s+[A-Z]", ln.strip().strip("*#| ").strip()) or re.match(r"^[#*\s]*0([1-4])\s+[A-Z]", ln)
        if m:
            if cur:
                parts[cur] = "\n".join(buf)
            cur, buf = m.group(1), []
        elif cur:
            buf.append(ln)
    if cur:
        parts[cur] = "\n".join(buf)
    return parts


def ints(s):
    out = []
    for a, b in re.findall(r"(\d+)\s*[–-]\s*(\d+)", s):
        out += list(range(int(a), int(b) + 1))
    rest = re.sub(r"\d+\s*[–-]\s*\d+", " ", s)
    return sorted(set(out + [int(x) for x in re.findall(r"\d+", rest)]))


def parse(text):
    rec, bad = {"parameters": [], "labs": []}, []
    head = text.split("01 ")[0] if "01 " in text else text[:800]
    m = re.search(r"DOCUMENT ID[^:]*:\s*(CoQ-PP_\d{2}-\d{3})", text) or re.search(r"(CoQ-PP_\d{2}-\d{3})", head)
    rec["coq_code"] = m.group(1) if m else None
    m = re.search(r"Issued[^0-9]{0,20}(\d{2}\.\d{2}\.\d{4})", text)
    rec["issued"] = m.group(1) if m else None
    m = re.search(r"supersedes\s+(CoQ-PP_\d{2}-\d{3})\s+of\s+(\d{2}\.\d{2}\.\d{4})", text)
    rec["supersedes"], rec["supersedes_issued"] = (m.group(1), m.group(2)) if m else (None, None)
    sec = sections(text)
    for n in "1234":
        if n not in sec:
            bad.append("section 0%s missing" % n)
    s1 = sec.get("1", "")
    m = re.search(r"^[#*\s]*([A-Z0-9_ ()\-*＊/]+?)\s*\|\s*([A-Z0-9 .&'’\-]+?)\s+(\d+\.\d+)\s*%", s1, re.M)
    rec["batch"], rec["strain"], rec["total_thc_title"] = (m.group(1).strip(), m.group(2).strip(), m.group(3)) if m else (None, None, None)
    for key, lab in FIELDS:
        m = re.search(r"%s[^:\n]*:\s*(.+)" % re.escape(lab), s1)
        rec[key] = m.group(1).strip() if m else None
        if not rec[key]:
            bad.append("field %s missing" % key)
    # 02: parameter rows; sub-rows inherit the last numbered parameter
    cur = None
    for ln in sec.get("2", "").splitlines():
        if not ln.strip().startswith("|") or re.match(r"^\|[\s\-|]+$", ln.strip()):
            continue
        c = cells(ln)
        if len(c) < 5 or re.search(r"(?i)^N[°№o]?$|^№$", c[0]) and "PARAMETER" in c[1].upper():
            continue
        if len(c) >= 9:   # bilingual columns split in two: PARAMETER|Параметар|METHOD|Метод|ACC|Критериум|RESULT|Резултат
            c = [c[0], (c[1] + " " + c[2]).strip(), c[3], c[5], c[7]]
        num = re.match(r"^\d+$", c[0])
        row = {"number": int(c[0]) if num else None, "parameter": c[1], "method": c[2], "acceptance": c[3], "result": c[4]}
        if num:
            cur = row["number"]
            row["group"], row["sub"] = cur, False
        else:
            row["group"], row["sub"] = cur, True
        rec["parameters"].append(row)
    nums = [r["number"] for r in rec["parameters"] if r["number"]]
    if nums != list(range(1, 13)):
        bad.append("parameter numbers read %s, expected 1-12" % nums)
    for g, k in SUBROWS.items():
        got = sum(1 for r in rec["parameters"] if r["sub"] and r["group"] == g)
        if got != k:
            bad.append("parameter %d has %d sub-rows, template prints %d" % (g, got, k))
    # 03: laboratory rows
    for ln in sec.get("3", "").splitlines():
        if not ln.strip().startswith("|") or re.match(r"^\|[\s\-|]+$", ln.strip()):
            continue
        c = cells(ln)
        if len(c) < 3 or "PARAM" in c[2].upper():
            continue
        dates = list(DATE.finditer(c[1]))
        certs, pos = [], 0
        for d in dates:
            code = re.sub(r"^[\s·|/\\]+|[\s·|/\\]+$", "", c[1][pos:d.start()])
            certs.append({"code": code, "issued": d.group(0)})
            pos = d.end()
        acc = re.search(r"L[TТ]-\d{3}", c[0])
        lab = {"lab": lab_key(c[0]), "printed": c[0], "accreditation": acc.group(0).replace("Т", "T") if acc else None,
               "certificates": certs, "parameters": ints(c[2])}
        rec["labs"].append(lab)
        k = lab["lab"]
        if k is None:
            bad.append("unrecognised laboratory: %s" % c[0][:50])
            continue
        canon, pat = LABS[k]
        if canon and lab["accreditation"] != canon:
            bad.append("%s accreditation printed %s, laboratory is %s" % (k, lab["accreditation"], canon))
        for ce in certs:
            if not re.fullmatch(pat, ce["code"]):
                bad.append("%s certificate code %r does not fit its pattern" % (k, ce["code"]))
        if not certs:
            bad.append("%s row has no certificate code and date" % k)
    allp = sorted(p for l in rec["labs"] for p in l["parameters"])
    if allp != list(range(1, 13)):
        bad.append("section 03 is not a partition of 1-12: %s" % allp)
    # wrong-script words: Macedonian text must not mix Latin letters into a Cyrillic word
    mixed = sorted({w for w in re.findall(r"[A-Za-z%s]{4,}" % CYR, text)
                    if re.search("[A-Za-z]", w) and re.search("[%s]" % CYR, w) and not re.search(r"(?i)iCoA|CoQ|ППК", w)})
    for w in mixed[:6]:
        bad.append("mixed-script word: %s" % w)
    m = re.search(r"(CONFORMS TO SPECIFICATION|DOES NOT CONFORM)", sec.get("4", ""))
    rec["conformity"] = None
    if sec.get("4"):
        on = re.search(r"(?:■|\[[Xx]\]|☒|☑|●|✓|✔)\s*(CONFORMS TO SPECIFICATION|DOES NOT CONFORM)", sec["4"])
        rec["conformity"] = on.group(1) if on else None
        if not on:
            bad.append("conformity box state is not in the parsed text (both boxes print without a tick)")
    return rec, bad


def derive(rec):
    """Structure-aware chunk texts: values copied as parsed, joined by the Section 03 parameter numbers."""
    who = "Certificate of Quality %s issued %s, batch %s (%s)" % (rec["coq_code"], rec["issued"], rec["batch"], rec["strain"])
    out = []
    ident = ["%s." % who, "Supersedes: %s of %s." % (rec["supersedes"], rec["supersedes_issued"]) if rec["supersedes"] else ""]
    for key, lab in FIELDS:
        if rec.get(key):
            ident.append("%s: %s" % (lab.title(), rec[key]))
    ident.append("Total THC in title: %s %%. Conformity: %s." % (rec["total_thc_title"], rec["conformity"]))
    out.append(("identity", "\n".join(x for x in ident if x)))
    owner = {}
    for lab in rec["labs"]:
        for p in lab["parameters"]:
            owner[p] = lab
    for g in range(1, 13):
        rows = [r for r in rec["parameters"] if r["group"] == g]
        if not rows:
            continue
        lines = ["%s — parameter %d." % (who, g)]
        for r in rows:
            lines.append("%s%s | method: %s | acceptance criteria: %s | result: %s" % (
                "  " if r["sub"] else "", r["parameter"], r["method"], r["acceptance"], r["result"]))
        lab = owner.get(g)
        if lab:
            lines.append("Tested by: %s%s. Certificate(s) cited for this laboratory: %s. Parameter numbers credited to it: %s." % (
                lab["lab"] or lab["printed"][:60], " (%s)" % lab["accreditation"] if lab["accreditation"] else "",
                "; ".join("%s of %s" % (c["code"], c["issued"]) for c in lab["certificates"]),
                ", ".join(map(str, lab["parameters"]))))
        else:
            lines.append("Section 03 credits no laboratory with this parameter number.")
        out.append(("parameter-%d" % g, "\n".join(lines)))
    for lab in rec["labs"]:
        names = {r["group"]: r["parameter"].split(" / ")[0].split(" · ")[0] for r in rec["parameters"] if not r["sub"]}
        lines = ["%s — laboratory %s." % (who, lab["lab"] or lab["printed"][:60]),
                 "Printed: %s" % lab["printed"],
                 "Accreditation: %s." % (lab["accreditation"] or "none printed (in-house)"),
                 "Certificates: %s." % "; ".join("%s issued %s" % (c["code"], c["issued"]) for c in lab["certificates"]),
                 "Parameters tested (Section 03 parameter numbers): " + "; ".join(
                     "%d %s = %s" % (p, names.get(p, "?"), next((r["result"] for r in rec["parameters"] if r["number"] == p), "?"))
                     for p in lab["parameters"])]
        out.append(("lab-%s" % (lab["lab"] or "unknown"), "\n".join(lines)))
    return out


if __name__ == "__main__":
    for f in sys.argv[1:]:
        rec, bad = parse(open(f, encoding="utf8").read())
        print(json.dumps({"file": f, "coq_code": rec["coq_code"], "defects": bad}, ensure_ascii=False))
