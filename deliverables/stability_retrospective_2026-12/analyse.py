"""Retrospective stability evaluation of all batches. Reads dataset_long.json, writes results.json and figures/."""
import json, collections, datetime as dt, math, pathlib, re
import numpy as np, openpyxl
from scipy import stats, optimize
import statsmodels.api as sm
import statsmodels.formula.api as smf
import pandas as pd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
H = pathlib.Path(__file__).parent; (H/'figures').mkdir(exist_ok=True)
R = json.load(open(H/'dataset_long.json'))
D = dt.date.fromisoformat
MED_LAG = 11  # days, median certificate date minus date received (153 cannabinoid certificates)
MISPRINT = set()
for r in R:
    rc = D(r['received']) if r['received'] else None; cd_ = D(r['cert_date'])
    if rc and not (0 <= (cd_ - rc).days <= 60):
        # the certificate prints a receipt date in the wrong year (IPH 2-0005-26 ... 10-0013-26: "12.01.2025" on certificates of 20.01.2026,
        # request of 08.01.2026; seen on the scan of 3/0006/26 on 02.12.2026) - the year is corrected for the time calculation only
        fix = rc.replace(year=rc.year + 1); rc = fix if 0 <= (cd_ - fix).days <= 60 else None
        MISPRINT.add((r['lot'], r['code'], r['received']))
    r['sampled'] = rc if rc else cd_ - dt.timedelta(days=MED_LAG)
    r['labm'] = ('CNP-' + r['method']) if r['lab']=='CNP' else r['lab']
ref0 = {}
for r in R:
    if r['cond'] != 'warehouse' or r['starred']: continue
    c = [r['sampled']] + ([D(r['packaged'])] if r['packaged'] else [])
    ref0[r['lot']] = min([ref0[r['lot']]] + c) if r['lot'] in ref0 else min(c)
for r in R:
    # lot age: from the lot's first sampling or its packaging, whichever is earlier
    r['age'] = (r['sampled'] - ref0[r['lot']]).days/30.4375 if r['lot'] in ref0 else None
W = [r for r in R if r['cond']=='warehouse' and not r['starred']]
res = {'receipt_date_misprints': sorted(MISPRINT), 'n_results_all': len(R), 'n_results': len(R), 'n_batches': len({r['lot'] for r in R}), 'n_certs': len({r['code'] for r in R}),
       'n_strains': len({r['strain'] for r in R}), 'strains': sorted({r['strain'] for r in R})}
mo = lambda a, b: (b - a).days/30.4375
# ---------------------------------------------------------------- A. Total THC
thc = collections.defaultdict(list)
for r in W:
    if r['par']=='thc': thc[r['lot']].append(r)
rows = []
for b, v in thc.items():
    v.sort(key=lambda r: r['sampled'])
    for r in v:
        rows.append(dict(batch=b, strain=r['strain'], labm=r['labm'], t=mo(v[0]['sampled'], r['sampled']), y=r['value'], lny=math.log(r['value']),
                         code=r['code'], first=v[0]['value'], n=len(v), age=r['age']))
T = pd.DataFrame(rows); T2 = T[T.n >= 2].copy()
res['thc'] = {'batches_all': int(T.batch.nunique()), 'batches_repeat': int(T2.batch.nunique()), 'results_repeat': int(len(T2)),
              'span_months': [float(T2.t[T2.t>0].min()), float(T2.t.max())], 'labm_counts': T2.labm.value_counts().to_dict()}
