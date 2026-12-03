"""Three-point stability study on the one lot, outside the Grape Pie lots already in SSR 1, that has three separate testing time points. Values: dataset_long.json (v57, verified
against the scans) and, where marked, read on the page image of the certificate in the eCoA / SS eCoA database on 02-03.12.2026."""
import json, math, sys, pathlib, datetime as dt
H = pathlib.Path(__file__).parent
sys.path.insert(0, str(H/'../../pp-document-suite/scripts'))
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm
import pp_report as pr, pp_assets
R = json.load(open(H/'dataset_long.json')); RES = json.load(open(H/'results.json')); I = RES['ich']
f1 = lambda x: f'{x:.1f}'; f2 = lambda x: f'{x:.2f}'; sg = lambda x: f'{x:+.2f}'
def val(lot, code, par):
    v = [o for o in R if o['lot'] == lot and o['code'] == code and o['par'] == par]
    return v[0] if v else None
def raw(lot, code, par):
    o = val(lot, code, par); return o['raw'].replace(' ᴰ', '').replace(' ᴿ', '').replace('**', '') if o else '—'
D = lambda s: dt.date(*map(int, reversed(s.split('.'))))
mo = lambda a, b: (D(b) - D(a)).days/30.4375
# ---- the lots. recv = date received by the laboratory as printed on the certificate (read on the page image)
WIN = {'P050022': (22.00, 25.99), 'P050072': (22.00, 25.99), 'P050202': (22.00, 25.99), 'P060202': (24.20, 27.79)}
GP = {  # 25 C / 60 % RH; THCA and D9-THC read on the page image
 'P050022': dict(cb='GP0824_02', packaged='03.06.2025', pts=[('0', 'ППК25174', '23.06.2025', 25.39, 0.92), ('6', 'ППК26032', '23.02.2026', 10.34, 12.23), ('9', 'ППК26059', '21.04.2026', 13.22, 11.49)]),
 'P050072': dict(cb='GP0824_03', packaged='14.07.2025', pts=[('0', 'ППК25175', '23.06.2025', 28.03, 0.86), ('6', 'ППК26034', '23.02.2026', 16.70, 9.97), ('9', 'ППК26060', '21.04.2026', 12.36, 15.14)]),
 'P050202': dict(cb='GP062501', packaged='30.10.2025', pts=[('0', 'ППК25312', '01.10.2025', 25.32, 0.69), ('3', 'ППК26036', '23.02.2026', 17.03, 7.90), ('6', 'ППК26057', '21.04.2026', 12.57, 13.49)])}
ACC = {'P050022': [('6', 'ППК26033')], 'P050072': [('6', 'ППК26035')], 'P050202': [('3', 'ППК26037'), ('6', 'ППК26058')]}
J = dict(packaged='17.04.2026', pts=[('051-5-К-26', '23.02.2026', 25.27, 1.55, 'aluminium'), ('100-1-К-26', '26.03.2026', 20.21, 1.24, 'plastic'), ('227-14-К-26', '24.08.2026', 23.85, 1.46, 'aluminium')])
def inwin(lot, y): return WIN[lot][0] <= y <= WIN[lot][1]
# ---- document helpers
d = Document(pp_assets.TEMPLATE); pr.wipe_body(d); pr.swap_header(d, '', 'THREE-POINT STABILITY STUDY', '', 'DRAFT', '', '')
for r_ in d.sections[0].header.tables[0].cell(0, 1).paragraphs[1].runs[3:]: r_.text = ''
def H1(n, t):
    p = d.add_paragraph(); pr.sp(p, 12, 6); pr.rin(p, f'{n}.  {t}', 15, pr.NAVY, bold=True); pr._outline(p, 0); p.paragraph_format.keep_with_next = True
def H2(n, t):
    p = d.add_paragraph(); pr.sp(p, 8, 3); pr.rin(p, f'{n}  {t}', 12, pr.NAVY, bold=True); pr._outline(p, 1); p.paragraph_format.keep_with_next = True
def P(t, after=4):
    p = d.add_paragraph(); pr.sp(p, 0, after, line=1.08); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY; pr.rin(p, t, 10, pr.BLACK)
