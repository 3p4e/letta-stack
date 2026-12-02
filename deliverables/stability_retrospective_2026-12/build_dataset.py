"""Every external-certificate result of every lot, against lot age.

Permitted sources only (Head of QC, 02.12.2026):
  1. CoQ Analysis Master v57 (../qc_gap_analysis/tracker/CoQ_Analysis_Master_v57.xlsx)
       'CoQ Parameter Tracker v57' : EVERY VALUE - result, certificate, certificate date, laboratory
       'CoQ References'            : date the sample was received by the laboratory
       'CoQ Compilation (long)'    : method of each certificate (CNP: DAB or Ph. Eur.)
       'Batch Dates'               : packaging date
       'Batch Coverage'            : strain
  2. eCoA database (Drive eCoA_DATABASE): file name = P lot (cultivation batch)_LAB_code_date.
       Used for the lot a certificate belongs to where v57 holds sub-lots in one row (ECOA_LOT below).
  3. SS eCoA database (Drive SS_eCoA_DATABASE): the ten stability certificates; file name gives lot,
       time point and condition (SS below). Their values are those v57 holds for the same certificates.
No value is taken from any other record. No scan is re-read.
"""
import csv, re, json, datetime as dt, pathlib, collections, openpyxl
H = pathlib.Path(__file__).parent
WB = openpyxl.load_workbook(H/'../qc_gap_analysis/tracker/CoQ_Analysis_Master_v57.xlsx', read_only=True, data_only=True)
SUP = str.maketrans('⁰¹²³⁴⁵⁶⁷⁸⁹','0123456789')
# SS_eCoA_DATABASE, file names as listed on Drive on 02.12.2026: STABILITY_GrapePie_<lot>_m<month>_<condition>_<code>.pdf
SS = {'PPK26032': ('P050022', 6, '25C-60RH'), 'PPK26033': ('P050022', 6, '40C-75RH'), 'PPK26059': ('P050022', 9, '25C-60RH'),
      'PPK26034': ('P050072', 6, '25C-60RH'), 'PPK26035': ('P050072', 6, '40C-75RH'), 'PPK26060': ('P050072', 9, '25C-60RH'),
      'PPK26036': ('P050202', 3, '25C-60RH'), 'PPK26037': ('P050202', 3, '40C-75RH'), 'PPK26057': ('P050202', 6, '25C-60RH'), 'PPK26058': ('P050202', 6, '40C-75RH')}
# eCoA_DATABASE file names (Drive, 02.12.2026) for the two v57 rows that hold more than one P lot
ECOA_LOT = {'051-6-K-26': 'P060182', '051-6-LOD-26': 'P060182', '220-14-K-26': 'P060182', '220-14-M-26': 'P060182', '136-0233-26': 'P060182', '1060-2026': 'P060182',
            '227-16-K-26': 'P060142', '227-16-M-26': 'P060142', '550-1081-26': 'P060142',
            'PPK26111': 'P060422', '220-18-K-26': 'P060422', '220-18-M-26': 'P060422', '406-0789-26': 'P060422', '3662-2026': 'P060422',
            'PPK26113': 'P060412', '220-17-K-26': 'P060412', '220-17-M-26': 'P060412', '405-0788-26': 'P060412', '3660-2026': 'P060412',
            '220-16-K-26': 'P060362', '220-16-M-26': 'P060362', '365-0695-26': 'P060362'}
# Corrections from the verification against the scans, 02.12.2026 (VERIFICATION_2026-12-02.tsv):
#  - IPH 548/1079/26: v57 holds it under P050192; the eCoA database files it as 'P060192 (SJ112501)_IJZ-MB_548-1079-26_31.08.2026.pdf'
RELOT = {'548-1079-26': ('P060192', 'SJ112501', 'Sleepy Joe')}
#  - P050042: v57 holds a second set of microbiology values ("< 10 R") against IPH 2156/2025; that certificate (4 pages) reports no microbiology
NOT_ON_CERT = {('P050042', '2156-2025', p) for p in ('tamc', 'tymc', 'btgn', 'salm', 'ecoli')}
def d(s, fmt='%d.%m.%Y'):
    try: return dt.datetime.strptime(s.strip(), fmt).date()
    except Exception: return None
