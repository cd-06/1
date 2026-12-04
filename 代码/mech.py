# -*- coding: utf-8 -*-
"""
机制检验与异质性分析
=========================================================
机制（4 条）：
  M1 信息治理   —— 机构持股 INST、四大审计 Big4
  M2 代理成本   —— 第二类代理成本 AgC2、大股东占款 Occupy、管理费用率 Mfee
  M3 风险承担   —— RiskT（盈利波动）
  M4 投资效率   —— 残差绝对值 InvResid（过度投资倾向）
异质性（4 组）：产权性质、管制行业、融资约束（Size）、杠杆水平
输出 mech.json
"""
import pandas as pd, numpy as np, os, json, warnings
from linearmodels.panel import PanelOLS
import statsmodels.api as sm
warnings.filterwarnings('ignore')

OUT = r'C:/Users/12466/WorkBuddy/金融大数据/stock_connect'
CTRL = ['Size','ROA','Growth','Top1','Board','Indep','Dual','TobinQ','Cashflow','ListAge']

df = pd.read_pickle(os.path.join(OUT,'panel_final.pkl'))
for c in CTRL+['RiskT','INST','AgC2','Occupy','Mfee','Big4','SOE','ATO','INV','FIXED','Lev','Mshare','Balance1']:
    if c in df.columns: df[c] = pd.to_numeric(df[c], errors='coerce')
df['year'] = df['year'].astype(int)

def w(s):
    return s.clip(s.quantile(.01), s.quantile(.99))

for c in ['RiskT','INST','AgC2','Occupy','Mfee','Mshare','Balance1','ATO']:
    if c in df.columns: df[c] = w(df[c])

# 投资效率：Richardson 模型残差
d0 = df.dropna(subset=['INV','Growth','Lev','Cashflow','Size','ListAge','ATO']).copy()
d0['INV_lag'] = d0.groupby('code')['INV'].shift(1)
d0['Growth_lag'] = d0.groupby('code')['Growth'].shift(1)
d0 = d0.dropna(subset=['INV_lag','Growth_lag'])
X = sm.add_constant(d0[['Growth_lag','Lev','Cashflow','Size','ListAge','ATO','INV_lag']])
try:
    m = sm.OLS(d0['INV'], X).fit()
    df.loc[d0.index,'InvResid'] = m.resid
    df['InvAbs'] = df['InvResid'].abs()
    print('Richardson 残差：n=%d, R2=%.3f'%(len(d0), m.rsquared))
except Exception as e:
    print('Richardson 失败', e)
    df['InvAbs'] = np.nan

df['InvAbs'] = w(df['InvAbs'])
df['RiskT'] = w(df['RiskT'])

M = df[(df.year>=2010)&(df.year<=2024)].copy()
M = M[~((M['Treat']==1)&(M['被调入年份']==2023))]

def fit(d, dv, rhs=None, cluster='entity', prov_cluster=False):
    rhs = rhs or ['TreatPost']+CTRL
    cc = [c for c in rhs if c != dv]
    d = d.dropna(subset=[dv]+cc)
    if len(d) < 200: return None
    d = d.set_index(['code','year'])
    if d.index.duplicated().any():
        d = d[~d.index.duplicated(keep='first')]
    try:
        r = PanelOLS(d[dv], d[rhs], entity_effects=True, time_effects=True,
                     drop_absorbed=True)
        if prov_cluster:
            f = r.fit(cov_type='clustered', clusters=d['prov'].astype('category').cat.codes)
        else:
            f = r.fit(cov_type='clustered', cluster_entity=True)
        return f
    except Exception as e:
        print('  fit fail', dv, str(e)[:60]); return None

def pack(r, key='TreatPost'):
    if r is None or key not in r.params.index: return None
    return dict(coef=float(r.params[key]), se=float(r.std_errors[key]),
                p=float(r.pvalues[key]), n=int(r.nobs))

# ============ 机制检验 ============
MECH = {}
# M1 代理成本渠道：大股东占款下降
for dv, lab in [('Occupy','大股东占款（第二类代理成本）')]:
    r = fit(M, dv)
    if r: MECH[lab] = pack(r)