def B(t):
    p = d.add_paragraph(); pr.sp(p, 0, 2, line=1.05); p.paragraph_format.left_indent = Cm(0.5); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pr.rin(p, '•  ', 10, pr.NAVY, bold=True); pr.rin(p, t, 10, pr.BLACK)
def N(t):
    p = d.add_paragraph(); pr.sp(p, 2, 6); pr.rin(p, t, 8, pr.GREY, ital=True)
def TB(head, rows, w, sz=8):
    t = d.add_table(rows=len(rows)+1, cols=len(head))
    for j, h in enumerate(head): pr.cellfmt(t.cell(0, j), h, None, sz, pr.WHITE, bold=True, fill=pr.NAVYF)
    for i, r_ in enumerate(rows, 1):
        for j, v in enumerate(r_): pr.cellfmt(t.cell(i, j), str(v), None, sz, pr.BLACK, bold=(j == 0), fill=('F4F7FA' if i % 2 == 0 else None))
    pr.fixed(t, w); pr.borders(t); pr._repeat_header(t); d.add_paragraph()
PACK = 'Triplex alu bag PET 12 · ALU 7 · PE 80, 300 × 500 mm, net 400.0 g ± 3 %; vacuum-packed, flushed with nitrogen, heat-sealed'
pr.cover_page(d, 'THREE-POINT STABILITY STUDY', 'Cannabis flos, Intermediate Bulk — Jokerz 31, lot P060202 (J31112501)',
    [('Subject', 'Study design and report on the production lot that has external certificates at three separate time points and is not already in a stability study'),
     ('Lot', 'Jokerz 31 P060202 (cultivation batch J31112501)'),
     ('Excluded', 'Grape Pie P050022, P050072 and P050202: already in stability study SSR 1 (Head of QC, 03.12.2026)'),
     ('Data sources', 'CoQ Analysis Master v57 and the eCoA database — no other. Every value read on the page image of its certificate'),
     ('Pack', PACK), ('Date', '03.12.2026'), ('Document code', 'to be assigned by QA')],
    'Study design and report', '', approval_rows=[('Prepared by (QC Department Manager)', ''), ('Reviewed by (QA Manager)', ''), ('Approved by (Qualified Person)', '')], status='draft')
pr.toc_page(d, 'CONTENTS', '')
W = WIN['P060202']; T0 = J['pts'][0][1]
H1(1, 'BOTTOM LINE')
P('All 482 certificates of the eCoA database were searched for lots tested at three separate time points. Four lots qualify. Three of them are the Grape Pie lots of stability study SSR 1 and are left out here, as instructed. One lot remains: Jokerz 31 P060202. This document is the three-point study on that lot.')
P(f'Result: CBN, Total CBD, loss on drying and microbiology are within specification at all points on file. Total THC is {f2(J["pts"][2][2])} % at the end point, {f2(W[0]-J["pts"][2][2])} % below the release window of {W[0]:.2f}–{W[1]:.2f} %; the laboratory states an uncertainty of ± {f2(J["pts"][2][3])} % for that result. On the letter of the content criterion the lot does not pass at six months; on the evidence it is inconclusive, because the shortfall is smaller than the uncertainty and the three samples are not the same sampling unit (section 6).')
P('One lot of one strain cannot set a shelf life. The study shows what a three-point evaluation of this lot yields and what it would take to make it conclusive.')
H1(2, 'HOW THE LOT WAS SELECTED')
TB(['Step', 'Result'], [
 ['Lots with certificates in the eCoA database', '89'],
 ['Lots with cannabinoid certificates at three or more separate dates', '4: P050022, P050072, P050202 (Grape Pie) and P060202 (Jokerz 31)'],
 ['Excluded: already in stability study SSR 1', 'P050022, P050072, P050202'],
 ['Remaining', 'P060202'],
 ['Lots with two time points', '68'],
 ['Lots with one time point', '17']], [9.0, 9.46])
