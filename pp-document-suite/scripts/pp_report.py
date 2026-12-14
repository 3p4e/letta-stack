# -*- coding: utf-8 -*-
# Purely Plant — REPORT / COMPUTATIONAL-RECORD engine (part of pp-document-suite).
# Bilingual MK|EN house style + native Word equations (OMML), worked calcs, forms, figures.
# House rules: body text JUSTIFIED; table text CENTERED (h+v); every table FITS the page;
# per-step two-role sign-off (Operator + QC Department Manager) for protocol record steps.
# Canonical tokens (pp_theme.py): one house navy #2B547E; 6 pt font floor.
import re
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

NAVY=RGBColor(0x2B,0x54,0x7E); GREY=RGBColor(0x59,0x59,0x59); BLACK=RGBColor(0,0,0)
WHITE=RGBColor(0xFF,0xFF,0xFF); GREEN=RGBColor(0x37,0x56,0x23); RED=RGBColor(0xC0,0,0); AMBER=RGBColor(0xC5,0x5A,0x11)
import pp_theme as T
LBL="F2F2F2"; BORDER=T.GRID_HEX; NAVYF="2B547E"; GREENF="E2EFDA"; REDF="FCE4D6"; AMBERF="FFF2CC"
HEADF=T.HEAD_HEX   # table header rows: pale blue, navy text (04.11.2026); NAVYF stays for white-on-navy maths only
PAGE_W=18.46   # A4 text width (cm) at 1.27 cm L/R margins — every table is fitted to this

def shade(cell,hexf):
    tcPr=cell._tc.get_or_add_tcPr()
    sh=OxmlElement('w:shd'); sh.set(qn('w:val'),'clear'); sh.set(qn('w:color'),'auto'); sh.set(qn('w:fill'),hexf); tcPr.append(sh)
def borders(tbl):
    tblPr=tbl._tbl.tblPr; b=OxmlElement('w:tblBorders')
    for e in ('top','left','bottom','right','insideH','insideV'):
        el=OxmlElement('w:'+e); el.set(qn('w:val'),'single'); el.set(qn('w:sz'),'4'); el.set(qn('w:space'),'0'); el.set(qn('w:color'),BORDER); b.append(el)
    tblPr.append(b)
def _tctext(tc):
    return "".join((n.text or "") for n in tc.iter(qn('w:t')))
def _settcw(tc, cm):
    tcPr=tc.get_or_add_tcPr()
    for old in tcPr.findall(qn('w:tcW')): tcPr.remove(old)
    e=OxmlElement('w:tcW'); e.set(qn('w:type'),'pct'); e.set(qn('w:w'),str(max(1,int(cm/PAGE_W*5000)))); tcPr.append(e)
def _gridspan(tc):
    tcPr=tc.find(qn('w:tcPr'))
    if tcPr is None: return 1
    gs=tcPr.find(qn('w:gridSpan'))
    return int(gs.get(qn('w:val'))) if gs is not None else 1
_ENTRY_TARGETS=[(('потпис','signature'),3.8),(('датум','date'),2.6),(('име','name','позиц','position'),5.2)]
def _settcw_dxa(tc, cm):
    tcPr=tc.get_or_add_tcPr()
    for old in tcPr.findall(qn('w:tcW')): tcPr.remove(old)
    w=OxmlElement('w:tcW'); w.set(qn('w:type'),'dxa'); w.set(qn('w:w'),str(max(1,int(cm*567)))); tcPr.append(w)

def _repeat_header(tbl, n=1):
    """Mark the first n row(s) as a repeating header so they reprint atop every page the table spans."""
    for tr in tbl._tbl.tr_lst[:n]:
        trPr=tr.get_or_add_trPr()
        if trPr.find(qn('w:tblHeader')) is None:
            e=OxmlElement('w:tblHeader'); e.set(qn('w:val'),'true'); trPr.append(e)

_TICK_HDR=re.compile(r'^(да|не|yes|no|n/?a|н/?п|ok|✓|✔|☐|☒|\+|−|-)$')
_ORD_HDR=re.compile(r'^(№|no\.?|nr\.?|#|бр\.?|р\.\s?бр\.?|ред\.?\s?бр\.?|n|i)$')
_SUM_ROW=re.compile(r'^\s*(вкупно|збир|просек|средна|total|sum|mean|average|σ|∑)\b', re.I)
_BOX=re.compile(r'^[☐☒✓✔\s/]+$')
_PLACEHOLDER=re.compile(r'^[\s\[\]_.…/\-—–]*$')
_SHORT_CODE=re.compile(r'^[A-Za-zА-Яа-я]{0,3}[-_.]?\d{1,3}[a-z]?$')

def _measure(t, chcm, pad):
    """(preferred, minimum) cm of one cell's text. Preferred = the whole text on one line
       (MK + separator + the smaller EN); minimum = its longest unbreakable word."""
    ps=t.split(" | ")
    L=(len(ps[0])+3+0.8*len(" | ".join(ps[1:]))) if len(ps)>1 else len(t)
    toks=[(x, 1.0) for x in ps[0].split()]+[(x, 0.8) for x in " ".join(ps[1:]).split()]
    word=max((len(x)*f for x,f in toks), default=1)
    return L*chcm+pad, word*chcm+pad

def _waterfill(widths, cols, extra):
    """Raise the narrowest of `cols` first until `extra` cm is used: write-in space ends up
       even across those columns, and none is lowered."""
    if not cols or extra<=1e-9: return extra
    cols=sorted(cols, key=lambda j: widths[j]); used=0.0
    for k in range(len(cols)):
        lvl=widths[cols[k]]; nxt=widths[cols[k+1]] if k+1<len(cols) else float('inf')
        need=(nxt-lvl)*(k+1)
        if used+need>=extra:
            top=lvl+(extra-used)/(k+1)
            for j in cols[:k+1]: widths[j]=top
            return 0.0
        used+=need
    return 0.0

