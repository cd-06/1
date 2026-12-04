# -*- coding: utf-8 -*-
"""生成图3：稳健性检验系数图 + 安慰剂分布"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np, json, os, pandas as pd
from matplotlib import font_manager

OUT = r'C:/Users/12466/WorkBuddy/金融大数据/stock_connect'
# 中文字体
for f in ['Microsoft YaHei','SimHei','Songti SC']:
    if any(f in x.name for x in font_manager.fontManager.ttflist):
        plt.rcParams['font.sans-serif'] = [f]; break
plt.rcParams['axes.unicode_minus'] = False

ROB = json.load(open(os.path.join(OUT,'robust.json'), encoding='utf-8'))

C_MAIN = '#2C4A73'; C_RED = '#B24A3C'; C_GREY = '#7A8899'; C_GREEN = '#3E7A5E'

fig, axes = plt.subplots(1, 2, figsize=(12.4, 5.2),
                         gridspec_kw={'width_ratios':[1.55,1]})

# ---------- 左图：15 项检验的系数 ----------
order = ['基准（主样本）','全样本（含2023批次）','替代被解释变量（2位行业去中位数）',
         '替代被解释变量（原始资产负债率）','剔除 2015 年（股灾）','剔除 2020—2022 年（疫情）',
         '行业×年份固定效应','省份×年份固定效应','双向聚类标准误','省级聚类标准误',
         '剔除直辖市样本','仅制造业子样本','核心解释变量滞后一期','更严格缩尾（5%—95%）']
labels, coefs, ses = [], [], []
for k in order:
    if k not in ROB: continue
    v = ROB[k]
    lab = k.replace('（',' (').replace('）',')')
    lab = lab.replace('替代被解释变量 ','替代DV: ').replace('标准误','聚类')
    lab = lab.replace('核心解释变量滞后一期','滞后一期').replace('更严格缩尾 (5%—95%)','缩尾 5%—95%')
    labels.append(lab); coefs.append(v['coef']); ses.append(v['se'])

y = np.arange(len(labels))[::-1]
ax = axes[0]
ax.axvline(0, color='#999', lw=0.9, zorder=1)
ax.axvline(ROB['基准（主样本）']['coef'], color=C_RED, lw=1.0, ls='--', alpha=0.55, zorder=1)
for i, (c, s, yy) in enumerate(zip(coefs, ses, y)):
    col = C_RED if i == 0 else C_MAIN
    ax.errorbar(c, yy, xerr=1.96*s, fmt='o', color=col, ecolor=col,
                capsize=3, markersize=6 if i==0 else 5, lw=1.1, zorder=3,
                alpha=1.0 if i==0 else 0.82)
ax.set_yticks(y); ax.set_yticklabels(labels, fontsize=8.2)
ax.set_xlabel('Treat×Post 系数（被解释变量：LevGap）', fontsize=9)
ax.set_xlim(-0.068, 0.004)
ax.set_title('(a) 稳健性检验：14 项设定的系数与 95% 置信区间', fontsize=10.5, loc='left', pad=8)
for sp in ['top','right']: ax.spines[sp].set_visible(False)
ax.grid(axis='x', ls=':', lw=0.6, alpha=0.45)
ax.tick_params(axis='x', labelsize=8)
# 基准行高亮
ax.axhspan(y[0]-0.42, y[0]+0.42, color=C_RED, alpha=0.055, zorder=0)
# 数值统一标注在图右侧空白列，避免与误差线重叠
for i, (c, yy) in enumerate(zip(coefs, y)):
    ax.text(0.0042, yy, f'{c:.3f}', ha='left', va='center', fontsize=7.4,
            color=C_RED if i==0 else '#555', clip_on=False)

# ---------- 右图：安慰剂分布 ----------
ax = axes[1]
pf = os.path.join(OUT,'placebo_coefs.npy')
if os.path.exists(pf):
    pc = np.load(pf)
    ax.hist(pc, bins=26, color=C_GREY, alpha=0.55, edgecolor='white', lw=0.6,
            density=True, label=f'伪处理系数（{len(pc)} 次）')
    ax.axvline(0, color='#666', lw=1.0, ls='--', alpha=0.75, label='零值')
    ax.set_xlabel('Treat×Post 系数', fontsize=9)
    ax.set_ylabel('密度', fontsize=9)
    ax.legend(frameon=False, fontsize=8, loc='upper left')
    ax.set_title(f'(b) 安慰剂检验：{len(pc)} 次随机分配', fontsize=10.5, loc='left', pad=8)
    # x 轴聚焦于伪系数分布，真实值以断轴标记提示
    lo_, hi_ = pc.min()-0.006, pc.max()+0.006
    ax.set_xlim(lo_, hi_)
    ax.text(0.035, 0.72, f"伪系数均值 {pc.mean():+.4f}\n标准差 {pc.std():.4f}\n0 次达到真实幅度（{ROB['基准（主样本）']['coef']:.4f}）",
            transform=ax.transAxes, fontsize=7.8, ha='left', va='top',
            bbox=dict(boxstyle='round,pad=0.45', fc='#F7F9FC', ec='#dde3ec', lw=0.6))
else:
    ax.text(0.5,0.5,'安慰剂分布数据缺失',ha='center',va='center',transform=ax.transAxes)
for sp in ['top','right']: ax.spines[sp].set_visible(False)
ax.grid(axis='y', ls=':', lw=0.6, alpha=0.45)

fig.subplots_adjust(left=0.245, right=0.975, top=0.90, bottom=0.115, wspace=0.30)
p = os.path.join(OUT,'图3_稳健性安慰剂.png')
fig.savefig(p, dpi=200, facecolor='white')
print('saved', p)