# within-batch (fixed-effects) model: ln y = batch + laboratory/method + k*t
fe = smf.ols('lny ~ C(batch) + C(labm, Treatment("FHM")) + t', T2).fit()
k, se = fe.params['t'], fe.bse['t']; df = fe.df_resid
ci = fe.conf_int().loc['t']; lo1 = k - stats.t.ppf(.95, df)*se
def ret(kk, t): return 100*math.exp(kk*t)
res['thc']['fe'] = dict(k_pct_month=100*k, se=100*se, ci95=[100*ci[0], 100*ci[1]], lower_one_sided=100*lo1, p=float(fe.pvalues['t']), df=int(df),
    resid_rsd_pct=100*math.sqrt(fe.mse_resid),
    lab_offsets_pct={n.split('[T.')[1].rstrip(']'): [100*(math.exp(fe.params[n])-1), float(fe.pvalues[n])] for n in fe.params.index if n.startswith('C(labm')},
    retention={str(m): [ret(k, m), ret(lo1, m), ret(ci[0], m), ret(ci[1], m)] for m in (6, 12, 18, 24)})
# months at which the one-sided lower bound of mean retention reaches 90 % (if the bound is a decline)
res['thc']['fe']['months_to_90_lower'] = math.log(0.9)/lo1 if lo1 < 0 else None
# sensitivity 1: robust (Huber) on the same model
X = pd.get_dummies(T2[['batch','labm']], drop_first=True).astype(float); X['t'] = T2.t.values; X = sm.add_constant(X)
rl = sm.RLM(T2.lny.values, X, M=sm.robust.norms.HuberT()).fit()
res['thc']['robust'] = dict(k_pct_month=100*rl.params['t'], ci95=[100*(rl.params['t']-1.96*rl.bse['t']), 100*(rl.params['t']+1.96*rl.bse['t'])])
# sensitivity 2: one pair per batch, first -> last, by laboratory pair
P = []
for b, g in T2.groupby('batch'):
    g = g.sort_values('t'); a, z = g.iloc[0], g.iloc[-1]
    P.append(dict(batch=b, strain=a.strain, pair=f'{a.labm}>{z.labm}', t=z.t, lr=z.lny - a.lny, y0=a.y, y1=z.y))
P = pd.DataFrame(P); res['thc']['pairs'] = {}
for pr, g in P.groupby('pair'):
    d_ = dict(n=int(len(g)), t_range=[float(g.t.min()), float(g.t.max())], mean_ratio_pct=100*math.exp(g.lr.mean()), sd_pct=100*g.lr.std() if len(g)>1 else None,
              within_90_110=int(((g.lr > math.log(.9)) & (g.lr < math.log(1.1))).sum()))
    if len(g) >= 8:
        o = stats.linregress(g.t, g.lr); ts = stats.theilslopes(g.lr, g.t)
        d_.update(slope_pct_month=100*o.slope, slope_ci=[100*(o.slope - stats.t.ppf(.975, len(g)-2)*o.stderr), 100*(o.slope + stats.t.ppf(.975, len(g)-2)*o.stderr)],
                  p=float(o.pvalue), intercept_pct=100*(math.exp(o.intercept)-1), theil_sen_pct_month=100*ts[0], theil_ci=[100*ts[2], 100*ts[3]])
    res['thc']['pairs'][pr] = d_
# sensitivity 3: does the slope differ for high-potency lots? (interaction)
T2['hi'] = (T2['first'] >= 18).astype(int)
fi = smf.ols('lny ~ C(batch) + C(labm, Treatment("FHM")) + t + t:hi', T2).fit()
res['thc']['interaction_hi_potency'] = dict(extra_slope_pct_month=100*fi.params['t:hi'], p=float(fi.pvalues['t:hi']))
# sampling + analytical variability from same-laboratory repeats within 60 days
dup = [(g.iloc[i], g.iloc[j]) for b, g in T2.groupby('batch') for i in range(len(g)) for j in range(i+1, len(g))
       if g.iloc[i].labm == g.iloc[j].labm and abs(g.iloc[i].t - g.iloc[j].t) <= 2]
