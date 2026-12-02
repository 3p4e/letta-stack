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
CH25 = {'ППК26032','ППК26034','ППК26036','ППК26057','ППК26059','ППК26060'}
CH40 = {'ППК26033','ППК26035','ППК26037','ППК26058'}
wb = openpyxl.load_workbook(H/'../qc_gap_analysis/tracker/CoQ_Analysis_Master_v57.xlsx', read_only=True, data_only=True)
DAB = {r[11] for r in wb['CoQ Compilation (long)'].iter_rows(min_row=2, values_only=True) if r[6]=='4' and 'DAB' in (r[8] or '')}
DAB = {c.replace('/','-') for c in DAB}
def cnp_dab(code):
    m = re.match(r'ППК(\d+)', code); return bool(m) and int(m.group(1)) <= 26069
for r in R:
    r['sampled'] = D(r['received']) if r['received'] else D(r['cert_date']) - dt.timedelta(days=MED_LAG)
    r['cond'] = 'chamber25' if r['code'] in CH25 else 'chamber40' if r['code'] in CH40 else 'warehouse'
    r['labm'] = ('CNP-DAB' if cnp_dab(r['code']) else 'CNP-PhEur') if r['lab']=='CNP' else 'FHM' if r['lab']=='FHM' else r['lab']
ref0 = {}
for r in R:
    if r['cond'] != 'warehouse' or r['starred']: continue
    c = [r['sampled']] + ([D(r['packaged'])] if r['packaged'] else [])
    ref0[r['lot']] = min([ref0[r['lot']]] + c) if r['lot'] in ref0 else min(c)
for r in R:
    # lot age: from the lot's first sampling or its packaging, whichever is earlier
    r['age'] = (r['sampled'] - ref0[r['lot']]).days/30.4375 if r['lot'] in ref0 else None
