# -*- coding: utf-8 -*-
"""
Purely Plant — pre-delivery VERIFICATION GATE (general purpose, all QMS teams).

Runs the SKILL.md §6 checks on any produced .docx and prints a PASS/FAIL report:
  * structure  : paragraphs, tables, native equations (oMath), figures (drawings)
  * typography : minimum font size across body + header + footer (house floor 6 pt)
  * glyphs     : every run's declared font can actually render that run's text, and
                 the render environment has no subset font shadowing a full face
                 (catches Macedonian scrambled into tofu — see pp_assets.py)
  * bilingual  : presence of Cyrillic (MK) and Latin (EN) text
  * fidelity   : (optional) output word & character counts vs a --source .docx
                 (content-fidelity / no-impoverishment rule §5A: output >= source)

Usage:
  python pp_verify.py <document.docx> [--source <source.docx>] [--min-pt 6]

Exit code 0 = PASS, 1 = FAIL (font floor breach or fidelity shortfall).
Pure-Python (python-docx + stdlib); runs anywhere, no Office needed.
"""
import os, sys, re, zipfile, argparse
import docx

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import pp_assets
except Exception:
    pp_assets = None

def _cells(tables, parts):
    # Recursive: a table nested in a cell (SOP §7 records, forms in a box) was invisible to the word, character
    # and bilingual counts — cell.text reads only the cell's own paragraphs (review 19.10.2026).
    for t in tables:
        for row in t.rows:
            for c in row.cells:
                parts.append(c.text)
                _cells(c.tables, parts)

def _text(path):
    d = docx.Document(path)
    parts = [p.text for p in d.paragraphs]
    _cells(d.tables, parts)
    return d, "\n".join(parts)

def _xml_parts(path):
    z = zipfile.ZipFile(path)
    return {n: z.read(n).decode("utf-8", "ignore") for n in z.namelist() if n.endswith(".xml")}

def _min_font(parts):
    mn = None
    for n, x in parts.items():
        if ("document" in n) or ("header" in n) or ("footer" in n):
            for m in re.findall(r'w:sz w:val="(\d+)"', x):
                v = int(m); mn = v if mn is None else min(mn, v)
    return mn

def _min_body_font(parts):
    """Smallest size in the document body only: the fixed template header carries a 6 pt line; the body floor is 7 pt."""
    sizes = [int(m) for m in re.findall(r'w:sz w:val="(\d+)"', parts.get("word/document.xml", ""))]
    return min(sizes) if sizes else None

# LaTeX that reached the page as plain text: a $…$ pair holding a backslash command, or a bare \frac{ \sqrt{ \text{ …
# (04.11.2026: a formula is a native Word equation or the build fails; it is never printed as source).
_LATEX_LEAK = re.compile(r"\$[^$\n]*\\[A-Za-z]+[^$\n]*\$|\\(?:frac|sqrt|text|times|cdot|sum|mathrm|left|right|bar|sigma|Delta)\b")

# The engine's own grammar that reached the page as text: a `~~` pair, a `|||` separator or a [[MARKER]] (a table written with
# single pipes printed all three, 04.11.2026). A document that shows its own markup is never delivered.
_GRAMMAR_LEAK = re.compile(r"~~|\|\|\||\[\[/?[A-Z]+")
# The QC department head's title (24.11.2026): "QC Department Manager" | "Менаџер на Сектор Контрола на Квалитет" in all
# instances ("на", not "за": QC Department Manager, 24.11.2026). The earlier forms (Head of QC, QC Manager, QC Head,
# Раководител (на) КК, Раководител на Сектор за контрола на квалитет, Сектор Контрола за Квалитет) are refused.
_OLD_QC_TITLE = re.compile(r"Head of (?:QC|Quality Control)|\bQC Manager\b|\bQC Head\b|Сектор Контрола за Квалитет|"
                           r"Раководител(?:от|от на|от на Секторот)?(?: на)?(?: Секторот| Сектор)?(?: за)? (?:КК|контрола на квалитет)")

