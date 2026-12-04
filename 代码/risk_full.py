# -*- coding: utf-8 -*-
"""
双重外部约束下的风险传染：完整实证
Y1 企业债务风险 = -Z''（越高越危险） 或 LevGap（过度负债）
Y2 股价尾部风险 = NCSKEW / DUVOL
X1 沪深港通 = Treat×Post（交错DID）
X2 融资融券强度 = FinInt（市场年度）
W  空间权重 = 同行业 / 同省份
"""
import pandas as pd, numpy as np, os, json, warnings
from linearmodels.panel import PanelOLS
warnings.filterwarnings('ignore')
OUT=r'C:/Users/12466/WorkBuddy/金融大数据/stock_connect'
df=pd.read_pickle(os.path.join(OUT,'panel_final.pkl'))
for c in ['Size','Lev','ROA','Growth','Top1','Board','Indep','Dual','TobinQ','Cashflow',
          'ListAge','SOE','ATO','INV','FIXED','INST']:
    df[c]=pd.to_numeric(df[c],errors='coerce')
df['year']=df['year'].astype(int)
df['EBIT_TL']=df['ROA']/df['Lev'].replace(0,np.nan)
def w(s): return s.clip(s.quantile(.01),s.quantile(.99))  # panel_final 已缩尾，此处仅备用

# 崩盘风险已在 panel_final.pkl 中，不重复合并
CTRL=['Size','ROA','Growth','Top1','Board','Indep','Dual','TobinQ','Cashflow','ListAge']
B=df[(df.year>=2010)&(df.year<=2024)]
M=B[~((B['Treat']==1)&(B['被调入年份']==2023))].copy()
print(f'主样本 {len(M)} obs / {M.code.nunique()} 家 / {M.year.min()}-{M.year.max()}')
print(f'处理组公司 {M[M.Treat==1].code.nunique()} / 对照组 {M[M.Treat==0].code.nunique()}')
print(f'崩盘风险可用 {M["NCSKEW"].notna().sum()} obs / {M.loc[M["NCSKEW"].notna(),"code"].nunique()} 家')

R={}
def fit(d,dv,rhs):
    keep=[r for r in rhs if r in d.columns]
    d=d.dropna(subset=[dv]+keep).copy().set_index(['code','year'])
    r=PanelOLS(d[dv],d[keep],entity_effects=True,time_effects=True,drop_absorbed=True).fit(cov_type='clustered',cluster_entity=True)
    return r
def rec(r,keys):
    return {k:{'coef':float(r.params[k]),'se':float(r.std_errors[k]),'p':float(r.pvalues[k])}
            for k in keys if k in r.params.index}

# ======== 表A 描述统计 ========
print('\n'+'='*78); print('表A  描述性统计'); print('='*78)
DSC=['LevGap','RiskZ2','Lev','NCSKEW','DUVOL','TreatPost','FinInt','Size','ROA','TobinQ','Cashflow','Top1']
desc={}
for v in DSC:
    s=M[v].dropna()
    if len(s)==0: continue
    desc[v]={'n':int(s.count()),'mean':float(s.mean()),'sd':float(s.std()),'min':float(s.min()),
             'p50':float(s.median()),'max':float(s.max())}
    print(f'  {v:10s} N={s.count():6d} mean={s.mean():>9.4f} sd={s.std():>8.4f} min={s.min():>9.4f} p50={s.median():>8.4f} max={s.max():>9.4f}')
R['desc']=desc

# ======== 表B 第一层：沪深港通 → 债务风险 ========
print('\n'+'='*78); print('表B  第一层：沪深港通 → 企业债务风险（TWFE）'); print('='*78)
lay1={}
specs=[('(1)',['TreatPost']),('(2)',['TreatPost']+CTRL)]
for dv in ['LevGap','RiskZ2']:
    for nm,rhs in specs:
        r=fit(M,dv,rhs)
        b,se,p=r.params['TreatPost'],r.std_errors['TreatPost'],r.pvalues['TreatPost']
        s='***' if p<.01 else '**' if p<.05 else '*' if p<.1 else ''
        print(f'  {dv:8s}{nm} b={b:+.5f} ({se:.5f}) t={b/se:>7.2f} p={p:.4f}{s:3s} N={r.nobs} R2w={r.rsquared_within:.3f}')
        lay1[f'{dv}{nm}']={'coef':float(b),'se':float(se),'p':float(p),'n':int(r.nobs),'r2w':float(r.rsquared_within)}
R['layer1']=lay1

