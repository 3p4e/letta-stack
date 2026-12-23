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



HIGH, MED = 4, 5
TODAY = '22.12.2026'
SIGN = {1: 'Blagoj Nikolov', 2: 'Jovana Romevska', 3: 'Sofija Petrova'}


def base(d, no, risk, due, notif, detected):
    t = d.tables; R = lambda i, j: t[i].rows[j]
    setbox(R(0, 1), 0); setbox(R(0, 1), risk)
    put(R(5, 0), 1, no); put(R(5, 0), 3, notif); put(R(5, 1), 1, detected); put(R(5, 1), 3, due); put(R(5, 2), 1, TODAY)
    for tb, rows in ((23, (1, 2, 3)), (25, (1, 2, 3))):
        for r in rows: put(R(tb, r), 1, SIGN[r])
    put(R(26, 1), 1, SIGN[2])
    return R


def checks(R, tb, vals):
    for r, v in enumerate(vals, 1):
        for k in range(3): setbox(R(tb, r), k, k == v)


def fb032601():
    d = docx.Document(T); R = base(d, 'PP-OOx-2026-001', MED, '21.01.2027', 'CNP certificate ППК26127, 21.07.2026', '21.07.2026')
    put(R(1, 0), 1, 'UKIM FF — Center for Natural Products (CNP)'); put(R(1, 0), 3, 'Mother Teresa 47, 1000 Skopje, MK')
    put(R(1, 1), 1, 'LT-083 (MKS EN ISO/IEC 17025)'); put(R(1, 1), 3, 'No contract number on record; certificates issued per order')
    put(R(1, 2), 1, 'CNP, Center for Natural Products'); put(R(1, 2), 3, '—'); put(R(1, 2), 5, '—')
    put(R(2, 1), 1, 'Dry cannabis flower — Fat Bastard (FB-IV)'); put(R(2, 1), 3, 'CNP ППК26127')
    put(R(2, 2), 1, 'FB032601 (P060452)'); put(R(2, 2), 3, 'Finished product (dry flower)')
    put(R(2, 3), 1, 'Fat Bastard'); put(R(2, 3), 3, 'Received by CNP 02.07.2026')
    put(R(2, 4), 1, 'Not released; CoQ-PP_26-081 holds foreign matter [pending] (OI-16)'); put(R(2, 4), 3, '02.07.2026')
    put(R(3, 0), 1, 'Foreign matter'); put(R(3, 0), 3, '0.08 %, seeds — printed “Не одговара” (does not conform)')
    put(R(3, 1), 1, 'Ph. Eur. 2.8.2'); put(R(3, 1), 3, 'QCSP 001 / FB-IV: ≤ 2.0 %, no seeds')
    put(R(3, 2), 1, '13.07.2026'); put(R(3, 2), 3, 'Certificate fails the lot on seeds although 0.08 % is below the 2.0 % limit (OI-16)')
    setbox(R(4, 1), 3)
    checks(R, 6, [YES, YES, NA, NA, NA, NA])
    remark(R(7, 1), 'CNP is accredited LT-083 (MKS EN ISO/IEC 17025); its certificate covers identification, foreign matter, loss on drying and cannabinoids. Supplier-list, QTA and audit status are held by the Head of QA and are not on the QC records used for this form (N/A).')
    checks(R, 8, [NA, YES, NA, YES, NA, NA, NA, NA, NA])
    remark(R(9, 1), 'The certificate itself (21.07.2026) is the only notification; CNP gave no separate 24-hour alert and sent no raw data. A chromatogram, instrument log, standard or SST does not exist for a gravimetric/visual foreign-matter test (N/A). Results on the certificate: identification A, B, C conform; foreign matter 0.08 % does not conform; loss on drying 7.77 %; CBN 0.04 %; CBD 0.06 %; total THC 12.39 %.')
    checks(R, 10, [NA, NA, NA, NA, NA, NA, NA, NA])
    remark(R(11, 1), 'No contractor investigation was requested: the certificate stands as issued.')
    remark(R(13, 1), 'N/A — no contractor investigation. Root cause on the contractor side: not stated. Proposed CAPA: none.')
    checks(R, 12, [NA, NA, NA, NA, NA, NA, YES, YES, YES])
    remark(R(13, 1), 'Internal test: the batch retest by the in-house QC laboratory conforms (internal certificate of analysis of FB032601). Historical data: the register row of FB032601 and OI-16 were reviewed; Fat Bastard foreign matter is tested for every production batch before packaging. Related batches: ППК26127 concerns FB032601 only. Transport, custody and sampling records for the CNP sample are not held in QC (N/A).')
    put(R(14, 1), 1, 'CNP'); put(R(14, 1), 2, '13.07.2026'); put(R(14, 1), 3, '0.08 %, seeds'); put(R(14, 1), 4, 'no seeds'); put(R(14, 1), 5, 'OOS')
    put(R(14, 2), 1, 'Purely Plant QC (in-house)'); put(R(14, 2), 2, 'Per internal CoA'); put(R(14, 2), 3, 'Conforms'); put(R(14, 2), 4, 'no seeds'); put(R(14, 2), 5, 'Conforms')
    put(R(14, 3), 1, '—'); put(R(14, 3), 3, 'No second retest'); put(R(14, 3), 5, 'N/A')
    setbox(R(15, 2), 0)   # Unknown
    setbox(R(16, 1), 1)   # compromised until ruled
    remark(R(17, 1), 'Root cause: not established. The gravimetric result (0.08 %) is within ≤ 2.0 %, so the certificate fails the lot on another criterion of Ph. Eur. 2.8.2 (seeds / leaf and stem size); the in-house retest conforms. CNP has to confirm the non-conformity or issue a corrected certificate (OI-16). Impact: the lot is not released and no CoQ has been issued, so no product reached a customer; CoQ-PP_26-081 prints foreign matter as [pending] until the ruling on ППК26127.')
    setbox(R(19, 1), 1)
    setbox(R(20, 1), 0)
    setbox(R(21, 2), 1)   # RETAIN
    remark(R(22, 1), 'Retained: the external certificate fails foreign matter while the in-house retest conforms. The lot stays on hold and its CoQ foreign-matter row stays [pending] until CNP confirms or corrects ППК26127 (OI-16); the Head of QC rules.')
    remark(R(24, 1), 'OOS on external certificate ППК26127 (foreign matter, seeds). In-house retest conforms; lot retained, CoQ-PP_26-081 row [pending]. Closure waits for CNP’s confirmation or corrected certificate. No CAPA required of the contractor; no change to CNP’s approved status proposed.')
    return d, 'QCSOP019-A02_PP-OOx-2026-001_FB032601_ForeignMatter_CNP.docx'


