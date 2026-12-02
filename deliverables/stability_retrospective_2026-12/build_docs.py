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
NSTR = len([x for x in R['strains'] if 'not stated' not in x])
LT = I['limits_at_covered']; COV = I['covered_all']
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
 'ICH Q1A(R2), Stability Testing of New Drug Substances and Products, Step 4 of 6 February 2003 (CPMP/ICH/2736/99) — §2.1.7 significant change for a drug substance (p. 4); §2.2.2 photostability (p. 6); §2.2.3 selection of batches (pp. 6–7); §2.2.4 container closure system (p. 7); §2.2.5 specification (p. 7); §2.2.6 testing frequency (pp. 7–8); §2.2.7.1 general case and significant change (pp. 8–9); §2.2.7.2 impermeable containers (p. 9); §2.2.8 stability commitment (p. 12); §2.2.9 evaluation (pp. 12–13); §2.2.10 statements/labelling (p. 13). No DOI.',
 'ICH Q1B, Photostability Testing of New Drug Substances and Products, Step 4 of November 1996 (CPMP/ICH/279/95) — drug product testing and confirmatory exposure (pp. 2–3). No DOI.',
 'ICH Q1D, Bracketing and Matrixing Designs for Stability Testing, Step 4 of February 2002 (CPMP/ICH/4104/00) — §2.3 bracketing, §2.3.1.1 strength (p. 2). No DOI.',
 'ICH Q1E, Evaluation of Stability Data, Step 4 of February 2003 (CPMP/ICH/420/02) — §2.1 general principles and mass balance (pp. 1–2); §2.3 extrapolation (p. 3); §2.4.2, §2.4.2.1, §2.4.2.2 significant change at the accelerated condition (p. 5); §2.6 general statistical approaches (pp. 6–7); Appendix B.2.2.1 analysis of covariance (p. 10); B.4 bracketing designs (p. 13). No DOI.',
 'EMA/HMPC, Guideline on quality of herbal medicinal products / traditional herbal medicinal products (CPMP/QWP/2819/00 Rev. 2), and Guideline on specifications for herbal substances, herbal preparations and herbal medicinal products (CPMP/QWP/2820/00 Rev. 2), 2011. No DOI.',
 'EMA, Guideline on declaration of storage conditions (CPMP/QWP/609/96 Rev. 2), 2007; Note for guidance on in-use stability testing of human medicinal products (CPMP/QWP/2934/99), 2001. No DOI. Cited from the author\'s knowledge; not re-read for this document.',
 'EudraLex Volume 4, EU GMP, Part I, Chapter 6 Quality Control — on-going stability programme (points 6.26–6.36, as cited in SSR 1); Annex 7 Manufacture of Herbal Medicinal Products.',
 'European Pharmacopoeia, monograph Cannabis flos (3028); general chapters 5.1.8, 2.6.12, 2.6.13, 2.6.31, 2.8.18, 2.8.22, 2.2.32.',
 'Purely Plant QCSOP 018 Stability Study Management (§6.7, 6.10, 6.12) and QCSOP 019 (out-of-trend results), as cited in SSR 1.',
 'Purely Plant, Stability study report SSR 1 rev. 09 and SSR 2. Cited for the study design only; no result is taken from them.',
 'Data sources of this study, and the only ones: CoQ Analysis Master v57 (27.09.2026); eCoA database (Drive folder eCoA_DATABASE); SS eCoA database (Drive folder SS_eCoA_DATABASE, ten certificates). Data set and calculation scripts: build_dataset.py, analyse.py, results.json.']
def refs(d, n):
    H1(d, n, 'REFERENCES')
    for i, r in enumerate(REFS, 1): P(d, f'[{i}]  {r}', 2)
    N(d, 'ICH section and page numbers were read on 02.12.2026 from the Step 4 texts published at database.ich.org. ICH has a consolidated revision of the Q1 series in progress (draft of 2025); its status is to be checked before this document is approved, and this document is to be revised if it has come into force.')
PACK = 'Triplex alu bag PET 12 · ALU 7 · PE 80, 300 × 500 mm, net 400.0 g ± 3 %; vacuum-packed, flushed with nitrogen (medical gas), heat-sealed'
# ============================================================================ DESIGN
d = new('STABILITY STUDY DESIGN', 'Study design and statistical analysis plan', [
 ('Subject', 'Part A: retrospective evaluation of every production lot and every external certificate of analysis on file. Part B: confirmatory bracketed study across strains.'),
 ('Product', 'Cannabis flos, dry cannabis flower for medical use, Intermediate Bulk (InB), all strains (THC chemotype)'),
 ('Pack', PACK), ('Date', DATE), ('Document code', 'to be assigned by QA'), ('Data sources', 'CoQ Analysis Master v57, the eCoA database and the SS eCoA database — no other')])
H1(d, 1, 'PURPOSE')
P(d, 'This design answers one question: does dry cannabis flower, Intermediate Bulk, in the 400 g triplex alu bag stay within its specification during storage, for every strain produced, and for how long. It does so in two parts.')
B(d, 'Part A uses what already exists: every lot ever produced and every certificate of analysis issued for it by an external laboratory. It measures how the stability-indicating attributes change with storage time.')
B(d, 'Part B is a prospective study that closes the gaps Part A cannot close: storage at the ICH conditions, the same laboratory and method throughout, a start value taken from the sealed bag, and replicate sampling.')
P(d, 'Part A is supporting data in the sense of ICH Q1A(R2) §2.2.3 ("Other supporting data can be provided") and ICH Q1E §2.1. It is not a formal stability study and cannot set a shelf life by itself. The formal studies are the chamber study on file (SS eCoA database) and Part B; section 4.7 says how the two kinds of evidence are combined.')
H1(d, 2, 'REGULATORY BASIS AND ICH CONFORMITY OF THE DESIGN')
H2(d, '2.1', 'Which arm of ICH Q1A(R2) applies')
P(d, 'ICH Q1A(R2) treats a drug substance (§2.1: retest period; significant change is failure to meet the specification) and a drug product (§2.2: shelf life; significant change includes a 5 % change in assay from the initial value). Cannabis flos Intermediate Bulk can be read either way: as a herbal substance that is the active substance of a later product, or as the bulk of a herbal medicinal product. This is a regulatory classification for QA and the Qualified Person to make. Until they do, this design follows the drug-product arm, because it is the stricter one; every requirement of the drug-substance arm is then met as well.')
H2(d, '2.2', 'Requirement by requirement')
TB(d, ['ICH text', 'Requirement', 'In this design'], [
 ['Q1A(R2) §2.2.2; Q1B', 'Photostability on at least one primary batch', 'Section 5.6: one lot, exposed outside the pack and in the pack'],
 ['Q1A(R2) §2.2.3', 'At least three primary batches, same formulation, same container closure system as marketed, production process representative', 'Part B: nine production lots; the chamber study on file: three lots. Part A is supporting data only'],
 ['Q1A(R2) §2.2.4', 'Testing in the container closure system proposed for marketing', 'Part B is run in the commercial 400 g bag; T0 is taken from the sealed bag'],
 ['Q1A(R2) §2.2.5', 'Attributes susceptible to change; validated, stability-indicating procedures; replication according to the validation results; shelf-life acceptance criteria', 'Section 5.4; the validation reports of the laboratory are filed with the protocol; three increments per bag because of the scatter found in Part A'],
 ['Q1A(R2) §2.2.6', 'Long-term every 3 months in year 1, every 6 months in year 2, then annually; accelerated at least 0, 3, 6; intermediate at least four points, e.g. 0, 6, 9, 12', 'Section 5.2 meets each'],
 ['Q1A(R2) §2.2.7.1', 'Long-term 25 °C/60 % RH (12 months of data at least); accelerated 40 °C/75 % RH (6 months); intermediate 30 °C/65 % RH when the accelerated condition shows significant change', 'All three conditions on all nine lots. Significant change is defined as in the guideline (section 4.4)'],
 ['Q1A(R2) §2.2.7.2', 'For impermeable containers humidity is not a concern', 'The alu laminate is impermeable only while the seal holds; seal integrity is therefore tested at every pull'],
 ['Q1A(R2) §2.2.8', 'Commitment to continue the studies through the shelf life and on production batches', 'Section 5.8'],
 ['Q1A(R2) §2.2.9; Q1E §2.6, App. B', '95 % confidence limit of the mean against the acceptance criterion; one-sided when the direction is known; poolability at 0.25', 'Section 5.7; the direction of each test is fixed before the data'],
 ['Q1E §2.4.2', 'With significant change at the accelerated condition the shelf life depends on the intermediate condition; with significant change there too, no extrapolation', 'Section 4.7, rules 1 and 2'],
 ['Q1E §2.1', 'Mass balance is assessed', 'Section 4.6.6'],
 ['Q1D §2.3', 'Bracketing covers intermediate levels only if the tested levels are the extremes, and for strengths of identical or closely related formulations', 'Section 5.1 applies it to potency by analogy and says what follows if that is not accepted'],
 ['Q1A(R2) §2.2.10', 'Storage statement linked directly to the demonstrated stability', 'Section 4.7, rule 6'],
 ['CPMP/QWP/2819/00 Rev. 2; EU GMP Chapter 6', 'Herbal substance: markers and degradation; on-going stability; out-of-trend results investigated', 'Total THC is the assay marker, CBN the degradation product; QCSOP 018 and 019']], [3.4, 7.4, 7.66], sz=7.5)
