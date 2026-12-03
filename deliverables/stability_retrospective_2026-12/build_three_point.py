"""Three-point stability study on the four lots that have three separate testing time points. Values: dataset_long.json (v57, verified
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
pr.cover_page(d, 'THREE-POINT STABILITY STUDY', 'Cannabis flos, Intermediate Bulk — Grape Pie P050022, P050072, P050202 and Jokerz 31 P060202',
    [('Subject', 'Study design and report on the four production lots that have three separate testing time points'),
     ('Lots', 'Grape Pie P050022, P050072, P050202 (the lots of stability study SSR 1); Jokerz 31 P060202'),
     ('Data sources', 'CoQ Analysis Master v57, the eCoA database and the SS eCoA database — no other. Every value checked against the scan of its certificate'),
     ('Pack', PACK), ('Date', '03.12.2026'), ('Document code', 'to be assigned by QA')],
    'Study design and report', '', approval_rows=[('Prepared by (QC Department Manager)', ''), ('Reviewed by (QA Manager)', ''), ('Approved by (Qualified Person)', '')], status='draft')
pr.toc_page(d, 'CONTENTS', '')
# =========================== 1
H1(1, 'BOTTOM LINE')
P('Of 89 lots on file, four have external certificates at three separate time points for the same attributes. Three are the Grape Pie lots already in stability study SSR 1; the fourth is Jokerz 31 P060202. This document designs and evaluates a three-point study on those four lots and on nothing else.')
TB(['Lot', 'Strain', 'Condition', 'Points', 'End point', 'Verdict at the end point'], [
 ['P050022', 'Grape Pie', '25 °C/60 % RH', '0, 6, 9 months', '9 months', 'Within specification'],
 ['P050072', 'Grape Pie', '25 °C/60 % RH', '0, 6, 9 months', '9 months', 'Within specification'],
 ['P050202', 'Grape Pie', '25 °C/60 % RH', '0, 3, 6 months', '6 months', 'Within specification'],
 ['P060202', 'Jokerz 31', 'Warehouse, below 25 °C', '0, 1, 6 months', '6 months', 'Total THC 0.35 % below the release window; everything else within specification']], [2.0, 2.2, 3.4, 3.0, 2.2, 5.66])
P('Grape Pie: the three lots support 6 months at 25 °C/60 % RH, and two of them 9 months. Jokerz 31: the end point does not meet the content criterion on the letter; the shortfall is smaller than the measurement uncertainty the laboratory states, so the lot is inconclusive, not failed. One intermediate point (P050022 at 6 months) is also below its release window and is back inside at 9 months.')
# =========================== 2
H1(2, 'RELATION TO STABILITY STUDY SSR 1')
P('The three Grape Pie lots are not new evidence. P050022, P050072 and P050202 are the lots of SSR 1 (long-term and accelerated study, revision 09 of 30.11.2026), and the chamber certificates used here are the same certificates. This document must not be counted beside SSR 1 as three more lots. It is a second evaluation of the same lots, and it differs from SSR 1 in four ways:')
TB(['', 'SSR 1 rev. 09', 'This document'], [
 ['Time points', '0, 3, 6, 9, 12 months', 'Only the points whose certificates are in the eCoA and SS eCoA databases: 0, 6, 9 (two lots) and 0, 3, 6 (one lot). The 12-month certificates, and the 3-month certificates of P050022 and P050072, are not in the databases'],
 ['Content criterion', '90–110 % of T0', 'The release acceptance criterion of the lot, its potency grade window (EMA herbal guideline §8.2)'],
 ['CBN of P050202, 3 months, 40 °C/75 % RH', '0.19 %', '1.09 %, as the certificate ППК26037 prints it'],
 ['Verification', '—', 'Every value read on the page image of its certificate']], [4.4, 5.0, 9.06])
P('The only lot that enters a stability evaluation for the first time here is Jokerz 31 P060202.')
# =========================== 3
H1(3, 'REGULATORY BASIS')
TB(['Text', 'Requirement', 'In this study'], [
 ['EMA herbal guideline, Rev. 3, §8.1 (pp. 13–14)', 'Constituents of known therapeutic activity and their degradation products are the stability attributes; a study may start up to three months after manufacture', 'Total THC, THCA, Δ9-THC, CBN'],
 ['EMA herbal guideline §8.2 (p. 14)', 'Content results must comply with the release acceptance criterion; accelerated and intermediate testing may be omitted if "below 25 °C" is labelled', 'Content criterion = release window of the lot. The 40 °C results are reported for information'],
 ['EMA existing active substances §2.1.3, §2.1.6 (pp. 5–6)', 'At least two production batches and six months of data; for herbal drugs with historical batch data the testing frequency may be reduced', 'Three production lots of one strain, three points each, 6 to 9 months'],
 ['WHO TRS 1010 Annex 10 §2.1.7.1 (pp. 316–317)', 'Long-term condition by climatic zone', '25 °C/60 % RH, zone II'],
 ['ICH Q1E §2.4.2, §2.6 (pp. 5–7)', 'No extrapolation beyond real-time data; regression where there is a trend to evaluate', 'No extrapolation. A line through three points per lot is given for information'],
 ['21 CFR §211.166(a)(4)', 'Testing in the marketed container closure', 'Chamber samples are from the pack; see section 8 for the start samples']], [4.8, 7.2, 6.46], sz=7.5)
# =========================== 4
H1(4, 'STUDY DESIGN')
H2('4.1', 'Lots and pack')
TB(['Lot', 'Cultivation batch', 'Strain', 'Packaged', 'Release window, Total THC (%)', 'Storage in this study'], [
 [l, v['cb'], 'Grape Pie', v['packaged'], f'{WIN[l][0]:.2f}–{WIN[l][1]:.2f}', 'Chamber, 25 °C ± 2 °C / 60 % RH ± 5 % RH'] for l, v in GP.items()] +
 [['P060202', 'J31112501', 'Jokerz 31', J['packaged'], f'{WIN["P060202"][0]:.2f}–{WIN["P060202"][1]:.2f}', 'Warehouse, monitored, below 25 °C']], [2.0, 2.6, 2.0, 2.2, 4.0, 5.66])
P('Pack: ' + PACK + '.')
H2('4.2', 'Time points')
rows = []
for l, v in GP.items():
    t0 = v['pts'][0][2]
    for m, c, rc, *_ in v['pts']: rows.append([l, m, c, 'CNP, DAB 2018', rc, f1(mo(t0, rc))])
for i, (c, rc, *_x) in enumerate(J['pts']): rows.append(['P060202', ['0', '1', '6'][i], c, 'Farmahem, Ph. Eur. 3028', rc, f1(mo(J['pts'][0][1], rc))])
TB(['Lot', 'Time point (months)', 'Certificate', 'Laboratory and method', 'Received by the laboratory', 'Months since the start sample'], rows, [2.0, 2.6, 3.0, 4.4, 3.4, 3.06])
N('For the Grape Pie lots the time point is the month the certificate prints ("стабилност месец 6, 25C/60% RH"), counted from chamber charging; the charging dates are not in the databases. The last column counts from the day the start sample reached the laboratory and is longer, which is on the safe side. Within each lot all three points are from one laboratory and one method.')
H2('4.3', 'Attributes and acceptance criteria')
TB(['Attribute', 'Criterion', 'Basis'], [
 ['Total THC', 'Within the release window of the lot', 'EMA herbal guideline §8.2'], ['CBN', '≤ 1.0 %', 'specification; certificates'], ['Total CBD', '≤ 1.0 %', 'specification'],
 ['Loss on drying', '≤ 12.0 % (the CNP certificates print ≤ 10.00 %)', 'specification; certificates'], ['TAMC / TYMC / bile-tolerant Gram-negative bacteria', '≤ 10⁵ / ≤ 10⁴ / ≤ 10⁴ CFU/g', 'Ph. Eur. 5.1.8 category C, as the IPH certificates print it'],
 ['Salmonella / E. coli', 'absent', 'as above'], ['Total aflatoxins', '≤ 4 µg/kg', 'specification']], [6.0, 6.6, 5.86])
H2('4.4', 'Evaluation')
B('Success is judged at the end point: every result at the last time point within its criterion. The earlier points show the trend and give early warning.')
B('A result outside its criterion at any point is reported and needs an investigation; it is not explained away.')
B('No extrapolation: the period supported is the last point tested.')
B('For the three Grape Pie lots together, a regression of Total THC (as % of the start value) on time with a common slope is given for information (ICH Q1E).')
# =========================== 5
H1(5, 'RESULTS')
H2('5.1', 'Grape Pie, 25 °C/60 % RH')
rows = []
for l, v in GP.items():
    y0 = val(l, v['pts'][0][1], 'thc')['value']
    for m, c, rc, thca, d9 in v['pts']:
        y = val(l, c, 'thc')['value']
        rows.append([l, m, f2(y), f1(100*y/y0), 'within' if inwin(l, y) else 'BELOW', f2(thca), f2(d9), raw(l, c, 'cbn'), raw(l, c, 'cbd'), raw(l, c, 'lod')])
TB(['Lot', 'Month', 'Total THC (%)', '% of start', 'Release window', 'THCA (%)', 'Δ9-THC (%)', 'CBN (%)', 'Total CBD (%)', 'Loss on drying (%)'], rows, [1.9, 1.3, 2.0, 1.7, 2.0, 1.7, 1.8, 1.7, 2.0, 2.36], sz=7.5)
N('THCA and Δ9-THC were read on the page images; v57 holds the totals. "< LOQ" for CBN is printed BLQ on the certificate.')
H2('5.2', 'Grape Pie, 40 °C/75 % RH (for information)')
rows = []
for l, pts in ACC.items():
    y0 = val(l, GP[l]['pts'][0][1], 'thc')['value']
    for m, c in pts:
        y = val(l, c, 'thc')['value']; rows.append([l, m, c, f2(y), f1(100*y/y0), raw(l, c, 'cbn'), raw(l, c, 'lod')])
TB(['Lot', 'Month', 'Certificate', 'Total THC (%)', '% of start', 'CBN (%)', 'Loss on drying (%)'], rows, [2.2, 1.6, 3.0, 2.8, 2.4, 2.4, 4.06])
P('At 40 °C the product loses 19 to 43 % of its Total THC and exceeds the CBN criterion within three to six months. These results are not part of the three-point evaluation. They are the reason the label must say "Store below 25 °C".')
H2('5.3', 'Grape Pie, microbiology and mycotoxins')
P('No certificate in the databases is marked as a microbiology time point of the chamber study. On file for these lots, from the warehouse:')
TB(['Lot', 'Date received', 'Certificate', 'TAMC (CFU/g)', 'TYMC (CFU/g)', 'Bile-tolerant Gram-negative', 'Salmonella / E. coli'], [
 [l, '.'.join(reversed(val(l, c, 'tamc')['received'].split('-'))) if val(l, c, 'tamc')['received'] else 'certificate of ' + '.'.join(reversed(val(l, c, 'tamc')['cert_date'].split('-'))), c, raw(l, c, 'tamc'), raw(l, c, 'tymc'), raw(l, c, 'btgn'), 'absent / absent']
 for l, c in (('P050022', '471-0862-25'), ('P050022', '627-1128-25'), ('P050072', '628-1129-25'), ('P050202', '1009-1813-25'), ('P050202', '1155-2056-25'), ('P050202', '557-1088-26'))], [1.9, 2.8, 2.6, 2.4, 2.4, 3.4, 2.96], sz=7.5)
P('P050202 has three microbiology points (October 2025, November 2025, August 2026): the counts fall from 1.3 × 10⁴ to below 10 CFU/g. Total aflatoxins are below 2 µg/kg at release in all three lots and not detected at the Farmahem retest of P050022 and P050072.')
H2('5.4', 'Jokerz 31 P060202, warehouse')
rows = []
for i, (c, rc, y, u, pk_) in enumerate(J['pts']):
    rows.append([['0', '1', '6'][i], c, rc, pk_, f'{f2(y)} ± {f2(u)}', f1(100*y/J['pts'][0][2]), 'within' if inwin('P060202', y) else 'BELOW', '< LOQ', '< LOQ'])
TB(['Month', 'Certificate', 'Received', 'Sample pack', 'Total THC ± U (%)', '% of start', 'Release window', 'CBN', 'Total CBD'], rows, [1.3, 2.6, 2.3, 2.0, 2.9, 1.7, 2.1, 1.6, 1.96], sz=7.5)
TB(['Attribute', 'Start (February 2026)', 'Later'], [
 ['Loss on drying (%)', '8.4 (051-5-ГС/26)', '7.6 (100-1-ГС/26, March 2026); 10.3 and 10.3 on two further samples of the same day, labelled hand-trimmed and trimmed flower (100-2-ГС/26, 100-3-ГС/26)'],
 ['TAMC / TYMC (CFU/g)', '1.8 × 10³ / 1.3 × 10³ (IPH 131/0228/26, read on the page image; not in v57)', '4.4 × 10² / 8.6 × 10² (IPH 547/1078/26, August 2026)'],
 ['Bile-tolerant Gram-negative; Salmonella; E. coli', '< 10² and > 10; absent; absent', '< 10² and > 10; absent; absent'],
 ['Total aflatoxins (µg/kg)', '2.1 (IPH 1057/2026)', 'not repeated on file in v57']], [5.0, 6.0, 7.46])
P('All three cannabinoid results are from Farmahem by one method. The lot was packaged on 17.04.2026, after the first two samples; only the third sample comes from the commercial pack after storage (4.2 months in the pack).')
# =========================== 6
H1(6, 'EVALUATION')
H2('6.1', 'Content')
lim = I['limits_at_covered']
P('Grape Pie. All three end points are inside the release window of 22.00–25.99 %: 23.08 % (P050022, 9 months), 25.98 % (P050072, 9 months), 24.51 % (P050202, 6 months). One intermediate point is outside: P050022 at 6 months, 21.31 %, 0.69 % below the window. At 9 months the same lot reads 23.08 %. Total THC cannot rise in a sealed bag, so the 6-month result is a low measurement and not a loss; it is nevertheless a result outside the criterion and has no investigation on file.')
P(f'Trend, for information. A common line through the nine points gives {sg(I["common_slope"])} % of the start value per month (95 % interval {sg(I["slope_ci"][0])} to {sg(I["slope_ci"][1])}; p = {f2(I["slope_p"])}): no loss. With three points per lot the interval is wide and says only that no decrease is visible.')
P('Jokerz 31. The end point, 23.85 %, is 0.35 % below the release window of 24.20–27.79 %. The laboratory states an expanded uncertainty of ± 1.46 % for that result, so the true value may lie inside the window; equally it may not. The middle point, 20.21 % ± 1.24, is far below the start value of 25.27 % ± 1.55 and below the end point: the three results cannot describe one material changing with time. The middle sample came in plastic packaging, the other two in aluminium, which points to a different sample of the lot. On the letter of the criterion the lot does not pass at its end point; on the evidence it is inconclusive.')
H2('6.2', 'Degradation product')
P('CBN at 25 °C/60 % RH is at most 0.30 % (P050022, 9 months) against a criterion of 1.0 %, and 0.04–0.05 % in the other two lots. In Jokerz 31 it is below the limit of quantification (0.20 %) at all three points. The criterion is met at every point in every lot.')
H2('6.3', 'Decarboxylation')
P('In the chamber about half of the THCA is converted to Δ9-THC within six months (for example P050072: THCA 28.03 → 16.70 → 12.36 %, Δ9-THC 0.86 → 9.97 → 15.14 %). Total THC accounts for the conversion and does not fall. A specification that states THCA or Δ9-THC separately would not be met at the end point.')
H2('6.4', 'Loss on drying and microbiology')
P('Loss on drying in the chamber stays between 5.8 and 7.1 %, without a trend. In Jokerz 31 two of four results are 10.3 %, on differently trimmed samples; all are below 12.0 %. Microbiology: the counts fall with time and every later result meets the criteria. One start result is above the nominal criterion: TYMC of P050072 at release, 1.2 × 10⁴ against 10⁴ CFU/g. Whether the maximum acceptable count of the Pharmacopoeia covers it is an open point for QA; it concerns release, not storage.')
# =========================== 7
H1(7, 'CONCLUSION')
TB(['Lot', 'Period supported by this study', 'Basis'], [
 ['P050022, Grape Pie', '9 months at 25 °C/60 % RH', 'End point within specification for Total THC, CBN, Total CBD and loss on drying'],
 ['P050072, Grape Pie', '9 months at 25 °C/60 % RH', 'as above'], ['P050202, Grape Pie', '6 months at 25 °C/60 % RH', 'as above'],
 ['P060202, Jokerz 31', 'None on the content criterion; 6 months for CBN and microbiology', 'End point 0.35 % below the release window, within the stated uncertainty']], [4.2, 5.8, 8.46])
P('For Grape Pie as a strain: 6 months is supported by three production lots, 9 months by two. That meets the EMA minimum for an existing herbal substance (two production lots, six months). For Jokerz 31 this study supports no period for content.')
P('This conclusion stands beside, not on top of, SSR 1 and the all-lot evaluation: the Grape Pie lots are the same lots in all three documents.')
H1(8, 'LIMITATIONS AND WHAT IS NEEDED')
B('Two strains, and for the second a single lot. Nothing here speaks for the other strains.')
B('The start samples were taken before packaging (Grape Pie P050072 and P050202 by about three to four weeks; Jokerz 31 by about eight weeks). Only the later points are the packaged product.')
B('One sample per time point. The Farmahem certificates themselves state about ± 6 % uncertainty on Total THC; a release window of ± 10 % of nominal leaves little room for it.')
B('No microbiology, mycotoxin or loss-on-drying series in the chamber beyond what the cannabinoid certificates carry.')
B('The chamber series stops at 6 and 9 months in the databases.')
P('Needed, in this order: an investigation of the two results outside their release window (P050022 at 6 months; P060202 at 6 months); a repeat test of P060202 from the stored pack, three increments, same laboratory; the later chamber certificates filed in the SS eCoA database; v57 brought up to date with IPH 131/0228/26.')
H1(9, 'APPROVAL')
TB(['Function', 'Name', 'Signature', 'Date'], [['Prepared by (QC Department Manager)', '', '', ''], ['Reviewed by (QA Manager)', '', '', ''], ['Approved by (Qualified Person)', '', '', '']], [6.0, 5.0, 4.0, 3.46])
H1(10, 'REFERENCES')
for i, r_ in enumerate([
 'EMA/HMPC/CHMP/CVMP/201116/2005 Rev. 3, Guideline on quality of herbal medicinal products / traditional herbal medicinal products, 18 January 2022 — §8.1 (pp. 13–14), §8.2 (pp. 14–15). No DOI.',
 'EMA, Guideline on stability testing: stability testing of existing active substances and related finished products, read in revision EMA/CVMP/QWP/709423/2022 Corr. 1, 13 July 2023 — §2.1.3 (p. 5), §2.1.6 (pp. 5–6). No DOI.',
 'WHO Technical Report Series No. 1010, 2018, Annex 10 — §2.1.7.1 (pp. 316–317). No DOI.',
 'ICH Q1E, Evaluation of Stability Data, Step 4, 2003 — §2.4.2 (p. 5), §2.6 (pp. 6–7). No DOI.',
 'United States, 21 CFR §211.166 (text of 1 January 2025).',
 'Purely Plant, Stability study report SSR 1 rev. 09 of 30.11.2026: cited to identify the lots; no result is taken from it.',
 'Certificates, eCoA database and SS eCoA database: CNP ППК25174, ППК25175, ППК25312, ППК26032–26037, ППК26057–26060; Farmahem 051-5-К/26, 051-5-ГС/26, 100-1-К/26, 100-1/2/3-ГС/26, 227-14-К/26; IPH 471/0862/25, 627/1128/25, 628/1129/25, 1009/1813/25, 1155/2056/25, 557/1088/26, 131/0228/26, 547/1078/26, 1057/2026. Values: CoQ Analysis Master v57, checked against the scans.'], 1):
    P(f'[{i}]  {r_}', 2)
d.save(H/'Three_Point_Stability_Study_2026-12-03.docx'); print('built')
