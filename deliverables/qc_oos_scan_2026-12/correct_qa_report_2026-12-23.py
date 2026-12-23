#!/usr/bin/env python3
"""Tracked corrections (author "QC") to the QC section of QA's combined annual report: deviations from the date
DE-26/09 was reported (20.10.2026) onward, OOS listed apart. Usage: correct_qa_report_2026-12-23.py IN.docx OUT.docx"""
import copy, sys, zipfile
from lxml import etree
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'; A = {W+'author': 'QC', W+'date': '2026-12-23T12:00:00Z'}
SP = '{http://www.w3.org/XML/1998/namespace}space'
z = zipfile.ZipFile(sys.argv[1]); root = etree.fromstring(z.read('word/document.xml')); nid = [900000]
def mark(tag): nid[0] += 1; return etree.Element(W+tag, {W+'id': str(nid[0]), **A})
def runs(p): return [r for r in p.iter(W+'r') if r.find(W+'t') is not None and r.getparent().tag != W+'del']
def rt(r): return ''.join(t.text or '' for t in r.findall(W+'t'))
def text(p): return ''.join(map(rt, runs(p)))
def mk(rpr, s, tag='t'):
    r = etree.Element(W+'r')
    if rpr is not None: r.append(copy.deepcopy(rpr))
    t = etree.SubElement(r, W+tag); t.text = s; t.set(SP, 'preserve'); return r
def find(sub, scope=None):
    h = [p for p in (root if scope is None else scope).iter(W+'p') if sub in text(p)]; assert len(h) == 1, (len(h), sub); return h[0]
def swap(old, new, scope=None):
    p = find(old, scope); T = text(p); assert T.count(old) == 1, old
    a = T.index(old); b = a+len(old); pos = 0; last = None
    for r in runs(p):
        s = rt(r); lo, hi = max(a, pos)-pos, min(b, pos+len(s))-pos; pos += len(s)
        if lo >= hi: continue
        assert all(c.tag in (W+'rPr', W+'t', W+'lastRenderedPageBreak') for c in r), 'run holds more than text'
        rpr = r.find(W+'rPr'); d = mark('del'); d.append(mk(rpr, s[lo:hi], 'delText'))
        seq = ([mk(rpr, s[:lo])] if lo else [])+[d]+([mk(rpr, s[hi:])] if hi < len(s) else [])
        par = r.getparent(); i = par.index(r); par.remove(r)
        for k, e in enumerate(seq): par.insert(i+k, e)
        last = (d, rpr)
    if new:
        n = mark('ins'); n.append(mk(last[1], new)); last[0].addnext(n)
    return p
def after(p, lines):
    rpr = next(iter(runs(p))).find(W+'rPr')
    for s in lines:
        q = etree.Element(W+'p'); pp = p.find(W+'pPr'); pp = copy.deepcopy(pp) if pp is not None else etree.Element(W+'pPr')
        for x in pp.findall(W+'rPr')+pp.findall(W+'sectPr'): pp.remove(x)
        pr = etree.Element(W+'rPr'); pr.append(mark('ins'))
        chg = pp.find(W+'pPrChange'); pp.append(pr) if chg is None else chg.addprevious(pr)
        q.append(pp); n = mark('ins'); n.append(mk(rpr, s)); q.append(n); p.addnext(q); p = q

swap('12 отстапувања, од кои 4 затворени', '3 отстапувања од 20.10.2026 наваму (едно пријавено како DE-26/09, другите две се доставуваат до QA) и 2 резултати надвор од спецификација (OOS)')
p = swap('Од 12 отстапувања, 6 се затворени, а повеќето од останатите се затвораат со проектите за 2027. ', 'Прегледот ги опфаќа отстапувањата од 20.10.2026 наваму, датумот на пријава на DE-26/09. Резултатите надвор од спецификација (OOS) се водат одделно, според QCSOP 019. ')
swap('бунарската вода е единственото отворено отстапување со ризик за производството', 'бунарската вода е отворен OOS резултат со ризик за производството')
after(p, [
 'Отстапувања од 20.10.2026 наваму:',
 '1. DE-26/09 (пријавено 20.10.2026, критично, отворено): дефект на комората за стабилност PP/QC/013; на 19.10.2026 влажноста падна од 75 % на 44 % RH. Чека поправка и реквалификација.',
 '2. 30.10.2026: неуспешна HPLC анализа поради температурни осцилации во лабораторијата. Причината е утврдена; CAPA: стабилна температура и валидација на методот (2027). Отворено; пријавата се доставува до QA.',
 '3. 26–27.11.2026: дефект на комората за стабилност PP/QC/012; влажноста падна на 44 % RH без враќање. Отворено; пријавата се доставува до QA.',
 'Резултати надвор од спецификација (OOS), надворешни лаборатории (QCSOP 019-A02):',
 '1. PP-OOx-2026-001: FB032601 (P060452), страни материи 0,08 % со присуство на семе, „Не одговара“ (CNP ППК26127, 21.07.2026). Серијата е интерно повторно испитана и ослободена со интерен сертификат за анализа (iCoA). OOS записот се затвора по приложување на записот од повторното испитување.',
 '2. PP-OOx-2026-002: бунарска вода BW-T162-002, мострирана на 21.07.2026 (GenLight 700094-25/2026, 27.07.2026), не ја исполнува QCSPW 001 за вкупен број микроорганизми на 22 °C и 36 °C, колиформни бактерии, P. aeruginosa и pH. Отворено; се чека одлука за третман и повторно мострирање.'])
