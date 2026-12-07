#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CoQ-PP_26-173 for JD032601 (P060472), and the internal-certificate issue date of -166 (CC042601).

    python3 tracker/apply_jd032601_coq173_2026-12-07.py --check   # writes nothing
    python3 tracker/apply_jd032601_coq173_2026-12-07.py --apply

**JD032601.** Head of QC, 22.10.2026: a production lot that gets a CoQ, `CoQ-PP_26-173` reserved, to be built
when the CNP potency certificate is filed (LAB_REQUESTS_JD032601_2026-10-22.tsv). It is filed: CNP (UKIM FF)
ППК26139 of 19.08.2026 (received 27.07.2026, completed 18.08.2026), Drive eCoA folder 1lm9Yt5jQ8IxZyuQa1Verm5iVfHF7q0cD,
_eCoA_DATABASE_INDEX row 525, RAGflow eCOA_INGEST bec4014eee50…. Read against the certificate image (03.12.2026):
identification Conforms, foreign matter "/" (conforms), loss on drying 7.61 %, Total CBN 0.11 %, Total CBD BLQ,
Total Δ9-THC 21.17 % on dry drug.

The lot's other two certificates, read from the RAGflow page-text cache (all_cert_texts_2026-10-22.json):
* IPH-MB 477/0929/26 of 04.08.2026 — TAMC 1.1 × 10³, TYMC 1.6 × 10³, bile-tolerant GNB < 10 CFU/g, E. coli and
  Salmonella absent; Ph. Eur. 5.1.8 cat. C; five parameters, so no 9.6/9.7 row (micro-panel ruling, 07.10.2026).
* IPH 4374/2026 of 11.08.2026, all four pages — 29 pesticide residues < 0,01 mg/kg; Pb 0,011, Cd 0,021, As 0,027,
  Hg 0,006 mg/kg; total aflatoxins < 2 µg/kg (AflaTest: the total only, so B1 and OTA are n/t; ruling 3).

The record follows -083 (JD022601, the same strain, the same CNP + IPH pattern):
* CNP tested identification A, B, C, foreign matter and loss on drying explicitly, so they cite ППК26139 and there
  is **no internal certificate** (ruling 6 of 26.09.2026; -075/-079/-080/-081…-083). `icoa_code` keeps the reserved
  number, as -083's does; no row cites it.
* Grade from the KVM4 potency builder (GET /api/specs/JD, read 07.12.2026): 22.00 ± 2.20, 19.80–24.19 % → JD-I,
  `JD_THC22 : CBD1`, QCSP_001_JD-I_v.01 (21.17 % inside the window). Spec attributes as -078 (JD-I).
* Issue date: seven days after the last external certificate (ППК26139, 19.08.2026) → 26.08.2026
  (`audit_empty_results.initial_issue`). Manufacture 24.06.2026, packaging 21.07.2026 (batch_dates_2026-09-10.csv).
* A `reg` entry with the three certificates, so the register's certificate list carries the lot.

