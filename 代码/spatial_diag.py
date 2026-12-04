# -*- coding: utf-8 -*-
"""
空间面板诊断
=========================================================
1. 逐年 Moran's I（2 位行业 / 省份 两种权重）
2. SDM 对 SAR（θ=0）与 SEM（θ+β=0）的 Wald 检验
3. 多权重稳健性：2位行业、门类、省份、行业×省份嵌套
输出 spatial_diag.json
"""
import pandas as pd, numpy as np, os, json, warnings
from linearmodels.panel import PanelOLS
from scipy.stats import norm, chi2
warnings.filterwarnings('ignore')

OUT = r'C:/Users/12466/WorkBuddy/金融大数据/stock_connect'
CTRL = ['Size','ROA','Growth','Top1','Board','Indep','Dual','TobinQ','Cashflow','ListAge']

df = pd.read_pickle(os.path.join(OUT,'panel_final.pkl'))
for c in CTRL+['Lev','ROA','TobinQ']:
    df[c] = pd.to_numeric(df[c], errors='coerce')
df['year'] = df['year'].astype(int)
df['industry'] = df['industry'].astype(str)
df['ind1'] = df['industry'].str[0]
df['prov'] = df['prov'].astype(str).str.strip()

M = df[(df.year>=2010)&(df.year<=2024)].copy()
M = M[~((M['Treat']==1)&(M['被调入年份']==2023))]

def build_W(g, key, min_n=8):
    """按组构造行标准化 0-1 权重，剔除组内成员 < min_n 的孤立节点"""
    g = g.copy()
    cnt = g.groupby(key)[key].transform('size')
    g = g[cnt>=min_n]
    if len(g) < 100: return None, None
    grp = np.asarray(g[key].astype(str).values, dtype=object)
    A = (grp[:,None]==grp[None,:]).astype(float)
    np.fill_diagonal(A, 0)
    rs = A.sum(1)
    if (rs==0).any(): return None, None
    W = A/rs[:,None]
    return W, g

def moran_year(dv, key, min_n=8):
    rows = []
    for yr, g in M.groupby('year'):
        g = g.dropna(subset=[dv])
        W, gg = build_W(g, key, min_n)
        if W is None: continue
        x = gg[dv].values.astype(float)
        n = len(x); z = x - x.mean()
        den = (z**2).sum()
        if den <= 0: continue
        S0 = W.sum()                     # 行标准化后 = n
        I = (n/S0)*((W*z[:,None]*z[None,:]).sum()/den)
        EI = -1/(n-1)
        S1 = 0.5*((W+W.T)**2).sum()
        S2 = ((W.sum(1)+W.sum(0))**2).sum()
        k = (z**4).sum()/(den**2)*n
        varI = (n*((n**2-3*n+3)*S1 - n*S2 + 3*S0**2)
                - k*((n**2-n)*S1 - 2*n*S2 + 6*S0**2))/((n-1)*(n-2)*(n-3)*S0**2) - EI**2
        varI = max(varI, 1e-14)
        Z = (I-EI)/np.sqrt(varI)
        p = 2*(1-norm.cdf(abs(Z)))
        rows.append(dict(year=int(yr), I=float(I), z=float(Z), p=float(p), n=int(n)))
    return pd.DataFrame(rows)

print('='*84)
print("Moran's I 逐年检验（2 位行业权重，剔除组内 <8 家）")
print('='*84)
MORAN = {}
for dv, lab in [('LevGap','过度负债 LevGap'), ('Lev','资产负债率 Lev'), ('RiskZ2','债务风险 RiskZ₂')]:
    for key, wlab, mn in [('industry','2位行业',8), ('prov','省份',3)]:
        r = moran_year(dv, key, mn)
        if r is None or len(r)==0: continue
        sig = (r['p']<0.01).mean()
        MORAN[f'{dv}|{wlab}'] = dict(
            mean_I=float(r['I'].mean()), mean_p=float(r['p'].mean()),
            sig_ratio=float(sig), years=r.to_dict('records'))
        print(f'  {lab:16s} W={wlab:6s} 均值I={r["I"].mean():+.4f} '
              f'1%显著年占比={sig:5.0%}  区间[{r["I"].min():+.3f},{r["I"].max():+.3f}]')
print()