dd = [abs(a.lny - b.lny)/math.sqrt(2) for a, b in dup]
res['thc']['short_interval_repeats'] = dict(n=len(dup), rsd_pct=100*math.sqrt(np.mean(np.square(dd))) if dd else None,
    list=[[a.batch, a.code, a.y, b.code, b.y, round(abs(a.t-b.t),1)] for a, b in dup])
fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=200)
col = {'CNP-DAB>FHM':'#1f6f8b', 'FHM>FHM':'#c0392b', 'CNP-PhEur>FHM':'#27ae60'}
for pr, g in P.groupby('pair'):
    ax.scatter(g.t, 100*np.exp(g.lr), s=22, label=f'{pr} (n={len(g)})', color=col.get(pr, '#7f8c8d'), alpha=.85, edgecolor='white', linewidth=.4)
tt = np.linspace(0, 19, 50)
ax.plot(tt, 100*np.exp(k*tt), 'k-', lw=1.2, label=f'within-batch slope {100*k:+.2f} %/month'); ax.plot(tt, 100*np.exp(lo1*tt), 'k--', lw=.9, label='lower one-sided 95 % bound')
ax.axhline(90, color='#999', lw=.7, ls=':'); ax.axhline(110, color='#999', lw=.7, ls=':'); ax.axhline(100, color='#999', lw=.5)
ax.set_xlabel('Months between the two samplings'); ax.set_ylabel('Total THC, later result as % of first'); ax.legend(fontsize=6.5, frameon=False, ncol=2); ax.set_ylim(70, 135)
fig.tight_layout(); fig.savefig(H/'figures/fig1_thc.png'); plt.close(fig)
# ---------------------------------------------------------------- B. CBN (left-censored)
CBNL = [r for r in W if r['par']=='cbn' and r['age'] is not None]
LOQ = {'FHM': 0.20}  # working LOQ: lowest quantified Farmahem value is 0.20 %; the same laboratory prints CBD "< LOQ (<0.20)"
cb = pd.DataFrame([dict(batch=r['lot'], strain=r['strain'], age=r['age'], labm=r['labm'], v=r['value'], cens=r['cens']!='' , loq=LOQ.get(r['labm'], 0.01), code=r['code']) for r in CBNL])
cb['obs'] = np.where(cb.cens, cb.loq, cb.v)
def nll(p):
    a, b, ls = p; s = math.exp(ls); mu = a + b*cb.age.values
    return -(np.where(cb.cens, stats.norm.logcdf((cb.obs.values - mu)/s), stats.norm.logpdf((cb.obs.values - mu)/s) - ls)).sum()
o = optimize.minimize(nll, [0.02, 0.01, math.log(0.08)], method='Nelder-Mead', options=dict(xatol=1e-8, fatol=1e-10, maxiter=20000))
a_, b_, s_ = o.x[0], o.x[1], math.exp(o.x[2])
# profile-likelihood 95 % upper bound of the slope
def prof(bfix):
    return optimize.minimize(lambda q: nll([q[0], bfix, q[1]]), [a_, o.x[2]], method='Nelder-Mead').fun
ub = optimize.brentq(lambda bb: prof(bb) - o.fun - stats.chi2.ppf(.90, 1)/2, b_, b_ + 0.2)
fw = cb[cb.labm=='FHM']; bands = [(0, 6), (6, 12), (12, 15), (15, 30)]
res['cbn'] = dict(n=int(len(cb)), batches=int(cb.batch.nunique()), age_range=[float(cb.age.min()), float(cb.age.max())], max=float(cb.v.max()),
    above_limit=int((cb.v >= 1.0).sum()), cp_upper95=1 - 0.05**(1/cb.batch.nunique()),
    tobit=dict(intercept=a_, rate_per_month=b_, rate_upper95=ub, sd=s_, mean_at={str(m): a_ + b_*m for m in (12, 18, 24)},
               upper_at={str(m): a_ + ub*m + stats.norm.ppf(.95)*s_ for m in (12, 18, 24)}, months_to_limit_upper=(1.0 - a_ - stats.norm.ppf(.95)*s_)/ub),
    bands=[dict(band=f'{lo}–{hi}', n=int(((fw.age>=lo)&(fw.age<hi)).sum()), quantified=int(((fw.age>=lo)&(fw.age<hi)&~fw.cens).sum()),
                max=float(fw.v[(fw.age>=lo)&(fw.age<hi)].max()) if ((fw.age>=lo)&(fw.age<hi)).any() else None) for lo, hi in bands])