**-166 (CC042601).** Its packaging date, 17.08.2026, came on 07.12.2026 from the signed reply of 02.12.2026
(Drive 20261202145355.pdf: T0 sampled 17.08.2026, chamber loaded 18.08.2026) into batch_dates_2026-09-10.csv and
the register (apply_batch_dates_2026-09-27.py: pk and icoa_tested). The register's iCoA issue date, 03.06.2026,
then fell before the iCoA's own test date, and with it the date rows 1, 2 and 7 give the iCoA. An initial iCoA is issued on its packaging date, as its sister lots'
are (-084: 13.08.2026 = packaging), so it becomes 17.08.2026, on the register and on those rows. Nothing of -166 has been issued.
"""
import argparse, copy, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAP = os.path.dirname(HERE)
REG = os.path.join(GAP, 'coq_artifact_data.json')

CNP = 'UKIM Faculty of Pharmacy — Center for Natural Products'
IPH = 'IPH — Institute of Public Health'
CNP_DOC, CNP_D = 'ППК26139', '19.08.2026'
MB_DOC, MB_D = '477/0929/26', '04.08.2026'
CT_DOC, CT_D = '4374/2026', '11.08.2026'
CNP_EXPL = 'covered — tested explicitly by CNP, ППК26139 (ruling 6 of 26.09.2026)'

RESULTS = {  # no: (res, doc, date, lab, fam, status)
    '1': ('Conforms | Одговара', CNP_DOC, CNP_D, CNP, 'UKIM CNP potency', CNP_EXPL),
    '2': ('Conforms | Одговара', CNP_DOC, CNP_D, CNP, 'UKIM CNP potency', CNP_EXPL),
    '3': ('Conforms | Одговара', CNP_DOC, CNP_D, CNP, 'UKIM CNP potency', 'covered'),
    '4': ('21.17', CNP_DOC, CNP_D, CNP, 'UKIM CNP potency', 'covered'),
    '5': ('< LOQ (below limit of quantification)', CNP_DOC, CNP_D, CNP, 'UKIM CNP potency', 'covered'),
    '6': ('0.11', CNP_DOC, CNP_D, CNP, 'UKIM CNP potency', 'covered'),
    '7': ('Conforms | Одговара', CNP_DOC, CNP_D, CNP, 'UKIM CNP potency', CNP_EXPL),
    '8': ('7.61', CNP_DOC, CNP_D, CNP, 'UKIM CNP potency', 'covered'),
    '9.1': ('1.1 × 10³ CFU/g', MB_DOC, MB_D, IPH, 'IJZ-MB microbiology', 'covered'),
    '9.2': ('1.6 × 10³ CFU/g', MB_DOC, MB_D, IPH, 'IJZ-MB microbiology', 'covered'),
    '9.3': ('< 10 CFU/g', MB_DOC, MB_D, IPH, 'IJZ-MB microbiology', 'covered'),
    '9.4': ('Absent', MB_DOC, MB_D, IPH, 'IJZ-MB microbiology', 'covered'),
    '9.5': ('Absent', MB_DOC, MB_D, IPH, 'IJZ-MB microbiology', 'covered'),
    '10.2': ('< 2', CT_DOC, CT_D, IPH, 'IPH mycotoxins, metals, pesticides', 'covered'),
    '11.1': ('0.011', CT_DOC, CT_D, IPH, 'IPH mycotoxins, metals, pesticides', 'covered'),
    '11.2': ('0.021', CT_DOC, CT_D, IPH, 'IPH mycotoxins, metals, pesticides', 'covered'),
    '11.3': ('0.027', CT_DOC, CT_D, IPH, 'IPH mycotoxins, metals, pesticides', 'covered'),
    '11.4': ('0.006', CT_DOC, CT_D, IPH, 'IPH mycotoxins, metals, pesticides', 'covered'),
    '12': ('< 0,01 mg/kg — all 29 residues', CT_DOC, CT_D, IPH, 'IPH mycotoxins, metals, pesticides', 'covered'),
}
# 9.6, 9.7 (not reported by 477/0929/26) and 10.1, 10.3 (AflaTest: total only) keep -083's status.

REG_ENTRY = {'cb': 'JD032601', 'pn': 'P060472', 'strain': 'Jelly Donuts', 'certs': [
    {'code': CNP_DOC, 'date': CNP_D, 'lab': CNP, 'fam': 'UKIM CNP potency', 'stab': False,
     'vals': {'E': '21.17', 'F': '≥ 5.00 %', 'G': 'BLQ (below limit of quantification)', 'H': '0.11', 'I': '7.61'},
     'flags': {}},
    {'code': CT_DOC, 'date': CT_D, 'lab': IPH, 'fam': 'IPH mycotoxins, metals, pesticides', 'stab': False,
     'vals': {'O': '<2', 'R': '0.011', 'S': '0.021', 'T': '0.027', 'U': '0.006', 'V': 'N.D.'}, 'flags': {}},
    {'code': MB_DOC, 'date': MB_D, 'lab': IPH, 'fam': 'IPH microbiology', 'stab': False,
     'vals': {'J': '1.1×10³', 'K': '1.6×10³', 'L': '<10', 'M': 'Одговара (absent)', 'N': 'Одговара (absent)'},
     'flags': {}},
]}


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--check', action='store_true')
    g.add_argument('--apply', action='store_true')
    a = ap.parse_args()
    d = json.load(open(REG, encoding='utf-8'))
    coqs = d['coqs']
    if any(c.get('regcode') == 'CoQ-PP_26-173' for c in coqs):
        sys.exit('CoQ-PP_26-173 is already on the register — nothing to do')
    if any(c.get('pp') == 'P060472' or c.get('cb') == 'JD032601' for c in coqs):
        sys.exit('a record for P060472 / JD032601 already exists')
    model = next(c for c in coqs if c.get('regcode') == 'CoQ-PP_26-083')
    jd1 = next(c for c in coqs if c.get('spec') == 'QCSP_001_JD-I_v.01')
    rec = copy.deepcopy(model)
    rec.update({'basis': CNP_D, 'issue': '26.08.2026', 'pp': 'P060472', 'cb': 'JD032601', 'grade': 'I', 'cls': 22,
                'thc': '21.17', 'spec': 'QCSP_001_JD-I_v.01', 'md': '24.06.2026', 'pk': '21.07.2026',
                'pcode': 'JD_THC22 : CBD1', 'spec_status': jd1['spec_status'], 'regcode': 'CoQ-PP_26-173',
                'icoa_code': 'iCoA-PP_26-173', 'icoa_issue': '', 'icoa_tested': '', 'last_external': CNP_D,
                'spc': copy.deepcopy(jd1['spc'])})
    crit4 = next(r['crit'] for r in jd1['rows'] if r['no'] == '4')
    for r in rec['rows']:
        r['also'] = ''
        if r['no'] == '4':
            r['crit'] = crit4
        if r['no'] in RESULTS:
            r['res'], r['doc'], r['dd'], r['lab'], r['fam'], r['st'] = RESULTS[r['no']]
    lo, hi = 19.80, 24.19
    assert lo <= 21.17 <= hi, 'THC outside JD-I'
    missing = sorted(set(RESULTS) - {r['no'] for r in rec['rows']})
    assert not missing, missing
    # -166's iCoA issue date (see the docstring)
    c166 = next(c for c in coqs if c.get('regcode') == 'CoQ-PP_26-166')
    if c166.get('pk') != '17.08.2026':
        sys.exit('-166 has no packaging date 17.08.2026 yet: run apply_batch_dates_2026-09-27.py --apply first')
    print('CoQ-PP_26-173  JD032601 / P060472  JD-I  21.17 %%  issue 26.08.2026  (%d rows)' % len(rec['rows']))
    for r in rec['rows']:
        print('   %-5s %-40s %-14s %s' % (r['no'], r['res'][:40], r['doc'], r['dd']))
    print('CoQ-PP_26-166  icoa_issue %s → 17.08.2026' % c166.get('icoa_issue'))
    if a.check:
        print('--check: nothing written')
        return
    c166['icoa_issue'] = '17.08.2026'
    for r in c166['rows']:  # the rows its iCoA covers (1, 2, 7) carry the iCoA's date
        if str(r.get('doc', '')).startswith('iCoA') and r.get('dd') == '03.06.2026':
            r['dd'] = '17.08.2026'
    at = max(i for i, c in enumerate(coqs) if c.get('regcode', '') <= 'CoQ-PP_26-173') + 1
    coqs.insert(at, rec)
    d['reg'].append(REG_ENTRY)
    with open(REG, 'w', encoding='utf-8') as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)
    print('written')


if __name__ == '__main__':
    main()
