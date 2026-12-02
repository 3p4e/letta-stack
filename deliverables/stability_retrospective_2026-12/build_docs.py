"""Builds the stability study design and the stability study report (.docx) from results.json. No figure is typed by hand."""
import json, math, os, sys, pathlib
H = pathlib.Path(__file__).parent
sys.path.insert(0, str(H/'../../pp-document-suite/scripts'))
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm
import pp_report as pr, pp_assets
R = json.load(open(H/'results.json'))
T, C, L, M, Y, I = R['thc'], R['cbn'], R['lod'], R['micro'], R['myco'], R['ich']
fe = T['fe']; ret = fe['retention']
DATE = '02.12.2026'
f1 = lambda x: f'{x:.1f}'; f2 = lambda x: f'{x:.2f}'; sg = lambda x: f'{x:+.2f}'
def sci(x):
    if x < 10: return '< 10'
    e = int(math.floor(math.log10(x))); m = x/10**e
    return f'{m:.1f} × 10{str(e).translate(str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹"))}'
def new(title, kind, info):
    d = Document(pp_assets.TEMPLATE); pr.wipe_body(d)
    pr.swap_header(d, '', title, '', 'DRAFT', '', '')
    for r in d.sections[0].header.tables[0].cell(0, 1).paragraphs[1].runs[3:]: r.text = ''
    pr.cover_page(d, title, 'Cannabis flos — dry cannabis flower, Intermediate Bulk, 400 g triplex alu bag — all strains', info, kind, '',
        approval_rows=[('Prepared by (QC Department Manager)', ''), ('Reviewed by (QA Manager)', ''), ('Approved by (Qualified Person)', '')], status='draft')
    pr.toc_page(d, 'CONTENTS', '')
    return d
def H1(d, n, t):
    p = d.add_paragraph(); pr.sp(p, 12, 6); pr.rin(p, f'{n}.  {t}', 15, pr.NAVY, bold=True); pr._outline(p, 0); p.paragraph_format.keep_with_next = True
def H2(d, n, t):
    p = d.add_paragraph(); pr.sp(p, 8, 3); pr.rin(p, f'{n}  {t}', 12, pr.NAVY, bold=True); pr._outline(p, 1); p.paragraph_format.keep_with_next = True
def P(d, t, after=4):
    p = d.add_paragraph(); pr.sp(p, 0, after, line=1.08); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY; pr.rin(p, t, 10, pr.BLACK); return p
def B(d, t):
    p = d.add_paragraph(); pr.sp(p, 0, 2, line=1.05); p.paragraph_format.left_indent = Cm(0.5); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pr.rin(p, '•  ', 10, pr.NAVY, bold=True); pr.rin(p, t, 10, pr.BLACK)
def N(d, t):
    p = d.add_paragraph(); pr.sp(p, 2, 6); pr.rin(p, t, 8, pr.GREY, ital=True)
def TB(d, head, rows, w, sz=8, first_bold=True):
    t = d.add_table(rows=len(rows)+1, cols=len(head))
    for j, h in enumerate(head): pr.cellfmt(t.cell(0, j), h, None, sz, pr.WHITE, bold=True, fill=pr.NAVYF)
    for i, r in enumerate(rows, 1):
        for j, v in enumerate(r): pr.cellfmt(t.cell(i, j), str(v), None, sz, pr.BLACK, bold=(first_bold and j == 0), fill=('F4F7FA' if i % 2 == 0 else None))
    pr.fixed(t, w); pr.borders(t); pr._repeat_header(t); d.add_paragraph(); return t
REFS = [
 'ICH Q1A(R2), Stability Testing of New Drug Substances and Products (CPMP/ICH/2736/99), 2003 — §2.2.3 selection of batches, §2.2.6 testing frequency, §2.2.7 storage conditions and significant change. No DOI.',
 'ICH Q1D, Bracketing and Matrixing Designs for Stability Testing of New Drug Substances and Products (CPMP/ICH/4104/00), 2002 — §2.3 bracketing. No DOI.',
 'ICH Q1E, Evaluation of Stability Data (CPMP/ICH/420/02), 2003 — §2.4.2 significant change at the accelerated condition, §2.6 general statistical approaches, Appendix B.2 poolability. No DOI.',
 'EMA/HMPC, Guideline on quality of herbal medicinal products / traditional herbal medicinal products (CPMP/QWP/2819/00 Rev. 2), and Guideline on specifications: test procedures and acceptance criteria for herbal substances, herbal preparations and herbal medicinal products (CPMP/QWP/2820/00 Rev. 2), 2011. No DOI.',
 'EudraLex Volume 4, EU GMP, Part I, Chapter 6 Quality Control — on-going stability programme (points 6.26–6.36, as cited in SSR 1); Annex 7 Manufacture of Herbal Medicinal Products.',
 'European Pharmacopoeia, monograph Cannabis flos (3028); general chapters 5.1.8, 2.6.12, 2.6.13, 2.6.31, 2.8.18, 2.8.22, 2.2.32.',
 'Purely Plant QCSOP 018 Stability Study Management (§6.7, 6.10, 6.12) and QCSOP 019 (out-of-trend results), as cited in SSR 1.',
 'Purely Plant, Stability study report SSR 1 — Grape Pie (P050022, P050072, P050202), revision 09 of 30.11.2026, and SSR 2 (T0), 02.12.2026.',
 'Purely Plant QC register (coq_artifact_data.json) and CoQ Analysis Master v57; data set and calculation scripts of this study: build_dataset.py, analyse.py, results.json.']
def refs(d, n):
    H1(d, n, 'REFERENCES')
    for i, r in enumerate(REFS, 1): P(d, f'[{i}]  {r}', 2)
    N(d, 'Section numbers of the ICH and EudraLex texts are given as used in SSR 1 and from the author\'s reading; page numbers were not verified against controlled copies and are therefore not stated.')
PACK = 'Triplex alu bag PET 12 · ALU 7 · PE 80, 300 × 500 mm, net 400.0 g ± 3 %; vacuum-packed, flushed with nitrogen (medical gas), heat-sealed'
# ============================================================================ DESIGN
d = new('STABILITY STUDY DESIGN', 'Study design and statistical analysis plan', [
 ('Subject', 'Part A: retrospective evaluation of every production lot and every external certificate of analysis on file. Part B: confirmatory bracketed study across strains.'),
 ('Product', 'Cannabis flos, dry cannabis flower for medical use, Intermediate Bulk (InB), all strains (THC chemotype)'),
 ('Pack', PACK), ('Date', DATE), ('Document code', 'to be assigned by QA'), ('Related documents', 'QCSOP 018; SSR 1 rev. 09; SSR 2')])
