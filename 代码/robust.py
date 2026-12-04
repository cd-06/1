# -*- coding: utf-8 -*-
"""
稳健性检验：11 项规范检验
=========================================================
输出 robust.json，供报告表7 使用
"""
import pandas as pd, numpy as np, os, json, warnings
from linearmodels.panel import PanelOLS
import statsmodels.api as sm
warnings.filterwarnings('ignore')

OUT = r'C:/Users/12466/WorkBuddy/金融大数据/stock_connect'
CTRL = ['Size','ROA','Growth','Top1','Board','Indep','Dual','TobinQ','Cashflow','ListAge']

df = pd.read_pickle(os.path.join(OUT,'panel_final.pkl'))
for c in CTRL + ['Lev','ROA','RiskT','INST','AgC2','ATO','INV','FIXED','SOE','Size']:
    if c in df.columns: df[c] = pd.to_numeric(df[c], errors='coerce')
df['year'] = df['year'].astype(int)

# 2 位行业口径的相对杠杆（替代指标）
df['Lev2Gap'] = df['Lev'] - df.groupby(['industry','year'])['Lev'].transform('median')
df['Lev2Gap'] = df['Lev2Gap'].clip(df['Lev2Gap'].quantile(.01), df['Lev2Gap'].quantile(.99))
# 2 位行业代码
df['ind2'] = df['industry'].astype(str).str[:2]

def sample(df, mode='main'):
    M = df[(df.year>=2010)&(df.year<=2024)].copy()
    if mode == 'main':
        M = M[~((M['Treat']==1)&(M['被调入年份']==2023))]
    return M

def fit(d, dv, rhs, entity=True, time=True, cluster='entity', extra_absorb=None):
    d = d.dropna(subset=[dv]+[c for c in rhs if c in d.columns]).copy()
    d = d.set_index(['code','year'])
    kw = dict(entity_effects=entity, time_effects=time, drop_absorbed=True)
    m = PanelOLS(d[dv], d[rhs], **kw)
    if cluster == 'entity':
        r = m.fit(cov_type='clustered', cluster_entity=True)
    elif cluster == 'both':
        r = m.fit(cov_type='clustered', cluster_entity=True, cluster_time=True)
    else:
        r = m.fit(cov_type='robust')
    return r

def rec(r, key='TreatPost', note=''):
    if key not in r.params.index:
        return None
    b, se = r.params[key], r.std_errors[key]
    p = r.pvalues[key]
    return dict(coef=float(b), se=float(se), p=float(p), n=int(r.nobs),
                r2w=float(r.rsquared_within), note=note)

R = {}

# ---------- (1) 基准：主样本 ----------
M = sample(df,'main')
r = fit(M, 'LevGap', ['TreatPost']+CTRL)
R['基准（主样本）'] = rec(r, note='剔除 2023 批次，2010—2024')

# ---------- (2) 全样本 ----------
Mf = sample(df,'full')
r = fit(Mf, 'LevGap', ['TreatPost']+CTRL)
R['全样本（含2023批次）'] = rec(r, note='保留全部处理批次')

# ---------- (3) 替代被解释变量：2 位行业相对杠杆 ----------
r = fit(M, 'Lev2Gap', ['TreatPost']+CTRL)
R['替代被解释变量（2位行业去中位数）'] = rec(r, note='LevGap 改用 2 位行业年度中位数')

# ---------- (4) 替代被解释变量：原始资产负债率 ----------
r = fit(M, 'Lev', ['TreatPost']+CTRL)
R['替代被解释变量（原始资产负债率）'] = rec(r, note='Lev 水平值，未去行业中位数')

# ---------- (5) 剔除 2015 年股灾 ----------
M15 = M[M.year!=2015]
r = fit(M15, 'LevGap', ['TreatPost']+CTRL)
R['剔除 2015 年（股灾）'] = rec(r, note='规避股市异常波动干扰')

# ---------- (6) 剔除 2020—2022 疫情年份 ----------
Myq = M[~M.year.isin([2020,2021,2022])]
r = fit(Myq, 'LevGap', ['TreatPost']+CTRL)
R['剔除 2020—2022 年（疫情）'] = rec(r, note='规避疫情冲击')

# ---------- (7) 行业×年份固定效应 ----------
# 手工吸收 ind2×year：先对每个 ind2-year 组去均值
d = M.dropna(subset=['LevGap']+CTRL).copy()
d['iy'] = d['ind2'].astype(str)+'_'+d['year'].astype(str)
cols = ['LevGap','TreatPost']+CTRL
for c in cols:
    d[c+'_dm'] = d[c] - d.groupby('iy')[c].transform('mean')
dd = d.set_index(['code','year'])
r = PanelOLS(dd['LevGap_dm'], dd[[c+'_dm' for c in ['TreatPost']+CTRL]],
             entity_effects=True, time_effects=False, drop_absorbed=True).fit(
             cov_type='clustered', cluster_entity=True)
R['行业×年份固定效应'] = rec(r, key='TreatPost_dm', note='吸收行业—年份联合冲击')

# ---------- (8) 双向聚类（公司+年份） ----------
r = fit(M, 'LevGap', ['TreatPost']+CTRL, cluster='both')
R['双向聚类标准误'] = rec(r, note='公司、年份双向聚类')

# ---------- (9) 省级聚类 ----------
d = M.dropna(subset=['LevGap']+CTRL).set_index(['code','year'])
mv = PanelOLS(d['LevGap'], d[['TreatPost']+CTRL], entity_effects=True,
              time_effects=True, drop_absorbed=True)
