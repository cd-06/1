# -*- coding: utf-8 -*-
"""用2位行业代码重做空间杜宾（修正门类C占67%的权重失衡）"""
import pandas as pd, numpy as np, os, json, warnings
from linearmodels.panel import PanelOLS
warnings.filterwarnings('ignore')
OUT=r'C:/Users/12466/WorkBuddy/金融大数据/stock_connect'
df=pd.read_pickle(os.path.join(OUT,'panel_final.pkl'))
CTRL=['Size','ROA','Growth','Top1','Board','Indep','Dual','TobinQ','Cashflow','ListAge']
M=df[(df.year>=2010)&(df.year<=2024)].copy()
M=M[~((M['Treat']==1)&(M['被调入年份']==2023))]

def run(dv,key,min_n):
    d=M.dropna(subset=[dv]+CTRL).copy()
    blocks=[]
    for yr,g in d.groupby('year'):
        g=g.copy()
        cnt=g.groupby(key)[key].transform('size')
        g=g[cnt>=min_n]
        if len(g)<100: continue
        grp=np.asarray(g[key].astype(str).values,dtype=object)
        A=(grp[:,None]==grp[None,:]).astype(float); np.fill_diagonal(A,0)
        rs=A.sum(1); W=A/np.where(rs==0,1,rs)[:,None]
        g['WY']=W@g[dv].values
        for c in ['TreatPost']+CTRL: g['W_'+c]=W@g[c].values
        blocks.append(g)
    dd=pd.concat(blocks)
    rhs=['TreatPost','W_TreatPost']+CTRL+[f'W_{c}' for c in CTRL]+['WY']
    dd=dd.dropna(subset=[dv]+rhs).set_index(['code','year'])
    r=PanelOLS(dd[dv],dd[rhs],entity_effects=True,time_effects=True,drop_absorbed=True).fit(cov_type='clustered',cluster_entity=True)
    # 效应分解
    rho=r.params['WY']; beta=r.params['TreatPost']; theta=r.params['W_TreatPost']
    res=[]
    for yr,g in dd.groupby('year'):
        grp=np.asarray(g[key].astype(str).values,dtype=object)
        A=(grp[:,None]==grp[None,:]).astype(float); np.fill_diagonal(A,0)
        rs=A.sum(1); W=A/np.where(rs==0,1,rs)[:,None]
        S=np.linalg.inv(np.eye(len(W))-rho*W)
        Mx=S@(beta*np.eye(len(W))+theta*W)
        tot=Mx.sum(axis=1).mean()
        res.append({'direct':np.trace(Mx)/len(W),'total':tot,'indirect':tot-np.trace(Mx)/len(W)})
    e=pd.DataFrame(res).mean()
    return r,dict(e)

print('='*78)
print('空间杜宾：门类(1位) vs 2位行业代码 对比')
print('='*78)
out={}
for dv in ['LevGap','RiskZ2']:
    for key,lab,mn in [('ind1','门类1位',3),('industry','2位行业',8)]:
        r,e=run(dv,key,mn)
        print(f'{dv:8s} W={lab:10s} N={r.nobs:6d} beta={r.params["TreatPost"]:+.4f}(p={r.pvalues["TreatPost"]:.3f}) '
              f'theta={r.params["W_TreatPost"]:+.4f}(p={r.pvalues["W_TreatPost"]:.3f}) rho={r.params["WY"]:+.4f}(p={r.pvalues["WY"]:.3f})')
        print(f'{"":8s} 效应: 直接={e["direct"]:+.4f} 间接={e["indirect"]:+.4f} 总={e["total"]:+.4f}')
        out[f'{dv}_{lab}']={'n':int(r.nobs),'beta':float(r.params['TreatPost']),'beta_p':float(r.pvalues['TreatPost']),
                            'theta':float(r.params['W_TreatPost']),'theta_p':float(r.pvalues['W_TreatPost']),
                            'rho':float(r.params['WY']),'rho_p':float(r.pvalues['WY']),
                            'effects':{k:float(v) for k,v in e.items()}}
        print()
json.dump(out,open(os.path.join(OUT,'sdm_c2.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('saved sdm_c2.json')