P('One further lot looks like a three-point lot in the database and is not one. Under P060182 (Grapes and Cream) the database files three cannabinoid certificates: 031-1-К/26, 051-6-К/26 and 220-14-К/26. The first prints only the parent code GRC102501 and reports 7.05 % Total THC against 11.53 % on the second; by the ruling of the Head of QC of 27.09.2026 it belongs to the sister lot P060142. Each of the two lots therefore has two time points and is counted so in the table.')
H1(3, 'REGULATORY BASIS')
TB(['Text', 'Requirement', 'In this study'], [
 ['EMA herbal guideline, Rev. 3, §8.1 (pp. 13–14)', 'Constituents of known therapeutic activity and their degradation products are the stability attributes', 'Total THC and CBN'],
 ['EMA herbal guideline §8.2 (p. 14)', 'Content results must comply with the release acceptance criterion; accelerated and intermediate testing may be omitted if "below 25 °C" is labelled', 'Content criterion = the release window of the lot; storage below 25 °C, no accelerated study'],
 ['EMA existing active substances §2.1.3, §2.1.6 (pp. 5–6)', 'At least two production batches and six months of data; reduced testing frequency acceptable for herbal drugs with historical batch data', 'One lot, three points over six months: below the minimum number of lots'],
 ['ICH Q1E §2.4.2 (p. 5)', 'No extrapolation beyond real-time data', 'No extrapolation'],
 ['21 CFR §211.166(a)(4)', 'Testing in the marketed container closure', 'Only the third sample comes from the commercial pack (section 4.2)']], [4.8, 7.2, 6.46], sz=7.5)
H1(4, 'STUDY DESIGN')
H2('4.1', 'Lot, pack and storage')
TB(['Item', 'Description'], [['Lot', 'P060202, cultivation batch J31112501, strain Jokerz 31'], ['Packaged', J['packaged']], ['Pack', PACK], ['Storage', 'Warehouse, monitored, below 25 °C'],
 ['Release window, Total THC', f'{W[0]:.2f}–{W[1]:.2f} % (potency grade of the release certificate of quality, v57)']], [4.6, 13.86])
H2('4.2', 'Time points')
TB(['Point', 'Received by the laboratory', 'Months since the start sample', 'Relative to packaging', 'Sample pack as received', 'Certificates'], [
 ['T0', '23.02.2026', '0.0', '7.5 weeks before', 'aluminium', 'Farmahem 051-5-К/26, 051-5-ГС/26; IPH 131/0228/26, 1057/2026'],
 ['T1', '26–27.03.2026', f1(mo(T0, '26.03.2026')), '3 weeks before', 'plastic', 'Farmahem 100-1-К/26, 100-1-ГС/26, 100-2-ГС/26, 100-3-ГС/26'],
 ['T2', '24–25.08.2026', f1(mo(T0, '24.08.2026')), f'{f1(mo(J["packaged"], "24.08.2026"))} months after', 'aluminium', 'Farmahem 227-14-К/26; IPH 547/1078/26']], [1.4, 3.2, 2.8, 2.8, 2.6, 5.66], sz=7.5)
P('Cannabinoids at all three points are from one laboratory (Farmahem) and one method (HPLC/DAD, Ph. Eur. 3028, accredited). Microbiology at T0 and T2 is from one laboratory (IPH).')
H2('4.3', 'Attributes and acceptance criteria')
TB(['Attribute', 'Criterion', 'Basis'], [
 ['Total THC', f'{W[0]:.2f}–{W[1]:.2f} %, the release window of the lot', 'EMA herbal guideline §8.2'], ['CBN', '≤ 1.0 %', 'specification'], ['Total CBD', '≤ 1.0 %', 'specification'],
 ['Loss on drying', '≤ 12.0 % (the Farmahem certificates print < 12)', 'specification; certificates'], ['TAMC / TYMC / bile-tolerant Gram-negative bacteria', '≤ 10⁵ / ≤ 10⁴ / ≤ 10⁴ CFU/g', 'Ph. Eur. 5.1.8 category C, as the IPH certificates print it'],
 ['Salmonella / E. coli', 'absent', 'as above'], ['Total aflatoxins', '≤ 4 µg/kg', 'specification']], [6.0, 6.6, 5.86])
