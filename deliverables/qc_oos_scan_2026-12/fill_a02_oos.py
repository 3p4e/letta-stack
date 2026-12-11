"""QCSOP 019-A02 v02 (approved-draft template, Drive 1kf7rPLGMaqJK0mCkBfpTAJLSh9Y363Dj) for each OOS of the scan of 10.12.2026
(OOS_SCAN_2026-12-10.md). Only facts on record are written; investigation numbers, dates and risk levels not on record stay
blank, and the signature and date cells are left for the signatories. The template is copied unchanged.

  1  FB032601 (P060452) — foreign matter, CNP ППК26127
  2  Tranche 3 — loss on drying 12.41 %, in-house control check before shipment (28.10.2026)
  3–5 LabCore (receiving party), 12.11.2026 — refreshed from the forms of 12.11.2026 with the outcome the QC Department
      Manager gave on 11.12.2026: LabCore retested the three lots, all were cleared and released by LabCore.

    python3 fill_a02_oos.py TEMPLATE_QCSOP019-A02_v02.docx OUT_DIR
"""
import copy, os, sys
import docx
from docx.oxml.ns import qn

W14 = '{http://schemas.microsoft.com/office/word/2010/wordml}'
T, OUT = sys.argv[1], sys.argv[2]


def tcs(row): return list(row._tr.iter(qn('w:tc')))
def boxes(row): return [s for s in row._tr.iter(qn('w:sdt')) if s.find('.//' + W14 + 'checkbox') is not None]


def plain(row, i, on=True):
    a, b = ('☐', '☒') if on else ('☒', '☐'); n = -1
    for t in row._tr.iter(qn('w:t')):
        txt = t.text or ''
        for k, ch in enumerate(txt):
            if ch in '☐☒':
                n += 1
                if n == i:
                    t.text = txt[:k] + b + txt[k + 1:]; return
    raise IndexError(i)


def setbox(row, i, on=True):
    bx = boxes(row)
    if not bx:
        return plain(row, i, on)
    s = bx[i]; s.find('.//' + W14 + 'checked').set(W14 + 'val', '1' if on else '0')
    for t in s.iter(qn('w:t')):
        t.text = t.text.replace('☐' if on else '☒', '☒' if on else '☐')


def rpr_of(tc):
    r = tc.find('.//' + qn('w:r')); p = r.find(qn('w:rPr')) if r is not None else None
    return copy.deepcopy(p) if p is not None else None


def put(row, ci, text, like=0, newpara=False):
    cells = tcs(row); tc = cells[ci]; rp = rpr_of(cells[like])
    ps = tc.findall(qn('w:p'))
    if newpara or (''.join(t.text or '' for t in tc.iter(qn('w:t'))).strip() and ci != like):
        p = copy.deepcopy(ps[-1]); [p.remove(x) for x in list(p) if x.tag != qn('w:pPr')]; tc.append(p)
    else:
        p = ps[0]
    for k, line in enumerate(text.split('\n')):
        r = p.makeelement(qn('w:r'), {})
        if rp is not None: r.append(copy.deepcopy(rp))
        if k: r.append(r.makeelement(qn('w:br'), {}))
        t = r.makeelement(qn('w:t'), {qn('xml:space'): 'preserve'}); t.text = line; r.append(t); p.append(r)


def remark(row, text):
    """A remark cell that ships 'Н/П | N/A': replace that text with the remark (one paragraph per line)."""
    tc = tcs(row)[0]; rp = rpr_of(tc); ps = tc.findall(qn('w:p'))
    for p in ps[1:]: tc.remove(p)
    p = ps[0]; [p.remove(x) for x in list(p) if x.tag != qn('w:pPr')]
    for k, line in enumerate(text.split('\n')):
        r = p.makeelement(qn('w:r'), {})
        if rp is not None: r.append(copy.deepcopy(rp))
        if k: r.append(r.makeelement(qn('w:br'), {}))
        t = r.makeelement(qn('w:t'), {qn('xml:space'): 'preserve'}); t.text = line; r.append(t); p.append(r)


YES, NO, NA = 0, 1, 2
SIGN = {1: 'Blagoj Nikolov', 2: 'Jovana Romevska', 3: 'Sofija Petrova'}   # as on the A02 forms of 12.11.2026


