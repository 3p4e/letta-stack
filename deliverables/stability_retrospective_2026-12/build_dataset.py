"""Every external-certificate result of every lot, against lot age.

Sources (no scan is re-read; every value below passed the desk's two reads when it entered the register):
  ../qc_gap_analysis/coq_artifact_data.json
      'coqs' : per lot and certificate of quality, the result, the certificate it comes from, its date and laboratory
               (the lot assignment and the rulings of the Head of QC are already applied here) - governs on a conflict
      'reg'  : per lot, every certificate on file with its values (adds repeat samples and the stability time points)
  ../qc_gap_analysis/tracker/CoQ_Analysis_Master_v57.xlsx 'CoQ References' : date received by the laboratory
  ../qc_gap_analysis/tracker/batch_dates.csv : packaging dates where the register has none
In-house records (Purely Plant, no certificate code) are not certificates (ruling of 17.09.2026) and are left out.
"""
import csv, re, json, datetime as dt, pathlib, collections, openpyxl
H = pathlib.Path(__file__).parent
A = json.load(open(H/'../qc_gap_analysis/coq_artifact_data.json'))
SUP = str.maketrans('⁰¹²³⁴⁵⁶⁷⁸⁹','0123456789')
def d(s, fmt='%d.%m.%Y'):
    try: return dt.datetime.strptime(s.strip(), fmt).date()
    except Exception: return None
def num(s):
    """-> (value, censor): '' exact, '<' below the stated number, 'nd' not detected / below LOQ, 'range' between two powers of ten"""
    t = re.sub(r'[ᴿᴰ*]', '', str(s)).split('|')[0].strip().replace(',', '.').replace(' x ', ' × ').replace('·10^', '×10').replace('·', '×')
    low = t.lower()
    if re.match(r'^(nd|n\.d\.?|н\.д\.?|blq|<\s*loq|≤\s*loq)', low): return (0.0, 'nd')
    m = re.match(r'^<\s*10\^?([0-9²³⁴⁵]?)\s*(and|и)?\s*>\s*10\^?([0-9¹²³⁴⁵]?)', t)
    if m:
        a = int((m.group(1) or '1').translate(SUP)); b = int((m.group(3) or '1').translate(SUP)); lo, hi = sorted((a, b))
        return ((10**lo*10**hi)**0.5, 'range')
    cens = ''
    if t.startswith('<'): cens = '<'; t = t[1:].strip()
    m = re.match(r'^([0-9.]+)\s*×\s*10\^?([0-9⁰¹²³⁴⁵⁶⁷⁸⁹]+)', t)
    if m: return (float(m.group(1))*10**int(m.group(2).translate(SUP)), cens)
    m = re.match(r'^10\^?([0-9⁰¹²³⁴⁵⁶⁷⁸⁹]+)$', t)
    if m: return (10.0**int(m.group(1).translate(SUP)), cens)
    m = re.match(r'^([0-9]+\.?[0-9]*)(\s|%|\(|—|$)', t)
    if m: return (float(m.group(1)), cens)
    return (None, 'txt')
norm = lambda c: re.sub(r'[/\s]', '-', c).replace('ППК', 'PPK').upper()
INHOUSE = re.compile(r'^(iCoA|PP CoA|n/a|In-house|—)')
NO = {'4':'thc','5':'cbd','6':'cbn','8':'lod','9.1':'tamc','9.2':'tymc','9.3':'btgn','9.4':'salm','9.5':'ecoli','10.1':'afb1','10.2':'afla','10.3':'ota'}
COL = {'E':'thc','G':'cbd','H':'cbn','I':'lod','J':'tamc','K':'tymc','L':'btgn','M':'salm','N':'ecoli','O':'afla','P':'afb1','Q':'ota'}
LAB = lambda s: 'CNP' if 'UKIM' in s else 'FHM' if 'Farmahem' in s else 'IPH' if 'IPH' in s else 'NGP' if 'New Garden' in s or 'NGP' in s else 'DFL' if 'Phyto' in s else s
wb = openpyxl.load_workbook(H/'../qc_gap_analysis/tracker/CoQ_Analysis_Master_v57.xlsx', read_only=True, data_only=True)
recv = {}
for r in wb['CoQ References'].iter_rows(min_row=2, values_only=True):
    for m in re.finditer(r'([^;]+?)\s+(\d\d\.\d\d\.\d\d)(?=;|$)', r[5] or ''):
        recv.setdefault(norm(m.group(1).strip()), d(m.group(2), '%d.%m.%y'))
pk = {}
for r in csv.DictReader(open(H/'../qc_gap_analysis/tracker/batch_dates.csv')):
    for k in (r['cu_batch'], r['p_batch']):
        if k and d(r['packaging_from']): pk.setdefault(k.strip(), d(r['packaging_from']))