def fixed(tbl, weights=None, min_cm=0.9, cap=34, mode=None, header_repeat=True):
    """INTELLIGENT, content-aware column distribution (the skill's single table-layout brain).
       Each column is classed by what it holds and sized to it, the way a browser lays out an
       auto table (min-content / max-content):
         • ordinal columns (№, A1, C01) and tick columns (Да/Не/N/A, ☐) take exactly what their
           content needs and never receive spare width;
         • a total/summary row label ("Вкупно …") in column 0 may wrap; it does not widen it;
         • hand-written ENTRY columns (Name/Date/Signature/Position) are purpose-sized;
         • blank WRITE-IN columns get at least a writable width and their header on two lines;
         • TEXT columns: when the content does not fit, every column starts at its longest word
           and the remaining width goes to the columns in proportion to how much they would
           otherwise wrap — the long-text column gets most of it, a short reference column almost
           none. When everything fits, the spare width goes to the write-in and entry columns
           (evenly, narrowest first), else to the text columns after the first.
         • narrow 'label | value' SUMMARY tables (≤3 columns that fit) stay COMPACT & CENTERED.
       The first row repeats on page breaks. Pass `weights` to force ratios, or
       mode='compact'/'full' to override the auto fit."""
    grid=tbl._tbl.tblGrid.gridCol_lst; ncol=len(grid)
    if ncol==0: return tbl
    rows=[tr for tr in tbl._tbl.tr_lst if len(tr.tc_lst)==ncol]
    CHCM=0.176; PAD=0.42                              # ≈ cm per char (10 pt Calibri) + cell padding
    hdr=[_tctext(rows[0].tc_lst[j]).lower().strip() if rows else "" for j in range(ncol)]
    ent={}; forced=bool(weights and len(weights)==ncol)
    word_cm=[0.6]*ncol; data_cm=[0.8]*ncol
    if forced:
        ideal=[float(w) for w in weights]
    else:
        ideal=[0.8]*ncol                              # one-line content width, capped: decides COMPACT
        lo=[min_cm]*ncol; hi=[min_cm]*ncol; filled=[0]*ncol; boxes=[0]*ncol; short=[0]*ncol
        sum_lo=0.0; sum_hi=0.0
        for ri,tr in enumerate(rows):
            summary = ri>0 and bool(_SUM_ROW.match(_tctext(tr.tc_lst[0]).strip()))
            for j,tc in enumerate(tr.tc_lst):
                t=_tctext(tc).replace("\n"," ").strip()
                if not t: continue
                pref,word=_measure(t, CHCM, PAD)
                ideal[j]=max(ideal[j], min(pref, cap*CHCM+PAD))
                if ri==0:                                 # header: may wrap MK over EN, never mid-word
                    ps=t.split(" | ")
                    two=max(len(ps[0]), 0.8*len(" | ".join(ps[1:])))*CHCM+PAD
                    hi[j]=max(hi[j], min(two, pref, 4.5)); lo[j]=max(lo[j], word); word_cm[j]=word   # a long header wraps further
                elif summary and j==0:                    # a total label wraps; it does not set the width
                    ps=t.split(" | ")
                    two=max(len(ps[0]), 0.8*len(" | ".join(ps[1:])))*CHCM+PAD
                    sum_lo=max(sum_lo, word); sum_hi=max(sum_hi, min(two, 2.4))
                else:
                    hi[j]=max(hi[j], min(pref, cap*CHCM*3)); lo[j]=max(lo[j], word)
                    data_cm[j]=max(data_cm[j], pref)
                    if _PLACEHOLDER.match(t): continue    # '[ ]', '___ / ___' — still a write-in
                    filled[j]+=1
                    if _BOX.match(t): boxes[j]+=1
                    if _SHORT_CODE.match(t): short[j]+=1
        for j,h in enumerate(hdr):                    # purpose-size hand-written entry columns
            if filled[j]: continue                    # printed content (C01…, a pallet 'position') is not hand-written
            for kws,cm in _ENTRY_TARGETS:             # match at a WORD boundary (prefix ok) so e.g. the
                if any(re.search(r'\b'+re.escape(k), h) for k in kws):  # 'име' in 'примерок' is NOT a hit
                    ent[j]=cm; break
        kind=[]
        for j in range(ncol):
            hmk=hdr[j].split(" | ")[0].strip()
            if j in ent: kind.append('entry')
            elif _TICK_HDR.match(hmk) or (filled[j] and boxes[j]==filled[j]): kind.append('tick')
            elif _ORD_HDR.match(hmk) or (j==0 and filled[j] and short[j]==filled[j]): kind.append('ord')
            elif not filled[j]: kind.append('write')
            else: kind.append('text')
        if kind[0] in ('ord','text','write') and sum_lo:
            lo[0]=max(lo[0], sum_lo); hi[0]=max(hi[0], sum_hi)
        for j,k in enumerate(kind):
            if k=='entry': lo[j]=hi[j]=ent[j]
            elif k=='tick': lo[j]=hi[j]=max(lo[j], hi[j], 1.1)    # room for a tick or a ✗
            elif k=='ord': lo[j]=hi[j]=max(lo[j], hi[j])
            elif k=='write': lo[j]=max(lo[j], 1.6); hi[j]=max(hi[j], 2.2)
            hi[j]=max(hi[j], lo[j])
        for j,cm in ent.items(): ideal[j]=cm
    ideal_sum=sum(ideal) or 1.0
    if   mode=="full":    compact=False
    elif mode=="compact": compact=True
    else: compact=(not forced) and ncol<=3 and ideal_sum<=0.86*PAGE_W and not ent
    if compact:
        widths=[max(w,min_cm) for w in ideal]
    elif forced:                                      # the caller decided (unchanged since 08.2026)
        even=PAGE_W/ncol
        if ncol>=4 and all(ideal[j]<=even+1e-6 for j in range(1,ncol)):
            c0=max(ideal[0],min_cm); widths=[c0]+[(PAGE_W-c0)/(ncol-1)]*(ncol-1)
        else:
            widths=[w/ideal_sum*PAGE_W for w in ideal]
    else:
        if sum(ent.values())>PAGE_W-2.0:              # entry columns alone would fill the page
            sc=(PAGE_W-2.0)/sum(ent.values())
            for j in ent: lo[j]=hi[j]=ent[j]*sc
        slo=sum(lo); shi=sum(hi)
        if slo>=PAGE_W:                               # even the words do not fit: share by need
            widths=[x/slo*PAGE_W for x in lo]
        elif shi>PAGE_W:                              # content wraps somewhere: give the width to
            k=(PAGE_W-slo)/(shi-slo)                  # the columns that would wrap the most
            widths=[lo[j]+(hi[j]-lo[j])*k for j in range(ncol)]
        else:                                         # everything fits on one line
            widths=list(hi); extra=PAGE_W-shi
            grow=[j for j in range(ncol) if kind[j] in ('write','entry')]
            if not grow:
                txt=[j for j in range(ncol) if kind[j]=='text']
                grow=[j for j in txt if j>0] or txt
            if not grow: grow=[j for j in range(ncol) if kind[j]!='ord'] or list(range(ncol))
            _waterfill(widths, grow, extra)
        if True:                                      # never break a header WORD mid-word: lift a column
            for _ in range(6):                        # to its longest header word, taking the width from
                short=[j for j in range(ncol) if widths[j]<word_cm[j]-1e-6]   # columns with room to spare
                if not short: break
                need=sum(word_cm[j]-widths[j] for j in short)
                floor=[max(word_cm[j],min_cm,min(data_cm[j],2.5)) for j in range(ncol)]
                spare={j:widths[j]-floor[j] for j in range(ncol) if j not in short and widths[j]>floor[j]}
                tot=sum(spare.values())
                if tot<=1e-6: break
                take=min(need,tot)
                for j in short: widths[j]+= (word_cm[j]-widths[j])*take/need
                for j,v in spare.items(): widths[j]-= v*take/tot
    if not compact:
        for _ in range(6):                            # enforce a minimum, redistribute the rest
            below=[i for i,w in enumerate(widths) if w<min_cm-1e-6]
            if not below: break
            for i in below: widths[i]=min_cm
            ab=[i for i in range(ncol) if i not in below]; rem=PAGE_W-min_cm*len(below); sab=sum(widths[i] for i in ab) or 1.0
            for i in ab: widths[i]=widths[i]/sab*rem
    total=sum(widths)
    tbl.autofit=False; tbl.allow_autofit=False
    tblPr=tbl._tbl.tblPr
    for tag in ('w:tblLayout','w:tblW','w:tblInd','w:jc'):
        for old in tblPr.findall(qn(tag)): tblPr.remove(old)
    lay=OxmlElement('w:tblLayout'); lay.set(qn('w:type'),'fixed'); tblPr.append(lay)
    tw=OxmlElement('w:tblW'); tw.set(qn('w:type'),'dxa'); tw.set(qn('w:w'),str(int(total*567))); tblPr.append(tw)
    ti=OxmlElement('w:tblInd'); ti.set(qn('w:type'),'dxa'); ti.set(qn('w:w'),'0'); tblPr.append(ti)
    jc=OxmlElement('w:jc'); jc.set(qn('w:val'),'center'); tblPr.append(jc)   # centre on the page (matters for compact)
    for j,gc in enumerate(grid): gc.set(qn('w:w'), str(max(1,int(widths[j]*567))))
    for tr in tbl._tbl.tr_lst:
        tcs=tr.tc_lst
        if len(tcs)==ncol:
            for j,tc in enumerate(tcs): _settcw_dxa(tc, widths[j])
        else:
            gi=0
            for tc in tcs:
                spn=_gridspan(tc); _settcw_dxa(tc, sum(widths[gi:gi+spn]) or min_cm); gi+=spn
    if header_repeat: _repeat_header(tbl)
    return tbl