def borewell():
    d = docx.Document(T); R = base(d, 'PP-OOx-2026-002', MED, '21.01.2027', 'GenLight report 700094-25/2026, 27.07.2026', '27.07.2026')
    put(R(1, 0), 1, 'GenLight DOOEL Štip (accredited laboratory, food and water)'); put(R(1, 0), 3, 'Štip, MK')
    put(R(1, 1), 1, 'Accredited; number not on file'); put(R(1, 1), 3, 'No contract number on record')
    put(R(1, 2), 1, '—'); put(R(1, 2), 3, '—'); put(R(1, 2), 5, '—')
    put(R(2, 1), 1, 'Borewell water (incoming material, QCSPW 001)'); put(R(2, 1), 3, 'BW-T162-002')
    put(R(2, 2), 1, 'Not a production batch — borewell sampling point'); put(R(2, 2), 3, 'Water sample')
    put(R(2, 3), 1, 'N/A'); put(R(2, 3), 3, '21.07.2026')
    put(R(2, 4), 1, 'Water in use; treatment decision open'); put(R(2, 4), 3, 'Report of 27.07.2026')
    put(R(3, 0), 1, 'Microorganisms 22/36 °C; coliforms; P. aeruginosa; pH'); put(R(3, 0), 3, '> 300 CFU/mL; > 150 CFU/100 mL; > 150 CFU/250 mL; pH 6.33; E. coli and enterococci 0')
    put(R(3, 1), 1, 'Per GenLight report 700094-25/2026'); put(R(3, 1), 3, 'QCSPW 001')
    put(R(3, 2), 1, 'Sampled 21.07.2026'); put(R(3, 2), 3, 'Microbial counts and coliforms above QCSPW 001; same point conformed on 05.06.2026 (CPH Kumanovo)')
    setbox(R(4, 0), 1)
    checks(R, 6, [YES, YES, NA, NA, NA, NA])
    remark(R(7, 1), 'GenLight is an accredited food-and-water laboratory per its report. Supplier-list, QTA and audit status are held by the Head of QA (N/A here).')
    checks(R, 8, [NA, YES, NA, YES, NA, NA, NA, NA, NA])
    remark(R(9, 1), 'Written report 700094-25/2026 of 27.07.2026 attached. The report’s Macedonian and English conformity wording differ: the signed PDF governs. Chromatograms, standards and SST do not apply to culture counts.')
    checks(R, 10, [NA, NA, NA, NA, NA, NA, NA, NA])
    remark(R(11, 1), 'No contractor investigation requested: the result is a true measurement of the source.')
    remark(R(13, 1), 'N/A — no contractor investigation; no contractor CAPA.')
    checks(R, 12, [NA, NA, NA, NA, NA, NA, NA, YES, YES])
    remark(R(13, 1), 'Historical data: the same point conformed on 05.06.2026 (CPH Kumanovo), so the source varies. Related points: a borewell treatment decision covers the whole source. Sampling, transport and custody records are not held in QC (N/A).')
    put(R(14, 1), 1, 'GenLight'); put(R(14, 1), 2, '21.07.2026'); put(R(14, 1), 3, 'Counts above QCSPW 001'); put(R(14, 1), 4, 'QCSPW 001'); put(R(14, 1), 5, 'OOS')
    put(R(14, 2), 1, 'Not retested'); put(R(14, 2), 3, '—'); put(R(14, 2), 5, 'N/A')
    put(R(14, 3), 1, '—'); put(R(14, 3), 3, '—'); put(R(14, 3), 5, 'N/A')
    setbox(R(15, 1), 2)   # product issue (true OOS)
    setbox(R(16, 1), 1)
    remark(R(17, 1), 'Root cause: true OOS — variable microbiological quality of the borewell source (compliant 05.06.2026, non-compliant 21.07.2026) needing sanitation and regular monitoring. Impact: risk to production through water that fails QCSPW 001; no finished lot is shown to be affected. A water treatment decision and a monitoring plan are management’s.')
    setbox(R(19, 1), 1); setbox(R(20, 1), 0)
    setbox(R(21, 2), 1)
    remark(R(22, 1), 'Retained: the source does not meet QCSPW 001. Use of this water for production stays on hold until sanitation and a conforming re-sample are on file.')
    remark(R(24, 1), 'OOS of incoming water against QCSPW 001 (GenLight 700094-25/2026). Open: treatment of the well under management decision. CAPA: sanitation and routine monitoring, to be set by the Head of QA.')
    return d, 'QCSOP019-A02_PP-OOx-2026-002_BorewellWater_GenLight.docx'


