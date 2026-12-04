# -*- coding: utf-8 -*-
"""
异质性分析（修正版）：分组回归 + 组间差异的 Bootstrap 检验
=========================================================
为何不用交互项检验组间差异：
  本样本中处理组高度集中于大规模企业（大规模组 TreatPost 均值 0.415，
  小规模组仅 0.045）。此时交互项 TP×G 与 TP 高度共线，且 G 的主效应
  被公司固定效应吸收，交互项系数无法还原为两组系数之差。
  故改用分组回归 + Bootstrap 抽样检验差值是否显著异于零。

输出 het_fix.json
"""
import pandas as pd, numpy as np, os, json, warnings
from linearmodels.panel import PanelOLS
warnings.filterwarnings('ignore')

OUT = r'C:/Users/12466/WorkBuddy/金融大数据/stock_connect'
CTRL = ['Size','ROA','Growth','Top1','Board','Indep','Dual','TobinQ','Cashflow','ListAge']

df = pd.read_pickle(os.path.join(OUT,'panel_final.pkl'))
for c in CTRL+['Lev','SOE','Big4']:
    df[c] = pd.to_numeric(df[c], errors='coerce')
df['year'] = df['year'].astype(int)

M = df[(df.year>=2010)&(df.year<=2024)].copy()
M = M[~((M['Treat']==1)&(M['被调入年份']==2023))]

# 时不变分组变量：用样本期均值，避免分组随政策内生变化
M['Size_base'] = M.groupby('code')['Size'].transform('mean')
M['Lev_base']  = M.groupby('code')['Lev'].transform('mean')
M['hi_size'] = (M['Size_base'] >= M['Size_base'].median()).astype(float)
M['hi_lev']  = (M['Lev_base']  >= M['Lev_base'].median()).astype(float)

def fit_group(d, dv='LevGap', ctrl=None):
    ctrl = ctrl or CTRL
    d = d.dropna(subset=[dv]+ctrl)
    if len(d) < 300: return None
    d = d.set_index(['code','year'])
    d = d[~d.index.duplicated(keep='first')]
    rhs = ['TreatPost']+[c for c in ctrl if c != dv]
    try:
        r = PanelOLS(d[dv], d[rhs], entity_effects=True, time_effects=True,
                     drop_absorbed=True).fit(cov_type='clustered', cluster_entity=True)
        return dict(coef=float(r.params['TreatPost']), se=float(r.std_errors['TreatPost']),
                    p=float(r.pvalues['TreatPost']), n=int(r.nobs))
    except Exception:
        return None

def boot_diff(d, gvar, B=200, seed=42):
    """按公司分块 bootstrap，计算两组系数之差的分布"""
    rng = np.random.default_rng(seed)
    firms = np.asarray(d['code'].unique())
    diffs = []
    for b in range(B):
        pick = rng.choice(firms, size=len(firms), replace=True)
        # 用位置索引快速取子样本
        idx = pd.Index(pick)
        sub = d[d['code'].isin(pick)]
        r1 = fit_group(sub[sub[gvar]==1]); r0 = fit_group(sub[sub[gvar]==0])
        if r1 and r0: diffs.append(r1['coef']-r0['coef'])
    diffs = np.array(diffs)
    if len(diffs) < 50: return None
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    # 双侧 p：bootstrap 分布中越过 0 的比例
    p = 2*min((diffs >= 0).mean(), (diffs <= 0).mean())
    return dict(mean=float(diffs.mean()), sd=float(diffs.std()),
                lo=float(lo), hi=float(hi), p=float(min(p,1.0)), B=int(len(diffs)))

SPECS = [
    ('产权性质', 'SOE', '国有企业', '非国有企业'),
    ('行业管制', '管制行业', '管制行业', '非管制行业'),
    ('公司规模', 'hi_size', '大规模', '小规模'),
    ('杠杆水平', 'hi_lev', '高杠杆', '低杠杆'),
    ('审计质量', 'Big4', '四大审计', '非四大审计'),
]

HET = {}
print('='*86)
print('异质性：分组回归 + Bootstrap 组间差异检验（B=200）')
print('='*86)
for lab, gv, n1, n0 in SPECS:
    d = M.dropna(subset=[gv])
    g1 = fit_group(d[d[gv]==1]); g0 = fit_group(d[d[gv]==0])
    if g1 is None or g0 is None:
        print(f'{lab}: 样本不足'); continue
    bd = boot_diff(d, gv, B=200)
    HET[lab] = dict(name1=n1, name0=n0, g1=g1, g0=g0, boot=bd,
                    raw_diff=g1['coef']-g0['coef'])
    st = lambda p: '***' if p<.01 else '**' if p<.05 else '*' if p<.1 else ''
    print(f'{lab:8s} {n1:8s} b={g1["coef"]:+.5f}({g1["se"]:.5f}){st(g1["p"]):3s} N={g1["n"]:,}')
    print(f'{"":8s} {n0:8s} b={g0["coef"]:+.5f}({g0["se"]:.5f}){st(g0["p"]):3s} N={g0["n"]:,}')
    if bd:
        print(f'{"":8s} 差值 {bd["mean"]:+.5f}  [{bd["lo"]:+.5f}, {bd["hi"]:+.5f}]  bootstrap p={bd["p"]:.3f}{st(bd["p"])}')
    print()

json.dump(HET, open(os.path.join(OUT,'het_fix.json'),'w',encoding='utf-8'),
          ensure_ascii=False, indent=2)
print('saved het_fix.json')