def _fmt_run(r,sz,col,bold=False,ital=False):
    f=r.font; f.name='Calibri'; f.size=Pt(sz); f.color.rgb=col; r.bold=bold; r.italic=ital; return r
def rin(p,t,sz,col,bold=False,ital=False):
    """One run in the house face, never below the 7 pt body floor. [[EX:…]] and [[FILL:…]] in t become their own runs
       (pp_theme.split_tokens): an example value red in brackets, a write-in a grey hint on a dotted line. $…$ and
       $$…$$ become native Word equations (pp_math)."""
    sz=max(sz,T.BODY_FLOOR_PT); r=None
    for kind,val in (T.split_tokens(t) if T.has_tokens(t) else [("plain",t)]):
        if kind=="plain" and PM.has_math(val):
            r=add_text_with_math(p,val,sz,col,bold,ital)
            continue
        r=p.add_run(T.token_text(kind,val)); _fmt_run(r,sz,col,bold,ital)
        if kind!="plain": T.style_run(r,kind,sz)
    return r if r is not None else p.add_run("")
def sp(p,bef=0,aft=0,line=None):
    pf=p.paragraph_format; pf.space_before=Pt(bef); pf.space_after=Pt(aft)
    if line: pf.line_spacing=line
def gap(d,pt=6):
    """A thin spacer paragraph — use ONLY at boundaries (between logical chunks, around tables/
       figures). Body paragraphs of the same style carry NO inter-paragraph space, so separation
       is added deliberately here, not after every line."""
    p=d.add_paragraph(); pf=p.paragraph_format
    pf.space_before=Pt(0); pf.space_after=Pt(0); pf.line_spacing=Pt(pt)   # exact thin height, no sub-6pt font run
    return p

# ---- house type scale ----
def keep_table(tbl, whole_max=8, head_rows=3):
    """Page-break discipline for a table: no row ever splits; a table of up to `whole_max` rows
       moves to the next page as a whole; a longer one keeps its header with its first rows.
       Works in Word and LibreOffice (both chain keep-with-next through table rows)."""
    rows=tbl.rows; n=len(rows)
    chain = n-1 if n<=whole_max else min(head_rows, n-1)
    for i,r in enumerate(rows):
        trPr=r._tr.get_or_add_trPr()
        if trPr.find(qn('w:cantSplit')) is None: trPr.append(OxmlElement('w:cantSplit'))
        if i<chain:
            for c in r.cells:
                for par in c.paragraphs: par.paragraph_format.keep_with_next=True
    return tbl

def chapter(d,num,mk,en):                       # MK20 | EN16 ; space BEFORE and AFTER ; outline lvl 0 -> TOC
    p=d.add_paragraph(); sp(p,12,7)
    rin(p,f"{num}.  {mk}",20,NAVY,bold=True); rin(p,"  |  ",18,GREY); rin(p,en,16,GREY)
    _outline(p,0); p.paragraph_format.keep_with_next=True; return p
def subsec(d,num,mk,en):                         # MK16 | EN12 ; space BEFORE and AFTER
    p=d.add_paragraph(); sp(p,8,4)
    rin(p,f"{num}  {mk}",16,NAVY,bold=True)
    if en: rin(p,"  |  ",14,GREY); rin(p,en,12,GREY)
    _outline(p,1); p.paragraph_format.keep_with_next=True; return p
def minilabel(d,mk,en):                          # unnumbered bold lead-in above a table
    p=d.add_paragraph(); sp(p,7,3)
    rin(p,mk,13,NAVY,bold=True)
    if en: rin(p,"  |  ",11,GREY); rin(p,en,11,GREY,ital=True)
    p.paragraph_format.keep_with_next=True
    return p
