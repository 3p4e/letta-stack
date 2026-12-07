# Session record: HPLC failure of 30.10.2026 and the Shimadzu HPLC training course

Requested by the Head of QC on 30.10.2026. Merged to `main` on his instruction of 04.12.2026.

## 1. The request

1. Analyse the official HPLC manuals and IQ/OQ documentation on file for the in-house HPLC.
2. Research why the runs were bad, including the separation deviations seen in blanks.
3. Assess whether the ambient temperature swing of 20 → 24 °C over a few hours, caused by air-conditioning adjustments outside QC's control, could be the cause.
4. Then build an in-depth, step-by-step training course on every function of the instrument, using the PDF manuals and real interface images.

## 2. What is on file (Drive folder `17FXzOkFeaBVk6P16yZhrTnYFC5t3O3pn`)

| Document | Finding |
|---|---|
| `0008090850IQ`, `…OQ`, `…EQR` (signed and unsigned), Shimadzu d.o.o., Ivan Slade Šilović, 20.02.2025; reviewer Filip Butikoski, approver Jovana Romevska Cvetkovski | **LabSolutions DB software and PC only.** IQ scope: "version verification of software and check tampering". OQ: 17 software tests (date/time, failed login, audit log, e-signature, archive/retrieve, calculations), all pass. **No hardware test:** no flow accuracy, gradient composition, oven temperature, wavelength accuracy, noise/drift, injection precision or carry-over. **No PQ.** |
| GettingStartedGuideHPLC (223-10811C), OperatorsGuide (223-10821H), SystemUsersGuide (223-10815S), Installation&MaintenanceGuide (223-10817AC), DataAcquisition&ProcessingTheoryGuide (223-60090O) | LabSolutions **software** manuals. The instrument hardware manual (LC-2030/2050 i-Series) is **not on file**, and Shimadzu does not publish it. |
| `QUALI/activate-code.txt`, `mashine_code.txt` | Node-locked LabSolutions licence for the qualified lab PC. Not opened. |

QMS context:
- **QCWI 001 v01** (06.03.2025): oven 50 °C; flow ramp 0.5 → 1.0 → 1.5 mL/min; 5 µL injection; room 4–35 °C with "minimal variation"; log-in "Admin or your User ID"; method named `HighThroughput_PDA.lcd`.
- Logbook: QCLB 018.

## 3. Evidence from the screen photos

- **15.09.2026, STD_005 (reference):** flat baseline. CBDA 2.838, CBD 3.228, CBN 4.155, d9-THC 4.859, d8-THC 4.983, THCA 5.802 min.
- **30.10.2026, STD_005:** CBDA 2.825 and CBD 3.223 min "found" (areas +64 % and ×4). d9-THC, d8-THC and THCA not found; unnamed peaks at about 2.65, 3.5 and 3.85 min; a dip at about 5 min. Sample Type **Unknown**, as it also was on 15.09.
- **30.10.2026, blank, vial −1 (no injection):** baseline excursion of about 50 mAU and a "CBN" peak at 4.129 min (area 55,122) with nothing injected.
- **Data Acquisition screen:**
  - pump mode Low pressure gradient; A = 0.1 % formic acid in water; B = 0.1 % formic acid in ACN; lines **C/D unassigned**;
  - method `HighThroughput_PDAcal 31102025_novi RT 1103.lcm`, End Time 8.00 min;
  - pressure **42–43 bar** that **does not rise with flow** (reported by the Head of QC);
  - during a run (2.62 / 8.00 min): flow **1.0000 mL/min**, B 70.0 %, oven **44.9 / 50 °C**, room 21.4 °C.
- **Sample `ZCAP082601_007.lcd`, spectrum at 2.62 min:** maxima about 268 and about 305 nm (an acidic cannabinoid). Strongly negative below about 250 nm, meaning the mobile-phase background changed after the detector was zeroed. A spike at about 656 nm (the D2 emission line). Data runs to about 19–20 min under a method with an 8-minute End Time.

## 4. Conclusions given to the Head of QC

- **The 20–24 °C ambient swing is not the root cause.** At most it contributes, through gas solubility and bubbles in the low-pressure gradient path.
  - The column sits in a 50 °C oven, and 20–24 °C is inside the 4–35 °C specification.
  - A disturbance in a no-injection blank, locked to the same retention time in successive runs, is a pump/composition event, not a room effect.
  - Temperature shifts all peaks one way; it cannot remove three late peaks while leaving two early ones in place.