H1(d, 1, 'PURPOSE')
P(d, 'This design answers one question: does dry cannabis flower, Intermediate Bulk, in the 400 g triplex alu bag stay within its specification during storage, for every strain produced, and for how long. It does so in two parts.')
B(d, 'Part A uses what already exists: every lot ever produced and every certificate of analysis issued for it by an external laboratory. It measures how the stability-indicating attributes change with storage time.')
B(d, 'Part B is a prospective study that closes the gaps Part A cannot close: storage at the ICH conditions, the same laboratory and method throughout, a start value taken from the sealed bag, and replicate sampling.')
P(d, 'Part A is supportive real-time evidence. It does not replace the long-term study required by ICH Q1A(R2); the shelf-life decision rules in section 4.7 say how the two are combined.')
H1(d, 2, 'REGULATORY BASIS')
TB(d, ['Text', 'Requirement', 'How it is applied here'], [
 ['ICH Q1A(R2) §2.2.3, §2.2.7', 'At least three primary batches in the marketed container closure system; long-term 25 °C/60 % RH; intermediate 30 °C/65 % RH when the accelerated condition shows significant change', 'SSR 1 (three Grape Pie lots) is the primary study. Part B adds nine lots across the potency range and the intermediate condition.'],
 ['ICH Q1E §2.6, App. B', 'Shelf life from the 95 % confidence limit of the mean; one-sided when the direction of change is known; poolability at the 0.25 level', 'Applied to SSR 1 and to Part B. For Part A the same principle is applied to the within-lot slope.'],
 ['ICH Q1E §2.4.2', 'With significant change at the accelerated condition the shelf life rests on real-time data, without extrapolation', 'No shelf life is proposed beyond the period covered by observed data.'],
 ['ICH Q1D §2.3', 'Bracketing: testing the extremes of a design factor covers the intermediate levels', 'Part B brackets the strains by potency and by loss on drying.'],
 ['CPMP/QWP/2819/00 Rev. 2', 'Stability of a herbal substance is shown on its markers and its degradation; the variability of the material is taken into account', 'Total THC is the assay marker; CBN is the degradation product.'],
 ['EU GMP Chapter 6', 'On-going stability programme; out-of-trend results are investigated', 'Part B is run under QCSOP 018; OOT under QCSOP 019.']], [3.6, 7.2, 7.66])
H1(d, 3, 'PRODUCT, PACK AND STORAGE')
TB(d, ['Item', 'Description'], [['Product', 'Cannabis flos, dry cannabis flower for medical use, Intermediate Bulk (InB)'], ['Strains', f'{R["n_strains"]} strains on file, all THC chemotype (Total CBD at most 0.25 % in every result)'],
 ['Pack', PACK], ['Warehouse storage (Part A)', 'Monitored warehouse, below 25 °C (nominal 20 °C), relative humidity below 50 %, as stated in SSR 1 §6.1'],
 ['Chamber storage (SSR 1, Part B)', '25 °C ± 2 °C / 60 % RH ± 5 % RH; 30 °C ± 2 °C / 65 % RH ± 5 % RH; 40 °C ± 2 °C / 75 % RH ± 5 % RH']], [4.5, 13.96])
H1(d, 4, 'PART A — RETROSPECTIVE EVALUATION OF ALL LOTS')
H2(d, '4.1', 'Type of study and its honest limits')
P(d, 'Part A is a retrospective observational study. This plan was written after the results existed. Three safeguards keep the evaluation from being steered by the results:')
B(d, 'Every lot is included by rule (section 4.2). No lot is chosen or left out because of its result.')
B(d, 'The model, the criteria and the decision rules are fixed in this document and applied once.')
B(d, 'Every sensitivity analysis listed in section 4.6 is reported, whatever it shows.')
H2(d, '4.2', 'Population')
TB(d, ['Rule', 'Content'], [
 ['Included', 'Every lot in the QC register with at least one certificate of analysis from an external laboratory (CNP – UKIM Faculty of Pharmacy, Farmahem, IPH, NGP).'],
 ['Lot identity', 'The lot and sub-lot assignment of the register governs. A certificate is never credited to a sister sub-lot.'],
 ['Excluded: in-house records', 'Purely Plant records without a certificate code are not certificates (ruling of 17.09.2026).'],
 ['Excluded: experimental samples', 'The starred experimental samples (three certificates).'],
 ['Analysed separately', 'The chamber time points of SSR 1 (CNP ППК26032–37, 26057–60) are not warehouse results; they enter only section 4.6.6.'],
 ['Not stability-indicating', 'Heavy metals and pesticide residues do not change in a sealed pack and are not evaluated.']], [4.5, 13.96])
H2(d, '4.3', 'Data source and data integrity')
P(d, 'The single source is the QC register, in which every value was entered from the certificate by two independent reads. No scan is read again for this study. The script build_dataset.py turns the register into one table (lot, strain, parameter, result, certificate, certificate date, date received by the laboratory, laboratory, packaging date); analyse.py makes every calculation; results.json holds every number printed in the report. The report is generated from results.json, so no figure is typed by hand and the whole evaluation can be re-run.')
H2(d, '4.4', 'Attributes and acceptance criteria')
TB(d, ['Attribute', 'Role', 'Acceptance criterion', 'Laboratory and method'], [
 ['Total THC', 'Assay marker', 'Mean retention: lower one-sided 95 % limit ≥ 90.0 % of the initial value at the end of the shelf life', 'CNP: HPLC, DAB 2018 until ППК26069, Ph. Eur. 3028 after; Farmahem: HPLC, Ph. Eur. 2.2.29'],
 ['CBN', 'Degradation product of THC; primary stability indicator', '≤ 1.0 %', 'as Total THC'],
 ['Loss on drying', 'Water content; pack tightness', '≤ 12.0 %', 'CNP; Farmahem (Ph. Eur. 2.2.32)'],
 ['TAMC / TYMC / bile-tolerant Gram-negative bacteria', 'Microbiological quality', '≤ 10⁵ / ≤ 10⁴ / ≤ 10⁴ CFU/g', 'IPH (Ph. Eur. 2.6.12, 2.6.31)'],
 ['Salmonella / E. coli', 'Microbiological quality', 'absent in 25 g / absent in 1 g', 'IPH'],
 ['Aflatoxin B1 / total aflatoxins / ochratoxin A', 'Mould metabolites that could form in storage', '≤ 2 / ≤ 4 / ≤ 20 µg/kg', 'IPH (total aflatoxins); Farmahem (all three)']], [3.6, 3.6, 5.2, 6.06])