H1(d, 3, 'PRODUCT, PACK AND STORAGE')
TB(d, ['Item', 'Description'], [['Product', 'Cannabis flos, dry cannabis flower for medical use, Intermediate Bulk (InB)'], ['Strains', f'{R["n_strains"]} strains on file, all THC chemotype (Total CBD at most 0.25 % in every result)'],
 ['Pack', PACK], ['Warehouse storage (Part A)', 'Monitored warehouse, below 25 °C (nominal 20 °C), relative humidity below 50 %, as described by the Head of QC; the record is to be filed'],
 ['Chamber storage', '25 °C ± 2 °C / 60 % RH ± 5 % RH; 30 °C ± 2 °C / 65 % RH ± 5 % RH; 40 °C ± 2 °C / 75 % RH ± 5 % RH']], [4.5, 13.96])
H1(d, 4, 'PART A — RETROSPECTIVE EVALUATION OF ALL LOTS')
H2(d, '4.1', 'Type of study and its honest limits')
P(d, 'Part A is a retrospective observational study. This plan was written after the results existed. Three safeguards keep the evaluation from being steered by the results:')
B(d, 'Every lot is included by rule (section 4.2). No lot is chosen or left out because of its result.')
B(d, 'The model, the criteria and the decision rules are fixed in this document and applied once.')
B(d, 'Every sensitivity analysis listed in section 4.6 is reported, whatever it shows.')
H2(d, '4.2', 'Population')
TB(d, ['Rule', 'Content'], [
 ['Included', 'Every lot in CoQ Analysis Master v57 with at least one certificate of analysis from an external laboratory (CNP – UKIM Faculty of Pharmacy, Farmahem, IPH, NGP).'],
 ['Lot identity', 'The lot assignment of v57 governs; where a v57 row holds several P lots, the file name in the eCoA database decides. A certificate is never credited to a sister sub-lot.'],
 ['Excluded: in-house records', 'Purely Plant records without a certificate code are not certificates (ruling of 17.09.2026).'],
 ['Excluded: experimental samples', 'The starred experimental samples (three certificates).'],
 ['Analysed separately', 'The ten certificates of the SS eCoA database (CNP ППК26032–37, 26057–60) are chamber time points, not warehouse results; they enter only section 4.6.6.'],
 ['Not stability-indicating', 'Heavy metals and pesticide residues do not change in a sealed pack and are not evaluated.']], [4.5, 13.96])
H2(d, '4.3', 'Data sources and data integrity')
P(d, 'Only three sources are used (Head of QC, 02.12.2026). No value comes from any other record, report or memory.')
TB(d, ['Source', 'What is taken from it'], [
 ['CoQ Analysis Master v57', 'Every result, with its certificate, certificate date and laboratory (sheet CoQ Parameter Tracker); the date the laboratory received the sample (CoQ References); the method of each certificate (CoQ Compilation); the packaging date (Batch Dates); the strain (Batch Coverage)'],
 ['eCoA database (Drive, eCoA_DATABASE)', 'The lot a certificate belongs to, from its file name, for the two v57 rows that hold several P lots (GRC102501, JD012603). One certificate that v57 does not hold: CNP ППК25312, the release certificate of P050202'],
 ['SS eCoA database (Drive, SS_eCoA_DATABASE)', 'Which certificates are stability time points, and their lot, month and condition, from the file names. Their values are those v57 holds for the same ten certificates']], [5.0, 13.46])
P(d, 'build_dataset.py turns these into one table; analyse.py makes every calculation; results.json holds every number printed in the report, and the report is generated from it. Two certificates were read from their Drive text layer on 02.12.2026: ППК25312 (not in v57) and ППК26037 (to settle a disagreement, see the report §3.6). What the databases do not hold is not used; the report lists it.')
H2(d, '4.4', 'Attributes and acceptance criteria')
TB(d, ['Attribute', 'Role', 'Acceptance criterion', 'Laboratory and method'], [
 ['Total THC', 'Assay marker', '90.0–110.0 % of the initial value (QCSOP 018 §6.10); evaluated on the 95 % confidence limit of the mean (ICH Q1E §2.6)', 'CNP: HPLC, DAB 2018 until ППК26069, Ph. Eur. 3028 after; Farmahem: HPLC, Ph. Eur. 2.2.29'],
 ['CBN', 'Degradation product of THC; primary stability indicator', '≤ 1.0 %', 'as Total THC'],
 ['Loss on drying', 'Water content; pack tightness', '≤ 12.0 %', 'CNP; Farmahem (Ph. Eur. 2.2.32)'],
 ['TAMC / TYMC / bile-tolerant Gram-negative bacteria', 'Microbiological quality', '≤ 10⁵ / ≤ 10⁴ / ≤ 10⁴ CFU/g', 'IPH (Ph. Eur. 2.6.12, 2.6.31)'],
 ['Salmonella / E. coli', 'Microbiological quality', 'absent in 25 g / absent in 1 g', 'IPH'],
 ['Aflatoxin B1 / total aflatoxins / ochratoxin A', 'Mould metabolites that could form in storage', '≤ 2 / ≤ 4 / ≤ 20 µg/kg', 'IPH (total aflatoxins); Farmahem (all three)']], [3.6, 3.6, 5.2, 6.06])