LC = [
    dict(no='PP-OOx-2026-003', sev=HIGH, due='11.01.2027', k='HPA', prod='CAYN HD 20 % THC / 1 % CBD (Hazy Daze)', sid='VZ26/284 – 1/2 · 000042-V90 · 26-HD-035', test='E. coli',
         res='Detected in 1 g', lim='Absent in 1 g (Ph. Eur. 5.1.8 C)', pp='P050182 (HPA052501), T2', st='High Pro Amnesia', spec='Absent in 1 g',
         ours='IPH 948/1686/25 (17.09.2025): E. coli absent, BTGN < 10, TAMC 2.7 × 10⁴, TYMC 2.6 × 10⁴, Salmonella absent.'),
    dict(no='PP-OOx-2026-004', sev=MED, due='21.01.2027', k='CJ', prod="STEADY OGB 24 % THC / 1 % CBD (OG Banana's)", sid='VZ26/292 – 1/2 · 000031-V90 · 26-OGB-022', test='Bile-tolerant gram-negative bacteria',
         res='> 10 000 MPN/g', lim='≤ 10⁴ /g (Ph. Eur. 5.1.8 C)', pp='P050222 (CJ062501/1), T2', st='Cap Junky', spec='≤ 10⁴ /g',
         ours='IPH 1217/2168/25 (01.12.2025): BTGN < 10; IPH 535/1066/26 (31.08.2026): BTGN > 10³ and < 10⁴, TAMC 4.2 × 10³, TYMC < 10, E. coli and Salmonella absent.'),
    dict(no='PP-OOx-2026-005', sev=MED, due='21.01.2027', k='CJ2', prod="STEADY OGB 18 % THC / 1 % CBD (OG Banana's)", sid='VZ26/304 – 1/2 · 000012-V90 · 26-OGB-049', test='Bile-tolerant gram-negative bacteria',
         res='> 10 000 MPN/g', lim='≤ 10⁴ /g (Ph. Eur. 5.1.8 C)', pp='P050212 (CJ062501-2), T1', st='Cap Junky', spec='≤ 10⁴ /g',
         ours='IPH 1032/1851/25 (17.10.2025): BTGN > 10³ and < 10⁴, TYMC 4.9 × 10⁴; IPH 534/1065/26 (31.08.2026): BTGN > 10³ and < 10⁴, TAMC 6.2 × 10³, TYMC 2.3 × 10², E. coli and Salmonella absent.'),
]