lg = sm.Logit((~fw.cens).astype(int), sm.add_constant(fw.age)).fit(disp=0)
res['cbn']['logit_quantifiable'] = dict(n=int(len(fw)), slope=float(lg.params['age']), p=float(lg.pvalues['age']), age50=float(-lg.params['const']/lg.params['age']))
fig, ax = plt.subplots(figsize=(7.2, 3.8), dpi=200)
q = cb[~cb.cens]; c_ = cb[cb.cens & (cb.labm=='FHM')]
ax.scatter(q.age, q.v, s=20, color='#1f6f8b', label='quantified', edgecolor='white', linewidth=.4)
ax.scatter(c_.age, c_.obs, s=26, marker='v', facecolors='none', edgecolors='#c0392b', label='< LOQ (Farmahem, plotted at 0.20 %)')
tt = np.linspace(0, 20, 50); ax.plot(tt, a_ + b_*tt, 'k-', lw=1.1, label=f'censored regression, {b_:.4f} %/month'); ax.plot(tt, a_ + ub*tt + 1.645*s_, 'k--', lw=.9, label='upper 95 % bound for a single result')
ax.axhline(1.0, color='#c0392b', lw=.8, ls=':'); ax.text(0.3, 1.02, 'acceptance criterion 1.0 %', fontsize=6.5, color='#c0392b')
ax.set_xlabel('Batch age from packaging (months)'); ax.set_ylabel('CBN (% m/m)'); ax.set_ylim(-0.02, 1.12); ax.legend(fontsize=6.5, frameon=False)
fig.tight_layout(); fig.savefig(H/'figures/fig2_cbn.png'); plt.close(fig)
# ---------------------------------------------------------------- C. loss on drying
def pairs(par, same_lab=False):
    by = collections.defaultdict(list)
    for r in W:
        if r['par']==par and r['value'] is not None: by[r['lot']].append(r)
    out = []
    for b, v in by.items():
        v.sort(key=lambda r: r['sampled'])
        if len(v) >= 2 and mo(v[0]['sampled'], v[-1]['sampled']) >= 1 and (not same_lab or v[0]['lab']==v[-1]['lab']):
            out.append((b, v[0], v[-1], mo(v[0]['sampled'], v[-1]['sampled'])))
    return out
L = [r for r in W if r['par']=='lod']; lv = np.array([r['value'] for r in L]); lp = pairs('lod')
res['lod'] = dict(n=len(L), batches=len({r['lot'] for r in L}), min=float(lv.min()), max=float(lv.max()), mean=float(lv.mean()), sd=float(lv.std(ddof=1)), above_12=int((lv > 12).sum()),
    pairs=[[b, a['value'], a['labm'], z['value'], z['labm'], round(t, 1)] for b, a, z, t in lp],
    pair_mean_change=float(np.mean([z['value']-a['value'] for b, a, z, t in lp])) if lp else None,
    pair_p=float(stats.wilcoxon([z['value']-a['value'] for b, a, z, t in lp]).pvalue) if len(lp) >= 6 else None)
