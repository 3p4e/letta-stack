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
    tc = tcs(row)[0]; rp = rpr_of(tc);
    if rp is not None:
        for x in rp.findall(qn('w:rFonts')): rp.remove(x)   # the N/A box is set in MS Gothic
    ps = tc.findall(qn('w:p'))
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
    # Sources: ППК26127 page text; coq_artifact_data.json (CoQ-PP_26-081); sector annual reports 2026 (warehouse, processing)
    d = docx.Document(T); R = base(d, 'PP-OOx-2026-001', HIGH, '11.01.2027', 'CNP certificate ППК26127, 21.07.2026', '21.07.2026 (date of certificate)')
    put(R(1, 0), 1, 'UKIM Faculty of Pharmacy — Center for Natural Products (CNP)'); put(R(1, 0), 3, 'Mother Teresa 47, 1000 Skopje, MK')
    put(R(1, 1), 1, 'LT-083'); put(R(1, 1), 3, 'QA to enter')
    put(R(1, 2), 1, 'Prof. Marija Karapandzova, quality responsible'); put(R(1, 2), 3, 'QA to enter'); put(R(1, 2), 5, '+389 23126024')
    put(R(2, 1), 1, 'Dry cannabis flower'); put(R(2, 1), 3, 'CNP ППК26127 (61.18 g)')
    put(R(2, 2), 1, 'FB032601 (P060452)'); put(R(2, 2), 3, 'Finished product')
    put(R(2, 3), 1, 'Fat Bastard'); put(R(2, 3), 3, 'On the sample label; not on the certificate')
    put(R(2, 4), 1, 'SHIPPED — sold to Bull Building, 05.11.2026'); put(R(2, 4), 3, '02.07.2026 (received by CNP)')
    put(R(3, 0), 1, 'Foreign matter'); put(R(3, 0), 3, '0.08 % — does not conform (cannabis seeds present)')
    put(R(3, 1), 1, 'Ph. Eur. 2.8.2'); put(R(3, 1), 3, '≤ 2.0 %, no seeds, no leaves > 1 cm')
    put(R(3, 2), 1, 'Completed 13.07.2026'); put(R(3, 2), 3, 'Seeds present; the mass limit itself is met')
    setbox(R(4, 1), 3)
    checks(R, 6, [YES, YES, NA, NA, NA, NA])
    remark(R(7, 1), 'Accreditation mark LT-083 is on the certificate; that the scope covers 2.8.2 is to be verified by QA. Supplier list, QTA, audit and GMP/GLP: QA records, to be completed by QA — N/A is a placeholder, not a finding.')
    checks(R, 8, [NA, YES, NO, YES, YES, NA, NA, NA, NA])
    remark(R(9, 1), 'Written notification is the certificate itself. No raw data are in the QC file. Whether CNP alerted PP within 24 h is not recorded. Methods are named on the certificate (2.8.23, 2.8.2, 2.2.32, 2.2.29). All other results on it are within the limits printed: identification conforms; LoD 7.77 %; CBN 0.04 %; CBD 0.06 %; THC 12.39 %.')
    checks(R, 10, [NO, NO, NO, NO, NA, NA, NA, NA])
    remark(R(11, 1), 'No contractor investigation is on file. The certificate’s conclusion is explicit: the sample does not conform “due to the established presence of cannabis seed”.')
    remark(R(11, 3), 'None given; the laboratory reports a finding in the sample, not a laboratory error.')
    remark(R(11, 5), 'None.')
    checks(R, 12, [NA, NA, NA, NA, NA, NA, NO, YES, NO])
    remark(R(13, 1), 'The in-house result (iCoA-PP_26-081, “Conforms”) was tested on 29.06.2026, BEFORE the CNP test was completed (13.07.2026). It is not evidence of a retest. The Head of QC states (23.12.2026) that the batch was retested internally and released with an iCoA; the dated record of that retest is to be attached. Microbiology, mycotoxins, metals and pesticides (IPH 433/0847/26, 3924/2026) conform. Transport, custody and sampling records were not reviewed. Retained samples: 1.151 kg in the vault.')
    put(R(14, 1), 1, 'CNP'); put(R(14, 1), 2, '13.07.2026'); put(R(14, 1), 3, '0.08 %, seeds'); put(R(14, 1), 4, 'No seeds'); put(R(14, 1), 5, 'OOS')
    put(R(14, 2), 1, 'Purely Plant QC'); put(R(14, 2), 2, 'To enter'); put(R(14, 2), 3, 'Conforms, per Head of QC'); put(R(14, 2), 4, 'No seeds'); put(R(14, 2), 5, 'Record due')
    put(R(14, 3), 1, '—'); put(R(14, 3), 2, '—'); put(R(14, 3), 3, '—'); put(R(14, 3), 4, '—'); put(R(14, 3), 5, '—')
    setbox(R(15, 2), 0)
    remark(R(17, 1), 'Root cause not yet established; the evidence points to seeds in the product, not to the laboratory. Impact: the lot was sold and issued to Bull Building on 05.11.2026 while this result was open and CoQ-PP_26-081 held foreign matter [pending]. A released product is affected, hence HIGH risk (QCSOP 019 § 6.2): QP notification within 24 h (A04 Part B). Impact boxes are left for the QP.')
    remark(R(22, 1), 'Per the Head of QC, the batch was retested internally, conforms and was released with an iCoA. RELEASE is ticked once the dated retest record is attached; until then the disposition is left open for the QP, together with the reason why the in-house result is accepted over the accredited one.')
    remark(R(24, 1), 'OPEN. CNP ППК26127 fails FB032601 on foreign matter because of cannabis seeds. Per the Head of QC, the internal retest conforms and the batch was released with an iCoA; it was shipped on 05.11.2026. To close: attach the dated retest record, and QP decision.')
    return d, 'QCSOP019-A02_PP-OOx-2026-001_FB032601_ForeignMatter_CNP.docx'