H2('4.4', 'Evaluation')
B('Success is judged at the end point: every result at T2 within its criterion.')
B('A result outside its criterion at any point is reported and needs an investigation.')
B('No extrapolation: the period evaluated is the six months between T0 and T2.')
B('Two results are taken to differ when their difference is larger than their combined stated uncertainty.')
H1(5, 'RESULTS')
rows = []
for i, (c, rc, y, u, pk_) in enumerate(J['pts']):
    rows.append([['T0', 'T1', 'T2'][i], c.replace('-26', '/26'), rc, f'{f2(y)} ± {f2(u)}', f1(100*y/J['pts'][0][2]), 'within' if inwin('P060202', y) else 'BELOW', '< LOQ (< 0.20)', '< LOQ (< 0.20)'])
TB(['Point', 'Certificate', 'Received', 'Total THC ± U (%)', '% of T0', 'Release window', 'CBN (%)', 'Total CBD (%)'], rows, [1.3, 2.8, 2.4, 3.2, 1.8, 2.3, 2.3, 2.36], sz=7.5)
TB(['Attribute', 'T0', 'T1', 'T2'], [
 ['Loss on drying (%)', '8.4 (051-5-ГС/26)', '7.6 (100-1-ГС/26); 10.3 and 10.3 on two further samples, labelled hand-trimmed flower and trimmed flower (100-2-ГС/26, 100-3-ГС/26)', 'not tested'],
 ['TAMC (CFU/g)', '1.8 × 10³', 'not tested', '4.4 × 10²'], ['TYMC (CFU/g)', '1.3 × 10³', 'not tested', '8.6 × 10²'],
 ['Bile-tolerant Gram-negative bacteria (CFU/g)', '< 10² and > 10', 'not tested', '< 10² and > 10'], ['Salmonella / E. coli', 'absent / absent', 'not tested', 'absent / absent'],
 ['Total aflatoxins (µg/kg)', '2.1 (IPH 1057/2026)', 'not tested', 'not on file in v57 for this point']], [5.4, 3.6, 6.2, 3.26], sz=7.5)
N('The T0 microbiology certificate IPH 131/0228/26 is in the eCoA database and not in v57; it was read on the page image on 03.12.2026. All cannabinoid values and receipt dates were read on the page images of the three Farmahem certificates.')
H1(6, 'EVALUATION')
H2('6.1', 'Content')
d02 = J['pts'][0][2]-J['pts'][2][2]; u02 = math.hypot(J['pts'][0][3], J['pts'][2][3]); d01 = J['pts'][0][2]-J['pts'][1][2]; u01 = math.hypot(J['pts'][0][3], J['pts'][1][3]); d12 = J['pts'][2][2]-J['pts'][1][2]; u12 = math.hypot(J['pts'][1][3], J['pts'][2][3])
TB(['Comparison', 'Difference (% m/m)', 'Combined stated uncertainty (% m/m)', 'Reading'], [
 ['T0 → T2 (six months)', f'−{f2(d02)}', f'± {f2(u02)}', 'not different'],
 ['T0 → T1 (one month)', f'−{f2(d01)}', f'± {f2(u01)}', 'different'],
 ['T1 → T2 (five months)', f'+{f2(d12)}', f'± {f2(u12)}', 'different, and upward']], [4.6, 3.6, 5.2, 5.06])