La = [r for r in L if r['age'] is not None]
o = stats.linregress([r['age'] for r in La], [r['value'] for r in La]); res['lod']['cross_sectional_slope'] = dict(n=len(La), slope=o.slope, p=float(o.pvalue))
# ---------------------------------------------------------------- D. microbiology (same laboratory at release and retest)
res['micro'] = {}
LIM = {'tamc': 1e5, 'tymc': 1e4, 'btgn': 1e4}; MAXC = {'tamc': 5e5, 'tymc': 5e4, 'btgn': 5e4}
for par in ('tamc', 'tymc', 'btgn'):
    allv = [r for r in W if r['par']==par]; pp = pairs(par)
    val = lambda r: max(r['value'], 5.0) if r['cens'] != '<' else max(r['value']/2, 5.0)
    dl = np.array([math.log10(val(z)) - math.log10(val(a)) for b, a, z, t in pp]); tm = np.array([t for *_, t in pp])
    d_ = dict(n_results=len(allv), n_batches=len({r['lot'] for r in allv}), above_limit_all=int(sum(r['value'] > LIM[par] and r['cens']=='' for r in allv)),
              above_limit_list=[[r['lot'], r['code'], r['raw']] for r in allv if r['value'] > LIM[par] and r['cens']==''], above_max_count=int(sum(r['value'] > MAXC[par] and r['cens']=='' for r in allv)), max_all=float(max(r['value'] for r in allv)),
              pairs=len(pp), t_range=[float(tm.min()), float(tm.max())], fell=int((dl < 0).sum()), same=int((dl == 0).sum()), rose=int((dl > 0).sum()),
              median_log_change=float(np.median(dl)), wilcoxon_p=float(stats.wilcoxon(dl[dl != 0]).pvalue),
              retest_above_limit=int(sum(z['value'] > LIM[par] and z['cens']=='' for b, a, z, t in pp)), retest_max=float(max(z['value'] for b, a, z, t in pp)),
              cp_upper95=1 - 0.05**(1/len(pp)), spearman_change_vs_time=[float(x) for x in stats.spearmanr(tm, dl)])
    res['micro'][par] = d_
    if par == 'tamc':
        fig, ax = plt.subplots(figsize=(7.2, 3.6), dpi=200)
        for b, a, z, t in pp: ax.plot([0, t], [val(a), val(z)], '-', color='#1f6f8b', alpha=.45, lw=.9); ax.scatter([0, t], [val(a), val(z)], s=9, color='#1f6f8b')
        ax.set_yscale('log'); ax.axhline(1e5, color='#c0392b', lw=.8, ls=':'); ax.text(0.2, 1.25e5, 'acceptance criterion 10⁵ CFU/g', fontsize=6.5, color='#c0392b')
        ax.set_xlabel('Months between release and retest sampling'); ax.set_ylabel('TAMC (CFU/g); < 10 plotted as 5'); ax.set_ylim(3, 4e5)
        fig.tight_layout(); fig.savefig(H/'figures/fig3_tamc.png'); plt.close(fig)
for par in ('salm', 'ecoli'):
    v = [r for r in W if r['par']==par]; res['micro'][par] = dict(n=len(v), absent=sum(r['cens']=='absent' for r in v), batches=len({r['lot'] for r in v}))
# ---------------------------------------------------------------- E. mycotoxins
res['myco'] = {}
for par, lim in (('afb1', 2), ('afla', 4), ('ota', 20)):
    v = [r for r in W if r['par']==par]; q = [r for r in v if r['cens']=='' and r['value'] > 0]
    res['myco'][par] = dict(n=len(v), batches=len({r['lot'] for r in v}), quantified=[[r['lot'], r['code'], r['value'], round(r['age'], 1) if r['age'] is not None else None] for r in q],
                            above_limit=sum(r['value'] > lim for r in q))