def num(s):
    """-> (value, censor): '' exact, '<' below the stated number, 'nd' not detected / below LOQ, 'range' between two powers of ten"""
    t = re.sub(r'[ᴿᴰ*]', '', str(s)).strip().replace(',', '.').replace(' x ', ' × ')
    low = t.lower()
    if low in ('nd', 'n.d.', 'n.d') or re.match(r'^(blq|<\s*loq|≤\s*loq)', low): return (0.0, 'nd')
    m = re.match(r'^<\s*10([0-9²³⁴⁵]?)\s*(and)?\s*>\s*10([0-9¹²³⁴⁵]?)', t)
    if m:
        a = int((m.group(1) or '1').translate(SUP)); b = int((m.group(3) or '1').translate(SUP)); lo, hi = sorted((a, b))
        return ((10**lo*10**hi)**0.5, 'range')
    cens = ''
    if t.startswith('<'): cens = '<'; t = t[1:].strip()
    m = re.match(r'^([0-9.]+)\s*×\s*10\^?([0-9⁰¹²³⁴⁵⁶⁷⁸⁹]+)', t)
    if m: return (float(m.group(1))*10**int(m.group(2).translate(SUP)), cens)
    m = re.match(r'^10([⁰¹²³⁴⁵⁶⁷⁸⁹]+)$', t)
    if m: return (10.0**int(m.group(1).translate(SUP)), cens)
    m = re.match(r'^([0-9]+\.?[0-9]*)(\s|%|\(|$)', t)
    if m: return (float(m.group(1)), cens)
    return (None, 'txt')
def ref(s):
    if not s: return None
    m = re.match(r'^(.*?),\s*\((\d\d\.\d\d\.\d{4})\)\s*\[([^\]]+)\](.*)$', str(s).strip(), re.S)
    return (m.group(1).strip(), d(m.group(2)), m.group(3), m.group(4).strip(' ·\n')) if m else None
TR = str.maketrans('КМГСЛоДПкм', 'KMGSLoDPkm')
norm = lambda c: re.sub(r'[/\s]', '-', c).replace('ППК', 'PPK').translate(TR).upper().replace('-ГС-', '-LOD-').replace('-GS-', '-LOD-')
pk = {}
for r in WB['Batch Dates'].iter_rows(min_row=2, values_only=True):
    if r[1] and isinstance(r[5], dt.datetime):
        for k in (r[1], r[2], r[8]):
            if k: pk.setdefault(str(k).strip(), r[5].date())
strain = {r[0]: r[2] for r in WB['Batch Coverage'].iter_rows(min_row=2, values_only=True) if r[0]}
recv = {}
for r in WB['CoQ References'].iter_rows(min_row=2, values_only=True):
    for m in re.finditer(r'([^;]+?)\s+(\d\d\.\d\d\.\d\d)(?=;|$)', r[5] or ''):
        recv.setdefault(norm(m.group(1).strip()), d(m.group(2), '%d.%m.%y'))
DAB = {norm(r[11]) for r in WB['CoQ Compilation (long)'].iter_rows(min_row=2, values_only=True) if r[6] == '4' and r[11] and 'DAB' in (r[8] or '')}
rows = list(WB['CoQ Parameter Tracker v57'].iter_rows(values_only=True))[4:]
SINGLE = {'thc': 15, 'cbd': 18, 'cbn': 21, 'lod': 27}; MICRO = {'tamc': 30, 'tymc': 31, 'btgn': 32, 'salm': 33, 'ecoli': 34}; MYCO = {'afb1': 36, 'afla': 37, 'ota': 38}
out = []; unparsed = []; unassigned = collections.Counter(); cu = p = None
for i, r in enumerate(rows):
    if r[0]: cu, p = r[0], (r[1] or '')
    if not r[3]: continue
    nxt = rows[i+1] if i+1 < len(rows) and not rows[i+1][3] else [None]*48
    multi = '/' in p and p.count('P') > 1
    def add(par, raw, rf):
        if raw in (None, '') or re.search(r'not on this|not reported|not ingested|MISSING|n/t|held for review', str(raw)) or not rf: return
        code, cdate, lab, note = rf; nc = norm(code)
        if lab == 'PP': return                                   # in-house record, not a certificate
        lot = (p if re.match(r'^P\d{6}$', p) else cu)
        if multi:
            lot = ECOA_LOT.get(nc)
            if lot is None: unassigned[code] += 1; return        # the eCoA database does not say which sub-lot
        if par in ('salm', 'ecoli'): v, cs = None, ('absent' if 'absent' in str(raw).lower() else 'CHECK')
        else:
            v, cs = num(raw)
            if v is None: unparsed.append((cu, par, raw)); return
        ss = SS.get(nc); rc = recv.get(nc); pkd = pk.get(lot) or pk.get(cu) or pk.get(cu.rstrip('*'))
        out.append(dict(lot=lot, cb=cu, strain=strain.get(cu, ''), par=par, raw=str(raw), value=v, cens=cs, code=code, cert_date=cdate.isoformat(),
            received=rc.isoformat() if rc else '', lab={'FHM-K': 'FHM', 'FHM-M': 'FHM', 'IJZ-MB': 'IPH', 'IJZ': 'IPH'}.get(lab, lab),
            method=('DAB' if nc in DAB else 'PhEur') if lab == 'CNP' else '', starred=int('starred' in note or '*' in cu),
            cond=('chamber ' + ss[2]) if ss else 'warehouse', ss_month=ss[1] if ss else '', packaged=pkd.isoformat() if pkd else ''))
    for par, c in SINGLE.items(): add(par, r[c], ref(r[c+1]))
    for par, c in MICRO.items(): add(par, r[c], ref(nxt[30]))
    for par, c in MYCO.items(): add(par, r[c], ref(nxt[36]))