def labcore(b):
    d = docx.Document(T); R = base(d, b['no'], b['sev'], b['due'], 'E-mail via Versa Pharma, 12.11.2026', '12.11.2026')
    put(R(1, 0), 1, 'LabCore d.o.o. (customer’s laboratory)'); put(R(1, 0), 3, 'Dunajska cesta 238e, 1000 Ljubljana, SI')
    put(R(1, 1), 1, 'Not provided'); put(R(1, 1), 3, 'N/A — no contract between PP and LabCore')
    put(R(1, 2), 1, 'Jaka Štirn, Head of Laboratory'); put(R(1, 2), 3, 'jaka.stirn@labcore.eu'); put(R(1, 2), 5, '+386 30 920 094')
    put(R(2, 1), 1, b['prod']); put(R(2, 1), 3, b['sid']); put(R(2, 2), 1, b['pp']); put(R(2, 2), 3, 'Dry cannabis flower (delivered product)')
    put(R(2, 3), 1, b['st']); put(R(2, 3), 3, 'Not on record'); put(R(2, 4), 1, 'Released and delivered to Versa Pharma'); put(R(2, 4), 3, 'Not on record')
    put(R(3, 0), 1, b['test']); put(R(3, 0), 3, b['res'])
    put(R(3, 1), 1, 'LabCore method (reference not provided)'); put(R(3, 1), 3, b['lim'])
    put(R(3, 2), 1, 'Not provided'); put(R(3, 2), 3, 'Above the limit at the first LabCore test; cleared at LabCore’s retest')
    setbox(R(4, 0), 1)
    checks(R, 6, [NA, NA, NA, NA, NA, NA])
    remark(R(7, 1), 'N/A — LabCore is the laboratory of the customer (Versa Pharma), not a Purely Plant contract laboratory: no supplier approval, QTA or audit applies.')
    checks(R, 8, [NA, YES, NO, NO, NO, NA, NA, NA, NA])
    remark(R(9, 1), 'Result notified in writing by e-mail on 12.11.2026. LabCore sent no raw data, CoA or method reference. No chromatograms, standards or SST for a culture test.')
    checks(R, 10, [YES, NA, NO, NA, YES, NO, NA, NO])
    remark(R(11, 1), 'LabCore retested the lot; the retest cleared it and LabCore released the lot (reported to the QC Department Manager, 11.12.2026). Retest values and date are not on record.')
    remark(R(13, 1), 'Root cause: not reported by LabCore. Proposed CAPA: none reported.')
    checks(R, 12, [NA, NA, NA, NA, NA, NA, YES, YES, YES])
    remark(R(13, 1), 'Internal test passing: our accredited IPH results are in specification — ' + b['ours'] + ' Historical data reviewed (above). Related batches: all three Versa lots reported on 12.11.2026 were evaluated; all Tranche 1 and 2 batches are released. Sampling and transport at LabCore are not Purely Plant’s records (N/A).')
    put(R(14, 1), 1, 'LabCore'); put(R(14, 1), 2, '12.11.2026'); put(R(14, 1), 3, b['res']); put(R(14, 1), 4, b['spec']); put(R(14, 1), 5, 'OOS')
    put(R(14, 2), 1, 'LabCore (retest)'); put(R(14, 2), 2, 'After 12.11.2026'); put(R(14, 2), 3, 'Cleared (value not provided)'); put(R(14, 2), 4, b['spec']); put(R(14, 2), 5, 'Conforms')
    put(R(14, 3), 1, '—'); put(R(14, 3), 3, 'No second retest'); put(R(14, 3), 5, 'N/A')
    setbox(R(15, 2), 0)
    setbox(R(16, 1), 0); setbox(R(16, 2), 0)
    remark(R(17, 1), 'Root cause: not identified; the cause at LabCore was not reported. Our IPH results for the lot are in specification and LabCore’s own retest cleared it, so the first LabCore result is not confirmed. Impact: none — the lot is released and delivered, and all Tranche 1 and 2 batches remain released.')
    setbox(R(19, 1), 0); setbox(R(19, 2), 0)
    setbox(R(21, 1), 0)
    remark(R(22, 1), 'Release maintained: the lot conforms on our accredited IPH results and on LabCore’s retest; LabCore released it.')
    remark(R(24, 1), 'OOS reported by the receiving party on 12.11.2026 for ' + b['test'] + '. LabCore’s retest cleared the lot and LabCore released it; our IPH results are in specification. No contractor CAPA applies (customer laboratory). Closed.')
    return d, 'QCSOP019-A02_%s_%s_Micro_LabCore.docx' % (b['no'], b['pp'].split()[0])


os.makedirs(OUT, exist_ok=True)
for make in [fb032601, borewell] + [lambda b=b: labcore(b) for b in LC]:
    d, name = make()
    d.save(os.path.join(OUT, name)); print(name)