# ---------------------------------------------------------------- F. chamber study, from the SS eCoA database certificates only
# T0 of a lot = its last release certificate by the same laboratory (CNP) before the stability certificates; time = nominal month of the SS file name
S = {}
for lot in ('P050022', 'P050072', 'P050202'):
    rel = sorted([r for r in R if r['lot']==lot and r['cond']=='warehouse' and r['lab']=='CNP'], key=lambda r: r['cert_date'])
    t0c = rel[-1]['code']
    def val(code, par):
        v = [r for r in R if r['lot']==lot and r['code']==code and r['par']==par]
        return (v[0]['value'] if v else None)
    pts = [(0, t0c, '25')] + sorted({(r['ss_month'], r['code'], r['cond'][8:10]) for r in R if r['lot']==lot and r['cond']!='warehouse'})
    S[lot] = dict(t0_code=t0c, lt=[dict(t=t, code=c, thc=val(c,'thc'), cbn=val(c,'cbn'), lod=val(c,'lod')) for t, c, k in pts if k=='25'],
                  acc=[dict(t=t, code=c, thc=val(c,'thc'), cbn=val(c,'cbn'), lod=val(c,'lod')) for t, c, k in pts if k=='40'])
F = pd.DataFrame([dict(batch=b, t=p['t'], y=p['thc'], pct=100*p['thc']/s['lt'][0]['thc'], cbn=p['cbn'] or 0.0) for b, s in S.items() for p in s['lt']])
m_full = smf.ols('pct ~ C(batch) + C(batch):t - 1', F).fit(); m_cs = smf.ols('pct ~ C(batch) + t - 1', F).fit(); m_cl = smf.ols('pct ~ t', F).fit()
dfF, dfC = int(m_full.df_resid), int(m_cs.df_resid)
Fs = ((m_cs.ssr - m_full.ssr)/2)/(m_full.ssr/dfF); Fi = ((m_cl.ssr - m_cs.ssr)/2)/(m_cs.ssr/dfC)
res['ich'] = dict(points=int(len(F)), lots={b: dict(t0_code=s['t0_code'], lt=s['lt'], acc=s['acc']) for b, s in S.items()},
    F_slopes=Fs, p_slopes=float(1-stats.f.cdf(Fs, 2, dfF)), df_slopes=[2, dfF], F_intercepts=Fi, p_intercepts=float(1-stats.f.cdf(Fi, 2, dfC)), df_intercepts=[2, dfC],
    common_slope=m_cs.params['t'], slope_ci=[float(x) for x in m_cs.conf_int().loc['t']], slope_p=float(m_cs.pvalues['t']), resid_sd=math.sqrt(m_cs.mse_resid), df=dfC,
    covered_all=min(max(p['t'] for p in s['lt']) for s in S.values()), covered_max=max(max(p['t'] for p in s['lt']) for s in S.values()))
# 95 % limits of the mean at the last month covered by all three lots, common slope, separate intercepts
T_ = res['ich']['covered_all']; lim = {}
for b in S:
    pr_ = m_cs.get_prediction(pd.DataFrame(dict(batch=[b], t=[T_]))); mean = float(pr_.predicted_mean[0]); se = float(pr_.se_mean[0])
    lim[b] = dict(pred=mean, lower1=mean - stats.t.ppf(.95, dfC)*se, two=[mean - stats.t.ppf(.975, dfC)*se, mean + stats.t.ppf(.975, dfC)*se],
                  observed=[round(100*p['thc']/S[b]['lt'][0]['thc'], 1) for p in S[b]['lt']])
res['ich']['limits_at_covered'] = lim
res['ich']['cbn_rate'] = {b: float(np.polyfit([p['t'] for p in s['lt']], [p['cbn'] or 0.0 for p in s['lt']], 1)[0]) for b, s in S.items()}
res['ich']['cbn_max_lt'] = max((p['cbn'] or 0) for s in S.values() for p in s['lt'])
res['ich']['lod_range_lt'] = [min(p['lod'] for s in S.values() for p in s['lt'] if p['lod']), max(p['lod'] for s in S.values() for p in s['lt'] if p['lod'])]
res['ich']['acc'] = {b: [dict(t=p['t'], thc=p['thc'], thc_loss_pct=100*(1 - p['thc']/s['lt'][0]['thc']), cbn=p['cbn'], lod=p['lod'], thc_lost_per_cbn=(s['lt'][0]['thc'] - p['thc'])/p['cbn']) for p in s['acc']] for b, s in S.items()}
fig, axs = plt.subplots(1, 2, figsize=(8.4, 3.1), dpi=200)
for b, s in S.items():
    axs[0].plot([p['t'] for p in s['lt']], [100*p['thc']/s['lt'][0]['thc'] for p in s['lt']], 'o-', ms=3, lw=1, label=b); axs[1].plot([p['t'] for p in s['lt']], [p['cbn'] or 0 for p in s['lt']], 'o-', ms=3, lw=1)