N(d, 'Open point for QA: the maximum acceptable count that corresponds to a criterion of 10ⁿ CFU/g is not stated in v57, which gives the nominal criterion only; QCSOP 018 A04 prints a factor of 5. The report evaluates the counts against the nominal criterion and against the factor-5 maximum, and states both.')
P(d, 'Shelf-life specification. ICH Q1A(R2) §2.2.5 and Q1E §2.6 compare the data with the acceptance criterion of the shelf-life specification. For Total THC the house stability criterion is 90.0–110.0 % of the initial value, while the specification on the certificate of quality is the potency grade window of the lot. The two are not the same thing. Both are reported in Part B; QA decides which of them is the shelf-life specification and records it in QCSOP 018.')
P(d, 'Significant change (accelerated and intermediate conditions), as in ICH Q1A(R2) §2.2.7.1: a 5 % change in Total THC from the initial value; CBN above 1.0 %; failure of appearance. It is judged on the mean of the time point. QCSOP 018 §6.10 uses 10 % for Total THC; that is not the ICH definition, and a change of the SOP to 5 % is proposed.')
H2(d, '4.5', 'Time axis')
B(d, 'Sampling date: the date the laboratory received the sample; where v57 does not hold it, the certificate date minus 11 days (the median delay of 153 cannabinoid certificates).')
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
H2(d, '4.6.6', 'Chamber study (SS eCoA database)')
B(d, 'The certificates of the SS eCoA database are evaluated under ICH Q1E: T0 is the last release certificate of the lot by the same laboratory; time is the month in the file name; analysis of covariance at the 0.25 level, then the 95 % confidence limits of the mean at the last month covered by all three lots.')
B(d, 'Mass balance: from the 40 °C/75 % RH data, the Total THC lost per unit of CBN formed. The ratio converts a CBN result into the THC loss that oxidation can explain, and gives a second estimate of the loss that does not depend on the THC assay.')
H2(d, '4.7', 'Decision rules for the shelf life')
P(d, 'The shelf life is set by the formal studies under ICH Q1E. Part A can support it or speak against it; it cannot lengthen it. A shelf life of T months is proposed when all six rules are met:')
TB(d, ['No.', 'Rule', 'Basis'], [
 ['1', 'Long-term data at 25 °C/60 % RH on at least three primary lots in the marketed pack cover T, and at T the 95 % confidence limit of the mean of every quantitative attribute is within its acceptance criterion (least favourable lot if the lots cannot be pooled).', 'Q1A(R2) §2.2.3, §2.2.9; Q1E §2.6'],
 ['2', 'While the accelerated condition shows significant change and no intermediate data exist, or the intermediate condition shows significant change too, T does not exceed the period covered by long-term data. With no significant change at the intermediate condition and a statistical analysis, T may be up to one and a half times that period, at most 6 months beyond it.', 'Q1E §2.4.2.1, §2.4.2.2'],
 ['3', 'Supporting data, Total THC: the lower one-sided 95 % limit of mean retention at T is at least 90.0 %, and the rate does not depend on potency.', 'Q1E §2.1 (supporting data)'],
 ['4', 'Supporting data, CBN: no result above 1.0 %, and the upper 95 % limit for a single result at T is at most 1.0 %. Loss on drying: none above 12.0 %, no rising trend. Microbiology: no retest above the criterion, no growth. Mycotoxins: none above the criterion.', 'Q1A(R2) §2.2.5'],
 ['5', 'Supporting data cover T: at least ten lots tested at or beyond T.', 'no extrapolation of supporting data'],
 ['6', 'The storage statement is the one the long-term condition supports: 25 °C/60 % RH gives "Do not store above 25 °C".', 'Q1A(R2) §2.2.10; CPMP/QWP/609/96 Rev. 2']], [1.2, 12.4, 4.86])
P(d, 'A strain is covered by a shelf life when it is one of the lots of rule 1, or when the bracketing of section 5.1 covers it. Until Part B has run, strains other than Grape Pie rest on rules 3 to 5 alone; the report says so wherever it states a shelf life.')
H2(d, '4.8', 'Known sources of bias and how they are handled')
TB(d, ['Source', 'Effect', 'Handling'], [
 ['Two laboratories and a method change at CNP', 'A constant difference between release and retest', 'Laboratory/method term in the model; same-laboratory pairs reported separately'],
 ['Release sample taken from the bulk before packaging', 'First and later samples are not the same sampling unit', 'Stated as a limitation; Part B takes T0 from the sealed bag'],
 ['Single sample per time point', 'Large scatter of single results', 'Scatter is estimated and reported; conclusions rest on the mean, not on single results; Part B uses three bags per point'],
 ['Warehouse below 25 °C, not 25 °C/60 % RH', 'Slower change than at the label condition', 'Rule 1: the chamber study must cover the shelf life'],
 ['Older lots released by the older CNP method', 'Method and storage time partly coincide', 'Separate term for CNP-DAB and CNP-Ph. Eur.; slope also estimated within the CNP-DAB→Farmahem pairs only'],
 ['Results below the limit of quantification', 'Bias if dropped or substituted', 'Censored regression'],
 ['Retests done in a few campaigns', 'A drift of the retest laboratory would look like a product change', 'Cannot be excluded from these data; Part B uses one laboratory throughout']], [5.0, 5.4, 8.06])