def note(d,mk,en):                               # small note MK10 | EN8 ; justified
    p=d.add_paragraph(); sp(p,4.5,4.5); p.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
    if mk: rin(p,mk,10,GREY,ital=True)
    if en:
        if mk: rin(p,"  |  ",8,GREY)
        rin(p,en,8,GREY,ital=True)
    return p
def body(d,mk,en):                               # prose MK11 | EN8 ; justified ; NO inter-paragraph space (same style)
    if en and mk and T.same_in_both(mk,en): en=''
    p=d.add_paragraph(); sp(p,0,0,line=1.04); p.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
    if mk: rin(p,mk,11,BLACK)
    if en:
        if mk: rin(p,"  |  ",8,GREY)
        rin(p,en,8,GREY,ital=True)
    return p
def bullet(d,mk,en):                             # bullet MK11 | EN8 ; justified ; tight within the list
    if en and mk and T.same_in_both(mk,en): en=''
    p=d.add_paragraph(); sp(p,0,1); p.paragraph_format.left_indent=Cm(0.5); p.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
    rin(p,"•  ",11,NAVY,bold=True); rin(p,mk,11,BLACK)
    if en: rin(p,"  |  ",8,GREY); rin(p,en,8,GREY,ital=True)
    return p

def titleblock(d,main,subtitle,annex,main_sz=18):
    p=d.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; sp(p,2,2); rin(p,main,main_sz,NAVY,bold=True)
    p=d.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; sp(p,0,1); rin(p,subtitle,12,GREY)
    p=d.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; sp(p,0,8); rin(p,annex,11,GREY,ital=True)

def cellfmt(cell,mk,en,sz=10,col=BLACK,bold=False,enital=True,fill=None):   # table cells CENTERED (h+v); MK sz | EN sz-2 (>=7)
    if fill: shade(cell,fill)
    try: cell.vertical_alignment=WD_ALIGN_VERTICAL.CENTER
    except Exception: pass
    p=cell.paragraphs[0]; p.text=''; p.alignment=WD_ALIGN_PARAGRAPH.CENTER; sp(p,1,1)
    ensz=max(sz-2,7)
    if en is None and isinstance(mk,str) and " | " in mk:
        mk,en = mk.split(" | ",1)     # auto-split combined "MK | EN" so EN renders smaller
    if en and mk and T.same_in_both(mk,en): en=None   # "CBD~~CBD", "1,097~~1.097": the same in both languages prints once
    if mk: rin(p,mk,sz,col,bold=bold)
    if en:
        if mk: rin(p," | ",ensz,col)
        rin(p,en,ensz,col,bold=bold and enital==False,ital=enital and not bold)
    return cell

def head_cell(cell,mk,en,sz=9):
    """A table header cell: pale blue, the Macedonian bold navy, the English after it in small grey italic
       (no pipe), as on the HPLC method validation draft (04.11.2026)."""
    shade(cell,HEADF)
    try: cell.vertical_alignment=WD_ALIGN_VERTICAL.CENTER
    except Exception: pass
    p=cell.paragraphs[0]; p.text=''; p.alignment=WD_ALIGN_PARAGRAPH.CENTER; sp(p,1,1)
    if en is None and isinstance(mk,str) and " | " in mk: mk,en=mk.split(" | ",1)
    if en and mk and T.same_in_both(mk,en): en=None
    if mk: rin(p,mk,sz,NAVY,bold=True)
    if en:
        if mk: rin(p," ",sz,NAVY)
        rin(p,en,max(sz-2,7),GREY,ital=True)
    return cell

# Result cells that carry a verdict are tinted (mint / rose / cream) wherever they are; a risk priority number (RPN)
# column is tinted by its score. Only short cells: a prose cell that happens to open with "Pass" is not a verdict.
import re as _re
_FAIL=_re.compile(r"^(FAIL|Fail|Не одговара|Does not conform|Неусогласен|Non-?compliant|OOS|Одбиено|Rejected|Невалидиран|Not validated)\b")
_PASS=_re.compile(r"^(PASS|Pass|Одговара|Conforms|Complies|Усогласен|Compliant|Прифатено|Accepted|Валидиран|Validated)\b")
_COND=_re.compile(r"^(CONDITIONAL|Conditional|Условно|УСЛОВНО|Pending|\[pending\]|Во тек)\b")
def verdict_tone(text):
    t=(text or "").strip()
    if not t or len(t)>40: return None
    if _FAIL.match(t): return "fail"
    if _PASS.match(t): return "pass"
    if _COND.match(t): return "caution"
    return None
TONE_FILL={"pass":GREENF,"fail":REDF,"caution":AMBERF}

def reshade(cell,hexf):
    tcPr=cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn('w:shd')): tcPr.remove(old)
    shade(cell,hexf)

def tint_table(tbl, rpn=(50,100), head_rows=1):
    """Tint verdict cells and RPN scores in a built table. rpn=(lo,hi): below lo mint, lo..hi cream, above hi rose."""
    rows=tbl.rows
    if not len(rows): return tbl
    heads=[c.text for c in rows[0].cells]
    rpn_cols={j for j,h in enumerate(heads) if _re.search(r"\bRPN\b",h)}
    for r in list(rows)[head_rows:]:
        for j,c in enumerate(r.cells):
            txt=c.text.split(" | ")[0].strip()
            if j in rpn_cols:
                m=_re.match(r"^\s*([0-9]+(?:[.,][0-9]+)?)\s*$",txt)
                if m:
                    v=float(m.group(1).replace(",","."))
                    reshade(c, GREENF if v<rpn[0] else (AMBERF if v<=rpn[1] else REDF))
                continue
            tone=verdict_tone(txt)
            if tone:
                reshade(c,TONE_FILL[tone])
                for p in c.paragraphs:
                    for run in p.runs: run.bold=True
    return tbl

def eqn_cell(cell, latex, fill=None, before=1, after=1):
    """Render a PURE formula inside a table cell as a NATIVE Word equation (OMML).
       Use on light/white cells only (OMML runs are black — unreadable on a navy fill)."""
    if fill: shade(cell, fill)
    try: cell.vertical_alignment=WD_ALIGN_VERTICAL.CENTER
    except Exception: pass
    cell.text=''
    p=cell.paragraphs[0]; p.alignment=WD_ALIGN_PARAGRAPH.CENTER; sp(p,before,after)
    eqn_in(p, latex)
    return cell

