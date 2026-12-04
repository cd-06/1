# -*- coding: utf-8 -*-
"""重建 LevGap 的 Bacon 分解与 CS 估计（供报告使用）"""
import pandas as pd, numpy as np, os, warnings
import statsmodels.api as sm
warnings.filterwarnings('ignore')
OUT=r'C:/Users/12466/WorkBuddy/金融大数据/stock_connect'
df=pd.read_pickle(os.path.join(OUT,'panel_final.pkl'))
CTRL=['Size','ROA','Growth','Top1','Board','Indep','Dual','TobinQ','Cashflow','ListAge']
M=df[(df.year>=2010)&(df.year<=2024)].copy()
M=M[~((M['Treat']==1)&(M['被调入年份']==2023))]
M=M.dropna(subset=['LevGap']+CTRL).copy()
M['g']=np.where(M['Treat']==1,M['被调入年份'],0).astype(int)
print('样本',len(M),'公司',M.code.nunique())

X=sm.add_constant(M[CTRL].astype(float))
M['y_adj']=sm.OLS(M['LevGap'].astype(float),X).fit().resid

def did2(d,ga,gb):
    if gb==0:
        sub=d[(d['g']==ga)|(d['g']==0)].copy()
    else:
        sub=d[(d['g']==ga)|(d['g']==gb)]
        sub=sub[sub['year']<gb].copy()
    if len(sub)<100: return None
    sub['T']=(sub['g']==ga).astype(float)
    sub['P']=(sub['year']>=ga).astype(float)
    if sub['T'].nunique()<2 or sub['P'].nunique()<2: return None
    sub['DID']=sub['T']*sub['P']
    try:
        m=sm.OLS(sub['y_adj'].astype(float),sm.add_constant(sub[['DID','T','P']].astype(float))).fit()
    except Exception: return None
    return m.params['DID'],len(sub),sub['T'].mean(),sub['P'].mean()

cohorts=sorted([g for g in M['g'].unique() if g>0])
rows=[]
for ga in cohorts:
    for gb in [0]+[g for g in cohorts if g>ga]:
        r=did2(M,ga,gb)
        if r is None: continue
        b,n,pt,pp=r
        rows.append({'treat_g':ga,'ctrl_g':gb,'did':b,'n':n,'p_treat':pt,'p_post':pp})
B=pd.DataFrame(rows)
B['weight']=B['n']*B['p_treat']*(1-B['p_treat'])*B['p_post']*(1-B['p_post'])
B['w_norm']=B['weight']/B['weight'].sum()
B['contrib']=B['w_norm']*B['did']
B=B.sort_values('w_norm',ascending=False)
B.to_csv(os.path.join(OUT,'bacon_levgap.csv'),index=False,encoding='utf-8-sig')
clean=B[B['ctrl_g']==0]; cont=B[B['ctrl_g']!=0]
print('Bacon 加权和 %.4f'%B['contrib'].sum())
print('  干净(never) 权重%.1f%% 贡献%.4f → 均值%.4f'%(clean['w_norm'].sum()*100,clean['contrib'].sum(),clean['contrib'].sum()/clean['w_norm'].sum()))
print('  污染(late)  权重%.1f%% 贡献%.4f → 均值%.4f'%(cont['w_norm'].sum()*100,cont['contrib'].sum(),cont['contrib'].sum()/cont['w_norm'].sum()))

def att_gt(d,gv,t):
    sub=d[((d['g']==gv)|(d['g']==0))&(d['year'].isin([gv-1,t]))].copy()
    if len(sub)<80: return None
    sub['post']=((sub['g']==gv)&(sub['year']==t)).astype(float)
    sub['tg']=(sub['g']==gv).astype(float)
    sub['yr']=(sub['year']==t).astype(float)
    X=sm.add_constant(sub[['post','tg','yr']+CTRL].astype(float))
    try:
        m=sm.OLS(sub['LevGap'].astype(float),X).fit(cov_type='cluster',cov_kwds={'groups':sub['code']})
        return m.params['post'],m.bse['post'],len(sub)
    except Exception: return None

recs=[]
for gv in cohorts:
    for t in range(max(gv-3,2010),min(gv+5,2024)+1):
        r=att_gt(M,gv,t)
        if r: recs.append({'g':gv,'t':t,'k':t-gv,'att':r[0],'se':r[1],'n':r[2]})
A=pd.DataFrame(recs)
A.to_csv(os.path.join(OUT,'cs_levgap.csv'),index=False,encoding='utf-8-sig')
post=A[A['k']>=0]; pre=A[A['k']<0]
w=1/post['se']**2
print('CS 政策后加权ATT = %.4f'%((post['att']*w).sum()/w.sum()))
print('CS 政策前均值   = %.4f'%pre['att'].mean())
print('saved bacon_levgap.csv / cs_levgap.csv')