H1(d, 5, 'PART B — FORMAL STUDY ACROSS STRAINS')
H2(d, '5.1', 'Lots and bracketing')
P(d, 'Nine production lots in the commercial pack, chosen before any result of the study is known:')
TB(d, ['Level', 'Total THC at release', 'Lots', 'Further condition'], [['Low extreme', 'the lowest potency produced (at or below 12 %)', '3', 'at least two strains'], ['High extreme', 'the highest potency produced (at or above 22 %)', '3', 'at least two strains'], ['Middle (check on the bracket)', 'between the two', '3', 'includes the lot with the highest loss on drying available']], [4.0, 5.6, 1.6, 7.26])
P(d, 'ICH Q1D §2.3.1.1 allows bracketing for strengths of identical or closely related formulations, and only when the tested levels are the extremes. Strains of cannabis flower are not strengths of one formulation; they are the same herbal substance, same process, same pack, differing in cannabinoid content and in minor constituents. Bracketing by potency is therefore an application by analogy. Its justification is the supporting data of Part A (no dependence of the rate of change on potency or strain) and the middle level, which is tested in full so that the assumption is checked and not only made. If the competent authority does not accept the analogy, each strain placed on the market needs its own three lots; the nine lots then count for their own strains.')
P(d, 'If the extremes differ in stability, every strain takes the shelf life of the less stable extreme (ICH Q1D §2.3.2). The three lots of SSR 2 (Fat Bastard 12.39 %, Cash Cow 14.90 %, Jelly Donuts 21.17 %) are already in the chambers; whether they count towards this study is for the Head of QC to decide. A strain of another chemotype (CBD above 1 %) is outside this design.')
H2(d, '5.2', 'Conditions and time points')
TB(d, ['Study', 'Condition', 'Time points (months)', 'Lots', 'ICH Q1A(R2)'], [['Long-term', '25 °C ± 2 °C / 60 % RH ± 5 % RH', '0, 3, 6, 9, 12, 18, 24', 'all nine', '§2.2.6, §2.2.7.1'], ['Intermediate', '30 °C ± 2 °C / 65 % RH ± 5 % RH', '0, 3, 6, 9, 12', 'all nine', '§2.2.6: at least four points'], ['Accelerated', '40 °C ± 2 °C / 75 % RH ± 5 % RH', '0, 3, 6', 'all nine', '§2.2.6: at least three points']], [2.6, 5.4, 4.2, 2.0, 4.26])
P(d, 'Accelerated testing showed significant change in all three lots on file. The intermediate condition is therefore started together with the other two and not after the accelerated result (ICH Q1A(R2) §2.2.7.1). The SS eCoA database holds 40 °C/75 % RH results at 6 months only for two of the three lots; three points are the minimum, and this design restores them.')
H2(d, '5.3', 'Pack and sampling')
B(d, 'Every sample is a commercial bag: ' + PACK + ' (ICH Q1A(R2) §2.2.4). No smaller study bag is used.')
B(d, 'One bag per lot, condition and time point; a second bag is stored for each point as reserve.')
B(d, 'T0 is taken from a sealed bag on the day of chamber charging, never from the bulk before packaging.')
B(d, 'From each bag three increments are taken (top, middle, bottom), homogenised separately and each analysed in duplicate. The result of the time point is the mean of the three; the three are reported. ICH Q1A(R2) §2.2.5 makes replication depend on the variability of the procedure; Part A found a relative standard deviation of 9 % for a single result.')
B(d, 'At T0, for one lot per level, three bags are tested with three increments each. This separates the scatter between bags from the scatter within a bag and shows whether three increments from one bag are enough.')
B(d, 'Withdrawal window: ± 7 days up to 6 months, ± 14 days afterwards. ICH sets no window; this is tighter than the ± 45 days of QCSOP 018 §6.7.1 and is proposed as a change to that SOP.')
H2(d, '5.4', 'Tests')
TB(d, ['Test', 'Time points', 'Note'], [
 ['Appearance, odour', 'every point', 'failure is a significant change'], ['Bag gross weight, vacuum and seal check', 'every point, every bag', 'the pack is impermeable only while the seal holds (ICH Q1A(R2) §2.2.7.2)'],
 ['Headspace oxygen', 'every point', 'new; shows whether the nitrogen atmosphere holds'], ['Loss on drying and water activity', 'every point', 'water activity is new; it governs mould growth'],
 ['Δ9-THC, THCA, Total THC, CBN, Total CBD; chromatogram inspected for new peaks', 'every point', 'one laboratory, Ph. Eur. 3028, validated and stability-indicating, for the whole study'], ['TAMC, TYMC, bile-tolerant Gram-negative bacteria, Salmonella, E. coli', '0, 6, 12, 18, 24 (long-term); 0 and last point (other conditions)', ''],
 ['Aflatoxins, ochratoxin A', '0 and the last point', ''], ['Heavy metals, pesticides', '0', 'release results; not susceptible to change']], [6.4, 4.6, 7.46])
H2(d, '5.5', 'Size of the study')
rsd = fe['resid_rsd_pct']; se_pt = rsd/math.sqrt(3); se_k = se_pt/math.sqrt(9*90); det = (1.645+0.842)*se_k*12
P(d, f'Part A gives the scatter of a single Total THC result: {f1(rsd)} % relative standard deviation (sampling and analysis together). If three increments scatter like three independent samples, the standard deviation of a time-point mean is {f1(se_pt)} %. With nine lots and five points to 12 months (sum of squares of time 90 per lot) the standard error of a common slope is {f2(se_k)} % per month, and the study detects a true loss of {f1(det)} % in 12 months with 80 % power at the one-sided 5 % level. The 5 % significant-change criterion of ICH can then be judged, which one sample per point cannot do. The assumption about the increments is tested at T0 (section 5.3); if bags differ more than increments, the number of bags per point is raised.')
H2(d, '5.6', 'Photostability')
P(d, 'ICH Q1A(R2) §2.2.2 and ICH Q1B: one primary lot, confirmatory study, at not less than 1.2 million lux hours and 200 watt hours per square metre of near ultraviolet, with a dark control. Tested on the flower exposed outside the pack and on the flower in the sealed bag. Tests: appearance, Total THC, Δ9-THC, THCA, CBN. The alu laminate is opaque, so the product in the pack is expected to be unchanged; the exposed sample shows what happens once a bag is opened.')
H2(d, '5.7', 'Evaluation')
B(d, 'ICH Q1E §2.6 and Appendix B: each attribute separately; poolability of slopes and intercepts at the 0.25 level (bracketing design: Appendix B.4); then the earliest time at which the 95 % confidence limit of the mean meets the acceptance criterion.')
B(d, 'Direction, fixed here before the data: Total THC decreases, lower one-sided limit; CBN increases, upper one-sided limit; loss on drying can move either way, two-sided limits.')
B(d, 'Total THC is evaluated in % m/m and as % of the in-bag T0. Goodness of fit of the line is checked (ICH Q1A(R2) §2.2.9).')
B(d, 'Significant change at the accelerated and intermediate conditions is judged as defined in section 4.4. Extrapolation follows rule 2 of section 4.7.')
B(d, 'Mass balance: Total THC lost against CBN formed, per lot and condition (ICH Q1E §2.1).')
B(d, 'A result outside the 95 % prediction interval of the lot is out of trend and is investigated under QCSOP 019 before the report is approved.')
B(d, 'If the laboratory or the method changes during the study, a bridging comparison on at least six samples precedes the change.')
H2(d, '5.8', 'Stability commitment')
B(d, 'The long-term studies on file and Part B are continued through the proposed shelf life, and the accelerated studies for 6 months (ICH Q1A(R2) §2.2.8).')
B(d, 'After approval of a shelf life, at least one production lot per year is added to the on-going stability programme at the long-term condition (EU GMP Chapter 6), with the same protocol.')
B(d, 'Commitment lots are evaluated with the same statistical method as the primary lots (ICH Q1E §2.6).')
H2(d, '5.9', 'Outside ICH Q1A(R2), still needed')
B(d, 'In-use period of an opened 400 g bag: a separate study (CPMP/QWP/2934/99), because a bulk bag is opened more than once and loses its nitrogen atmosphere.')
B(d, 'A final retail pack, when there is one, is a different container closure system and needs its own study.')
H1(d, 6, 'RESPONSIBILITIES AND RECORDS')
TB(d, ['Function', 'Responsibility'], [['QC Department Manager', 'Owns the design and the report; selects the Part B lots; evaluates the data'], ['QA Manager', 'Reviews design and report; assigns the document codes; settles the open point in section 4.4'], ['Qualified Person', 'Approves the shelf life'], ['Warehouse', 'Provides the temperature and humidity records of the storage period']], [5.0, 13.46])
P(d, 'A departure from this design is recorded as a deviation with its effect on the conclusions. A change to the model or to the decision rules after approval is a protocol amendment and is stated in the report.')
refs(d, 7)
d.save(H/'Stability_Study_Design_2026-12-02.docx')
# ============================================================================ REPORT
d = new('STABILITY STUDY REPORT', 'Retrospective evaluation of all production lots', [
 ('Subject', 'Stability of dry cannabis flower, Intermediate Bulk, in the 400 g triplex alu bag, evaluated on every production lot and every external certificate of analysis on file (Part A of the stability study design)'),
 ('Data sources', 'CoQ Analysis Master v57, the eCoA database and the SS eCoA database — no other'),
 ('Data', f'{R["n_results"]} results from {R["n_certs"]} certificates, {R["n_batches"]} lots, {NSTR} named strains'),
 ('Pack', PACK), ('Report type', 'Supporting data (ICH Q1A(R2) §2.2.3, Q1E §2.1), retrospective; evaluated together with the chamber certificates of the SS eCoA database'), ('Date', DATE), ('Document code', 'to be assigned by QA')])