def common(d, inv_note):
    t = d.tables; R = lambda i, j: t[i].rows[j]
    setbox(R(0, 1), 0)                                                       # OOS
    put(R(5, 0), 1, 'PP-OOx-2026-')                                           # number assigned by QA
    for tb, rows in ((23, (1, 2, 3)), (25, (1, 2, 3)), (26, (1,))):
        names = SIGN if tb != 26 else {1: 'Jovana Romevska'}
        for r in rows: put(R(tb, r), 1, names[r])
    return R


def fb032601():
    d = docx.Document(T); R = common(d, '')
    put(R(1, 0), 1, 'UKIM FF — Center for Natural Products (CNP)'); put(R(1, 0), 3, 'Mother Teresa 47, 1000 Skopje, MK')
    put(R(1, 1), 1, 'LT-083 (MKS EN ISO/IEC 17025)')
    put(R(2, 1), 1, 'Dry cannabis flower — Fat Bastard'); put(R(2, 1), 3, 'CNP ППК26127')
    put(R(2, 2), 1, 'FB032601 (P060452)'); put(R(2, 2), 3, 'Dry cannabis flower')
    put(R(2, 3), 1, 'Fat Bastard'); put(R(2, 4), 1, 'Not shipped under a CoQ; CoQ-PP_26-081 holds foreign matter [pending] (OI-16)')
    put(R(2, 4), 3, '02.07.2026 (received by CNP)')
    put(R(3, 0), 1, 'Foreign matter'); put(R(3, 0), 3, '0.08 %, seeds present — printed “Не одговара” (does not conform)')
    put(R(3, 1), 1, 'Ph. Eur. 2.8.2'); put(R(3, 1), 3, '≤ 2.0 % / 25–50 g; < 1 cm leaves, no seeds (QCSP 001)')
    put(R(3, 2), 1, '13.07.2026'); put(R(3, 2), 3, 'Seeds present; the specification allows none')
    setbox(R(4, 1), 3)                                                        # Other: foreign matter
    put(R(5, 0), 3, 'CNP certificate ППК26127, issued 21.07.2026'); put(R(5, 1), 1, '21.07.2026')
    setbox(R(6, 1), YES); setbox(R(6, 2), YES)
    remark(R(7, 1), 'CNP is accredited LT-083 (MKS EN ISO/IEC 17025); identification, foreign matter, loss on drying and cannabinoids are on its certificate. Supplier-list, QTA and audit status are not on the records used here.')
    setbox(R(8, 2), YES); setbox(R(8, 4), YES)
    remark(R(9, 1), 'Written result: certificate ППК26127 (21.07.2026). Results on it: identification A, B, C conform; foreign matter 0.08 % (seeds), does not conform; loss on drying 7.77 %; CBN 0.04 %; CBD 0.06 %; total THC 12.39 %.')
    remark(R(13, 1), 'The batch’s retest passed (internal certificate of analysis of the batch); deviation 06 of the 2026 deviation register closed. Foreign matter is tested for every production batch before packaging, and packaging does not start until the result conforms. The Drive eCoA index lists this result as “Conforms”; the certificate itself says it does not conform, and the certificate governs.')
    put(R(14, 1), 1, 'CNP'); put(R(14, 1), 2, '13.07.2026'); put(R(14, 1), 3, '0.08 %, seeds'); put(R(14, 1), 4, 'no seeds'); put(R(14, 1), 5, 'OOS')
    put(R(14, 2), 1, 'Purely Plant QC (in-house)'); put(R(14, 2), 3, 'Conforms'); put(R(14, 2), 4, 'no seeds'); put(R(14, 2), 5, 'Conforms')
    remark(R(24, 1), 'OOS on the external certificate (seeds in foreign matter); the batch retest conforms. The ruling on the lot and its CoQ (CoQ-PP_26-081, OI-16) rests with the Head of QC.')
    return d, 'QCSOP019-A02_P060452_FB032601_ForeignMatter_CNP.docx'