# ---------- SDM 估计 + Wald 检验 ----------
def sdm(dv, key, min_n, Wtype='2位行业'):
    d = M.dropna(subset=[dv]+CTRL).copy()
    blocks = []
    for yr, g in d.groupby('year'):
        W, gg = build_W(g, key, min_n)
        if W is None: continue
        gg = gg.copy()
        gg['WY'] = W @ gg[dv].values
        for c in ['TreatPost']+CTRL:
            gg['W_'+c] = W @ gg[c].values
        blocks.append(gg)
    if not blocks: return None
    dd = pd.concat(blocks)
    rhs = ['TreatPost','W_TreatPost']+CTRL+['W_'+c for c in CTRL]+['WY']
    dd = dd.dropna(subset=[dv]+rhs).set_index(['code','year'])
    dd = dd[~dd.index.duplicated(keep='first')]
    r = PanelOLS(dd[dv], dd[rhs], entity_effects=True, time_effects=True,
                 drop_absorbed=True).fit(cov_type='clustered', cluster_entity=True)
    # Wald: SDM vs SAR (theta=0)
    th = r.params['W_TreatPost']; se_th = r.std_errors['W_TreatPost']
    wald_sar = (th/se_th)**2; p_sar = 1-chi2.cdf(wald_sar, 1)
    # Wald: SDM vs SEM (theta + beta = 0, 近似 OLS 遗漏空间误差)
    b = r.params['TreatPost']; se_b = r.std_errors['TreatPost']
    # Var(theta+beta) 需要协方差
    try:
        V = r.cov.loc[['TreatPost','W_TreatPost'],['TreatPost','W_TreatPost']].values
        s = np.array([1.0,1.0]); vsum = s@V@s
        wald_sem = ((th+b)**2)/vsum; p_sem = 1-chi2.cdf(wald_sem,1)
    except Exception:
        wald_sem, p_sem = np.nan, np.nan
    # 效应分解：逐年在原始（非索引）数据上重建 W
    rho = r.params['WY']
    res = []
    for yr, g in dd.reset_index().groupby('year'):
        W, gg = build_W(g, key, min_n)
        if W is None: continue
        S = np.linalg.inv(np.eye(len(W)) - rho*W)
        Mx = S @ (b*np.eye(len(W)) + th*W)
        tot = Mx.sum(axis=1).mean()
        dir_ = np.trace(Mx)/len(W)
        res.append(dict(direct=dir_, total=tot, indirect=tot-dir_))
    e = pd.DataFrame(res).mean().to_dict()
    return dict(n=int(r.nobs), beta=float(b), beta_p=float(r.pvalues['TreatPost']),
                theta=float(th), theta_p=float(r.pvalues['W_TreatPost']),
                rho=float(rho), rho_p=float(r.pvalues['WY']),
                r2w=float(r.rsquared_within),
                wald_sar=float(wald_sar), p_sar=float(p_sar),
                wald_sem=float(wald_sem), p_sem=float(p_sem),
                effects={k:float(v) for k,v in e.items()}, Wtype=Wtype)

print('='*84)
print('空间杜宾模型：设定检验与多权重稳健性（被解释变量 LevGap）')
print('='*84)
SDM = {}
specs = [('industry','2位行业',8,'2 位行业'),
         ('ind1','门类（1位）',3,'门类（稳健性）'),
         ('prov','省份',3,'同省份'),
         ('ind2xprov','行业×省份',3,'行业×省份嵌套')]
# 构造嵌套键
M['ind2xprov'] = M['industry'].str[:2].astype(str)+'_'+M['prov'].astype(str)
for key, wlab, mn, lab in specs:
    v = sdm('LevGap', key, mn, lab)
    if v is None: continue
    SDM[lab] = v
    print(f'  W={lab:16s} N={v["n"]:6d} β={v["beta"]:+.4f}(p={v["beta_p"]:.3f}) '
          f'θ={v["theta"]:+.4f}(p={v["theta_p"]:.3f}) ρ={v["rho"]:+.4f}(p={v["rho_p"]:.3f})')
    print(f'  {"":18s} 效应: 直接{v["effects"]["direct"]:+.4f} 间接{v["effects"]["indirect"]:+.4f} 总{v["effects"]["total"]:+.4f}')
    print(f'  {"":18s} 检验: SDM vs SAR  χ²(1)={v["wald_sar"]:6.2f} p={v["p_sar"]:.4f} | '
          f'SDM vs SEM  χ²(1)={v["wald_sem"]:6.2f} p={v["p_sem"]:.4f}')
print()

json.dump(dict(moran=MORAN, sdm=SDM), open(os.path.join(OUT,'spatial_diag.json'),'w',encoding='utf-8'),
          ensure_ascii=False, indent=2)
print('saved spatial_diag.json')