N(d, 'Open point for QA: the maximum acceptable count that corresponds to a criterion of 10ⁿ CFU/g is printed as a factor of 5 in SSR 1 and QCSOP 018 A04 and as a factor of 2 in the register. The report evaluates the counts against the nominal criterion and against the factor-5 maximum, and states both.')
H2(d, '4.5', 'Time axis')
B(d, 'Sampling date: the date the laboratory received the sample; where the register does not hold it, the certificate date minus 11 days (the median delay of 153 cannabinoid certificates).')
B(d, 'Between two results of a lot: the months between the two sampling dates. This needs no packaging date and is used for Total THC and microbiology.')
B(d, 'Lot age: months since the lot was first sampled or packaged, whichever is earlier. Release sampling precedes packaging by a median of about 20 days, so lot age is slightly longer than time in the pack. The shelf life runs from the packaging date; the difference is on the safe side.')
H2(d, '4.6', 'Statistical analysis plan')
H2(d, '4.6.1', 'Total THC — within-lot model')
P(d, 'A release result and a retest result of the same lot usually come from two laboratories. A difference between laboratories is not a change of the product, so the two cannot be compared directly. The model separates them:')
pr.eqn(d, r'\ln y_{ij} = \mu_i + \lambda_{m(ij)} + k\,t_{ij} + \varepsilon_{ij}')
P(d, 'where y is the Total THC result j of lot i, μ the level of the lot, λ the offset of the laboratory and method m (CNP-DAB, CNP-Ph. Eur., Farmahem, NGP), t the months since the first sampling of the lot, k the rate of change, and ε the sampling and analytical error. Every lot with two or more results enters. The laboratory offset is constant; the storage times differ from lot to lot (about 1 to 18 months), and that spread identifies k. The model is fitted by least squares; 100·k is the change in % per month.')
B(d, 'Reported: k with its two-sided 95 % confidence interval, the lower one-sided 95 % limit, the residual relative standard deviation, and the laboratory offsets.')
B(d, 'Mean retention after T months is 100·exp(k·T); its lower one-sided 95 % limit is compared with 90.0 % (ICH Q1E §2.6, attribute expected to decrease).')
B(d, 'Sensitivity analyses: (1) robust regression (Huber); (2) one pair per lot, first to last result, separately for each laboratory pair, by least squares and by Theil–Sen; (3) interaction of the slope with potency (lots at or above 18 % Total THC); (4) repeat results from the same laboratory within two months, as a direct estimate of sampling and analytical variability.')
H2(d, '4.6.2', 'CBN — censored regression')
P(d, 'Most retest results are below the limit of quantification. Dropping them or replacing them by a fixed number would bias the rate. They enter as left-censored observations in a linear model of CBN against lot age with normal error, fitted by maximum likelihood (Tobit). The working limit of quantification is 0.20 % for Farmahem (its lowest quantified result; the laboratory prints CBD as "< LOQ (< 0.20)") and 0.01 % for CNP. Reported: the rate with its upper one-sided 95 % limit (profile likelihood), the upper 95 % limit for a single result at 12, 18 and 24 months, the number of results above 1.0 % with the exact (Clopper–Pearson) upper limit of the proportion, and a logistic regression of "quantified" on lot age.')
H2(d, '4.6.3', 'Loss on drying')
P(d, 'Range and number of results above 12.0 %; change within lots where a lot has two results; slope of loss on drying on lot age across lots.')
H2(d, '4.6.4', 'Microbiology')
P(d, 'Release and retest are from the same laboratory (IPH). For each lot with both: the change in log₁₀ count ("< 10" is taken as 5 CFU/g), Wilcoxon signed-rank test, the number of retests above the criterion with its exact upper 95 % limit, and the Spearman correlation of the change with storage time.')
H2(d, '4.6.5', 'Mycotoxins')
P(d, 'Number of results above the criterion; quantified results listed with lot age.')
H2(d, '4.6.6', 'Cross-check against the chamber study (SSR 1)')
B(d, 'The ICH Q1E evaluation of SSR 1 is recomputed.')
B(d, 'A second model uses only the samples of the packaged product (3 to 12 months) in % m/m, with a common slope, because the T0 samples of two lots were taken from the bulk before packaging.')
B(d, 'Mass balance: from the 40 °C/75 % RH data, the Total THC lost per unit of CBN formed. The ratio converts a CBN result into the THC loss that oxidation can explain, and gives a second estimate of the loss that does not depend on the THC assay.')
H2(d, '4.7', 'Decision rules for the shelf life')
P(d, 'A shelf life of T months, for all strains, in the pack studied, is supported when all six rules are met:')
TB(d, ['No.', 'Rule'], [
 ['1', 'Total THC: the lower one-sided 95 % limit of mean retention at T is at least 90.0 %.'],
 ['2', 'CBN: no result above 1.0 %, and the upper 95 % limit for a single result at T is at most 1.0 %.'],
 ['3', 'Loss on drying: no result above 12.0 % and no rising trend.'],
 ['4', 'Microbiology: no retest above the criterion and no growth with storage time; mycotoxins: no result above the criterion.'],
 ['5', 'No extrapolation: T lies within the storage times actually observed, with at least ten lots at or beyond T.'],
 ['6', 'A long-term study at 25 °C/60 % RH on at least three lots covers T with every result within the criteria (ICH Q1A(R2)), and the slope does not depend on potency (sensitivity analysis 3).']], [1.4, 17.06])
P(d, 'If rules 1 to 5 are met for a longer period than rule 6, the longer period is reported as "supported by warehouse data" and is not assigned until the chamber data reach it.')
H2(d, '4.8', 'Known sources of bias and how they are handled')
TB(d, ['Source', 'Effect', 'Handling'], [
 ['Two laboratories and a method change at CNP', 'A constant difference between release and retest', 'Laboratory/method term in the model; same-laboratory pairs reported separately'],
 ['Release sample taken from the bulk before packaging', 'First and later samples are not the same sampling unit', 'Stated as a limitation; Part B takes T0 from the sealed bag'],
 ['Single sample per time point', 'Large scatter of single results', 'Scatter is estimated and reported; conclusions rest on the mean, not on single results; Part B uses three bags per point'],
 ['Warehouse below 25 °C, not 25 °C/60 % RH', 'Slower change than at the label condition', 'Rule 6: the chamber study must cover the shelf life'],
 ['Older lots released by the older CNP method', 'Method and storage time partly coincide', 'Separate term for CNP-DAB and CNP-Ph. Eur.; slope also estimated within the CNP-DAB→Farmahem pairs only'],
 ['Results below the limit of quantification', 'Bias if dropped or substituted', 'Censored regression'],
 ['Retests done in a few campaigns', 'A drift of the retest laboratory would look like a product change', 'Cannot be excluded from these data; Part B uses one laboratory throughout']], [5.0, 5.4, 8.06])