# M2 风险承担渠道
r = fit(M, 'RiskT')
if r: MECH['盈利波动（风险承担）'] = pack(r)
# M3 管理层激励渠道
r = fit(M, 'Mshare')
if r: MECH['管理层持股比例'] = pack(r)
# M4 投资扩张（Richardson 残差，正=投资超出预期）
r = fit(M, 'InvResid')
if r: MECH['投资偏离（Richardson残差）'] = pack(r)
# 经济后果：盈利与亏损概率
r = fit(M, 'ROA', [c for c in ['TreatPost']+CTRL if c!='ROA'])
if r: MECH['总资产收益率（ROA）'] = pack(r)
r = fit(M, 'Loss')
if r: MECH['亏损概率（Loss）'] = pack(r)
# 无效渠道（作为对照，说明不是通过机构持股）
r = fit(M, 'INST')
if r: MECH['机构持股比例（无效渠道）'] = pack(r)
r = fit(M, 'Big4')
if r: MECH['四大审计（无效渠道）'] = pack(r)
r = fit(M, 'Mfee')
if r: MECH['管理费用率（无效渠道）'] = pack(r)

# ============ 异质性 ============
HET = {}
def subgroup(name, mask, dv='LevGap'):
    d = M[mask]
    r = fit(d, dv)
    if r is None: return
    HET[name] = pack(r)

# H1 产权性质 —— SOE 时不变，用分组回归
subgroup('国有企业', M['SOE']==1)
subgroup('非国有企业', M['SOE']==0)

# H2 管制行业
subgroup('管制行业', M['管制行业']==1)
subgroup('非管制行业', M['管制行业']==0)

# H3 规模（融资约束）
smed = M['Size'].median()
subgroup('大规模（Size≥中位数）', M['Size']>=smed)
subgroup('小规模（Size<中位数）', M['Size']<smed)

# H4 杠杆水平
lmed = M['Lev'].median()
subgroup('高杠杆（Lev≥中位数）', M['Lev']>=lmed)
subgroup('低杠杆（Lev<中位数）', M['Lev']<lmed)

# H5 是否四大审计（外部信息环境）
subgroup('四大审计', M['Big4']==1)
subgroup('非四大审计', M['Big4']==0)

# ============ 组间系数差异检验（交互项法） ============
DIFF = {}
def diff_test(var, dv='LevGap', binary=True):
    d = M.dropna(subset=[dv,var]+CTRL).copy()
    if binary:
        d['_g'] = d[var].astype(float)
        d['_int'] = d['TreatPost']*d['_g']
        r = fit(d, dv, ['TreatPost','_int','_g']+CTRL)
        if r and '_int' in r.params.index:
            DIFF[var] = dict(coef=float(r.params['_int']), se=float(r.std_errors['_int']),
                             p=float(r.pvalues['_int']))
    else:
        d['_g'] = (d[var]>=d[var].median()).astype(float)
        d['_int'] = d['TreatPost']*d['_g']
        r = fit(d, dv, ['TreatPost','_int','_g']+CTRL)
        if r and '_int' in r.params.index:
            DIFF[var] = dict(coef=float(r.params['_int']), se=float(r.std_errors['_int']),
                             p=float(r.pvalues['_int']))

diff_test('SOE')
diff_test('管制行业')
diff_test('Size', binary=False)
diff_test('Lev', binary=False)
diff_test('Big4')

json.dump({'mech':MECH,'het':HET,'diff':DIFF}, open(os.path.join(OUT,'mech.json'),'w',encoding='utf-8'),
          ensure_ascii=False, indent=2)

print('='*80)
print('机制检验（被解释变量=各机制变量，核心解释变量=TreatPost）')
print('='*80)
for k,v in MECH.items():
    st='***' if v['p']<.01 else '**' if v['p']<.05 else '*' if v['p']<.1 else ''
    print(f"{k:22s} b={v['coef']:+.5f} se={v['se']:.5f} t={v['coef']/v['se']:7.2f} p={v['p']:.4f}{st:3s} N={v['n']}")
print()
print('='*80)
print('异质性（被解释变量=LevGap）')
print('='*80)
for k,v in HET.items():
    st='***' if v['p']<.01 else '**' if v['p']<.05 else '*' if v['p']<.1 else ''
    print(f"{k:26s} b={v['coef']:+.5f} se={v['se']:.5f} t={v['coef']/v['se']:7.2f} p={v['p']:.4f}{st:3s} N={v['n']}")
print()
print('='*80)
print('组间差异检验（交互项系数）')
print('='*80)
for k,v in DIFF.items():
    st='***' if v['p']<.01 else '**' if v['p']<.05 else '*' if v['p']<.1 else ''
    print(f"{k:12s} b_int={v['coef']:+.5f} se={v['se']:.5f} p={v['p']:.4f}{st}")
print()
print('saved mech.json')
