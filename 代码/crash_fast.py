# -*- coding: utf-8 -*-
"""向量化计算崩盘风险 NCSKEW / DUVOL（全样本，快速）"""
import pandas as pd, numpy as np, os, glob, warnings
warnings.filterwarnings('ignore')
OUT=r'C:/Users/12466/WorkBuddy/金融大数据/stock_connect'

files=glob.glob(os.path.join(OUT,'weekly','*.csv'))
print('周度文件数',len(files),flush=True)
rows=[]
for f in files:
    code=os.path.basename(f)[:-4]
    try:
        d=pd.read_csv(f)
        if len(d)<26: continue
        d['ret']=pd.to_numeric(d['pctChg'],errors='coerce')/100
        d['date']=pd.to_datetime(d['date'],errors='coerce')
        d=d.dropna(subset=['ret','date'])
        if len(d)<26: continue
        d['code']=code
        rows.append(d[['code','date','ret']])
    except Exception:
        continue
px=pd.concat(rows,ignore_index=True)
print('周度观测',len(px),'股票',px.code.nunique(),flush=True)
px['year']=px.date.dt.year

mkt=px.groupby('date')['ret'].mean().rename('mkt')
px=px.merge(mkt,on='date',how='left')

res=[]
for (code,yr),g in px.groupby(['code','year'],sort=False):
    n=len(g)
    if n<26: continue
    x=g['mkt'].values; y=g['ret'].values
    X=np.column_stack([np.ones(n),x,x**2])
    try:
        beta,_,_,_=np.linalg.lstsq(X,y,rcond=None)
        eps=y-X@beta
    except Exception:
        continue
    ss=(eps**2).sum()
    if ss<=0: continue
    sd=np.sqrt(ss/(n-1)); w=eps/sd
    S=(w**3).sum()
    ncskew=-(n*(n-1)**1.5*S)/((n-1)*(n-2)*((w**2).sum())**1.5)
    up=y>=np.median(y)
    nu=int(up.sum()); nd=int((~up).sum())
    dn=(eps[~up]**2).sum(); upss=(eps[up]**2).sum()
    duvol=np.log(((nd-1)*dn)/((nu-1)*upss)) if (nu>2 and nd>2 and dn>0 and upss>0) else np.nan
    res.append((code,int(yr),ncskew,duvol,n))

cr=pd.DataFrame(res,columns=['code','year','NCSKEW','DUVOL','nweek'])
print('公司-年',len(cr),'公司',cr.code.nunique(),flush=True)
print(cr[['NCSKEW','DUVOL']].describe().round(4).to_string())
cr.to_csv(os.path.join(OUT,'crash.csv'),index=False,encoding='utf-8-sig')
print('saved crash.csv',flush=True)