W = [r for r in R if r['cond']=='warehouse' and not r['starred']]
res = {'n_results': len(R), 'n_batches': len({r['lot'] for r in R}), 'n_certs': len({r['code'] for r in R}),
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
# ---------------------------------------------------------------- F. formal ICH study (values of SSR 1, revision 09 of 30.11.2026)
S = {'P050022': dict(t=[0, 3.00, 7.06, 8.94, 12.00], thc=[23.19, 21.01, 21.31, 23.08, 22.59], d9=[0.92, 5.13, 12.23, 11.49, 15.18], thca=[25.39, 18.10, 10.34, 13.22, 8.46], cbn=[0, 0.08, 0.23, 0.30, 0.35], lod=[6.51, 6.11, 6.32, 6.62, 6.70]),
     'P050072': dict(t=[0, 3.00, 7.06, 8.94, 12.00], thc=[25.45, 23.60, 24.62, 25.98, 23.48], d9=[0.86, 5.23, 9.97, 15.14, 14.99], thca=[28.03, 20.94, 16.70, 12.36, 9.69], cbn=[0, 0.04, 0.05, 0.04, 0.66], lod=[6.58, 6.02, 5.92, 7.07, 6.71]),
     'P050202': dict(t=[0, 3.78, 5.65, 9.00, 12.00], thc=[22.89, 22.83, 24.51, 25.00, 24.91], d9=[0.69, 7.90, 13.49, 16.63, 19.30], thca=[25.32, 17.03, 12.57, 9.54, 6.39], cbn=[0.03, 0.05, 0.04, 0.07, 0.12], lod=[6.21, 5.83, 6.85, 6.53, 6.72])}
ACC = {'P050022': [(6, 13.16, 2.35)], 'P050072': [(6, 14.99, 2.15)], 'P050202': [(3, 18.62, 0.19), (6, 17.05, 2.05)]}
F = pd.DataFrame([dict(batch=b, t=t, y=y, pct=100*y/s['thc'][0], packaged=i > 0, thca=a, cbn=c) for b, s in S.items() for i, (t, y, a, c) in enumerate(zip(s['t'], s['thc'], s['thca'], s['cbn']))])
m_full = smf.ols('pct ~ C(batch) + C(batch):t - 1', F).fit(); m_cs = smf.ols('pct ~ C(batch) + t - 1', F).fit(); m_cl = smf.ols('pct ~ t', F).fit()
res['ich'] = dict(F_slopes=((m_cs.ssr - m_full.ssr)/2)/(m_full.ssr/9), F_intercepts=((m_cl.ssr - m_cs.ssr)/2)/(m_cs.ssr/11), common_slope=m_cs.params['t'], resid_sd=math.sqrt(m_cs.mse_resid))
# alternative: packaged samples only (3-12 months), absolute % m/m, common slope
Fp = F[F.packaged]; mp = smf.ols('y ~ C(batch) + t - 1', Fp).fit(); kp, sp = mp.params['t'], mp.bse['t']; dfp = mp.df_resid
res['ich']['packaged_only'] = dict(slope_abs_per_month=kp, ci95=[kp - stats.t.ppf(.975, dfp)*sp, kp + stats.t.ppf(.975, dfp)*sp], lower_one_sided=kp - stats.t.ppf(.95, dfp)*sp, p=float(mp.pvalues['t']),
    resid_sd=math.sqrt(mp.mse_resid), rsd_pct=100*math.sqrt(mp.mse_resid)/Fp.y.mean(), df=int(dfp),
    worst_case_loss_12m_pct=100*12*(kp - stats.t.ppf(.95, dfp)*sp)/Fp.y.mean())
res['ich']['thca_k'] = {b: -stats.linregress(s['t'], np.log(s['thca'])).slope for b, s in S.items()}
res['ich']['thca_halflife'] = {b: math.log(2)/v for b, v in res['ich']['thca_k'].items()}
res['ich']['cbn_rate'] = {b: stats.linregress(s['t'][:4] if b=='P050072' else s['t'], s['cbn'][:4] if b=='P050072' else s['cbn']).slope for b, s in S.items()}
res['ich']['acc'] = {b: [dict(t=t, thc_loss_pct=100*(1 - y/S[b]['thc'][0]), k_per_month=-math.log(y/S[b]['thc'][0])/t, cbn=c, thc_lost_per_cbn=(S[b]['thc'][0] - y)/c) for t, y, c in v] for b, v in ACC.items()}
k40 = np.mean([v[-1]['k_per_month'] for v in res['ich']['acc'].values()]); res['ich']['k40_mean'] = k40
res['ich']['p050072_12m_mass_balance'] = dict(thc_lost=25.45 - 23.48, cbn=0.66, ratio=(25.45 - 23.48)/0.66)
fig, axs = plt.subplots(1, 3, figsize=(9.6, 3.1), dpi=200)
for b, s in S.items():
    axs[0].plot(s['t'], [100*y/s['thc'][0] for y in s['thc']], 'o-', ms=3, lw=1, label=b); axs[1].plot(s['t'], s['cbn'], 'o-', ms=3, lw=1); axs[2].plot(s['t'], s['thca'], 'o-', ms=3, lw=1); axs[2].plot(s['t'], s['d9'], 's--', ms=3, lw=.8, color=axs[2].lines[-1].get_color())
axs[0].axhline(90, color='#999', ls=':', lw=.7); axs[0].axhline(110, color='#999', ls=':', lw=.7); axs[0].set_ylabel('Total THC (% of T0)'); axs[0].legend(fontsize=6, frameon=False)
axs[1].axhline(1.0, color='#c0392b', ls=':', lw=.7); axs[1].set_ylabel('CBN (% m/m)'); axs[2].set_ylabel('THCA (—) and Δ9-THC (- -), % m/m')
for a in axs: a.set_xlabel('Months at 25 °C / 60 % RH'); a.tick_params(labelsize=7)
fig.tight_layout(); fig.savefig(H/'figures/fig4_ich.png'); plt.close(fig)
# ---------------------------------------------------------------- annex tables
res['annex_thc'] = [[r.batch, r.strain, r.pair, round(r.y0, 2), round(r.y1, 2), round(r.t, 1), round(100*math.exp(r.lr), 1)] for r in P.sort_values(['pair', 't']).itertuples()]
res['annex_cbn'] = [[r.batch, r.strain, round(r.age, 1), r.labm, ('< LOQ' if r.cens else f'{r.v:.2f}'), r.code] for r in cb.sort_values('age').itertuples()]
res['coverage'] = {p: dict(results=sum(r['par']==p for r in W), batches=len({r['lot'] for r in W if r['par']==p})) for p in ('thc','cbd','cbn','lod','tamc','tymc','btgn','salm','ecoli','afb1','afla','ota')}
ages = [r['age'] for r in W if r['age'] is not None]; res['age_range_all'] = [min(ages), max(ages)]
json.dump(res, open(H/'results.json', 'w'), ensure_ascii=False, indent=1, default=float)
print(json.dumps({k: v for k, v in res.items() if not k.startswith('annex')}, ensure_ascii=False, indent=1, default=float))