H1(d, 5, 'PART B — CONFIRMATORY BRACKETED STUDY')
H2(d, '5.1', 'Lots')
P(d, 'Nine lots, packed in the commercial pack, chosen before any result of the study is known:')
TB(d, ['Bracket', 'Total THC at release', 'Lots', 'Further condition'], [['Low', 'at or below 12 %', '3', 'at least two strains'], ['Middle', 'above 12 % and below 22 %', '3', 'includes the lot with the highest loss on drying available'], ['High', 'at or above 22 %', '3', 'at least two strains']], [3.0, 5.2, 2.0, 8.26])
P(d, 'The three lots of SSR 2 (Fat Bastard 12.39 %, Cash Cow 14.90 %, Jelly Donuts 21.17 %) are already in the chambers and count towards the middle bracket if the Head of QC so decides. A strain of another chemotype (CBD above 1 %) is outside this design and needs its own study.')
H2(d, '5.2', 'Conditions and time points')
TB(d, ['Study', 'Condition', 'Time points (months)', 'Lots'], [['Long-term', '25 °C ± 2 °C / 60 % RH ± 5 % RH', '0, 3, 6, 9, 12, 18, 24', 'all nine'], ['Intermediate', '30 °C ± 2 °C / 65 % RH ± 5 % RH', '0, 3, 6, 9, 12', 'all nine'], ['Stress', '40 °C ± 2 °C / 75 % RH ± 5 % RH', '0, 3, 6', 'one per bracket']], [3.0, 6.0, 5.46, 4.0])
P(d, 'The accelerated condition showed significant change in all three lots of SSR 1. The intermediate condition is therefore part of the design from the start (ICH Q1A(R2) §2.2.7), and 40 °C/75 % RH is kept only to characterise degradation.')
H2(d, '5.3', 'Sampling')
B(d, 'T0 is taken from sealed bags on the day of chamber charging, never from the bulk.')
B(d, 'Three bags per lot, condition and time point. Each bag is homogenised and analysed in duplicate; the result of the time point is the mean of the three bags, and the three bag results are reported.')
B(d, 'Study bags are of the commercial laminate, vacuum-packed and nitrogen-flushed on the commercial line, filled with 30 g. One 400 g commercial bag per lot is tested at 12 and at 24 months at 25 °C/60 % RH as the bridge between study bag and commercial bag.')
B(d, 'Withdrawal window: ± 7 days up to 6 months, ± 14 days afterwards. This is tighter than the ± 45 days of QCSOP 018 §6.7.1 and is proposed as a change to that SOP.')
H2(d, '5.4', 'Tests')
TB(d, ['Test', 'Time points', 'Note'], [
 ['Appearance, odour', 'every point', ''], ['Bag gross weight, vacuum and seal check', 'every point, every bag', 'non-destructive indicator of a leaking bag (QCSOP 018 A09)'],
 ['Headspace oxygen', 'every point, one bag', 'new; shows whether the nitrogen atmosphere holds'], ['Loss on drying and water activity', 'every point', 'water activity is new; it governs mould growth'],
 ['Δ9-THC, THCA, Total THC, CBN, Total CBD', 'every point', 'one laboratory, Ph. Eur. 3028, for the whole study'], ['TAMC, TYMC, bile-tolerant Gram-negative bacteria, Salmonella, E. coli', '0, 6, 12, 18, 24', ''],
 ['Aflatoxins, ochratoxin A', '0 and the last point', ''], ['Heavy metals, pesticides', '0', 'release results']], [6.4, 4.4, 7.66])
H2(d, '5.5', 'Size of the study')
rsd = fe['resid_rsd_pct']; se_pt = rsd/math.sqrt(3); se_k = se_pt/math.sqrt(9*90); det = (1.645+0.842)*se_k*12
P(d, f'Part A gives the scatter of a single Total THC result: {f1(rsd)} % relative standard deviation (sampling and analysis together). With three bags per point the standard deviation of a time-point mean is {f1(se_pt)} %. With nine lots and five points to 12 months (0, 3, 6, 9, 12; sum of squares of time 90 per lot) the standard error of the common slope is {f2(se_k)} % per month. The study then detects a true loss of {f1(det)} % in 12 months with 80 % power at the one-sided 5 % level. A loss of 10 % is therefore shown or excluded with a clear margin, which three lots and one sample per point could not do.')
H2(d, '5.6', 'Evaluation')
B(d, 'ICH Q1E: poolability of slopes and intercepts at the 0.25 level, then the lower one-sided 95 % limit of Total THC and the upper one-sided 95 % limit of CBN against the criteria. The direction of each test is fixed here, before the data.')
B(d, 'Total THC is evaluated in % m/m and as % of the in-bag T0.')
B(d, 'A result outside the 95 % prediction interval of the lot is out of trend and is investigated under QCSOP 019 before the report is approved.')
B(d, 'If the laboratory or the method changes during the study, a bridging comparison on at least six samples precedes the change.')
H1(d, 6, 'RESPONSIBILITIES AND RECORDS')
TB(d, ['Function', 'Responsibility'], [['QC Department Manager', 'Owns the design and the report; selects the Part B lots; evaluates the data'], ['QA Manager', 'Reviews design and report; assigns the document codes; settles the open point in section 4.4'], ['Qualified Person', 'Approves the shelf life'], ['Warehouse', 'Provides the temperature and humidity records of the storage period']], [5.0, 13.46])
P(d, 'A departure from this design is recorded as a deviation with its effect on the conclusions. A change to the model or to the decision rules after approval is a protocol amendment and is stated in the report.')
refs(d, 7)
d.save(H/'Stability_Study_Design_2026-12-02.docx')
# ============================================================================ REPORT
d = new('STABILITY STUDY REPORT', 'Retrospective evaluation of all production lots', [
 ('Subject', 'Stability of dry cannabis flower, Intermediate Bulk, in the 400 g triplex alu bag, evaluated on every production lot and every external certificate of analysis on file (Part A of the stability study design)'),
 ('Data', f'{R["n_results"]} results from {R["n_certs"]} certificates, {R["n_batches"]} lots, {R["n_strains"]} strains; certificates of 29.01.2025 to 16.09.2026'),
 ('Pack', PACK), ('Report type', 'Retrospective, supportive real-time data; cross-checked against the chamber study SSR 1 rev. 09'), ('Date', DATE), ('Document code', 'to be assigned by QA')])