P(f'Start and end point do not differ: {f2(J["pts"][0][2])} % and {f2(J["pts"][2][2])} % lie within their combined uncertainty. Over the six months no loss of Total THC is shown.')
P(f'The middle point does not belong to the same series. It is {f2(d01)} % below the start and {f2(d12)} % below the end point, both by more than the uncertainty, and Total THC cannot fall by a fifth in one month and rise again in a sealed pack. The T1 sample arrived in plastic packaging and three weeks before the lot was packaged; the T0 and T2 samples arrived in aluminium. T1 is a different sample of the lot, and the difference is sampling, not time.')
P(f'Against the criterion: T0 is inside the release window; T1 is {f2(W[0]-J["pts"][1][2])} % below it; T2 is {f2(W[0]-J["pts"][2][2])} % below it. The end point therefore does not comply on the letter. The shortfall at T2 is about a quarter of the stated uncertainty, so compliance can be neither shown nor excluded from one result.')
H2('6.2', 'Degradation product')
P('CBN is below the limit of quantification (0.20 %) at all three points, against a criterion of 1.0 %. No degradation to CBN is detected in six months.')
H2('6.3', 'Loss on drying')
P('8.4 % at T0 and 7.6 % at T1 on the untrimmed sample; 10.3 % on the two trimmed samples of the same day. All are below 12.0 %. The spread of 2.7 % between samples taken on one day is larger than any change with time could be shown to be, and loss on drying was not tested at T2.')
H2('6.4', 'Microbiology')
P('TAMC falls from 1.8 × 10³ to 4.4 × 10² CFU/g and TYMC from 1.3 × 10³ to 8.6 × 10² CFU/g between T0 and T2. Both are within the criteria at both points; pathogens are absent. There is no microbial growth in six months.')
H1(7, 'CONCLUSION')
TB(['Attribute', 'At the end point, six months', 'Verdict'], [
 ['Total THC', f'{f2(J["pts"][2][2])} ± {f2(J["pts"][2][3])} %; window {W[0]:.2f}–{W[1]:.2f} %', 'Below the window by less than the uncertainty: inconclusive'],
 ['CBN', '< 0.20 %', 'Within specification'], ['Total CBD', '< 0.20 %', 'Within specification'],
 ['Microbiology', 'TAMC 4.4 × 10², TYMC 8.6 × 10² CFU/g; pathogens absent', 'Within specification'], ['Loss on drying', 'not tested at T2', 'Not evaluated']], [3.6, 8.0, 6.86])
P('The study does not support a retest period or shelf life. Three reasons: it is one lot, where the regulation asks for at least two; the end point does not demonstrably meet the content criterion; and only the last of the three samples is the packaged product, so the study covers 4.2 months in the pack, not six.')
P('What the study does show: no formation of CBN, no microbial growth and no loss of Total THC between start and end point.')
H1(8, 'WHAT WOULD MAKE IT CONCLUSIVE')
B('A repeat test of P060202 from the stored pack: three increments, analysed in duplicate, at Farmahem by the same method. The mean has a third of the variance of a single result and can be set against the window.')
B('Loss on drying, microbiology and mycotoxins on the same samples, so that the end point is complete.')
B('An investigation of the T1 result (20.21 %, 3.99 % below the window): which sample it was and why it was sent in plastic.')
B('A second lot. 68 lots have two time points. By the rule that a study may consist of T0 and an end point, those lots are the material for a multi-strain study; a three-point requirement leaves only this one.')
B('IPH 131/0228/26 entered in v57.')
H1(9, 'APPROVAL')
TB(['Function', 'Name', 'Signature', 'Date'], [['Prepared by (QC Department Manager)', '', '', ''], ['Reviewed by (QA Manager)', '', '', ''], ['Approved by (Qualified Person)', '', '', '']], [6.0, 5.0, 4.0, 3.46])
H1(10, 'REFERENCES')
for i, r_ in enumerate([
 'EMA/HMPC/CHMP/CVMP/201116/2005 Rev. 3, Guideline on quality of herbal medicinal products / traditional herbal medicinal products, 18 January 2022 — §8.1 (pp. 13–14), §8.2 (pp. 14–15). No DOI.',
 'EMA, Guideline on stability testing: stability testing of existing active substances and related finished products, read in revision EMA/CVMP/QWP/709423/2022 Corr. 1, 13 July 2023 — §2.1.3 (p. 5), §2.1.6 (pp. 5–6). No DOI.',
 'ICH Q1E, Evaluation of Stability Data, Step 4, 2003 — §2.4.2 (p. 5). No DOI.',
 'United States, 21 CFR §211.166 (text of 1 January 2025).',
 'Certificates, eCoA database: Farmahem 051-5-К/26 (04.03.2026), 051-5-ГС/26 (02.03.2026), 100-1-К/26, 100-1-ГС/26, 100-2-ГС/26, 100-3-ГС/26 (09.04.2026), 227-14-К/26 (11.09.2026); IPH 131/0228/26 (06.03.2026), 547/1078/26 (31.08.2026), 1057/2026 (09.03.2026). Lot data: CoQ Analysis Master v57.'], 1):
    P(f'[{i}]  {r_}', 2)
d.save(H/'Three_Point_Stability_Study_2026-12-03.docx'); print('built')