# eCoA database, one certificate v57 does not hold (filed 14.10.2026): 'P050202 (GP062501)_CNP_PPK25312_13.10.2025.pdf',
# read from the Drive text layer on 02.12.2026: received 01.10.2025; loss on drying 6.21; CBN 0.03; Total CBD 0.05; Total THC 22.89
for par, raw in (('thc', '22.89'), ('cbd', '0.05'), ('cbn', '0.03'), ('lod', '6.21')):
    out.append(dict(lot='P050202', cb='GP062501', strain='Grape Pie', par=par, raw=raw, value=float(raw), cens='', code='ППК25312', cert_date='2025-10-13',
        received='2025-10-01', lab='CNP', method='DAB', starred=0, cond='warehouse', ss_month='', packaged=pk['P050202'].isoformat()))
for o in out:
    if not o['strain']: o['strain'] = {'P060142': 'Grapes And Cream', 'P060182': 'Grapes And Cream', 'P060362': 'Jelly Donuts', 'P060412': 'Jelly Donuts', 'P060422': 'Jelly Donuts', 'P060332': 'Cash Cow'}.get(o['lot'], strain.get(o['cb']) or 'not stated in v57')
for o in out:
    if norm(o['code']) in RELOT: o['lot'], o['cb'], o['strain'] = RELOT[norm(o['code'])]; o['packaged'] = pk[o['lot']].isoformat()
out = [o for o in out if (o['lot'], norm(o['code']), o['par']) not in NOT_ON_CERT]
seen = set(); ded = []
for o in out:
    k = (o['lot'], o['par'], norm(o['code']))
    if k not in seen: seen.add(k); ded.append(o)
out = ded
json.dump(out, open(H/'dataset_long.json', 'w'), ensure_ascii=False, indent=0)
with open(H/'dataset_long.tsv', 'w', newline='') as f:
    w = csv.DictWriter(f, out[0].keys(), delimiter='\t'); w.writeheader(); w.writerows(out)
if __name__ == '__main__':
    print(len(out), 'results;', len({o['lot'] for o in out}), 'lots;', len({norm(o['code']) for o in out}), 'certificates;', len({o['strain'] for o in out}), 'strains')
    print('by parameter', dict(collections.Counter(o['par'] for o in out))); print('by lab', dict(collections.Counter(o['lab'] for o in out)))
    print('chamber', sorted({(o['lot'], o['ss_month'], o['cond'], o['code']) for o in out if o['cond'] != 'warehouse'}))
    print('SS certificates not found in v57', sorted(set(SS) - {norm(o['code']) for o in out}))
    print('no packaging date', sorted({o['lot'] for o in out if not o['packaged']})); print('no strain', sorted({o['lot'] for o in out if not o['strain']}))
    print('sub-lot not stated by the eCoA database (left out)', dict(unassigned)); print('unparsed', unparsed)
    print('pathogen not absent', [(o['lot'], o['code'], o['raw']) for o in out if o['cens'] == 'CHECK'])
    for l in ('P050022', 'P050072', 'P050202'):
        print(l, [(o['par'], o['raw'], o['code'], o['cert_date'], o['cond']) for o in out if o['lot'] == l and o['par'] in ('thc',)])