H1(d, 1, 'BOTTOM LINE')
P(d, f'Shelf life supported: 12 months from the packaging date, for all strains of the THC chemotype, in the 400 g triplex alu bag, "Do not store above 25 °C". The warehouse data alone support 18 months, but no chamber data reach 18 months yet, so 18 months is not assigned.')
TB(d, ['Attribute', 'Finding', 'Verdict'], [
 ['Total THC', f'{T["batches_repeat"]} lots tested twice or more, {f1(T["span_months"][1])} months apart at most. Change {sg(fe["k_pct_month"])} % per month (95 % interval {sg(fe["ci95"][0])} to {sg(fe["ci95"][1])}); no decrease is detected. Lower one-sided 95 % limit of mean retention: {f1(ret["12"][1])} % at 12 months, {f1(ret["18"][1])} % at 18 months.', 'within 90.0 %'],
 ['CBN', f'{C["n"]} results, {C["batches"]} lots, lot age up to {f1(C["age_range"][1])} months. Highest {f2(C["max"])} %; none above 1.0 %. Rate {C["tobit"]["rate_per_month"]:.4f} % per month; upper 95 % limit for a single result {f2(C["tobit"]["upper_at"]["12"])} % at 12 and {f2(C["tobit"]["upper_at"]["18"])} % at 18 months.', 'within 1.0 %'],
 ['Loss on drying', f'{L["n"]} results, {f1(L["min"])} to {f1(L["max"])} %; none above 12.0 %; no trend with lot age (p = {f2(L["cross_sectional_slope"]["p"])}).', 'within 12.0 %'],
 ['Microbiology', f'{M["tamc"]["pairs"]} lots retested after {f1(M["tamc"]["t_range"][0])} to {f1(M["tamc"]["t_range"][1])} months: no retest above the criterion; TAMC fell in {M["tamc"]["fell"]}, rose in {M["tamc"]["rose"]}; Salmonella and E. coli absent in all {M["salm"]["n"]} results.', 'no growth'],
 ['Mycotoxins', f'{Y["afla"]["n"]} total-aflatoxin and {Y["ota"]["n"]} ochratoxin A results; none above the criterion.', 'complies']], [3.0, 12.66, 2.8])
P(d, 'Three conditions attach to the 12 months: the two out-of-trend results of SSR 1 are closed under QCSOP 019, with the bag integrity of P050072 examined; the warehouse temperature record of the storage period is filed with this report; and the confirmatory study (Part B of the design) is started, because a single Total THC result scatters too much for one sample per time point to prove anything about one lot (section 3.1.3).')
H1(d, 2, 'DATA EVALUATED')
cov = R['coverage']
TB(d, ['Parameter', 'Results', 'Lots'], [[n, cov[k]['results'], cov[k]['batches']] for k, n in (('thc', 'Total THC'), ('cbd', 'Total CBD'), ('cbn', 'CBN'), ('lod', 'Loss on drying'), ('tamc', 'TAMC'), ('tymc', 'TYMC'), ('btgn', 'Bile-tolerant Gram-negative bacteria'), ('salm', 'Salmonella'), ('ecoli', 'E. coli'), ('afla', 'Total aflatoxins'), ('afb1', 'Aflatoxin B1'), ('ota', 'Ochratoxin A'))], [8.0, 3.0, 3.0])
P(d, f'Warehouse results only; the ten chamber time points of SSR 1 and three experimental samples are not counted here. Strains ({R["n_strains"]}): ' + ', '.join(R['strains']) + '. Lot age at sampling ranges from 0 to ' + f1(R['age_range_all'][1]) + ' months. The complete table is dataset_long.tsv (and the workbook Stability_Dataset_All_Lots.xlsx).')
H1(d, 3, 'RESULTS')
H2(d, '3.1', 'Total THC')
H2(d, '3.1.1', 'Within-lot model')
lo = fe['lab_offsets_pct']
TB(d, ['Quantity', 'Value'], [
 ['Lots with two or more results / results', f'{T["batches_repeat"]} / {T["results_repeat"]}'], ['Time between first and later sampling (months)', f'{f1(T["span_months"][0])} to {f1(T["span_months"][1])}'],
 ['Rate of change, k (% per month)', f'{sg(fe["k_pct_month"])}  (standard error {f2(fe["se"])}; p = {f2(fe["p"])}; {fe["df"]} degrees of freedom)'], ['Two-sided 95 % interval (% per month)', f'{sg(fe["ci95"][0])} to {sg(fe["ci95"][1])}'],
 ['Lower one-sided 95 % limit (% per month)', sg(fe['lower_one_sided'])], ['Residual relative standard deviation of a single result', f'{f1(fe["resid_rsd_pct"])} %'],
 ['CNP (DAB method) relative to Farmahem', f'{sg(lo["CNP-DAB"][0])} %  (p = {f2(lo["CNP-DAB"][1])})'], ['CNP (Ph. Eur. method) relative to Farmahem', f'{sg(lo["CNP-PhEur"][0])} %  (p = {f2(lo["CNP-PhEur"][1])}; 6 results)']], [8.5, 9.96])
TB(d, ['Storage time (months)', 'Mean retention, estimate (%)', 'Lower one-sided 95 % limit (%)', 'Criterion ≥ 90.0 %'], [[m, f1(ret[m][0]), f1(ret[m][1]), 'met'] for m in ('6', '12', '18', '24')], [4.2, 4.8, 5.0, 4.46])
P(d, f'The estimated rate is positive and not different from zero. Total THC cannot rise in a sealed bag, so the estimate means "no measurable loss". The lower limit is what matters: with 95 % confidence the mean loss is at most {f1(100-ret["12"][1])} % in 12 months and {f1(100-ret["18"][1])} % in 18 months. The 24-month row is an extrapolation beyond the data and is shown for information only.')
pr.figure(d, str(H/'figures/fig1_thc.png'), None, 'Total THC: last result of each lot as % of its first, against the months between the two samplings. The points are not corrected for the laboratory difference; the lines are the within-lot model.', 15.5)
H2(d, '3.1.2', 'Sensitivity analyses')
pp = T['pairs']; rows = []
for k_, n_ in (('CNP-DAB>FHM', 'CNP (DAB) → Farmahem'), ('FHM>FHM', 'Farmahem → Farmahem (same laboratory)'), ('CNP-PhEur>FHM', 'CNP (Ph. Eur.) → Farmahem'), ('NGP>FHM', 'NGP → Farmahem')):
    g = pp[k_]; rows.append([n_, g['n'], f'{f1(g["t_range"][0])}–{f1(g["t_range"][1])}', f1(g['mean_ratio_pct']), f1(g['sd_pct']) if g['sd_pct'] else '—',
        f'{sg(g["slope_pct_month"])} ({sg(g["slope_ci"][0])} to {sg(g["slope_ci"][1])})' if 'slope_pct_month' in g else '—', f'{g["within_90_110"]} of {g["n"]}'])