# ======== 表C 第二层：融资融券调节 ========
print('\n'+'='*78); print('表C  第二层：融资融券强度调节效应'); print('='*78)
lay2={}
for dv in ['LevGap','RiskZ2']:
    d=M.dropna(subset=[dv]+CTRL+['FinInt']).copy()
    d['TP_F']=d['TreatPost']*d['FinInt']
    d['F_c']=d['FinInt']-d['FinInt'].mean()
    d['TP_Fc']=d['TreatPost']*d['F_c']
    r=fit(d,dv,['TreatPost','TP_Fc','F_c']+CTRL)
    b2,se2,p2=r.params['TP_Fc'],r.std_errors['TP_Fc'],r.pvalues['TP_Fc']
    b1=r.params['TreatPost']
    s='***' if p2<.01 else '**' if p2<.05 else '*' if p2<.1 else ''
    print(f'  {dv:8s} β1(TreatPost)={b1:+.5f} | β2(TP×FinInt_c)={b2:+.6f} ({se2:.6f}) t={b2/se2:>7.2f} p={p2:.4f}{s} N={r.nobs}')
    lay2[dv]={'b1':float(b1),'b2':float(b2),'se2':float(se2),'p2':float(p2),'n':int(r.nobs)}
R['layer2']=lay2

# ======== 表D 崩盘风险 ========
print('\n'+'='*78); print('表D  沪深港通 → 股价崩盘风险'); print('='*78)
lay3={}
for dv in ['NCSKEW','DUVOL']:
    if M[dv].notna().sum()<500: continue
    for nm,rhs in specs:
        r=fit(M,dv,rhs)
        b,se,p=r.params['TreatPost'],r.std_errors['TreatPost'],r.pvalues['TreatPost']
        s='***' if p<.01 else '**' if p<.05 else '*' if p<.1 else ''
        print(f'  {dv:8s}{nm} b={b:+.4f} ({se:.4f}) t={b/se:>7.2f} p={p:.4f}{s:3s} N={r.nobs} R2w={r.rsquared_within:.3f}')
        lay3[f'{dv}{nm}']={'coef':float(b),'se':float(se),'p':float(p),'n':int(r.nobs)}
R['layer3']=lay3

# ======== 表E 空间杜宾 ========
print('\n'+'='*78); print('表E  第三层：空间杜宾模型（双向固定效应）'); print('='*78)
def sdm(d,dv,key):
    blocks=[]
    for yr,g in d.groupby('year'):
        g=g.copy()
        grp=np.asarray(g[key].astype(str).values,dtype=object)
        A=(grp[:,None]==grp[None,:]).astype(float); np.fill_diagonal(A,0)
        rs=A.sum(1); W=A/np.where(rs==0,1,rs)[:,None]
        g['WY']=W@g[dv].values
        for c in ['TreatPost']+CTRL: g['W_'+c]=W@g[c].values
        blocks.append(g)
    dd=pd.concat(blocks).dropna(subset=[dv]+CTRL).set_index(['code','year'])
    rhs=['TreatPost','W_TreatPost']+CTRL+[f'W_{c}' for c in CTRL]+['WY']
    r=PanelOLS(dd[dv],dd[rhs],entity_effects=True,time_effects=True,drop_absorbed=True).fit(cov_type='clustered',cluster_entity=True)
    return r
lay4={}
for dv in ['LevGap','RiskZ2']:
    for key,lab in [('ind1','同行业'),('prov','同省份')]:
        try: r=sdm(M,dv,key)
        except Exception as e:
            print(f'  {dv}/{lab} ERR {str(e)[:60]}'); continue
        out={'n':int(r.nobs),'r2w':float(r.rsquared_within)}
        line=f'  {dv:8s}W={lab:6s}'
        for k in ['TreatPost','W_TreatPost','WY']:
            if k in r.params.index:
                b,se,p=r.params[k],r.std_errors[k],r.pvalues[k]
                s='***' if p<.01 else '**' if p<.05 else '*' if p<.1 else ''
                line+=f' | {k}={b:+.4f}({se:.4f}){s}'
                out[k]={'coef':float(b),'se':float(se),'p':float(p)}
        print(line+f' N={r.nobs}')
        lay4[f'{dv}_{lab}']=out
R['layer4']=lay4

with open(os.path.join(OUT,'risk_results.json'),'w',encoding='utf-8') as f:
    json.dump(R,f,ensure_ascii=False,indent=2)
print('\n✓ risk_results.json 已保存')