lots = {}                                   # lot key -> identity
cb2lot = {}
for c in A['coqs']:
    key = c['pp'] if re.match(r'^P\d{6}$', c['pp'] or '') else c['cb']
    L = lots.setdefault(key, dict(lot=key, cb=c['cb'], strain=c['strain'], packaged=None))
    if d(c.get('pk') or ''): L['packaged'] = L['packaged'] or d(c['pk'])
    cb2lot[c['cb']] = key
rec = {}; conflicts = []; unparsed = []
def put(lot, par, raw, code, cdate, lab, src, series=''):
    if INHOUSE.match(code) or not cdate: return
    if par in ('salm', 'ecoli'):
        v, cs = None, ('absent' if re.search(r'absent|отсут|одговара|conform', str(raw).lower()) else 'CHECK')
    else:
        v, cs = num(raw)
        if v is None: unparsed.append((lot, par, raw, code)); return
    k = (lot, par, norm(code))
    if k in rec:
        o = rec[k]
        if o['value'] != v and src == 'reg': conflicts.append((lot, par, code, o['raw'], raw))
        return
    rc = recv.get(norm(code))
    rec[k] = dict(lot=lot, cb=lots[lot]['cb'], strain=lots[lot]['strain'], par=par, raw=str(raw), value=v, cens=cs, code=code, cert_date=cdate.isoformat(),
                  received=rc.isoformat() if rc else '', lab=LAB(lab), series=series, source=src,
                  packaged=(lots[lot]['packaged'] or pk.get(lot) or pk.get(lots[lot]['cb']) or ''))
    if rec[k]['packaged']: rec[k]['packaged'] = rec[k]['packaged'].isoformat()
SKIP = re.compile(r'n/t|pending|not tested|awaiting|^\[|^$')
for c in A['coqs']:
    if c.get('reg_issuable') == 'withdrawn': continue
    lot = cb2lot[c['cb']] if not re.match(r'^P\d{6}$', c['pp'] or '') else c['pp']
    for r in c['rows']:
        if r['no'] in NO and r.get('doc') and not SKIP.search(r.get('res') or ''):
            put(lot, NO[r['no']], r['res'], r['doc'], d(r.get('dd') or ''), r.get('lab') or '', 'coq', c['t'].split(' —')[0])
REGFIX = {'GRC102501-2': 'GRC102501/2', 'JD012603-02': 'JD012603/02', 'JD012603-02V': 'JD012603/02V'}
for b in A['reg']:
    cb = REGFIX.get(b['cb'], b['cb'])
    lot = b['pn'] if b['pn'] in lots else cb2lot.get(cb)
    if lot is None:
        lot = b['pn'] or cb; lots[lot] = dict(lot=lot, cb=cb, strain=b['strain'], packaged=None)
    for c in b['certs']:
        for col, par in COL.items():
            if col in c['vals'] and not SKIP.search(c['vals'][col]):
                put(lot, par, c['vals'][col], c['code'], d(c['date']), c['lab'], 'reg', 'stability' if c['stab'] else '')
starred = set()
for r in wb['CoQ Parameter Tracker v57'].iter_rows(min_row=5, values_only=True):
    for c in r:
        if c and 'starred' in str(c):
            m = re.match(r'^(.*?),\s*\(', str(c).strip())
            if m: starred.add(norm(m.group(1)))
for o in rec.values(): o['starred'] = int(norm(o['code']) in starred)
out = sorted(rec.values(), key=lambda r: (r['lot'], r['par'], r['cert_date']))
STR = {'OrangePunchMimosa':'Orange Punch Mimosa','HighProAmnesia':'High Pro Amnesia','Jokerz31':'Jokerz 31','Jelly Donutz':'Jelly Donuts'}
for o in out: o['strain'] = STR.get(o['strain'], o['strain'])
json.dump(out, open(H/'dataset_long.json', 'w'), ensure_ascii=False, indent=0)
with open(H/'dataset_long.tsv', 'w', newline='') as f:
    w = csv.DictWriter(f, out[0].keys(), delimiter='\t'); w.writeheader(); w.writerows(out)
if __name__ == '__main__':
    print(len(out), 'results;', len({o['lot'] for o in out}), 'lots;', len({norm(o['code']) for o in out}), 'certificates;', len({o['strain'] for o in out}), 'strains')
    print('by parameter', dict(collections.Counter(o['par'] for o in out)))
    print('starred (experimental) certificates', sorted({o['code'] for o in out if o['starred']}))
    print('by lab', dict(collections.Counter(o['lab'] for o in out)))
    print('no packaging date', sorted({o['lot'] for o in out if not o['packaged']}))
    print('no received date', len({o['code'] for o in out if not o['received']}), 'certificates')
    print('unparsed', unparsed)
    print('conflicts (register row kept)', conflicts)
    print('pathogen not absent', [(o['lot'], o['code'], o['raw']) for o in out if o['cens']=='CHECK'])