def hmerge(tbl, row_idx, c0, c1, mk=None, en=None, sz=9, col=NAVY, bold=True, fill=LBL):
    """Merge cells [c0..c1] of a row into ONE centered cell with a single (optional) label.
       Use for summary/footer rows (e.g. a 'Mean …' row) so a spanning label is written ONCE,
       never repeated across columns. Pair with a single value cell in the remaining column(s)."""
    a=tbl.cell(row_idx,c0); b=tbl.cell(row_idx,c1); m=a.merge(b)
    for extra in m.paragraphs[1:]:        # collapse paragraphs left over from the merged cells
        extra._p.getparent().remove(extra._p)
    if mk is not None or en is not None:
        cellfmt(m, mk, en, sz, col, bold=bold, fill=fill)
    else:
        if fill: shade(m, fill)
        m.paragraphs[0].text=''
    return m

def _apply_widths(tbl, widths):
    """Apply EXACT column widths (cm) with AutoFit-to-Window + fixed layout (no content estimate)."""
    grid=tbl._tbl.tblGrid.gridCol_lst
    tbl.autofit=False; tbl.allow_autofit=False
    tblPr=tbl._tbl.tblPr
    for tag in ('w:tblLayout','w:tblW','w:tblInd'):
        for old in tblPr.findall(qn(tag)): tblPr.remove(old)
    lay=OxmlElement('w:tblLayout'); lay.set(qn('w:type'),'fixed'); tblPr.append(lay)
    tw=OxmlElement('w:tblW'); tw.set(qn('w:type'),'pct'); tw.set(qn('w:w'),'5000'); tblPr.append(tw)
    ti=OxmlElement('w:tblInd'); ti.set(qn('w:type'),'dxa'); ti.set(qn('w:w'),'0'); tblPr.append(ti)
    for j,gc in enumerate(grid):
        if j<len(widths): gc.set(qn('w:w'), str(max(1,int(widths[j]*567))))
    for tr in tbl._tbl.tr_lst:
        for j,tc in enumerate(tr.tc_lst):
            if j<len(widths): _settcw(tc, widths[j])
    borders(tbl); return tbl

def _noborder(cell):
    tcPr=cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn('w:tcBorders')): tcPr.remove(old)
    b=OxmlElement('w:tcBorders')
    for e in ('top','left','bottom','right'):
        el=OxmlElement('w:'+e); el.set(qn('w:val'),'nil'); b.append(el)
    tcPr.append(b)

def status_grid(d, options, selected, ncols=2, sz=12, cb=1.1, gap=0.5):
    """Compact checkbox / option grid for a short mutually-exclusive list (e.g. the six method-status
       tiers). Lays options out column-major into `ncols` side-by-side blocks — each block a narrow
       checkbox column + a wide label column — separated by a thin borderless gap, so the list occupies
       minimal vertical space yet stays presentable. The selected option is ticked (☒) and highlighted."""
    n=len(options); nrows=(n+ncols-1)//ncols; tot=3*ncols-1
    t=d.add_table(rows=nrows,cols=tot); t.alignment=WD_TABLE_ALIGNMENT.CENTER
    lblw=(PAGE_W-ncols*cb-(ncols-1)*gap)/ncols
    widths=[]
    for b in range(ncols):
        widths+=[cb,lblw]
        if b<ncols-1: widths+=[gap]
    spacers=[b*3+2 for b in range(ncols-1)]
    for b in range(ncols):
        cbc=b*3; lbc=b*3+1
        for r in range(nrows):
            idx=b*nrows+r
            if idx<n:
                opt=options[idx]; sel=(opt==selected)
                cellfmt(t.cell(r,cbc),("☒" if sel else "☐"),None,sz,(GREEN if sel else BLACK),bold=sel)
                cellfmt(t.cell(r,lbc),opt,None,sz,(GREEN if sel else BLACK),bold=sel)
            else:
                cellfmt(t.cell(r,cbc),"",None,sz,BLACK); cellfmt(t.cell(r,lbc),"",None,sz,BLACK)
    for r in range(nrows):
        for sc in spacers: cellfmt(t.cell(r,sc),"",None,sz,BLACK)
    _apply_widths(t,widths)
    for r in range(nrows):
        for sc in spacers: _noborder(t.cell(r,sc))
    return t

def databox(d,lines,fill,tcol):    # caveat/status box; lines=(mk,en,sz,bold)
    t=d.add_table(rows=1,cols=1); t.alignment=WD_TABLE_ALIGNMENT.CENTER
    cc=t.cell(0,0); shade(cc,fill); first=True
    for (mk,en,sz,bold) in lines:
        p=cc.paragraphs[0] if first else cc.add_paragraph(); first=False
        p.alignment=WD_ALIGN_PARAGRAPH.CENTER; sp(p,2,2)
        if mk: rin(p,mk,sz,tcol,bold=bold)
        if en:
            if sz>=13:
                p2=cc.add_paragraph(); p2.alignment=WD_ALIGN_PARAGRAPH.CENTER; sp(p2,0,2); rin(p2,en,max(sz-2,11),tcol,ital=True)
            else:
                rin(p,"  |  ",10,tcol); rin(p,en,10,tcol,ital=True)
    fixed(t,[PAGE_W]); borders(t); return t

def swap_header(d,title_mk_prefix,title_code,title_en,code_prefix,code_suffix_a,code_suffix_b):
    h=d.sections[0].header.tables[0]
    c1=h.cell(0,1).paragraphs[1].runs
    c1[0].text=title_mk_prefix; c1[2].text=title_code; c1[5].text=title_en
    c2=h.cell(0,2).paragraphs[2].runs
    c2[0].text=code_prefix; c2[2].text=code_suffix_a; c2[3].text=code_suffix_b

def wipe_body(d):
    bodyel=d.element.body; sectPr=bodyel.find(qn('w:sectPr'))
    for ch in list(bodyel):
        if ch is not sectPr: bodyel.remove(ch)
    return bodyel,sectPr

# =====================================================================
# Native Word math: LaTeX -> OMML through pp_math (pandoc), one converter, no silent fallback (04.11.2026).
# =====================================================================
import pp_math as PM
from pp_math import MathError   # noqa: F401  (re-exported: callers catch it)

def _color_hex(col):
    return None if col is None else "%02X%02X%02X" % (col[0], col[1], col[2])

