# -*- coding: utf-8 -*-
"""重建事件研究系数（LevGap / RiskZ2）"""
import pandas as pd, numpy as np, os, warnings
from linearmodels.panel import PanelOLS
warnings.filterwarnings('ignore')
OUT=r'C:/Users/12466/WorkBuddy/金融大数据/stock_connect'
df=pd.read_pickle(os.path.join(OUT,'panel_final.pkl'))
CTRL=['Size','ROA','Growth','Top1','Board','Indep','Dual','TobinQ','Cashflow','ListAge']
M=df[(df.year>=2010)&(df.year<=2024)].copy()
M=M[~((M['Treat']==1)&(M['被调入年份']==2023))]
M['evt']=np.where(M.Treat==1, M.year-M['被调入年份'], -999)

for dv in ['LevGap','RiskZ2']:
    d=M.copy(); d['eb']=d['evt'].clip(-4,6)
    dl=[]
    for k in sorted([x for x in d['eb'].unique() if x not in(-999,-1)]):
        nm=f'D{k}'.replace('-','m'); d[nm]=(d['eb']==k).astype(float); dl.append((k,nm))
    dd=d.dropna(subset=[dv]+CTRL).set_index(['code','year'])
    r=PanelOLS(dd[dv],dd[[n for _,n in dl]+CTRL],entity_effects=True,time_effects=True,drop_absorbed=True).fit(cov_type='clustered',cluster_entity=True)
    rows=[{'k':-1,'coef':0.0,'se':0.0,'p':np.nan}]
    for k,n in dl:
        if n in r.params.index:
            rows.append({'k':k,'coef':float(r.params[n]),'se':float(r.std_errors[n]),'p':float(r.pvalues[n])})
    out=pd.DataFrame(rows).sort_values('k')
    out.to_csv(os.path.join(OUT,f'event_{dv.lower()}.csv'),index=False)
    pres=[(k,n) for k,n in dl if k<0 and n in r.params.index]
    R=np.zeros((len(pres),len(r.params)))
    for i,(k,n) in enumerate(pres): R[i,list(r.params.index).index(n)]=1
    wt=r.wald_test(R,np.zeros(len(pres)))
    print(f'{dv}: 前置chi2={wt.stat:.2f} p={wt.pval:.4f} N={r.nobs}')
    print(out.round(4).to_string(index=False))