- **Most probable cause: low-pressure gradient delivery** (channel A short, air in the lines or the proportioning valve, open drain valve, leak, check valve). It explains all of:
  - the low pressure that does not follow flow;
  - the compressed late peaks;
  - the negative low-UV spectrum;
  - the disturbed blank.
- Shimadzu's i-Series Virtual Advisor gives two checks for "pressure does not rise": **drain valve open? leak at a connection?**
- **Contributing:**
  - runs started before [Ready] (oven 44.9 °C);
  - flow set by hand in the Instrument Monitor, which is not saved to the method (Operators Guide p. 26);
  - standards entered as Unknown;
  - D2 lamp energy (check hours and intensity).
- **GMP gaps:**
  - no hardware OQ/PQ (Annex 15 §3.10–3.13, Glossary);
  - no requalification (§4.1);
  - hardware manual not collected (§3.5(iii));
  - QCWI 001 lacks SST criteria, equilibration, baseline check, mobile-phase preparation and a pressure check; names a method that is not in use; allows a shared Admin log-in (Annex 11 §9, §12);
  - no numeric room-temperature limit and no monitoring records (Ch. 6 §6.7(vi)).
- **Actions advised:**
  1. Invalidate the 30.10 batch and open a laboratory deviation.
  2. Pressure-vs-flow test at 0.5 / 1.0 / 1.5 mL/min.
  3. Single-channel test (100 % A, then 100 % B).
  4. Timed volumetric flow check.
  5. Fill and purge all four lines.
  6. Close the drain valve; check for leaks.
  7. Clean or replace the check valves.
  8. No-injection blank; column-vs-union blank.
  9. SST with six injections.
  10. Commission a Shimadzu service visit and a hardware OQ.
- **On installing LabSolutions on a laptop:** postrun processing works without the instrument; acquisition does not. The licence is node-locked to the qualified PC, so don't reuse its activation code. A laptop copy sits outside the qualification and must never hold or process GMP data; a licensed LabSolutions DB client PC is the proper route.
- **Claude Design vs PDF:** the controlled course stays a reproducible PDF in the repository. Claude Design suits derivatives (slide deck, start-up checklist poster, troubleshooting card) once QA has approved the course.

## 5. The course (`Shimadzu_HPLC_Training_Course_2026-10-30.pdf`, 67 pages)

**Modules**
1. System, files and GMP status
2. Start-up and log-in
3. [Data Acquisition] window and method
4. Preparation: mobile phase, auto-purge, pressure-vs-flow, baseline check, slope test, system check, daily checklist
5. Single run (vial −1)
6. Realtime batch: wizard, Sample Type/Level, pause/stop, startup/shutdown, bracket, SST with stop-on-fail action, run order
7. Data analysis: integration, identification window/band, external standard, compound table, column performance
8. PDA: contour, spectra, library, purity, reading cannabinoid spectra
9. Quant Browser and export
10. Data management and integrity: Data Manager, audit trail, reasons for change, rights, screen lock, Log Browser, backup, program check
11. Maintenance: PDA Utility for the LC-2030/2040/2050/2060, consumables reset, i-Series periodic items, shutdown
12. Troubleshooting, with the 30.10.2026 case study

Annexes: 20-question assessment (pass 16/20), answer key, training record, references.

**How it was built**
- 110 interface figures were cropped with PyMuPDF from the five manuals (827 pages; figure clusters found from the raster image boxes) and checked on contact sheets. Four wrong picks were found that way and fixed.
- Rendering: HTML → A4 PDF with Chromium/Playwright, Inter font.
- Every step cites its manual page. Hardware content comes from the Shimadzu i-Series Virtual Advisor and the LC Troubleshooting Guide SSI-12-24.

**Status:** draft for QA review. The document code is left for QA to assign, and the model/serial number is to be copied from the nameplate.

**Copyright:** the Shimadzu figures are © Shimadzu Corporation, reproduced for internal training only. Only the PDF is committed; the cropped figures are not.

## 6. Open items

- Shimadzu d.o.o.: hardware instruction manual; hardware OQ/PQ; service visit for the pressure fault.
- QA:
  - assign the document code;
  - correct QCWI 001 (personal log-in, method name, SST criteria, pressure check at start-up, lines C/D, mobile-phase preparation record);
  - set a start-up pressure range from the QCLB 018 history;
  - set a numeric room-temperature limit.
- Deviation for the 30.10.2026 batch; root cause still to be confirmed by the tests above.
- Possible derivatives after approval: a start-up checklist poster, a classroom deck, a Macedonian translation.