def borewell():
    # Source: GenLight report 700094-25/2026, six pages, read on Drive 23.12.2026
    d = docx.Document(T); R = base(d, 'PP-OOx-2026-002', MED, '21.01.2027', 'Report 700094-25/2026, 27.07.2026', '28.07.2026 (received by PP)')
    put(R(1, 0), 1, 'GenLight DOOEL Štip — Laboratory for testing food and water'); put(R(1, 0), 3, 'St. 852 No. 58, Skopje, MK')
    put(R(1, 1), 1, 'Accredited, ISO/IEC 17025:2018; number: QA to enter'); put(R(1, 1), 3, 'QA to enter (request 03-422/1, 21.07.2026)')
    put(R(1, 2), 1, 'Sašo Antevski, Microbiology Manager'); put(R(1, 2), 3, 'laboratorija@genlight.mk'); put(R(1, 2), 5, '+389 75 441 937')
    put(R(2, 1), 1, 'Borewell water'); put(R(2, 1), 3, 'BW-T162-002 (700094/775)')
    put(R(2, 2), 1, 'N/A — water sampling point'); put(R(2, 2), 3, 'Incoming material (water)')
    put(R(2, 3), 1, 'N/A'); put(R(2, 3), 3, '21.07.2026, 14:15')
    put(R(2, 4), 1, 'N/A — water source'); put(R(2, 4), 3, '21.07.2026, 15:00 (received by laboratory)')
    put(R(3, 0), 1, 'Microbiology and pH'); put(R(3, 0), 3, 'Counts 22 °C and 36 °C > 300 CFU/mL each; coliforms > 150 CFU/100 mL; P. aeruginosa > 150 CFU/250 mL; pH 6.33')
    put(R(3, 1), 1, 'ISO 6222; ISO 9308-1; ISO 16266; ISO 10523'); put(R(3, 1), 3, 'QCSPW 001, as printed on the report: 100/mL (22 °C); 20/mL (36 °C); 0/100 mL; 0/100 mL; pH 6.5–9.5')
    put(R(3, 2), 1, 'Started 21.07.2026'); put(R(3, 2), 3, 'Four microbiological limits exceeded; pH 0.17 below the minimum')
    setbox(R(4, 0), 1); setbox(R(4, 1), 3)
    checks(R, 6, [YES, YES, NA, NA, NA, NA])
    remark(R(7, 1), 'ISO/IEC 17025:2018 accreditation is stated on the report, and none of the failing methods is marked as non-accredited. Supplier list, QTA, audit and GMP/GLP: QA records, to be completed by QA — N/A is a placeholder, not a finding.')
    checks(R, 8, [YES, YES, NO, YES, YES, NA, NA, NA, NA])
    remark(R(9, 1), 'Report issued 27.07.2026 and marked received 28.07 (the handwritten year reads 2016). The Macedonian statement of conformity says the sample is NOT in accordance with QCSPW 001; the English microbiology sentence says it complies, and the English chemistry sentence is an unfilled template line. GenLight should issue a corrected report. No raw data on file.')
    checks(R, 10, [NO, NO, NO, NO, NA, NA, NA, NA])
    remark(R(11, 1), 'No laboratory investigation is on file.')
    remark(R(11, 3), 'None given.')
    remark(R(11, 5), 'None.')
    checks(R, 12, [YES, NA, YES, YES, NA, NA, NA, YES, NA])
    remark(R(13, 1), 'Sampled and transported by GenLight (Nikola Gogu); received after 45 minutes, condition acceptable; sterile bottle; testing started the same day. No transport temperature is printed. E. coli, intestinal enterococci and sulphite-reducing clostridia 0. The same point conformed on 05.06.2026 (CPH Kumanovo). No resample after 21.07.2026 has been found.')
    put(R(14, 1), 1, 'GenLight'); put(R(14, 1), 2, '21.07.2026'); put(R(14, 1), 3, 'See 1.4'); put(R(14, 1), 4, 'QCSPW 001'); put(R(14, 1), 5, 'OOS')
    put(R(14, 2), 1, '—'); put(R(14, 2), 2, '—'); put(R(14, 2), 3, 'No resample on file'); put(R(14, 2), 4, 'QCSPW 001'); put(R(14, 2), 5, 'Open')
    put(R(14, 3), 1, '—'); put(R(14, 3), 2, '—'); put(R(14, 3), 3, '—'); put(R(14, 3), 4, '—'); put(R(14, 3), 5, '—')
    setbox(R(15, 2), 0)
    remark(R(17, 1), 'Root cause not yet established. Conforming on 05.06.2026 and failing on 21.07.2026 shows a changed or variable source; sampling error is not excluded without a resample. Whether this water was used in production after 21.07.2026, and after what treatment, is not in the records reviewed. Impact boxes are left for QA.')
    remark(R(22, 1), 'NOT DECIDED — no batch to dispose of. For QA and management: the use of the well until it is treated, a resample of BW-T162-002, and the treatment itself. No disposition is ticked on purpose.')
    remark(R(24, 1), 'OPEN. Borewell BW-T162-002 fails QCSPW 001 on four microbiological parameters and pH. It cannot be closed before treatment, a conforming resample and an assessment of the water’s use since 21.07.2026.')
    return d, 'QCSOP019-A02_PP-OOx-2026-002_BorewellWater_GenLight.docx'


os.makedirs(OUT, exist_ok=True)
for make in (fb032601, borewell):
    d, name = make()
    d.save(os.path.join(OUT, name)); print(name)