def _math_or_text(p, latex, display, color_hex=None, bold=False, size_pt=None):
    """Append one formula to paragraph p. A formula that cannot be converted raises MathError (the build stops);
       PP_MATH_FALLBACK=text prints it as text instead, for a developer machine without pandoc."""
    try:
        root=PM.to_omml(latex, display=display)
    except MathError:
        if not PM.fallback_text_allowed(): raise
        rin(p,latex,size_pt or 11,BLACK); return p
    if color_hex or bold or size_pt: PM.format_omml(root,color_hex,bold,size_pt)
    p._p.append(root); return p

def add_text_with_math(p, text, sz, col, bold=False, ital=False, kind_style=None):
    """Runs and equations for one piece of text: $…$ inline, $$…$$ display (only when the text is nothing else)."""
    whole=PM.whole_formula(text)
    if whole and whole[1] and not p.runs:
        # a display formula alone in its paragraph: centred, in display style (m:oMathPara)
        p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        return _math_or_text(p, whole[0], True, _color_hex(col), bold, sz)
    last=None
    for kind,val in PM.pieces(text):
        if kind=="text":
            if val: last=p.add_run(val); _fmt_run(last,sz,col,bold,ital)
        else:
            last=_math_or_text(p, val, False, _color_hex(col), bold, sz)
    return last

def eqn(d, latex, center=True, before=3, after=3):
    """Display equation as native, editable Word math (OMML)."""
    p=d.add_paragraph(); sp(p,before,after)
    if center: p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    return _math_or_text(p, latex, True) and p

def eqn_in(p, latex, white=False, color_hex=None, bold=False):
    """Insert an inline native equation into an existing paragraph (white=True: white maths, for a navy cell)."""
    if white: color_hex="FFFFFF"
    _math_or_text(p, latex, False, color_hex, bold, None); return p

def mathcell(cell, latex, fill=NAVYF, white=True, before=1, after=1):
    """Render a NATIVE equation as a table HEADER (or any) cell. On a navy fill the math is white
       and therefore legible — use for headers that are mathematical expressions (xᵢ, xᵢ−x̄, (xᵢ−x̄)²,
       u_c, RSD, U …). For a light cell pass fill=None, white=False (math renders black)."""
    if fill: shade(cell, fill)
    try: cell.vertical_alignment=WD_ALIGN_VERTICAL.CENTER
    except Exception: pass
    cell.text=''
    p=cell.paragraphs[0]; p.alignment=WD_ALIGN_PARAGRAPH.CENTER; sp(p,before,after)
    eqn_in(p, latex, white=white)
    return cell

def eqn_result(d, latex, mk=None, en=None):
    """An EMPHASISED result/conclusion equation: a navy left-rule + light fill, the math in NAVY bold,
       optionally led by a short bilingual label. Use to mark the conclusion of a logical calc block."""
    p=d.add_paragraph(); sp(p,4,4); p.paragraph_format.left_indent=Cm(0.3)
    pPr=p._p.get_or_add_pPr()
    pbdr=OxmlElement('w:pBdr'); lb=OxmlElement('w:left')
    lb.set(qn('w:val'),'single'); lb.set(qn('w:sz'),'18'); lb.set(qn('w:space'),'8'); lb.set(qn('w:color'),'2B547E')
    pbdr.append(lb); pPr.append(pbdr)
    shd=OxmlElement('w:shd'); shd.set(qn('w:val'),'clear'); shd.set(qn('w:fill'),'EAF1F8'); pPr.append(shd)
    if mk or en:
        rin(p,(mk or ""),11,NAVY,bold=True)
        if en: rin(p,"  |  ",9,GREY); rin(p,en,9,GREY,ital=True)
        rin(p,"   ",11,NAVY)
    eqn_in(p, latex, color_hex="2B547E", bold=True)
    return p

def calc_step(d, mk=None, en=None, formula=None, substituted=None, result=None, tag=None):
    """Worked-calculation step: bilingual label → general formula (OMML) → substituted (OMML) →
       EMPHASISED concluding result as a NATIVE equation (navy left-rule + light fill, navy bold).
       `result` is LaTeX; `tag` is optional trailing text (e.g. a ✓ / verdict)."""
    if mk or en:
        p=d.add_paragraph(); sp(p,5,1); rin(p,(mk or ""),12,NAVY,bold=True)
        if en: rin(p,"  |  ",11,GREY); rin(p,en,11,GREY,ital=True)
    if formula: eqn(d, formula, before=2, after=2)
    if substituted: eqn(d, substituted, before=2, after=2)
    if result:
        p=d.add_paragraph(); sp(p,2,5); p.paragraph_format.left_indent=Cm(0.3)   # concluding result = EMPHASISED native eqn
        pPr=p._p.get_or_add_pPr()
        pbdr=OxmlElement('w:pBdr'); lb=OxmlElement('w:left')
        lb.set(qn('w:val'),'single'); lb.set(qn('w:sz'),'18'); lb.set(qn('w:space'),'8'); lb.set(qn('w:color'),'2B547E')
        pbdr.append(lb); pPr.append(pbdr)
        shd=OxmlElement('w:shd'); shd.set(qn('w:val'),'clear'); shd.set(qn('w:fill'),'EAF1F8'); pPr.append(shd)
        eqn_in(p, result, color_hex="2B547E", bold=True)
        if tag: rin(p,"   "+tag,11.5,NAVY,bold=True)

def step_signoff(d, mk=None, en=None, sz=9):
    """Per-step TWO-ROLE sign-off for protocol record steps that occur at different dates/times:
       (1) Operator/Analyst who executed the step and entered the raw data;
       (2) QC Department Manager who checked and approved this record-making part.
       Place ONE after every logical record-making step (table) in a validation/verification protocol."""
    if mk or en:
        p=d.add_paragraph(); sp(p,3,1)
        rin(p,(mk or "Потпис за овој запис"),9,NAVY,bold=True,ital=True)
        if en: rin(p,"  |  ",8,GREY); rin(p,en,8,GREY,ital=True)
        p.paragraph_format.keep_with_next=True
    h=["Улога | Role","Име | Name","Датум | Date","Потпис | Signature"]
    roles=["Извршил и внел сурови податоци (оператор/аналитичар) | Executed & entered raw data (Operator/Analyst)",
           "Проверил и одобрил овој запис (Менаџер на Сектор Контрола на Квалитет) | Checked & approved this record (QC Department Manager)"]
    t=d.add_table(rows=3,cols=4); t.alignment=WD_TABLE_ALIGNMENT.CENTER
    for j,x in enumerate(h): head_cell(t.cell(0,j),x,None,sz)
    for i,role in enumerate(roles,start=1):
        cellfmt(t.cell(i,0),role,None,sz,BLACK,fill=LBL)
        for j in (1,2,3): cellfmt(t.cell(i,j),"",None,sz,BLACK)
    fixed(t,[9.46,3.5,2.0,3.5]); borders(t); keep_table(t); return t