axs[0].axhline(90, color='#999', ls=':', lw=.7); axs[0].axhline(110, color='#999', ls=':', lw=.7); axs[0].set_ylabel('Total THC (% of T0)'); axs[0].legend(fontsize=6, frameon=False); axs[0].set_ylim(85, 115)
axs[1].axhline(1.0, color='#c0392b', ls=':', lw=.7); axs[1].set_ylabel('CBN (% m/m)')
for a_ in axs: a_.set_xlabel('Months at 25 °C / 60 % RH (nominal)'); a_.tick_params(labelsize=7); a_.set_xlim(-0.5, 12.5)
fig.tight_layout(); fig.savefig(H/'figures/fig4_ich.png'); plt.close(fig)
# ---------------------------------------------------------------- G. end-point evaluation: last result of each lot against the specification
SPEC = {'cbn': 1.0, 'cbd': 1.0, 'lod': 12.0, 'tamc': 1e5, 'tymc': 1e4, 'btgn': 1e4, 'afb1': 2.0, 'afla': 4.0, 'ota': 20.0}
ep = collections.defaultdict(dict)
for r in W:
    if r['age'] is None or r['age'] < 6: continue
    if r['par'] in SPEC: ok = not (r['value'] > SPEC[r['par']] and r['cens'] in ('', 'range'))
    elif r['par'] in ('salm', 'ecoli'): ok = r['cens'] == 'absent'
    else: continue
    e = ep[r['lot']].setdefault(r['par'], dict(age=r['age'], ok=ok, raw=r['raw'], code=r['code']))
    if r['age'] > e['age']: e.update(age=r['age'], ok=ok, raw=r['raw'], code=r['code'])
res['endpoint'] = {}
for lim in (6, 9, 12, 15, 18):
    lots = {l: {p: e for p, e in d_.items() if e['age'] >= lim} for l, d_ in ep.items()}; lots = {l: d_ for l, d_ in lots.items() if d_}
    fails = [[l, p, e['raw'], e['code'], round(e['age'], 1)] for l, d_ in lots.items() for p, e in d_.items() if not e['ok']]
    res['endpoint'][str(lim)] = dict(lots=len(lots), strains=len({r['strain'] for r in W if r['lot'] in lots}), lots_all_within=len(lots) - len({f[0] for f in fails}), failures=fails,
        with_cannabinoids=sum('cbn' in d_ for d_ in lots.values()), with_micro=sum('tamc' in d_ for d_ in lots.values()), with_myco=sum(('afla' in d_ or 'ota' in d_) for d_ in lots.values()), with_lod=sum('lod' in d_ for d_ in lots.values()),
        thc_pairs=[[r_.batch, round(r_.t, 1), round(100*math.exp(r_.lr), 1), r_.pair] for r_ in P.itertuples() if r_.t >= lim])