H1(d, 1, 'BOTTOM LINE')
P(d, f'Proposed shelf life: {COV} months from the packaging date, in the 400 g triplex alu bag, "Do not store above 25 °C". This is what the permitted data support under ICH Q1E §2.4.2: the accelerated condition showed significant change, no intermediate data exist, so the shelf life cannot exceed the period covered by long-term data on three lots. The SS eCoA database holds 25 °C/60 % RH certificates to {COV} months for all three Grape Pie lots and to {I["covered_max"]} months for two of them. It holds no 12-month certificate.')
P(d, 'The supporting data of all lots reach 18 months without an adverse trend and would carry 12 months. Under ICH they cannot lengthen the shelf life. The 12 months become available the day the 9- and 12-month chamber certificates are filed in the SS eCoA database and this evaluation is run again.')
TB(d, ['Attribute', 'Finding', 'Verdict'], [
 ['Total THC', f'{T["batches_repeat"]} lots tested twice or more, {f1(T["span_months"][1])} months apart at most. Change {sg(fe["k_pct_month"])} % per month (95 % interval {sg(fe["ci95"][0])} to {sg(fe["ci95"][1])}); no decrease is detected. Lower one-sided 95 % limit of mean retention: {f1(ret["12"][1])} % at 12 months, {f1(ret["18"][1])} % at 18 months.', 'within 90.0 %'],
 ['CBN', f'{C["n"]} results, {C["batches"]} lots, lot age up to {f1(C["age_range"][1])} months. Highest {f2(C["max"])} %; none above 1.0 %. Rate {C["tobit"]["rate_per_month"]:.4f} % per month; upper 95 % limit for a single result {f2(C["tobit"]["upper_at"]["12"])} % at 12 and {f2(C["tobit"]["upper_at"]["18"])} % at 18 months.', 'within 1.0 %'],
 ['Loss on drying', f'{L["n"]} results, {f1(L["min"])} to {f1(L["max"])} %; none above 12.0 %; no trend with lot age (p = {f2(L["cross_sectional_slope"]["p"])}).', 'within 12.0 %'],
 ['Microbiology', f'{M["tamc"]["pairs"]} lots retested after {f1(M["tamc"]["t_range"][0])} to {f1(M["tamc"]["t_range"][1])} months: no retest above the criterion; TAMC fell in {M["tamc"]["fell"]}, rose in {M["tamc"]["rose"]}; Salmonella and E. coli absent in all {M["salm"]["n"]} results.', 'no growth'],
 ['Mycotoxins', f'{Y["afla"]["n"]} total-aflatoxin and {Y["ota"]["n"]} ochratoxin A results; none above the criterion.', 'complies']], [3.0, 12.66, 2.8])
P(d, 'What is missing for more: the later chamber certificates in the SS eCoA database; the intermediate study at 30 °C/65 % RH; and the formal study across strains (Part B of the design), because a single Total THC result scatters too much for one sample per time point to prove anything about one lot (section 3.1.3).')
H1(d, 2, 'DATA EVALUATED')
cov = R['coverage']
TB(d, ['Parameter', 'Results', 'Lots'], [[n, cov[k]['results'], cov[k]['batches']] for k, n in (('thc', 'Total THC'), ('cbd', 'Total CBD'), ('cbn', 'CBN'), ('lod', 'Loss on drying'), ('tamc', 'TAMC'), ('tymc', 'TYMC'), ('btgn', 'Bile-tolerant Gram-negative bacteria'), ('salm', 'Salmonella'), ('ecoli', 'E. coli'), ('afla', 'Total aflatoxins'), ('afb1', 'Aflatoxin B1'), ('ota', 'Ochratoxin A'))], [8.0, 3.0, 3.0])
P(d, f'Warehouse results only; the ten chamber time points and the experimental samples are not counted here. Strains ({NSTR}): ' + ', '.join(x for x in R['strains'] if 'not stated' not in x) + '; for three lots (P160012, P160022, P160032) v57 states no strain' + '. Lot age at sampling ranges from 0 to ' + f1(R['age_range_all'][1]) + ' months. The complete table is dataset_long.tsv (and the workbook Stability_Dataset_All_Lots.xlsx).')
H1(d, 3, 'RESULTS')
H2(d, '3.1', 'Total THC')
H2(d, '3.1.1', 'Within-lot model')
lo = fe['lab_offsets_pct']
TB(d, ['Quantity', 'Value'], [
 ['Lots with two or more results / results', f'{T["batches_repeat"]} / {T["results_repeat"]}'], ['Time between first and later sampling (months)', f'{f1(T["span_months"][0])} to {f1(T["span_months"][1])}'],
 ['Rate of change, k (% per month)', f'{sg(fe["k_pct_month"])}  (standard error {f2(fe["se"])}; p = {f2(fe["p"])}; {fe["df"]} degrees of freedom)'], ['Two-sided 95 % interval (% per month)', f'{sg(fe["ci95"][0])} to {sg(fe["ci95"][1])}'],
 ['Lower one-sided 95 % limit (% per month)', sg(fe['lower_one_sided'])], ['Residual relative standard deviation of a single result', f'{f1(fe["resid_rsd_pct"])} %'],
 ['CNP (DAB method) relative to Farmahem', f'{sg(lo["CNP-DAB"][0])} %  (p = {f2(lo["CNP-DAB"][1])})'], ['CNP (Ph. Eur. method) relative to Farmahem', f'{sg(lo["CNP-PhEur"][0])} %  (p = {f2(lo["CNP-PhEur"][1])})']], [8.5, 9.96])