def entry_table(d, headers, rows, widths, label_mk=None, label_en=None, sz=9, signoff=False, signoff_mk=None, signoff_en=None):
    """Blank data-ENTRY table. rows = int (all blank) or list of first-column labels.
       signoff=True appends a per-step two-role sign-off (Operator + QC Department Manager)."""
    if label_mk or label_en: minilabel(d, label_mk, label_en)
    rowlabels = rows if isinstance(rows,(list,tuple)) else [None]*int(rows)
    t=d.add_table(rows=len(rowlabels)+1,cols=len(headers)); t.alignment=WD_TABLE_ALIGNMENT.CENTER
    for j,h in enumerate(headers): head_cell(t.cell(0,j),h,None,sz)
    for i,rl in enumerate(rowlabels,start=1):
        cellfmt(t.cell(i,0),(rl if rl else ""),None,sz,(NAVY if rl else BLACK),bold=bool(rl),fill=(LBL if rl else None))
        for j in range(1,len(headers)): cellfmt(t.cell(i,j),"",None,sz,BLACK)
    fixed(t,widths); borders(t); keep_table(t)
    if signoff: step_signoff(d, signoff_mk, signoff_en)
    return t

def execution_signoff(d, mk_exec="Извршил (КК) | Executed (QC)", en_exec=None, reviewer="J. Romevska", approver="B. Nikolov, M.Pharm. (Менаџер на Сектор Контрола на Квалитет | QC Department Manager)"):
    """Overall protocol-level sign-off cascade: Executed (analyst) -> Reviewed (QA) -> Approved (QC Department Manager)."""
    h=["Дејство | Action","Име | Name","Датум | Date","Потпис | Signature"]
    rws=[(mk_exec,"____________________"),("Прегледал (QA) | Reviewed (QA)",reviewer),("Одобрил (Менаџер на Сектор Контрола на Квалитет) | Approved (QC Department Manager)",approver)]
    t=d.add_table(rows=4,cols=4); t.alignment=WD_TABLE_ALIGNMENT.CENTER
    for j,x in enumerate(h): head_cell(t.cell(0,j),x,None,10)
    for i,(a,n) in enumerate(rws,start=1):
        cellfmt(t.cell(i,0),a,None,10,BLACK); cellfmt(t.cell(i,1),n,None,10,BLACK)
        cellfmt(t.cell(i,2),"",None,10,BLACK); cellfmt(t.cell(i,3),"",None,10,BLACK)
    fixed(t,[5.4,4.66,3.4,5.0]); borders(t); keep_table(t); return t

def figure(d, png_path, mk=None, en=None, width_cm=15.5):
    """Embed a chart PNG (centered) with a bilingual MK | EN caption. Pair with pp_charts.py."""
    from docx.shared import Cm as _Cm
    d.add_picture(png_path, width=_Cm(width_cm))
    d.paragraphs[-1].alignment=WD_ALIGN_PARAGRAPH.CENTER
    if mk or en:
        p=d.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; sp(p,1,8)
        rin(p,"Слика | Figure — ",9,NAVY,bold=True)
        if mk: rin(p,mk,9,GREY,ital=True)
        if en: rin(p,"  |  ",8,GREY); rin(p,en,9,GREY,ital=True)
    return d

# =====================================================================
# Cover page (unnumbered) + Table of Contents (page 2) + TOC outline levels.
# Standard document opening for every report/protocol from this skill:
#   page 1 = cover (no number) ; page 2 = TOC ; page 3+ = content (Executive Summary first).
# =====================================================================
def _outline(p, lvl):
    pPr=p._p.get_or_add_pPr(); o=OxmlElement('w:outlineLvl'); o.set(qn('w:val'),str(lvl)); pPr.append(o)

def _info_table(d, rows):
    t=d.add_table(rows=len(rows),cols=2); t.alignment=WD_TABLE_ALIGNMENT.CENTER
    for i,(k,v) in enumerate(rows):
        cellfmt(t.cell(i,0),k,None,10,NAVY,bold=True,fill=LBL); cellfmt(t.cell(i,1),v,None,10,BLACK)
    fixed(t,[5.6,12.86]); borders(t); return t

def _cover_header_footer(sec):
    """Cover (page 1) keeps the STANDARD running header (logo + doc name + code) like every other page,
       but carries NO page number; numbering resumes on page 2 via the default footer (bottom-right)."""
    sectPr=sec._sectPr
    if sectPr.find(qn('w:titlePg')) is None: sectPr.append(OxmlElement('w:titlePg'))
    defid=None
    for hr in sectPr.findall(qn('w:headerReference')):
        if hr.get(qn('w:type'))=='default': defid=hr.get(qn('r:id'))
    for hr in list(sectPr.findall(qn('w:headerReference'))):
        if hr.get(qn('w:type'))=='first': sectPr.remove(hr)
    if defid:
        h1=OxmlElement('w:headerReference'); h1.set(qn('w:type'),'first'); h1.set(qn('r:id'),defid); sectPr.insert(0,h1)
    for fr in list(sectPr.findall(qn('w:footerReference'))):     # no first-page footer -> cover unnumbered
        if fr.get(qn('w:type'))=='first': sectPr.remove(fr)

_COVER_PREPARED=("Изготвил (Менаџер на Сектор Контрола на Квалитет) | Prepared (QC Department Manager)","B. Nikolov, M.Pharm.")
_COVER_REVIEWED=("Прегледал | Reviewed (QA)","J. Romevska")
_COVER_APPROVER=("Одобрил (Менаџер на Сектор Контрола на Квалитет) | Approved (QC Department Manager)","B. Nikolov, M.Pharm.")

def _approval_label_key(label):
    """Compare approval-row labels ignoring case and runs of whitespace."""
    return " ".join(str(label or "").split()).casefold()