swap('отстапувањето е отворено, третман во разгледување', 'отворен OOS (PP-OOx-2026-002), третман во разгледување')
swap('Контролната проверка пред испорака за Т3: серијата со повисок резултат повторно испитана и одговара; сите серии одговараат. ', '')
swap('Отстапувањето со прецизната вага е затворено, резултатите се ориентациони', 'Резултатите добиени со прецизната вага се ориентациони')
swap('отстапувањето (несообразност со QCSPW 001, 21.07) е отворено', 'OOS резултатот (несообразност со QCSPW 001, 21.07; PP-OOx-2026-002) е отворен')
# --- QA part: section 5.1 and Annex A.3 (QAT 033), the QC deviations only
swap('Пријавени се 9 отстапувања (критично – 1, големи – 3, други – 5).', 'Евидентирани се 11 отстапувања: 9 пријавени (критично – 1, големи – 3, други – 5) и 2 од Контрола на квалитет што се доставуваат до QA (класификацијата ја доделува QA). Од Контрола на квалитет се вкупно 3.')
swap('Отворени – 2: едно големо', 'Отворени – 4: едно големо')
swap('поради дефект на комората за стабилност.', 'поради дефект на комората за стабилност PP/QC/013 (DE-26/09), и две од Контрола на квалитет што се доставуваат до QA: неуспешна HPLC анализа (30.10.2026) и дефект на комората за стабилност PP/QC/012 (26–27.11.2026).')
reg = next(t for t in root.iter(W+'tbl') if any('DE-26/09' in text(p) for p in t.iter(W+'p')))
rows = reg.findall(W+'tr'); tr9 = next(x for x in rows if any('DE-26/09' in text(p) for p in x.iter(W+'p')))
base = copy.deepcopy(tr9); prev = tr9
swap('Дефект на комора за стабилност', 'Дефект на комора за стабилност PP/QC/013 (19.10.2026)', tr9)
for no, subj in (('10', 'Неуспешна HPLC анализа поради температурни осцилации (30.10.2026)'), ('11', 'Дефект на комора за стабилност PP/QC/012 (26–27.11.2026)')):
    tr = copy.deepcopy(base)
    for k in list(tr.attrib): del tr.attrib[k]
    pr = tr.find(W+'trPr')
    if pr is None: pr = etree.Element(W+'trPr'); tr.insert(0, pr)
    pr.append(mark('ins'))
    for c, val in zip(tr.findall(W+'tc'), (no, 'Доделува QA', 'Во поднесување', 'Контрола на квалитет', subj, 'Доделува QA', 'Отворено', '', '')):
        p = c.find(W+'p'); old = runs(p); rpr = old[0].find(W+'rPr') if old else None
        for k in list(p.attrib): del p.attrib[k]
        for x in list(p):
            if x.tag != W+'pPr': p.remove(x)
        pp = p.find(W+'pPr')
        if pp is None: pp = etree.Element(W+'pPr'); p.insert(0, pp)
        for x in pp.findall(W+'rPr'): pp.remove(x)
        q = etree.SubElement(pp, W+'rPr'); q.append(mark('ins'))
        if val: n = mark('ins'); n.append(mk(rpr, val)); p.append(n)
    prev.addnext(tr); prev = tr
last = reg.findall(W+'tr')[-1]; assert text(last.find(W+'tc').find(W+'p')) == 'Контрола на квалитет'
swap('1', '3', last.findall(W+'tc')[1])
swap('Неколку денови по дефектот на комората за стабилност PP/QC/012, дефект се појави и на другата комора PP/QC/013.', 'Прво откажа комората PP/QC/013 (19.10.2026, DE-26/09), а потоа PP/QC/012 (26–27.11.2026). Третото отстапување е неуспешна HPLC анализа (30.10.2026): причината се температурни осцилации во лабораторијата; CAPA е валидација на методот во 2027. Последните две се доставуваат до QA и не се вклучени во збирот по класификација.', last)
with zipfile.ZipFile(sys.argv[2], 'w', zipfile.ZIP_DEFLATED) as o:
    for i in z.infolist():
        o.writestr(i, etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True) if i.filename == 'word/document.xml' else z.read(i.filename))
print('ins', len(root.findall('.//'+W+'ins')), 'del', len(root.findall('.//'+W+'del')))