TB(d, ['Laboratory pair (first → last result)', 'Lots', 'Months', 'Mean ratio (%)', 'SD (%)', 'Slope, % per month (95 % interval)', 'Within 90–110 %'], rows, [4.6, 1.2, 2.0, 2.0, 1.4, 4.9, 2.36], sz=7.5)
B(d, f'Robust regression (Huber): {sg(T["robust"]["k_pct_month"])} % per month (95 % interval {sg(T["robust"]["ci95"][0])} to {sg(T["robust"]["ci95"][1])}). Same conclusion.')
B(d, f'Within the CNP (DAB) → Farmahem pairs alone the slope is {sg(pp["CNP-DAB>FHM"]["slope_pct_month"])} % per month by least squares and {sg(pp["CNP-DAB>FHM"]["theil_sen_pct_month"])} by Theil–Sen. Lots stored 18 months do not read lower than lots stored 4 months.')
B(d, f'Same-laboratory pairs (Farmahem, 4 to 7 months): mean {f1(pp["FHM>FHM"]["mean_ratio_pct"])} % of the first result. No laboratory difference is involved here, and there is no loss.')
B(d, f'Potency: the slope of lots at or above 18 % Total THC differs by {sg(T["interaction_hi_potency"]["extra_slope_pct_month"])} % per month from the others (p = {f2(T["interaction_hi_potency"]["p"])}). No dependence on potency is detected.')
H2(d, '3.1.3', 'Scatter of a single result')
sd_pair = fe['resid_rsd_pct']*math.sqrt(2); from scipy import stats as _st; pout = 2*(1-_st.norm.cdf(10/sd_pair))
P(d, f'A single Total THC result scatters with a relative standard deviation of {f1(fe["resid_rsd_pct"])} % (sampling and analysis together). The ratio of two results of one lot therefore scatters with about {f1(sd_pair)} %, which is what the pairs show ({f1(pp["CNP-DAB>FHM"]["sd_pct"])} % and {f1(pp["FHM>FHM"]["sd_pct"])} %). With that scatter a perfectly stable lot falls outside "± 10 % of release" in about {round(100*pout)} of 100 retests. The three repeat samplings by one laboratory within two months show the same: ' + '; '.join(f'{a} {f2(y1)} % and {f2(y2)} %' for a, c1, y1, c2, y2, t in T['short_interval_repeats']['list']) + '. A single retest result outside ± 10 % is therefore no evidence of degradation, and a single result inside is no evidence of stability. The criterion can be applied to a mean, not to one sample.')
P(d, 'The laboratories also differ: CNP by the DAB method reads about 7 % lower than Farmahem, and CNP by the Ph. Eur. method about 10 % higher (six results; neither difference is significant at 5 %). An inter-laboratory comparison on shared samples is needed before results of the two laboratories are placed side by side on a certificate.')
H2(d, '3.2', 'CBN')
tb = C['tobit']
TB(d, ['Lot age (months)', 'Farmahem results', 'Quantified (≥ 0.20 %)', 'Highest (%)'], [[b['band'].replace('15–30', '15 and over'), b['n'], b['quantified'], f2(b['max']) if b['max'] else '< LOQ'] for b in C['bands']], [4.5, 4.5, 4.8, 4.0])
TB(d, ['Quantity', 'Value'], [
 ['Results / lots', f'{C["n"]} / {C["batches"]}'], ['Results above 1.0 %', f'{C["above_limit"]}; exact upper 95 % limit of the proportion of lots: {f1(100*C["cp_upper95"])} %'], ['Highest result', f'{f2(C["max"])} %'],
 ['Rate (censored regression)', f'{tb["rate_per_month"]:.4f} % per month; upper one-sided 95 % limit {tb["rate_upper95"]:.4f}'],
 ['Mean at 12 / 18 / 24 months', ' / '.join(f2(tb['mean_at'][m]) for m in ('12', '18', '24')) + ' %'], ['Upper 95 % limit for a single result at 12 / 18 / 24 months', ' / '.join(f2(tb['upper_at'][m]) for m in ('12', '18', '24')) + ' %'],
 ['Quantified more often in older lots (logistic regression)', f'p = {C["logit_quantifiable"]["p"]:.3f}; half of the results quantified at about {f1(C["logit_quantifiable"]["age50"])} months']], [8.5, 9.96])
P(d, f'CBN rises slowly and measurably with lot age: it is the one attribute in which storage is seen. At the upper limit of the rate a single result would reach 1.0 % only after about {round(tb["months_to_limit_upper"]/12)} years, far outside any shelf life considered. The 24-month values are an extrapolation.')
pr.figure(d, str(H/'figures/fig2_cbn.png'), None, 'CBN against lot age, all lots. Triangles: Farmahem results below the limit of quantification.', 15.5)
H2(d, '3.3', 'Loss on drying')
P(d, f'{L["n"]} results from {L["batches"]} lots: {f1(L["min"])} to {f1(L["max"])} %, mean {f2(L["mean"])} % (standard deviation {f2(L["sd"])}). None is above 12.0 %. Across lots there is no trend with lot age (slope {L["cross_sectional_slope"]["slope"]:+.3f} % per month, p = {f2(L["cross_sectional_slope"]["p"])}). Loss on drying was repeated in only {len(L["pairs"])} lots in the warehouse (' + '; '.join(f'{b}: {a} → {z} % after {t} months' for b, a, _, z, _, t in L['pairs']) + '), so the within-lot evidence is the chamber study (5.8 to 7.1 % over 12 months, no trend). The highest loss on drying on file is ' + f1(L['max']) + ' %; lots between that value and the 12.0 % limit have never been stored and tested, which is why Part B includes the wettest lot available and water activity.')
H2(d, '3.4', 'Microbiology')
TB(d, ['Parameter', 'Criterion (CFU/g)', 'Results / lots', 'Highest result', 'Above criterion, all results', 'Lots retested', 'Fell / same / rose', 'Median change (log₁₀)', 'Retests above criterion'],
 [[n, c, f'{M[k]["n_results"]} / {M[k]["n_batches"]}', sci(M[k]['max_all']), M[k]['above_limit_all'], M[k]['pairs'], f'{M[k]["fell"]} / {M[k]["same"]} / {M[k]["rose"]}', f'{M[k]["median_log_change"]:+.2f}', M[k]['retest_above_limit']]
  for k, n, c in (('tamc', 'TAMC', '≤ 10⁵'), ('tymc', 'TYMC', '≤ 10⁴'), ('btgn', 'Bile-tolerant Gram-negative', '≤ 10⁴'))], [2.9, 1.8, 1.9, 1.9, 2.1, 1.6, 2.2, 2.0, 2.06], sz=7.5)
