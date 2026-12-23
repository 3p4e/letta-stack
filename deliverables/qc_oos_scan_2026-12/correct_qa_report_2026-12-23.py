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
def find(sub):
    h = [p for p in root.iter(W+'p') if sub in text(p)]; assert len(h) == 1, (len(h), sub); return h[0]
def swap(old, new):
    p = find(old); T = text(p); assert T.count(old) == 1, old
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

swap('12 отстапувања, од кои 4 затворени', '4 отстапувања од 20.10.2026 наваму (едно пријавено како DE-26/09, останатите се доставуваат до QA) и 2 резултати надвор од спецификација (OOS)')
p = swap('Од 12 отстапувања, 6 се затворени, а повеќето од останатите се затвораат со проектите за 2027. ', 'Прегледот ги опфаќа отстапувањата од 20.10.2026 наваму, датумот на пријава на DE-26/09. Резултатите надвор од спецификација (OOS) се водат одделно, според QCSOP 019. ')
swap('бунарската вода е единственото отворено отстапување со ризик за производството', 'бунарската вода е отворен OOS резултат со ризик за производството')
after(p, [
 'Отстапувања од 20.10.2026 наваму:',
 '1. DE-26/09 (пријавено 20.10.2026, критично, отворено): дефект на комората за стабилност PP/QC/013; на 19.10.2026 влажноста падна од 75 % на 44 % RH. Чека поправка и реквалификација.',
 '2. 28.10.2026: губиток при сушење 12,41 % кај 1 од 14 примероци од Транша 3 (интерна контролна проверка, ориентационо мерење). Серијата е повторно испитана и одговара. Пријавата се доставува до QA.',
 '3. 30.10.2026: неуспешна HPLC анализа поради температурни осцилации во лабораторијата. Причината е утврдена; CAPA: стабилна температура и валидација на методот (2027). Пријавата се доставува до QA.',
 '4. 26–27.11.2026: дефект на комората за стабилност PP/QC/012; влажноста падна на 44 % RH без враќање. Отворено; се доставува до QA како дополнување на DE-26/09.',
 'Резултати надвор од спецификација (OOS), надворешни лаборатории (QCSOP 019-A02):',
 '1. PP-OOx-2026-001: FB032601 (P060452), страни материи 0,08 % со присуство на семе, „Не одговара“ (CNP ППК26127, 21.07.2026). Отворено; истрагата е во тек.',
 '2. PP-OOx-2026-002: бунарска вода BW-T162-002, мострирана на 21.07.2026 (GenLight 700094-25/2026, 27.07.2026), не ја исполнува QCSPW 001 за вкупен број микроорганизми на 22 °C и 36 °C, колиформни бактерии, P. aeruginosa и pH. Отворено; се чека одлука за третман и повторно мострирање.'])
swap('отстапувањето е отворено, третман во разгледување', 'отворен OOS (PP-OOx-2026-002), третман во разгледување')
swap('Отстапувањето со прецизната вага е затворено, резултатите се ориентациони', 'Резултатите добиени со прецизната вага се ориентациони')
swap('отстапувањето (несообразност со QCSPW 001, 21.07) е отворено', 'OOS резултатот (несообразност со QCSPW 001, 21.07; PP-OOx-2026-002) е отворен')
with zipfile.ZipFile(sys.argv[2], 'w', zipfile.ZIP_DEFLATED) as o:
    for i in z.infolist():
        o.writestr(i, etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True) if i.filename == 'word/document.xml' else z.read(i.filename))
print('ins', len(root.findall('.//'+W+'ins')), 'del', len(root.findall('.//'+W+'del')))
