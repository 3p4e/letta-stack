"""Second read of every certificate: each value v57 holds is looked for in the OCR text of the certificate's own scan
(eCoA database / SS eCoA database files, SHA-256 verified against _eCoA_DATABASE_INDEX.xlsx). Usage: verify_against_scans.py <ocr dir>
Writes VERIFICATION_2026-12-02.tsv. 'not found' is not an error by itself: it sends the certificate to a reading of the page image."""
import json, re, os, sys, csv, pathlib, collections, unicodedata
H = pathlib.Path(__file__).parent; OCR = sys.argv[1]
R = json.load(open(H/'dataset_long.json'))
TR = str.maketrans('КМГСЛоДПкм', 'KMGSLoDPkm')
norm = lambda c: re.sub(r'[/\s]', '-', c).replace('ППК', 'PPK').translate(TR).upper().replace('-ГС-', '-LOD-').replace('-GS-', '-LOD-')
files = {}
for f in os.listdir(OCR):
    m = re.match(r'^(.*)_(CNP|FHM|IJZ-MB|IJZ|NGP|DFL)_(.+)_(\d\d\.\d\d\.\d{4})\.txt$', f)
    if m: files.setdefault(norm(m.group(3)), []).append((f, m.group(1), m.group(4)))
    m = re.match(r'^STABILITY_.*_(PPK\d+)\.txt$', f)
    if m: files.setdefault(m.group(1), []).append((f, f.split('_')[2], ''))
SUP = str.maketrans('⁰¹²³⁴⁵⁶⁷⁸⁹', '0123456789')
def found(raw, text):
    t = re.sub(r'[ᴿᴰ*]', '', raw).split('(')[0].split('±')[0].strip()
    T = text.replace(',', '.')
    low = t.lower()
    if re.match(r'^(nd|n\.d|blq|<\s*loq|≤\s*loq)', low): return bool(re.search(r'ND|BLQ|LOQ|н\.\s*д|НД|Н\.Д|не е детект', text))
    if low.startswith('absent'): return bool(re.search(r'(?i)отсут|одговара|absent|нема|негатив', text))
    m = re.match(r'^<?\s*([0-9.]+)\s*×\s*10\^?([0-9⁰¹²³⁴⁵⁶⁷⁸⁹]+)', t)
    if m:
        a = m.group(1); a2 = a.rstrip('0').rstrip('.') if '.' in a else a
        return bool(re.search(r'(?<![0-9.])(%s|%s)\s*[xх×*]\s*10' % (re.escape(a), re.escape(a2)), T))
    m = re.match(r'^<\s*10', t)
    if m: return bool(re.search(r'[<‹]\s*10', T))
    m = re.match(r'^<?\s*([0-9]+\.?[0-9]*)', t)
    if m:
        a = m.group(1); alts = {a}
        if '.' in a: alts |= {a.rstrip('0').rstrip('.'), a + '0'}
        return any(re.search(r'(?<![0-9.])%s(?![0-9])' % re.escape(x), T) for x in alts)
    return None
out = []; byc = collections.defaultdict(list)
for r in R: byc[norm(r['code'])].append(r)
for code, recs in sorted(byc.items()):
    fl = files.get(code)
    if not fl:
        for r in recs: out.append([r['lot'], r['code'], r['par'], r['raw'], '', 'NO SCAN IN DATABASE', '']);
        continue
    for r in recs:
        best = None
        for f, lotname, fdate in fl:
            text = unicodedata.normalize('NFC', open(os.path.join(OCR, f), encoding='utf-8', errors='ignore').read())
            ok = found(r['raw'], text)
            lot_ok = (r['lot'] in f) or (r['cb'].replace('/', '-').replace('_', '-') in f.replace('_', '-'))
            d = '.'.join(reversed(r['cert_date'].split('-'))); date_ok = (fdate == d) if fdate else None
            cand = (f, 'found' if ok else 'not found' if ok is False else 'unparsed', 'lot ok' if lot_ok else 'LOT DIFFERS: file ' + lotname, '' if date_ok in (True, None) else 'DATE DIFFERS: file ' + fdate)
            if best is None or (cand[1] == 'found' and best[1] != 'found') or (lot_ok and 'DIFFERS' in best[2] and cand[1] == best[1]): best = cand
        out.append([r['lot'], r['code'], r['par'], r['raw'], best[0], best[1], '; '.join(x for x in best[2:] if x and x != 'lot ok')])
with open(H/'VERIFICATION_2026-12-02.tsv', 'w', newline='') as f:
    w = csv.writer(f, delimiter='\t'); w.writerow(['lot', 'certificate', 'parameter', 'value in v57', 'scan file', 'second read (OCR)', 'identity']); w.writerows(out)
c = collections.Counter(o[5] for o in out); print(c)
print('identity flags', collections.Counter(o[6].split(':')[0] for o in out if o[6]))
print('by parameter not found', collections.Counter(o[2] for o in out if o[5] == 'not found'))
print('certificates with something to look at', len({o[1] for o in out if o[5] != 'found' or o[6]}), 'of', len({o[1] for o in out}))