TB(d, ['Storage time (months)', 'Mean retention, estimate (%)', 'Lower one-sided 95 % limit (%)', 'Criterion ≥ 90.0 %'], [[m, f1(ret[m][0]), f1(ret[m][1]), 'met'] for m in ('6', '12', '18', '24')], [4.2, 4.8, 5.0, 4.46])
P(d, f'The estimated rate is positive and not different from zero. Total THC cannot rise in a sealed bag, so the estimate means "no measurable loss". The lower limit is what matters: with 95 % confidence the mean retention is at least {f1(ret["12"][1])} % at 12 months and {f1(ret["18"][1])} % at 18 months, that is, no loss is shown. The 24-month row is an extrapolation beyond the data and is shown for information only.')
pr.figure(d, str(H/'figures/fig1_thc.png'), None, 'Total THC: last result of each lot as % of its first, against the months between the two samplings. The points are not corrected for the laboratory difference; the lines are the within-lot model.', 15.5)
H2(d, '3.1.2', 'Sensitivity analyses')
pp = T['pairs']; rows = []
for k_, n_ in (('CNP-DAB>FHM', 'CNP (DAB) → Farmahem'), ('FHM>FHM', 'Farmahem → Farmahem (same laboratory)'), ('CNP-PhEur>FHM', 'CNP (Ph. Eur.) → Farmahem'), ('NGP>FHM', 'NGP → Farmahem')):
    if k_ not in pp: continue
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
P(d, f'Between laboratories the model finds CNP (DAB) at {sg(lo["CNP-DAB"][0])} % and CNP (Ph. Eur.) at {sg(lo["CNP-PhEur"][0])} % relative to Farmahem; neither differs from zero (p = {f2(lo["CNP-DAB"][1])} and {f2(lo["CNP-PhEur"][1])}). The uncorrected pairs CNP (DAB) → Farmahem nevertheless average {f1(pp["CNP-DAB>FHM"]["mean_ratio_pct"])} %, so an inter-laboratory comparison on shared samples is still needed.')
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
P(d, f'{L["n"]} results from {L["batches"]} lots: {f1(L["min"])} to {f1(L["max"])} %, mean {f2(L["mean"])} % (standard deviation {f2(L["sd"])}). None is above 12.0 %. Across lots there is no trend with lot age (slope {L["cross_sectional_slope"]["slope"]:+.3f} % per month, p = {f2(L["cross_sectional_slope"]["p"])}). Loss on drying was repeated in only {len(L["pairs"])} lots in the warehouse, and partly by different laboratories, so the within-lot evidence is the chamber study ({f1(I["lod_range_lt"][0])} to {f1(I["lod_range_lt"][1])} % at 25 °C/60 % RH, no trend). The highest loss on drying on file is ' + f1(L['max']) + ' % (P060202, as v57 files the certificate); lots between that value and the 12.0 % limit have never been stored and tested, which is why Part B includes the wettest lot available and water activity.')
H2(d, '3.4', 'Microbiology')
TB(d, ['Parameter', 'Criterion (CFU/g)', 'Results / lots', 'Highest result', 'Above criterion, all results', 'Lots retested', 'Fell / same / rose', 'Median change (log₁₀)', 'Retests above criterion'],
 [[n, c, f'{M[k]["n_results"]} / {M[k]["n_batches"]}', sci(M[k]['max_all']), M[k]['above_limit_all'], M[k]['pairs'], f'{M[k]["fell"]} / {M[k]["same"]} / {M[k]["rose"]}', f'{M[k]["median_log_change"]:+.2f}', M[k]['retest_above_limit']]
  for k, n, c in (('tamc', 'TAMC', '≤ 10⁵'), ('tymc', 'TYMC', '≤ 10⁴'), ('btgn', 'Bile-tolerant Gram-negative', '≤ 10⁴'))], [2.9, 1.8, 1.9, 1.9, 2.1, 1.6, 2.2, 2.0, 2.06], sz=7.5)
P(d, f'Release and retest are from the same laboratory. Between release and retest ({f1(M["tamc"]["t_range"][0])} to {f1(M["tamc"]["t_range"][1])} months) the counts fall: TAMC p = {M["tamc"]["wilcoxon_p"]:.4f}, TYMC p = {M["tymc"]["wilcoxon_p"]:.5f} (Wilcoxon). No retest is above the criterion; with {M["tamc"]["pairs"]} lots the exact upper 95 % limit for the proportion of lots that could exceed it is {f1(100*M["tamc"]["cp_upper95"])} %. The fall is not smaller in lots stored longer (Spearman ρ = {M["tamc"]["spearman_change_vs_time"][0]:+.2f} for TAMC). Salmonella and E. coli are absent in all {M["salm"]["n"]} results.')
P(d, f'{M["tymc"]["above_limit_all"]} release results for TYMC are above the nominal 10⁴ CFU/g (highest {sci(M["tymc"]["max_all"])}); none is above 5 × 10⁴. Which maximum acceptable count applies to a criterion of 10⁴ is the open point for QA named in the design (§4.4). It concerns release, not stability: every one of these lots that was retested was below 10⁴ at retest.')
pr.figure(d, str(H/'figures/fig3_tamc.png'), None, 'TAMC at release (month 0) and at retest, one line per lot.', 15.0)
H2(d, '3.5', 'Mycotoxins')
P(d, f'Aflatoxin B1: {Y["afb1"]["n"]} results, none quantified. Total aflatoxins: {Y["afla"]["n"]} results; {len(Y["afla"]["quantified"])} quantified, all at release, between {min(q[2] for q in Y["afla"]["quantified"])} and {max(q[2] for q in Y["afla"]["quantified"])} µg/kg (criterion 4); none of the retests quantifies aflatoxins. Ochratoxin A: {Y["ota"]["n"]} results; one quantified, {Y["ota"]["quantified"][0][2]} µg/kg in {Y["ota"]["quantified"][0][0]} at {Y["ota"]["quantified"][0][3]} months (criterion 20). No mycotoxin forms in storage.')
H2(d, '3.6', 'Chamber study (SS eCoA database)')
P(d, 'Three Grape Pie lots. T0 is the last release certificate of the lot by CNP; the later points are the ten certificates of the SS eCoA database, with the month and the condition their file names state.')
rows = []
for b, s_ in I['lots'].items():
    for p_ in s_['lt']: rows.append([b, '25 °C/60 % RH', p_['t'], p_['code'], f2(p_['thc']), f1(100*p_['thc']/s_['lt'][0]['thc']), f2(p_['cbn']) if p_['cbn'] else 'ND', f2(p_['lod'])])
    for p_ in I['acc'][b]: rows.append([b, '40 °C/75 % RH', p_['t'], [q['code'] for q in s_['acc'] if q['t']==p_['t']][0], f2(p_['thc']), f1(100-p_['thc_loss_pct']), f2(p_['cbn']), f2(p_['lod'])])
TB(d, ['Lot', 'Condition', 'Month', 'Certificate', 'Total THC (%)', '% of T0', 'CBN (%)', 'Loss on drying (%)'], rows, [2.0, 3.0, 1.4, 2.6, 2.4, 1.8, 1.8, 3.46], sz=7.5)
TB(d, ['ICH Q1E evaluation, 25 °C/60 % RH, Total THC as % of T0', 'Result'], [
 ['Points', f'{I["points"]} (three per lot)'],
 ['Equal slopes', f'F = {f2(I["F_slopes"])}, degrees of freedom {I["df_slopes"][0]}; {I["df_slopes"][1]}, p = {f2(I["p_slopes"])} — pooled (p > 0.25)'],
 ['Equal intercepts', f'F = {f2(I["F_intercepts"])}, degrees of freedom {I["df_intercepts"][0]}; {I["df_intercepts"][1]}, p = {f2(I["p_intercepts"])} — pooled (p > 0.25); evaluated with separate intercepts all the same, the more cautious choice'],
 ['Common slope', f'{sg(I["common_slope"])} % per month (95 % interval {sg(I["slope_ci"][0])} to {sg(I["slope_ci"][1])}; p = {f2(I["slope_p"])}); residual standard deviation {f1(I["resid_sd"])} %, {I["df"]} degrees of freedom']], [7.0, 11.46])