r = mv.fit(cov_type='clustered', clusters=d['prov'].astype('category').cat.codes)
R['省级聚类标准误'] = rec(r, note='按注册省份聚类，33 类')

# ---------- (10) 剔除直辖市 ----------
pv = M['prov'].astype(str)
mask_z = pv.str.contains('北京')|pv.str.contains('上海')|pv.str.contains('天津')|pv.str.contains('重庆')
Mz = M[~mask_z]
r = fit(Mz, 'LevGap', ['TreatPost']+CTRL)
R['剔除直辖市样本'] = rec(r, note='剔除京津沪渝，规避特殊政策环境')

# ---------- (11) 仅保留制造业 ----------
Mm = M[M['ind1']=='C']
r = fit(Mm, 'LevGap', ['TreatPost']+CTRL)
R['仅制造业子样本'] = rec(r, note='同质行业，缓解行业构成变化')

# ---------- (12) 滞后一期处理变量 ----------
d = M.sort_values(['code','year']).copy()
d['TP_lag'] = d.groupby('code')['TreatPost'].shift(1)
r = fit(d, 'LevGap', ['TP_lag']+CTRL)
R['核心解释变量滞后一期'] = rec(r, key='TP_lag', note='缓解反向因果')

# ---------- (13) 缩尾 5%/95% ----------
d = M.copy()
lo, hi = d['LevGap'].quantile(.05), d['LevGap'].quantile(.95)
d['LevGap_w5'] = d['LevGap'].clip(lo, hi)
r = fit(d, 'LevGap_w5', ['TreatPost']+CTRL)
R['更严格缩尾（5%—95%）'] = rec(r, note='降低极端值影响')

# ---------- (14) 控制省份×年份趋势 ----------
d = M.dropna(subset=['LevGap']+CTRL).copy()
d['py'] = d['prov'].astype(str)+'_'+d['year'].astype(str)
for c in ['LevGap','TreatPost']+CTRL:
    d[c+'_dm'] = d[c] - d.groupby('py')[c].transform('mean')
dd = d.set_index(['code','year'])
r = PanelOLS(dd['LevGap_dm'], dd[[c+'_dm' for c in ['TreatPost']+CTRL]],
             entity_effects=True, time_effects=False, drop_absorbed=True).fit(
             cov_type='clustered', cluster_entity=True)
R['省份×年份固定效应'] = rec(r, key='TreatPost_dm', note='吸收地区—年份联合冲击')

# ---------- (15) 安慰剂：随机分配处理时点 ----------
# 正确做法：随机抽取与真实处理组同等数量的公司作为“伪处理组”，
# 并从真实获批年份分布中为其随机指定获批年份，构造随时间变化的伪处理变量。
rng = np.random.default_rng(2024)
d = M.dropna(subset=['LevGap']+CTRL).copy()
all_firms = np.asarray(sorted(d['code'].unique()))
real_firms = np.asarray(sorted(d.loc[d.Treat==1,'code'].unique()))
n_treat = len(real_firms)
real_years = d.loc[d.Treat==1,'被调入年份'].dropna().astype(int).values
base = R['基准（主样本）']['coef']

# 公司 -> 年份映射，构造伪 TreatPost
firm_year = {}
coefs = []
for it in range(120):
    pick = rng.choice(all_firms, size=n_treat, replace=False)
    gy = rng.choice(real_years, size=n_treat, replace=True)
    mp = dict(zip(pick.tolist(), gy.tolist()))
    d['g_fake'] = d['code'].map(mp)
    d['TP_fake'] = ((d['g_fake'].notna()) & (d['year'] >= d['g_fake'])).astype(float)
    try:
        rr = fit(d, 'LevGap', ['TP_fake']+CTRL)
        if 'TP_fake' in rr.params.index:
            coefs.append(float(rr.params['TP_fake']))
    except Exception:
        pass
coefs = np.array(coefs)
n_hit = int((np.abs(coefs) >= abs(base)).sum())
# 加一修正，避免 p 恰为 0
p_emp = (n_hit + 1) / (len(coefs) + 1)
R['安慰剂（随机处理时点）'] = dict(coef=float(coefs.mean()), se=float(coefs.std()),
                              p=float(p_emp), n=int(len(coefs)), r2w=np.nan, n_hit=n_hit,
                              note=f'{len(coefs)} 次随机分配中 {n_hit} 次达到真实效应幅度；均值 {coefs.mean():+.5f}，sd {coefs.std():.5f}')
print(f'安慰剂完成：{len(coefs)} 次，均值 {coefs.mean():+.5f}，{n_hit} 次达到真实幅度，p={p_emp:.4f}')

json.dump(R, open(os.path.join(OUT,'robust.json'),'w',encoding='utf-8'),
          ensure_ascii=False, indent=2)
# 单独保存安慰剂系数分布，供绘图使用
np.save(os.path.join(OUT,'placebo_coefs.npy'), coefs)
print(f'安慰剂系数已保存，共 {len(coefs)} 个')

print('='*82)
print('稳健性检验汇总（被解释变量：LevGap）')
print('='*82)
for k,v in R.items():
    if v is None: continue
    st = '***' if v['p']<.01 else '**' if v['p']<.05 else '*' if v['p']<.1 else ''
    print(f"{k:30s} b={v['coef']:+.5f} se={v['se']:.5f} t={v['coef']/v['se']:7.2f} p={v['p']:.4f}{st:3s} N={v['n']}")
print()
print('saved robust.json')