P(d, f'Release and retest are from the same laboratory. Between release and retest ({f1(M["tamc"]["t_range"][0])} to {f1(M["tamc"]["t_range"][1])} months) the counts fall: TAMC p = {M["tamc"]["wilcoxon_p"]:.4f}, TYMC p = {M["tymc"]["wilcoxon_p"]:.5f} (Wilcoxon). No retest is above the criterion; with {M["tamc"]["pairs"]} lots the exact upper 95 % limit for the proportion of lots that could exceed it is {f1(100*M["tamc"]["cp_upper95"])} %. The fall is not smaller in lots stored longer (Spearman ρ = {M["tamc"]["spearman_change_vs_time"][0]:+.2f} for TAMC). Salmonella and E. coli are absent in all {M["salm"]["n"]} results.')
P(d, f'{M["tymc"]["above_limit_all"]} release results for TYMC are above the nominal 10⁴ CFU/g (highest {sci(M["tymc"]["max_all"])}); none is above 5 × 10⁴, the maximum acceptable count printed in SSR 1. Whether the factor is 5 or 2 is the open point for QA named in the design (§4.4). It concerns release, not stability: every one of these lots that was retested was below 10⁴ at retest.')
pr.figure(d, str(H/'figures/fig3_tamc.png'), None, 'TAMC at release (month 0) and at retest, one line per lot.', 15.0)
H2(d, '3.5', 'Mycotoxins')
P(d, f'Aflatoxin B1: {Y["afb1"]["n"]} results, none quantified. Total aflatoxins: {Y["afla"]["n"]} results; {len(Y["afla"]["quantified"])} quantified, all at release, between {min(q[2] for q in Y["afla"]["quantified"])} and {max(q[2] for q in Y["afla"]["quantified"])} µg/kg (criterion 4); none of the retests quantifies aflatoxins. Ochratoxin A: {Y["ota"]["n"]} results; one quantified, {Y["ota"]["quantified"][0][2]} µg/kg in {Y["ota"]["quantified"][0][0]} at {Y["ota"]["quantified"][0][3]} months (criterion 20). No mycotoxin forms in storage.')
H2(d, '3.6', 'Cross-check against the chamber study (SSR 1, 25 °C/60 % RH)')
po = I['packaged_only']
TB(d, ['Evaluation', 'Result'], [
 ['ICH Q1E as in SSR 1 (% of T0, 15 points)', f'Recomputed and identical: equal slopes F = {f2(I["F_slopes"])}, equal intercepts F = {f2(I["F_intercepts"])}, common slope {sg(I["common_slope"])} % per month, residual SD {f1(I["resid_sd"])} %'],
 ['Packaged samples only (3–12 months, % m/m, common slope)', f'{po["slope_abs_per_month"]:+.3f} % m/m per month (95 % interval {po["ci95"][0]:+.3f} to {po["ci95"][1]:+.3f}; p = {f2(po["p"])}); lower one-sided 95 % limit {po["lower_one_sided"]:+.4f}; residual RSD {f1(po["rsd_pct"])} %'],
 ['CBN rate at 25 °C/60 % RH', '; '.join(f'{b} {v:.3f}' for b, v in I['cbn_rate'].items()) + ' % per month (P050072: 0–9 months, before its out-of-trend 12-month result)'],
 ['THCA → Δ9-THC (first-order)', 'half-life ' + ', '.join(f'{f1(v)}' for v in I['thca_halflife'].values()) + ' months'],
 ['40 °C/75 % RH, 6 months: THC lost per CBN formed (% m/m per % m/m)', ', '.join(f2(v[-1]['thc_lost_per_cbn']) for v in I['acc'].values())],
 ['P050072 at 12 months, 25 °C/60 % RH', f'THC lost {f2(I["p050072_12m_mass_balance"]["thc_lost"])} % m/m, CBN {f2(I["p050072_12m_mass_balance"]["cbn"])} %: ratio {f2(I["p050072_12m_mass_balance"]["ratio"])}']], [6.6, 11.86])
r_lo = min(v[-1]['thc_lost_per_cbn'] for v in I['acc'].values()); r_hi = max(v[-1]['thc_lost_per_cbn'] for v in I['acc'].values())
P(d, f'Three findings. First, on the packaged samples alone the chamber study shows no loss either; the worst case compatible with the data is no change. Second, CBN forms at 25 °C/60 % RH at 0.004 to 0.031 % per month, of the same order as the {tb["rate_per_month"]:.3f} % per month of the warehouse lots; chamber and warehouse agree. Third, under stress {f1(r_lo)} to {f1(r_hi)} % m/m of Total THC is lost for each 1 % of CBN formed. Applied to the warehouse CBN (mean {f2(tb["mean_at"]["18"])} % at 18 months), oxidation explains a loss of {f2(tb["mean_at"]["18"]*r_lo)} to {f2(tb["mean_at"]["18"]*r_hi)} % m/m, that is {f1(100*tb["mean_at"]["18"]*r_lo/20)} to {f1(100*tb["mean_at"]["18"]*r_hi/20)} % of a 20 % lot. This estimate does not use the THC assay and agrees with the limit found in section 3.1.1.')
P(d, f'The out-of-trend 12-month result of P050072 fits the same ratio ({f2(I["p050072_12m_mass_balance"]["ratio"])}): the THC it lost is the THC that its CBN accounts for. That is the signature of real oxidation in that bag, not of an analytical error, and it points to the bag. The investigation under QCSOP 019 should start with the seal and the remaining bags of that lot.')
P(d, 'THCA converts to Δ9-THC with a half-life of 6 to 8 months at 25 °C/60 % RH. Total THC accounts for it, but the product changes from a THCA product to a largely decarboxylated one within the shelf life. If a customer specification states THCA or Δ9-THC separately, it will not be met at 12 months.')
pr.figure(d, str(H/'figures/fig4_ich.png'), None, 'Chamber study SSR 1, 25 °C/60 % RH: Total THC as % of T0, CBN, and THCA with Δ9-THC.', 16.5)
H1(d, 4, 'EVALUATION AGAINST THE DECISION RULES')
n12 = sum(1 for a in R['annex_thc'] if a[5] >= 12); n18 = sum(1 for a in R['annex_thc'] if a[5] >= 18); c12 = sum(b['n'] for b in C['bands'][2:]); c15 = C['bands'][3]['n']
TB(d, ['Rule', '12 months', '18 months'], [
 ['1  Total THC lower limit ≥ 90.0 %', f'{f1(ret["12"][1])} % — met', f'{f1(ret["18"][1])} % — met'],
 ['2  CBN: none above 1.0 %; single-result upper limit ≤ 1.0 %', f'{f2(tb["upper_at"]["12"])} % — met', f'{f2(tb["upper_at"]["18"])} % — met'],
 ['3  Loss on drying: none above 12.0 %, no trend', 'met', 'met'], ['4  Microbiology and mycotoxins', 'met', 'met'],
 ['5  At least ten lots at or beyond the period', f'Total THC {n12} lots, CBN {c12} results — met', f'Total THC {n18} lot(s) at 18 months; CBN {c15} results at 15 months and over — not met for Total THC'],
 ['6  Chamber study at 25 °C/60 % RH on three lots covers the period; no dependence on potency', 'covered to 12 months by SSR 1; two out-of-trend results open — met on condition', 'not covered']], [7.4, 5.4, 5.66])
