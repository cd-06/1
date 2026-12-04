# -*- coding: utf-8 -*-
"""构建干净的分析面板：含 LevGap / RiskZ2 / 崩盘风险 / 融资融券强度"""
import pandas as pd, numpy as np, os, warnings
warnings.filterwarnings('ignore')
OUT=r'C:/Users/12466/WorkBuddy/金融大数据/stock_connect'
df=pd.read_pickle(os.path.join(OUT,'panel3.pkl'))

for c in ['Size','Lev','ROA','Growth','Top1','Board','Indep','Dual','TobinQ','Cashflow',
          'ListAge','SOE','ATO','INV','FIXED','INST','FinInt','FinInt2','ShortInt']:
    if c in df.columns: df[c]=pd.to_numeric(df[c],errors='coerce')
df['year']=df['year'].astype(int)
df['ind1']=df['industry'].astype(str).str[0]
df['prov']=df['prov'].astype(str).str.strip()

df['LevGap']=df['Lev']-df.groupby(['ind1','year'])['Lev'].transform('median')
df['EBIT_TL']=df['ROA']/df['Lev'].replace(0,np.nan)
df['EqTA']=1-df['Lev']
df['MVE_TL']=(df['TobinQ']*df['EqTA'])/df['Lev'].replace(0,np.nan)
# Altman Z''（新兴市场版）；RiskZ2 = -Z''，越高风险越大
df['Z2']=3.25+6.56*df['EqTA']+3.26*df['ROA']+6.72*df['ROA']+1.05*df['MVE_TL']
df['RiskZ2']=-df['Z2']

def w(s): return s.clip(s.quantile(.01),s.quantile(.99))
for c in ['LevGap','RiskZ2','Lev','EBIT_TL','ATO','TobinQ','ROA','Cashflow','Growth']:
    df[c]=w(df[c])

# 崩盘风险
crf=os.path.join(OUT,'crash.csv')
if os.path.exists(crf):
    cr=pd.read_csv(crf,dtype={'code':str})
    cr['sc']=cr['code'].astype(str).str.zfill(6)
    df['sc']=df['证券代码'].astype(str).str.strip().str.zfill(6)
    df=df.merge(cr[['sc','year','NCSKEW','DUVOL']],on=['sc','year'],how='left')
    for c in ['NCSKEW','DUVOL']: df[c]=w(pd.to_numeric(df[c],errors='coerce'))

df=df.sort_values(['code','year'])
df.to_pickle(os.path.join(OUT,'panel_final.pkl'))
print('saved panel_final.pkl',df.shape)
print('LevGap',df.LevGap.notna().sum(),'RiskZ2',df.RiskZ2.notna().sum())
print('NCSKEW',df['NCSKEW'].notna().sum() if 'NCSKEW' in df else 0)
print('FinInt',df.FinInt.notna().sum() if 'FinInt' in df else 0)