TB(d, ['Lot', f'Predicted at {COV} months (%)', 'Lower one-sided 95 % limit (%)', 'Two-sided 95 % limits (%)', 'Within 90.0–110.0 %'], [[b, f1(v['pred']), f1(v['lower1']), f'{f1(v["two"][0])}–{f1(v["two"][1])}', 'yes' if v['two'][0] >= 90 and v['two'][1] <= 110 else 'NO'] for b, v in LT.items()], [2.6, 4.0, 4.4, 4.2, 3.26])
r_lo = min(v[-1]['thc_lost_per_cbn'] for v in I['acc'].values()); r_hi = max(v[-1]['thc_lost_per_cbn'] for v in I['acc'].values())
a3 = I['acc']['P050202'][0]
P(d, f'Long-term. At {COV} months, the last month all three lots reach, every confidence limit is within 90.0–110.0 %, one-sided and two-sided. CBN is at most {f2(I["cbn_max_lt"])} %; it forms at ' + ', '.join(f'{v:.3f}' for v in I['cbn_rate'].values()) + f' % per month in the three lots, of the same order as the {tb["rate_per_month"]:.3f} % per month of the warehouse lots: chamber and warehouse agree. Three points per lot is the minimum for a line; the limits are wide for that reason, and no single lot could be evaluated alone.')
P(d, f'Accelerated. Significant change in all three lots at 6 months (Total THC −' + ', −'.join(f1(v[-1]['thc_loss_pct']) for v in I['acc'].values()) + ' %; CBN ' + ', '.join(f2(v[-1]['cbn']) for v in I['acc'].values()) + f' %). For P050202 it is already there at 3 months: Total THC −{f1(a3["thc_loss_pct"])} % and CBN {f2(a3["cbn"])} %, above the 1.0 % criterion. ICH Q1A(R2) §2.2.7.1 then asks for a discussion of short excursions above the label temperature: at 40 °C this product does not tolerate three months.')
P(d, f'A disagreement settled. For that 3-month point v57 holds CBN {f2(a3["cbn"])} %; SSR 1 rev. 09 prints 0.19 %. The certificate ППК26037 in the SS eCoA database was read on 02.12.2026 (Drive text layer, one read): CBN 1.09 %, Δ9-THC 18.47 %, THCA 0.17 %, Total THC 18.62 %. v57 is right; SSR 1 needs correcting, and with it its statement that P050202 showed no CBN failure at 3 months.')
P(d, f'Mass balance (ICH Q1E §2.1). Under stress {f1(r_lo)} to {f1(r_hi)} % m/m of Total THC is lost for each 1 % of CBN formed, so CBN accounts for about {round(100/r_hi)}–{round(100/r_lo)} % of the loss and the rest goes to products that are not measured. Applied to the warehouse CBN (mean {f2(tb["mean_at"]["18"])} % at 18 months), oxidation explains a loss of {f2(tb["mean_at"]["18"]*r_lo)} to {f2(tb["mean_at"]["18"]*r_hi)} % m/m, that is {f1(100*tb["mean_at"]["18"]*r_lo/20)} to {f1(100*tb["mean_at"]["18"]*r_hi/20)} % of a 20 % lot. This estimate does not use the THC assay and agrees with section 3.1.1.')
pr.figure(d, str(H/'figures/fig4_ich.png'), None, 'Chamber study, 25 °C/60 % RH: Total THC as % of T0 and CBN, from the certificates of the SS eCoA database.', 14.5)
H2(d, '3.7', 'What the permitted sources do not hold')
TB(d, ['Missing', 'Consequence'], [
 ['25 °C/60 % RH certificates at 12 months (all three lots), at 9 months for P050202, at 3 months for P050022 and P050072', f'Long-term coverage ends at {COV} months for the three lots together; the shelf life is capped there'],
 ['40 °C/75 % RH certificates at 3 months for P050022 and P050072', 'Two lots have fewer than the three accelerated points of ICH Q1A(R2) §2.2.6'],
 ['Chamber charging and withdrawal dates', 'Time is the nominal month of the file name'],
 ['Microbiology certificates marked as stability time points', 'Microbiology in the chamber cannot be evaluated; the warehouse retests stand in (section 3.4)'],
 ['Release cannabinoid certificate of P060142 under its own lot (031-1-К/26 is filed under P060182 with the parent code)', 'P060142 has no release–retest pair'],
 ['THCA and Δ9-THC as separate values in v57', 'Decarboxylation is not evaluated']], [9.0, 9.46])
H1(d, 4, 'EVALUATION AGAINST THE DECISION RULES')
n12 = sum(1 for a in R['annex_thc'] if a[5] >= 12); n18 = sum(1 for a in R['annex_thc'] if a[5] >= 18); c12 = sum(b['n'] for b in C['bands'][2:]); c15 = C['bands'][3]['n']
TB(d, ['Rule (design §4.7)', f'{COV} months', '12 months', '18 months'], [
 ['1  Long-term data on three primary lots cover the period; 95 % limit within the criterion', 'Grape Pie: covered; lower one-sided limits ' + '–'.join([f1(min(v['lower1'] for v in LT.values())), f1(max(v['lower1'] for v in LT.values()))]) + ' % — met. Other strains: no formal study', 'not covered', 'not covered'],
 ['2  No extrapolation while the intermediate condition is untested', 'met', 'not allowed', 'not allowed'],
 ['3  Supporting data, Total THC lower limit ≥ 90.0 %; no dependence on potency', f'{f1(ret["6"][1])} % — met', f'{f1(ret["12"][1])} % — met', f'{f1(ret["18"][1])} % — met'],
 ['4  Supporting data, CBN, loss on drying, microbiology, mycotoxins', 'met', f'CBN single-result upper limit {f2(tb["upper_at"]["12"])} % — met', f'{f2(tb["upper_at"]["18"])} % — met'],
 ['5  At least ten lots at or beyond the period', 'met', f'Total THC {n12} lots, CBN {c12} results — met', f'Total THC {n18} lot(s); CBN {c15} results at 15 months and over — not met'],
 ['6  Storage statement follows the long-term condition', '"Do not store above 25 °C" — met', '—', '—']], [5.6, 4.6, 4.2, 4.06], sz=7.5)