def analyse(path):
    d, txt = _text(path)
    parts = _xml_parts(path)
    doc = parts.get("word/document.xml", "")
    words = len(re.findall(r"\S+", txt)); chars = len(re.sub(r"\s+", "", txt))
    return dict(
        path=path, words=words, chars=chars, paras=len(d.paragraphs), tables=len(d.tables),
        omath=doc.count("<m:oMath"), figures=doc.count("<w:drawing"),
        min_half=_min_font(parts), min_body_half=_min_body_font(parts),
        cyr=bool(re.search(r"[Ѐ-ӿ]", txt)), lat=bool(re.search(r"[A-Za-z]", txt)),
        grammar_leak=(_GRAMMAR_LEAK.search(txt).group(0) if _GRAMMAR_LEAK.search(txt) else None),
        latex_leak=(_LATEX_LEAK.search(txt).group(0) if _LATEX_LEAK.search(txt) else None),
        old_title=(_OLD_QC_TITLE.search(txt).group(0) if _OLD_QC_TITLE.search(txt) else None),
    )

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("docx"); ap.add_argument("--source", action="append", default=[])
    ap.add_argument("--min-pt", type=float, default=6.0)
    # Body text floor (04.11.2026): 6 pt English did not survive print and scan; the template header keeps its 6 pt line.
    ap.add_argument("--body-min-pt", type=float, default=7.0)
    # From the DocEngine canon-2026-07 gate (09.10.2026): "true" makes a document missing a
    # language FAIL instead of WARN. Default "false" keeps the suite's CLI behaviour;
    # DocEngine's builder passes "true" (with a per-document opt-out).
    ap.add_argument("--require-bilingual", choices=("true", "false"), default="false")
    a = ap.parse_args()
    require_bl = a.require_bilingual == "true"
    r = analyse(a.docx); ok = True
    print(f"== VERIFY: {r['path']}")
    print(f"   paragraphs {r['paras']} · tables {r['tables']} · equations(oMath) {r['omath']} · figures {r['figures']}")
    print(f"   words {r['words']} · chars {r['chars']}")
    mnpt = (r['min_half']/2) if r['min_half'] else None
    floor_ok = (mnpt is None) or (mnpt >= a.min_pt)
    if mnpt is None:
        # No run or paragraph mark names a size: everything inherits from styles.xml, which this check does not
        # read. It used to print "min font None pt [OK]" as if the floor had been checked (review 19.10.2026).
        print("   min font: inherited (styles not checked)  [WARN]")
    else:
        print(f"   min font {mnpt} pt  [{'OK' if floor_ok else 'FAIL <%.0f pt'%a.min_pt}]")
    ok &= floor_ok
    bmn = (r['min_body_half']/2) if r['min_body_half'] else None
    if bmn is not None:
        bok = bmn >= a.body_min_pt
        print(f"   min body font {bmn} pt  [{'OK' if bok else 'FAIL <%.0f pt' % a.body_min_pt}]")
        ok &= bok
    if pp_assets is not None:
        env = pp_assets.check_environment()
        bad = pp_assets.audit_docx(a.docx)
        print(f"   render environment {'OK' if not env else 'FAIL'}")
        for e in env:
            print(f"     ! {e}")
        print(f"   glyph coverage {'OK' if not bad else 'FAIL'}")
        for face, miss, sample in bad:
            print(f"     ! {face} cannot render {miss!r}  e.g. {sample!r}")
        ok &= (not env) and (not bad)
    else:
        print("   glyph coverage SKIPPED (pp_assets unavailable)")
    if r['grammar_leak']:
        print(f"   grammar: the engine's markup printed as text, e.g. {r['grammar_leak']!r}  [FAIL]")
        ok = False
    if r['latex_leak']:
        print(f"   equations: LaTeX printed as text, e.g. {r['latex_leak'][:50]!r}  [FAIL]")
        ok = False
    if r['old_title']:
        print(f"   QC title: {r['old_title']!r} — write 'QC Department Manager' | 'Менаџер на Сектор Контрола на Квалитет'  [FAIL]")
        ok = False
    biling = r['cyr'] and r['lat']
    print(f"   bilingual MK+EN {'OK' if biling else ('FAIL (missing a language)' if require_bl else 'WARN (missing a language)')}")
    ok &= biling or not require_bl
    if a.source:
        sw = sc = 0
        for s in a.source:
            rs = analyse(s); sw += rs['words']; sc += rs['chars']
            print(f"   source {s}: words {rs['words']} · chars {rs['chars']}")
        fid = (r['words'] >= sw) and (r['chars'] >= sc)
        print(f"   FIDELITY (§5A) output>=source: words {r['words']}>={sw}, chars {r['chars']}>={sc}  [{'OK' if fid else 'FAIL'}]")
        ok &= fid
    print("RESULT:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