H1(d, 5, 'SHELF LIFE')
P(d, 'Shelf life: 12 months from the packaging date. Storage statement: "Do not store above 25 °C". Scope: dry cannabis flower, Intermediate Bulk, every strain of the THC chemotype, in the triplex alu bag of 400 g, vacuum-packed and nitrogen-flushed.')
P(d, 'This is one step beyond SSR 1, which could speak for Grape Pie only. The extension to all strains rests on the unselected data of this report: 68 lots of 23 strains with repeated Total THC results, 89 lots with CBN results, no dependence of the rate on potency, and agreement between warehouse and chamber.')
P(d, 'Conditions:')
B(d, 'The two out-of-trend results of SSR 1 are closed under QCSOP 019. If the P050072 bag is found to have leaked, a seal and vacuum check is added to packaging and to every stability pull.')
B(d, 'The warehouse temperature and humidity record for 01.2025–09.2026 is filed with this report. The data were generated at the conditions actually held (nominal 20 °C); if the record shows long periods well below 25 °C, the statement at 25 °C rests on SSR 1 alone.')
B(d, 'Part B of the design is started. The 12 months are confirmed, shortened or extended on its 12-month data.')
P(d, 'Not concluded: 18 or 24 months (no chamber data); the final retail pack; an opened bag (in-use period); strains of another chemotype; lots with loss on drying above 10.3 %.')
H1(d, 6, 'LIMITATIONS')
B(d, 'Retrospective study; the plan was written after the data existed. The safeguards are in the design, §4.1.')
B(d, 'Release and retest come mostly from different laboratories. The model removes a constant difference; a drift of a laboratory over time cannot be told from a product change.')
B(d, 'The release sample is from the bulk before packaging; the retest sample from one bag. One sample per occasion.')
B(d, 'Warehouse storage is below 25 °C, not at 25 °C/60 % RH.')
B(d, 'For low-potency lots the same absolute loss is a larger relative loss; only a few lots below 12 % Total THC were retested. Part B brackets them.')
B(d, 'Terpenes, appearance, water activity and headspace oxygen were never measured in storage.')
H1(d, 7, 'APPROVAL')
TB(d, ['Function', 'Name', 'Signature', 'Date'], [['Prepared by (QC Department Manager)', '', '', ''], ['Reviewed by (QA Manager)', '', '', ''], ['Approved by (Qualified Person)', '', '', '']], [6.0, 5.0, 4.0, 3.46], first_bold=False)
refs(d, 8)
H1(d, 9, 'ANNEX A — TOTAL THC, FIRST AND LAST RESULT OF EVERY LOT TESTED TWICE OR MORE')
TB(d, ['Lot', 'Strain', 'Laboratories', 'First (%)', 'Last (%)', 'Months', 'Last as % of first'], [[a[0], a[1], a[2].replace('>', ' → ').replace('FHM', 'Farmahem'), f2(a[3]), f2(a[4]), f1(a[5]), f1(a[6])] for a in R['annex_thc']], [2.2, 3.8, 4.6, 1.8, 1.8, 1.6, 2.66], sz=7.5)
N(d, 'Not corrected for the laboratory difference. A ratio in this table is not a measure of degradation; see section 3.1.')
H1(d, 10, 'ANNEX B — CBN, QUANTIFIED RESULTS AT LOT AGE OF SIX MONTHS AND OVER')
TB(d, ['Lot', 'Strain', 'Lot age (months)', 'Laboratory', 'CBN (%)', 'Certificate'], [[a[0], a[1], f1(a[2]), a[3].replace('FHM', 'Farmahem'), a[4], a[5]] for a in R['annex_cbn'] if a[4] != '< LOQ' and a[2] >= 6], [2.2, 4.0, 2.6, 2.6, 2.0, 5.06], sz=7.5)
N(d, f'All {C["n"]} CBN results, including those below the limit of quantification, are in dataset_long.tsv.')
H1(d, 11, 'ANNEX C — CALCULATIONS')
P(d, 'Within-lot model for Total THC (least squares; one level per lot, one offset per laboratory and method, one common rate):')
pr.eqn(d, r'\ln y_{ij} = \mu_i + \lambda_{m(ij)} + k\,t_{ij} + \varepsilon_{ij}')
P(d, 'Mean retention after T months and its lower one-sided 95 % limit:')
pr.eqn(d, r'R(T) = 100\,e^{kT} \qquad R_L(T) = 100\,e^{(k - t_{0.95,\nu}\,s_k)\,T}')
P(d, f'With k = {fe["k_pct_month"]/100:+.5f} per month, s = {fe["se"]/100:.5f}, ν = {fe["df"]}: R_L(12) = {f1(ret["12"][1])} %.')
P(d, 'Censored regression for CBN (c the result, L the limit of quantification, Φ and φ the standard normal distribution and density):')
pr.eqn(d, r'\ell(a,b,\sigma) = \sum_{\mathrm{quantified}} \ln\!\left[\tfrac{1}{\sigma}\,\varphi\!\left(\tfrac{c_i - a - b\,t_i}{\sigma}\right)\right] + \sum_{<L} \ln \Phi\!\left(\tfrac{L_i - a - b\,t_i}{\sigma}\right)')
P(d, 'Upper 95 % limit for a single result at T, with b_U the profile-likelihood upper limit of the rate:')
pr.eqn(d, r'c_U(T) = a + b_U\,T + 1.645\,\sigma')
P(d, 'Exact upper 95 % limit of a proportion when none of n lots exceeds the criterion:')
pr.eqn(d, r'p_U = 1 - 0.05^{1/n}')
P(d, 'Calculations: Python 3 (NumPy, SciPy, statsmodels); scripts and data are filed with this report.')
d.save(H/'Stability_Study_Report_2026-12-02.docx')
print('built')