H1(d, 5, 'CONFORMITY OF THE EVIDENCE WITH ICH')
P(d, 'This table sets the evidence in the permitted sources against the ICH requirements. It shows what a shelf life granted today stands on and what is still missing.')
cbn_share = (100/r_hi, 100/r_lo)
TB(d, ['ICH text', 'Requirement', 'Status today'], [
 ['Q1A(R2) §2.2.3', 'Three primary batches in the marketed pack', 'Met for Grape Pie (three lots). Not met for any other strain: supporting data only'],
 ['Q1A(R2) §2.2.5', 'Validated, stability-indicating procedures; replication', 'Open: the validation reports of the laboratories are not in the sources; one sample per point, no replication'],
 ['Q1A(R2) §2.2.6', 'Long-term every 3 months in year 1; accelerated at least 0, 3, 6', 'Not met on the certificates in the SS eCoA database: long-term points 0, 6, 9 (two lots) and 0, 3, 6 (one lot); accelerated at 6 months only for two lots'],
 ['Q1A(R2) §2.2.7', 'Long-term data covering at least 12 months on three batches', f'Not met: {COV} months for the three lots together'],
 ['Q1A(R2) §2.2.7.1', 'Significant change: 5 % change in assay from initial, or a degradation product above its criterion', 'Accelerated: significant change in all three lots at 6 months, and in P050202 at 3 months'],
 ['Q1A(R2) §2.2.7.1', 'Intermediate 30 °C/65 % RH after significant change at the accelerated condition', 'Not met: no certificate'],
 ['Q1A(R2) §2.2.2; Q1B', 'Photostability on one primary batch', 'Not met: no certificate'],
 ['Q1E §2.6', '95 % confidence limit of the mean within the acceptance criterion', f'Met at {COV} months for all three lots, one-sided and two-sided'],
 ['Q1E §2.4.2', 'No extrapolation without intermediate data', f'Met: {COV} months proposed on {COV} months of data'],
 ['Q1E §2.1', 'Mass balance assessed', f'Assessed in section 3.6: CBN accounts for about {round(100/r_hi)}–{round(100/r_lo)} % of the Total THC lost under stress'],
 ['Q1A(R2) §2.2.10', 'Storage statement linked to demonstrated stability', 'Met: 25 °C/60 % RH long-term data, "Do not store above 25 °C"']], [3.0, 6.2, 9.26], sz=7.5)
P(d, 'By the 5 % criterion several single long-term results also differ from T0 by more than 5 % in either direction (for example P050022, 91.9 % at 6 months and 99.5 % at 9 months). ICH applies that criterion to the accelerated and intermediate conditions, and at the long-term condition compares the confidence limit of the mean with the acceptance criterion. With a scatter of 9 % per result, a 5 % change cannot be seen in a single sample at all; this is the strongest reason for replicate sampling in Part B.')
H1(d, 6, 'SHELF LIFE')
P(d, f'Proposed shelf life: {COV} months from the packaging date. Storage statement: "Do not store above 25 °C". Pack: triplex alu bag of 400 g, vacuum-packed and nitrogen-flushed. Provisional (ICH Q1E §2.4.2).')
TB(d, ['Strain', 'Basis', 'Standing under ICH'], [['Grape Pie', f'Chamber certificates of the SS eCoA database: three lots, {COV} months at 25 °C/60 % RH; supporting data of this report', 'Formal data, short of ICH Q1A(R2) in the points listed in section 5'], ['All other strains of the THC chemotype', f'Supporting data of this report: {T["batches_repeat"]} lots with repeated Total THC results, {C["batches"]} lots with CBN results, no dependence of the rate on potency, agreement between warehouse and chamber', 'Supporting data only. A justified company position until Part B provides the formal study']], [4.2, 8.6, 5.66])
P(d, f'Why not 12 months. The supporting data meet every rule at 12 months. The formal data do not reach it: the databases hold no chamber certificate after {I["covered_max"]} months. If the 12-month certificates exist, they belong in the SS eCoA database; with them filed, this evaluation is run again and the shelf life follows the data.')
P(d, 'Whether "shelf life" or "retest period" is the right term depends on the classification of the Intermediate Bulk (design §2.1).')
P(d, 'To be done:')
B(d, 'File the 3-, 9- and 12-month chamber certificates, and the microbiology certificates of the stability pulls, in the SS eCoA database.')
B(d, 'Start the intermediate study at 30 °C/65 % RH; without it the shelf life stays capped at the long-term data (ICH Q1E §2.4.2.2).')
B(d, 'Correct SSR 1 for the CBN result of ППК26037 (section 3.6).')
B(d, 'File the warehouse temperature and humidity record for 01.2025–09.2026 with this report.')
B(d, 'Start Part B of the design; the photostability study with it.')
P(d, 'Not concluded: more than ' + str(COV) + ' months; the final retail pack; an opened bag (in-use period); strains of another chemotype; lots with loss on drying above 10.3 %.')
H1(d, 7, 'LIMITATIONS')
B(d, 'Retrospective study; the plan was written after the data existed. The safeguards are in the design, §4.1. Under ICH these are supporting data, not a formal study.')
B(d, 'Release and retest come mostly from different laboratories. The model removes a constant difference; a drift of a laboratory over time cannot be told from a product change.')
B(d, 'The release sample is from the bulk before packaging; the retest sample from one bag. One sample per occasion.')
B(d, 'Warehouse storage is below 25 °C, not at 25 °C/60 % RH.')
B(d, 'For low-potency lots the same absolute loss is a larger relative loss; only a few lots below 12 % Total THC were retested. Part B brackets them.')
B(d, 'Terpenes, appearance, water activity and headspace oxygen were never measured in storage.')
H1(d, 8, 'APPROVAL')
TB(d, ['Function', 'Name', 'Signature', 'Date'], [['Prepared by (QC Department Manager)', '', '', ''], ['Reviewed by (QA Manager)', '', '', ''], ['Approved by (Qualified Person)', '', '', '']], [6.0, 5.0, 4.0, 3.46], first_bold=False)
refs(d, 9)
H1(d, 10, 'ANNEX A — TOTAL THC, FIRST AND LAST RESULT OF EVERY LOT TESTED TWICE OR MORE')
TB(d, ['Lot', 'Strain', 'Laboratories', 'First (%)', 'Last (%)', 'Months', 'Last as % of first'], [[a[0], a[1], a[2].replace('>', ' → ').replace('FHM', 'Farmahem'), f2(a[3]), f2(a[4]), f1(a[5]), f1(a[6])] for a in R['annex_thc']], [2.2, 3.8, 4.6, 1.8, 1.8, 1.6, 2.66], sz=7.5)
N(d, 'Not corrected for the laboratory difference. A ratio in this table is not a measure of degradation; see section 3.1.')
H1(d, 11, 'ANNEX B — CBN, QUANTIFIED RESULTS AT LOT AGE OF SIX MONTHS AND OVER')
TB(d, ['Lot', 'Strain', 'Lot age (months)', 'Laboratory', 'CBN (%)', 'Certificate'], [[a[0], a[1], f1(a[2]), a[3].replace('FHM', 'Farmahem'), a[4], a[5]] for a in R['annex_cbn'] if a[4] != '< LOQ' and a[2] >= 6], [2.2, 4.0, 2.6, 2.6, 2.0, 5.06], sz=7.5)
N(d, f'All {C["n"]} CBN results, including those below the limit of quantification, are in dataset_long.tsv.')
H1(d, 12, 'ANNEX C — CALCULATIONS')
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