def t3_lod():
    d = docx.Document(T); R = common(d, '')
    put(R(1, 0), 1, 'Purely Plant QC Department (in-house)'); put(R(1, 0), 3, 'Kojlija 1043, Petrovec-Skopje, MK')
    put(R(1, 1), 1, 'N/A — in-house'); put(R(1, 1), 3, 'N/A — in-house')
    put(R(2, 1), 1, 'Dry cannabis flower, Tranche 3'); put(R(2, 1), 3, '1 of 14 samples')
    put(R(2, 2), 1, 'One Tranche 3 batch — not named in the records'); put(R(2, 2), 3, 'Dry cannabis flower')
    put(R(2, 4), 1, 'Before shipment; retested, conforms')
    put(R(3, 0), 1, 'Loss on drying'); put(R(3, 0), 3, '12.41 %')
    put(R(3, 1), 1, 'Ph. Eur. 2.2.32 — control check before shipment (orientation measurement)'); put(R(3, 1), 3, '≤ 12.0 % (QCSP 001)')
    put(R(3, 2), 1, '28.10.2026'); put(R(3, 2), 3, '+0.41 % above the limit')
    setbox(R(4, 0), 2)                                                        # Loss on drying
    put(R(5, 0), 3, 'In-house result'); put(R(5, 1), 1, '28.10.2026')
    for r in range(1, 7): setbox(R(6, r), NA)
    remark(R(7, 1), 'N/A — in-house test; no contract laboratory.')
    for r in range(1, 10): setbox(R(8, r), NA)
    remark(R(9, 1), 'N/A — in-house test.')
    for r in range(1, 9): setbox(R(10, r), NA)
    remark(R(13, 1), 'Control check before shipment of Tranche 3: 1 of 14 samples gave 12.41 %. The QC Department Manager (09.12.2026) classes it as an orientation measurement, not a release weighing. The batch was retested and conforms; all batches conform (deviation 11 of the 2026 register, closed). Loss on drying is weighed on the analytical balance with four decimals.')
    put(R(14, 1), 1, 'Purely Plant QC'); put(R(14, 1), 2, '28.10.2026'); put(R(14, 1), 3, '12.41 %'); put(R(14, 1), 4, '≤ 12.0 %'); put(R(14, 1), 5, 'OOS')
    put(R(14, 2), 1, 'Purely Plant QC'); put(R(14, 2), 3, 'Conforms'); put(R(14, 2), 4, '≤ 12.0 %'); put(R(14, 2), 5, 'Conforms')
    setbox(R(21, 1), 0)                                                       # RELEASE
    remark(R(22, 1), 'The retest conforms and all Tranche 3 batches conform; the batch was released with its shipment.')
    remark(R(24, 1), 'OOS at an in-house control check before shipment (orientation measurement); the retest conforms. Closed.')
    return d, 'QCSOP019-A02_T3_LoD_12-41_InHouse.docx'


LC = [
    dict(k='HPA', sev=4, prod='CAYN HD 20 % THC / 1 % CBD (Hazy Daze)', sid='VZ26/284 – 1/2 · 000042-V90 · 26-HD-035', test='E. coli',
         res='Detected in 1 g', lim='Absent in 1 g (Ph. Eur. 5.1.8 C)', pp='P050182 (HPA052501), T2', st='High Pro Amnesia', spec='Absent in 1 g',
         ours='IPH 948/1686/25 (17.09.2025): E. coli absent, BTGN < 10, TAMC 2.7 × 10⁴, TYMC 2.6 × 10⁴, Salmonella absent.'),
    dict(k='CJ', sev=5, prod="STEADY OGB 24 % THC / 1 % CBD (OG Banana's)", sid='VZ26/292 – 1/2 · 000031-V90 · 26-OGB-022', test='Bile-tolerant gram-negative bacteria',
         res='> 10 000 MPN/g', lim='≤ 10⁴ /g (Ph. Eur. 5.1.8 C)', pp='P050222 (CJ062501/1), T2', st='Cap Junky', spec='≤ 10⁴ /g',
         ours='IPH 1217/2168/25 (01.12.2025): BTGN < 10; IPH 535/1066/26 (31.08.2026): BTGN > 10³ and < 10⁴, TAMC 4.2 × 10³, TYMC < 10, E. coli and Salmonella absent.'),
    dict(k='CJ', sev=5, prod="STEADY OGB 18 % THC / 1 % CBD (OG Banana's)", sid='VZ26/304 – 1/2 · 000012-V90 · 26-OGB-049', test='Bile-tolerant gram-negative bacteria',
         res='> 10 000 MPN/g', lim='≤ 10⁴ /g (Ph. Eur. 5.1.8 C)', pp='P050212 (CJ062501-2), T1', st='Cap Junky', spec='≤ 10⁴ /g',
         ours='IPH 1032/1851/25 (17.10.2025): BTGN > 10³ and < 10⁴, TYMC 4.9 × 10⁴; IPH 534/1065/26 (31.08.2026): BTGN > 10³ and < 10⁴, TAMC 6.2 × 10³, TYMC 2.3 × 10², E. coli and Salmonella absent.'),
]