res['endpoint_list'] = sorted([[l, max(e['age'] for e in d_.values()), sorted(d_)] for l, d_ in ep.items() if max(e['age'] for e in d_.values()) >= 12], key=lambda x: -x[1])
# ---------------------------------------------------------------- H. Total THC against the release acceptance criterion (EMA/HMPC/201116/2005 Rev. 3, section 8.2)
wb = openpyxl.load_workbook(H/'../qc_gap_analysis/tracker/CoQ_Analysis_Master_v57.xlsx', read_only=True, data_only=True)
# release acceptance criterion of a lot = the potency grade window of its initial certificate of quality (v57, sheet CoQ Register)
win = {}
for r_ in wb['CoQ Register'].iter_rows(min_row=2, values_only=True):
    if r_[10] and 'initial' in str(r_[10]) and r_[24]:
        m_ = re.findall(r'([0-9]+\.[0-9]+)', str(r_[24]))
        if len(m_) >= 2:
            for k_ in (r_[12], r_[11]):
                if k_: win.setdefault(str(k_).strip(), (float(m_[0]), float(m_[1])))
TW = []
for r_ in P.itertuples():
    w_ = win.get(r_.batch)
    if w_: TW.append(dict(lot=r_.batch, pair=r_.pair, t=r_.t, y0=r_.y0, y1=r_.y1, ratio=100*math.exp(r_.lr), lo=w_[0], hi=w_[1], inside=w_[0] <= r_.y1 <= w_[1], below=r_.y1 < w_[0], above=r_.y1 > w_[1]))
def tw(sel): return dict(n=len(sel), inside=sum(x['inside'] for x in sel), below=sum(x['below'] for x in sel), above=sum(x['above'] for x in sel),
                         ca=sum(80 <= x['ratio'] <= 120 for x in sel), pm5=sum(95 <= x['ratio'] <= 105 for x in sel), pm10=sum(90 <= x['ratio'] <= 110 for x in sel))
res['thc_window'] = dict(all=tw(TW), m6=tw([x for x in TW if x['t'] >= 6]), m12=tw([x for x in TW if x['t'] >= 12]), same_lab=tw([x for x in TW if x['pair'] == 'FHM>FHM']),
    list12=sorted([[x['lot'], round(x['y0'], 2), round(x['y1'], 2), f"{x['lo']:.2f}–{x['hi']:.2f}", round(x['t'], 1), round(x['ratio'], 1), 'within' if x['inside'] else 'above' if x['above'] else 'below'] for x in TW if x['t'] >= 12], key=lambda z: z[0]),
    below_all=[[x['lot'], round(x['y0'], 2), round(x['y1'], 2), f"{x['lo']:.2f}–{x['hi']:.2f}", round(x['t'], 1), x['pair']] for x in TW if x['below']])
ch = {}
for b_, s_ in S.items():
    w_ = win.get(b_); ch[b_] = dict(window=f"{w_[0]:.2f}–{w_[1]:.2f}", lt=[[p_['t'], p_['thc'], w_[0] <= p_['thc'] <= w_[1]] for p_ in s_['lt']])
res['thc_window']['chamber'] = ch
# ---------------------------------------------------------------- annex tables
res['annex_thc'] = [[r.batch, r.strain, r.pair, round(r.y0, 2), round(r.y1, 2), round(r.t, 1), round(100*math.exp(r.lr), 1)] for r in P.sort_values(['pair', 't']).itertuples()]
res['annex_cbn'] = [[r.batch, r.strain, round(r.age, 1), r.labm, ('< LOQ' if r.cens else f'{r.v:.2f}'), r.code] for r in cb.sort_values('age').itertuples()]
res['coverage'] = {p: dict(results=sum(r['par']==p for r in W), batches=len({r['lot'] for r in W if r['par']==p})) for p in ('thc','cbd','cbn','lod','tamc','tymc','btgn','salm','ecoli','afb1','afla','ota')}
ages = [r['age'] for r in W if r['age'] is not None]; res['age_range_all'] = [min(ages), max(ages)]
json.dump(res, open(H/'results.json', 'w'), ensure_ascii=False, indent=1, default=float)
print(json.dumps({k: v for k, v in res.items() if not k.startswith('annex')}, ensure_ascii=False, indent=1, default=float))