def _approval_rows(approval_rows=None, approval_qp=None, approval_qp_name=None):
    """Rows of the cover's "Одобрување | Approval" table.

    No approval_rows: the house default (prepared, reviewed, approver), the approver taken
    from approval_qp / approval_qp_name when given.

    approval_rows given: they are kept as passed, and the approver row (approval_qp,
    approval_qp_name) is appended when the caller passed either of them, unless a row with
    the same label is already there. Until 25.11.2026 custom rows silently dropped the
    approver (HPLC verification protocol, QCWI 023, AMVR template, resource plan).
    A caller that passes custom rows and no approver keeps its rows unchanged: several
    builders put their own approver row (QA, QP) under another label, and appending the
    default one would add a signatory nobody chose (CLAUDE.md §4)."""
    asked=approval_qp is not None or approval_qp_name is not None
    qp=(_COVER_APPROVER[0] if approval_qp is None else approval_qp,
        _COVER_APPROVER[1] if approval_qp_name is None else approval_qp_name)
    if not approval_rows:
        return [_COVER_PREPARED,_COVER_REVIEWED,qp]
    rows=[tuple(r) for r in approval_rows]
    if asked and _approval_label_key(qp[0]) not in {_approval_label_key(r[0]) for r in rows}:
        rows.append(qp)
    return rows

def cover_page(d, title_mk, title_en, info_rows, kind_mk="", kind_en="", study_mk=None, study_en=None,
               approval_rows=None, approval_qp=None, approval_qp_name=None,
               status="draft", version="1.0", effective_date=None):
    """Distinct, UNNUMBERED cover page (different-first-page): wordmark + big bilingual title +
       method INFORMATION block + APPROVAL block. Followed by a page break (TOC goes on page 2).
       Cover title is centered (NOT justified). Use once, first thing, in every report/protocol."""
    _cover_header_footer(d.sections[0])   # cover keeps the standard running header (logo+name+code); page 1 unnumbered, footer resumes p.2
    if kind_mk:
        p=d.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; sp(p,40,2); rin(p,kind_mk,13,GREY,bold=True)
        if kind_en: rin(p,"  |  ",11,GREY); rin(p,kind_en,11,GREY)
    p=d.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; sp(p,10,2); rin(p,title_mk,22,NAVY,bold=True)
    p=d.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; sp(p,0,2); rin(p,title_en,13,NAVY)
    if study_mk:
        p=d.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; sp(p,4,16); rin(p,study_mk,12,GREY,bold=True)
        if study_en: rin(p,"  |  ",10,GREY); rin(p,study_en,10,GREY,ital=True)
    else:
        p=d.add_paragraph(); sp(p,0,12)
    # ---- Document-control status band (same lifecycle rule as SOPs/annexes) ----
    # A controlled version + effective date appear ONLY when status == 'approved'; otherwise the
    # document is a draft / in review: it is NOT for use and carries no effective date.
    _st=(status or "draft").strip().lower().replace("-","_").replace(" ","_")
    if _st not in ("draft","in_review","approved"): _st="draft"
    _appr=_st=="approved"
    _lbl={"draft":("РАБОТНА ВЕРЗИЈА — НЕ ЗА УПОТРЕБА","DRAFT — NOT FOR USE"),
          "in_review":("ЗА ПРЕГЛЕД И ОДОБРУВАЊЕ — НЕ ЗА УПОТРЕБА","IN REVIEW / FOR APPROVAL — NOT FOR USE"),
          "approved":("ОДОБРЕНО ЗА УПОТРЕБА","APPROVED FOR USE")}[_st]
    _hv=("v%s"%version) if _appr else ("DRAFT" if _st=="draft" else "IN REVIEW")
    _eff=(effective_date or "____.____.______") if _appr else "—"
    _tb=d.add_table(rows=1,cols=1); _tb.alignment=WD_TABLE_ALIGNMENT.CENTER
    _c=_tb.cell(0,0); cellfmt(_c,"%s | %s"%_lbl,None,11,(GREEN if _appr else RED),bold=True,fill=(GREENF if _appr else REDF))
    _p2=_c.add_paragraph(); _p2.alignment=WD_ALIGN_PARAGRAPH.CENTER
    rin(_p2,"Верзија | Version: %s     ·     Датум на важност | Effective date: %s"%(_hv,_eff),10,BLACK,bold=True)
    fixed(_tb,[min(15.0,PAGE_W)]); borders(_tb)   # explicit width: content-sizing caps a line at
    d.add_paragraph()                              # 34 chars and squeezed the band to ~6 cm
    minilabel(d,"Информации за документот | Document information",None)
    _info_table(d, info_rows)
    minilabel(d,"Одобрување | Approval",None)
    rows=_approval_rows(approval_rows, approval_qp, approval_qp_name)
    h=["Дејство | Action","Име/Позиција | Name/Position","Датум | Date","Потпис | Signature"]
    t=d.add_table(rows=len(rows)+1,cols=4); t.alignment=WD_TABLE_ALIGNMENT.CENTER
    for j,x in enumerate(h): head_cell(t.cell(0,j),x,None,10)
    for i,(a,n) in enumerate(rows,start=1):
        cellfmt(t.cell(i,0),a,None,10,BLACK); cellfmt(t.cell(i,1),n,None,10,BLACK)
        cellfmt(t.cell(i,2),"",None,10,BLACK); cellfmt(t.cell(i,3),"",None,10,BLACK)
    fixed(t,[5.0,5.46,3.5,4.5]); borders(t)
    p=d.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; sp(p,10,0); rin(p,"Контролиран документ | Controlled document",8,GREY,ital=True)
    d.add_page_break()

def _toc_field(d, placeholder="Десен-клик → Ажурирај поле (Update Field) | Right-click → Update Field"):
    p=d.add_paragraph()
    r=p.add_run()
    b=OxmlElement('w:fldChar'); b.set(qn('w:fldCharType'),'begin'); r._r.append(b)
    it=OxmlElement('w:instrText'); it.set(qn('xml:space'),'preserve'); it.text=' TOC \\o "1-3" \\h \\z \\u '; r._r.append(it)
    s=OxmlElement('w:fldChar'); s.set(qn('w:fldCharType'),'separate'); r._r.append(s)
    r2=p.add_run(placeholder); r2.font.size=Pt(9); r2.font.italic=True; r2.font.color.rgb=GREY
    r3=p.add_run(); e=OxmlElement('w:fldChar'); e.set(qn('w:fldCharType'),'end'); r3._r.append(e)
    return p

def toc_page(d, mk="СОДРЖИНА", en="Table of Contents"):
    """Table of contents on its own page (page 2). Native Word TOC field — user updates it on open
       (Right-click -> Update Field). Picks up chapter()/subsec() via their outline levels."""
    p=d.add_paragraph(); sp(p,6,8); rin(p,mk,16,NAVY,bold=True); rin(p,"  |  ",12,GREY); rin(p,en,12,GREY)
    _toc_field(d)
    d.add_page_break()