def labcore(b):
    d = docx.Document(T); R = common(d, '')
    setbox(R(0, 1), b['sev'])
    put(R(1, 0), 1, 'LabCore d.o.o. (customer’s laboratory)'); put(R(1, 0), 3, 'Dunajska cesta 238e, 1000 Ljubljana, SI')
    put(R(1, 1), 1, 'Not provided'); put(R(1, 1), 3, 'N/A — no contract with PP')
    put(R(1, 2), 1, 'Jaka Štirn, Head of Laboratory'); put(R(1, 2), 3, 'jaka.stirn@labcore.eu'); put(R(1, 2), 5, '+386 30 920 094')
    put(R(2, 1), 1, b['prod']); put(R(2, 1), 3, b['sid']); put(R(2, 2), 1, b['pp']); put(R(2, 2), 3, 'Dry cannabis flower (delivered product)')
    put(R(2, 3), 1, b['st']); put(R(2, 4), 1, 'Released, delivered to Versa Pharma; cleared and released by LabCore after retest')
    put(R(3, 0), 1, b['test']); put(R(3, 0), 3, b['res'])
    put(R(3, 1), 1, 'LabCore method, reference not provided'); put(R(3, 1), 3, b['lim'] + '; ours ' + b['spec'])
    put(R(3, 2), 3, 'Above limit at the first LabCore test; cleared at the LabCore retest')
    setbox(R(4, 0), 1)                                                        # Microbiology
    put(R(5, 0), 3, 'Via Versa Pharma to PP CEO; e-mail to LabCore, 12.11.2026'); put(R(5, 1), 1, '12.11.2026')
    for r in (3, 4, 5, 6): setbox(R(6, r), NA)
    remark(R(7, 1), 'N/A — LabCore is the laboratory of the customer (Versa Pharma), not a Purely Plant contract laboratory: no supplier approval, QTA or audit applies.')
    setbox(R(8, 2), YES)
    remark(R(9, 1), 'Result notified by e-mail (12.11.2026). LabCore retested the lot; the retest cleared it (QC Department Manager, 11.12.2026). Retest values and dates are not on the records used here.')
    setbox(R(10, 1), YES)
    remark(R(11, 1), 'LabCore retested the lot. The retest cleared it, and LabCore released the lot.')
    remark(R(13, 1), 'Our accredited results were in specification: ' + b['ours'] + ' All three Versa lots reported on 12.11.2026 were retested by LabCore and cleared; all Tranche 1 and 2 batches are released.')
    put(R(14, 1), 1, 'LabCore'); put(R(14, 1), 2, '12.11.2026'); put(R(14, 1), 3, b['res']); put(R(14, 1), 4, b['spec']); put(R(14, 1), 5, 'OOS')
    put(R(14, 2), 1, 'LabCore (retest)'); put(R(14, 2), 3, 'Cleared'); put(R(14, 2), 4, b['spec']); put(R(14, 2), 5, 'Conforms')
    setbox(R(21, 1), 0)                                                       # RELEASE
    remark(R(22, 1), 'LabCore’s retest cleared the lot and LabCore released it; our own accredited results were in specification.')
    remark(R(24, 1), 'OOS reported by the receiving party (LabCore) on 12.11.2026; LabCore’s retest cleared the lot, which LabCore released. Closed.')
    return d, 'QCSOP019-A02_%s_%s_Micro_LabCore.docx' % (b['pp'].split()[0], b['k'])


os.makedirs(OUT, exist_ok=True)
for make in [fb032601, t3_lod] + [lambda b=b: labcore(b) for b in LC]:
    d, name = make()
    d.save(os.path.join(OUT, name)); print(name)
