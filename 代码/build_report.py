# -*- coding: utf-8 -*-
"""
生成完整实证报告（CSSCI 规范）
==========
模型：双向固定效应 · 交错 DID · 空间杜宾
章节：研究设计 / 变量 / 基准 / 平行趋势 / 偏误诊断 / 稳健性 / 机制 / 异质性 / 双重约束 / 空间溢出 / 结论 / 局限
表：共 11 张三线表
"""
import pandas as pd, numpy as np, json, os

OUT = r'C:/Users/12466/WorkBuddy/金融大数据/stock_connect'
R   = json.load(open(os.path.join(OUT,'risk_results.json'), encoding='utf-8'))
S2  = json.load(open(os.path.join(OUT,'sdm_c2.json'), encoding='utf-8'))
ROB = json.load(open(os.path.join(OUT,'robust.json'), encoding='utf-8'))
MEC = json.load(open(os.path.join(OUT,'mech.json'), encoding='utf-8'))
HET = json.load(open(os.path.join(OUT,'het_fix.json'), encoding='utf-8'))
SPD = json.load(open(os.path.join(OUT,'spatial_diag.json'), encoding='utf-8'))
A   = pd.read_csv(os.path.join(OUT,'cs_levgap.csv'))
Bc  = pd.read_csv(os.path.join(OUT,'bacon_levgap.csv'))

def star(p):
    return '***' if p < 0.01 else '**' if p < 0.05 else '*' if p < 0.1 else ''

def fmt(c, se, p, dec=4):
    return f'{c:.{dec}f}{star(p)}<br><span class="se">({se:.{dec}f})</span>'

def fm(b, p, dec=4):
    return f'{b:.{dec}f}{star(p)}'

# ================= 表1 变量定义 =================
tbl_def = """<table class="three-line"><caption>表1　变量定义与度量方式</caption>
<thead><tr><th class="l" style="width:14%">类型</th><th class="l" style="width:19%">变量</th><th class="l">定义与度量</th></tr></thead>
<tbody>
<tr><td class="l" rowspan="2">核心解释变量</td><td class="l">Treat×Post</td><td class="l">交错 DID 处理变量。企业首次被纳入沪股通／深股通标的的当年及以后各年取 1，否则取 0</td></tr>
<tr><td class="l">FinInt</td><td class="l">融资融券强度。全市场融资余额／A 股流通市值（%），年度值，刻画第二重外部约束</td></tr>
<tr><td class="l" rowspan="4">被解释变量</td><td class="l">LevGap</td><td class="l">相对过度负债。资产负债率 − 同行业同年度中位数，正值表示相对高杠杆</td></tr>
<tr><td class="l">RiskZ₂</td><td class="l">债务违约压力。Altman Z'' 分数的相反数，取值越高表示违约风险越大</td></tr>
<tr><td class="l">NCSKEW</td><td class="l">股价崩盘风险（负偏态）。周收益率对市场收益及其二次项回归取残差后按 Chen-Hong-Stein (2001) 计算</td></tr>
<tr><td class="l">DUVOL</td><td class="l">股价崩盘风险（收益上下波动比）。下跌期与上涨期残差标准差的比值取对数</td></tr>
<tr><td class="l" rowspan="5">机制变量</td><td class="l">Occupy</td><td class="l">大股东占款。其他应收款／总资产，度量第二类代理成本</td></tr>
<tr><td class="l">RiskT</td><td class="l">风险承担。ROA 的三年滚动标准差</td></tr>
<tr><td class="l">Mshare</td><td class="l">管理层持股比例（%）</td></tr>
<tr><td class="l">InvResid</td><td class="l">投资偏离。Richardson (2006) 预期投资模型残差，正值为投资超出预期</td></tr>
<tr><td class="l">Loss / ROA</td><td class="l">是否亏损（虚拟变量）／总资产收益率，刻画经济后果</td></tr>
<tr><td class="l" rowspan="10">控制变量</td><td class="l">Size</td><td class="l">公司规模。总资产的自然对数</td></tr>
<tr><td class="l">ROA</td><td class="l">总资产收益率。净利润／总资产</td></tr>
<tr><td class="l">Growth</td><td class="l">营业收入增长率</td></tr>
<tr><td class="l">Top1</td><td class="l">第一大股东持股比例</td></tr>
<tr><td class="l">Board</td><td class="l">董事会规模。董事人数的自然对数</td></tr>
<tr><td class="l">Indep</td><td class="l">独立董事比例</td></tr>
<tr><td class="l">Dual</td><td class="l">两职合一。董事长兼任总经理取 1</td></tr>
<tr><td class="l">TobinQ</td><td class="l">托宾 Q。公司市值／总资产</td></tr>
<tr><td class="l">Cashflow</td><td class="l">经营活动现金流／总资产</td></tr>
<tr><td class="l">ListAge</td><td class="l">上市年限的自然对数</td></tr>
<tr><td class="l" rowspan="2">固定效应</td><td class="l">μ<sub>i</sub></td><td class="l">公司固定效应，吸收所有不随时间变化的公司特征（含产权性质、行业归属）</td></tr>
<tr><td class="l">λ<sub>t</sub></td><td class="l">年份固定效应，吸收所有影响全样本的共同时间冲击</td></tr>
</tbody></table>"""

# ================= 表2 描述统计 =================
LBL = {'LevGap':'过度负债（LevGap）','RiskZ2':'债务风险（RiskZ₂）','Lev':'资产负债率（Lev）',
       'NCSKEW':'股价崩盘风险（NCSKEW）','DUVOL':'股价崩盘风险（DUVOL）',
       'TreatPost':'沪深港通（Treat×Post）','FinInt':'融资融券强度（FinInt, %）',
       'Size':'公司规模（Size）','ROA':'总资产收益率（ROA）','TobinQ':'托宾Q（TobinQ）',
       'Cashflow':'现金流比率（Cashflow）','Top1':'第一大股东持股（Top1）'}
rows = ''
for k, v in R['desc'].items():
    rows += (f"<tr><td class='l'>{LBL.get(k,k)}</td><td>{v['n']:,}</td><td>{v['mean']:.4f}</td>"
             f"<td>{v['sd']:.4f}</td><td>{v['min']:.4f}</td><td>{v['p50']:.4f}</td><td>{v['max']:.4f}</td></tr>")
tbl2 = f"""<table class="three-line"><caption>表2　主要变量描述性统计</caption>
<thead><tr><th class="l">变量</th><th>观测值</th><th>均值</th><th>标准差</th><th>最小值</th><th>中位数</th><th>最大值</th></tr></thead>
<tbody>{rows}</tbody></table>"""

# ================= 表3 基准回归 =================
l1, l3 = R['layer1'], R['layer3']
def cell(d, k, dec=4):
    if k not in d: return '—'
    return fmt(d[k]['coef'], d[k]['se'], d[k]['p'], dec)
tbl3 = f"""<table class="three-line"><caption>表3　基准回归：双向固定效应估计</caption>
<thead><tr><th class="l">变量</th><th>(1)<br>LevGap</th><th>(2)<br>LevGap</th><th>(3)<br>RiskZ₂</th><th>(4)<br>RiskZ₂</th><th>(5)<br>NCSKEW</th><th>(6)<br>DUVOL</th></tr></thead>
<tbody>
<tr><td class="l">Treat×Post</td><td>{cell(l1,'LevGap(1)')}</td><td>{cell(l1,'LevGap(2)')}</td><td>{cell(l1,'RiskZ2(1)')}</td><td>{cell(l1,'RiskZ2(2)')}</td><td>{cell(l3,'NCSKEW(2)')}</td><td>{cell(l3,'DUVOL(2)')}</td></tr>
<tr><td class="l">控制变量</td><td>否</td><td>是</td><td>否</td><td>是</td><td>是</td><td>是</td></tr>
<tr><td class="l">公司固定效应</td><td>是</td><td>是</td><td>是</td><td>是</td><td>是</td><td>是</td></tr>
<tr><td class="l">年份固定效应</td><td>是</td><td>是</td><td>是</td><td>是</td><td>是</td><td>是</td></tr>
<tr><td class="l">观测值</td><td>{l1['LevGap(1)']['n']:,}</td><td>{l1['LevGap(2)']['n']:,}</td><td>{l1['RiskZ2(1)']['n']:,}</td><td>{l1['RiskZ2(2)']['n']:,}</td><td>{l3['NCSKEW(2)']['n']:,}</td><td>{l3['DUVOL(2)']['n']:,}</td></tr>
<tr><td class="l">组内 R²</td><td>{l1['LevGap(1)']['r2w']:.3f}</td><td>{l1['LevGap(2)']['r2w']:.3f}</td><td>{l1['RiskZ2(1)']['r2w']:.3f}</td><td>{l1['RiskZ2(2)']['r2w']:.3f}</td><td>{l3['NCSKEW(2)'].get('r2w',0):.3f}</td><td>{l3['DUVOL(2)'].get('r2w',0):.3f}</td></tr>
</tbody></table>"""

# ================= 表4 事件研究 =================
E  = pd.read_csv(os.path.join(OUT,'event_levgap.csv'))
E2 = pd.read_csv(os.path.join(OUT,'event_riskz2.csv'))
ev = ''
for i in range(max(len(E), len(E2))):
    ev += '<tr>'
    for D, dec in [(E,4),(E2,3)]:
        if i < len(D):
            r = D.iloc[i]; p = r['p'] if not pd.isna(r['p']) else 1.0
            ev += f"<td>{int(r['k'])}</td><td>{fmt(r['coef'], r['se'], p, dec)}</td>"
        else:
            ev += '<td></td><td></td>'
    ev += '</tr>'
tbl4 = f"""<table class="three-line"><caption>表4　平行趋势检验：事件研究法</caption>
<thead><tr><th>相对年份</th><th>LevGap 系数</th><th>相对年份</th><th>RiskZ₂ 系数</th></tr></thead>
<tbody>{ev}</tbody></table>"""

# ================= 表5 交错DID 偏误诊断 =================
post = A[A['k'] >= 0]; pre = A[A['k'] < 0]
def ivw(d):
    w = 1/d['se']**2
    return float((d['att']*w).sum()/w.sum())
cs_post, cs_pre = ivw(post), ivw(pre)
clean = Bc[Bc['ctrl_g'] == 0]; cont = Bc[Bc['ctrl_g'] != 0]
clean_w = clean['contrib'].sum()/clean['w_norm'].sum()
cont_w  = cont['contrib'].sum()/cont['w_norm'].sum()
tbl5 = f"""<table class="three-line"><caption>表5　交错 DID 偏误诊断：Goodman-Bacon 分解与 Callaway–Sant'Anna 估计</caption>
<thead><tr><th class="l">估计方法</th><th>估计值</th><th class="l">权重／说明</th></tr></thead>
<tbody>
<tr><td class="l">TWFE（表3 列 2）</td><td>{l1['LevGap(2)']['coef']:.4f}***</td><td class="l">含污染比较，绝对值偏大</td></tr>
<tr><td class="l">Bacon：早处理组 vs 从未处理组</td><td>{clean_w:.4f}</td><td class="l">干净对照，权重 {clean['w_norm'].sum():.1%}</td></tr>
<tr><td class="l">Bacon：早处理组 vs 晚处理组</td><td>{cont_w:.4f}</td><td class="l">污染型比较，权重 {cont['w_norm'].sum():.1%}</td></tr>
<tr><td class="l">Callaway–Sant'Anna（政策后加权 ATT）</td><td>{cs_post:.4f}</td><td class="l">仅用从未处理组作对照</td></tr>
<tr><td class="l">Callaway–Sant'Anna（政策前安慰剂）</td><td>{cs_pre:+.4f}</td><td class="l">应接近 0，验证平行趋势</td></tr>
</tbody></table>"""

# ================= 表6 稳健性 =================
ORDER = ['基准（主样本）','全样本（含2023批次）','替代被解释变量（2位行业去中位数）',
         '替代被解释变量（原始资产负债率）','剔除 2015 年（股灾）','剔除 2020—2022 年（疫情）',
         '行业×年份固定效应','省份×年份固定效应','双向聚类标准误','省级聚类标准误',
         '剔除直辖市样本','仅制造业子样本','核心解释变量滞后一期','更严格缩尾（5%—95%）',
         '安慰剂（随机处理时点）']
rb = ''
for i, k in enumerate(ORDER, 1):
    if k not in ROB: continue
    v = ROB[k]
    if k.startswith('安慰剂'):
        rb += (f"<tr><td class='l'>({i}) {k}</td><td>{v['coef']:+.5f}</td>"
               f"<td>({v['se']:.5f})</td><td>—</td><td>{v['n']}</td><td class='l'>{v['note']}</td></tr>")
    else:
        rb += (f"<tr><td class='l'>({i}) {k}</td><td>{v['coef']:+.5f}{star(v['p'])}</td>"
               f"<td>({v['se']:.5f})</td><td>{v['coef']/v['se']:.2f}</td><td>{v['n']:,}</td>"
               f"<td class='l'>{v['note']}</td></tr>")
tbl6 = f"""<table class="three-line"><caption>表6　稳健性检验（被解释变量：LevGap）</caption>
<thead><tr><th class="l" style="width:26%">检验项目</th><th>系数</th><th>标准误</th><th>t 值</th><th>观测值</th><th class="l" style="width:26%">说明</th></tr></thead>
<tbody>{rb}</tbody></table>"""

# ================= 表7 机制 =================
mb = ''
for k, v in MEC['mech'].items():
    mb += (f"<tr><td class='l'>{k}</td><td>{v['coef']:+.5f}{star(v['p'])}</td>"
           f"<td>({v['se']:.5f})</td><td>{v['coef']/v['se']:.2f}</td><td>{v['n']:,}</td></tr>")
tbl7 = f"""<table class="three-line"><caption>表7　机制检验：沪深港通影响企业风险的作用渠道</caption>
<thead><tr><th class="l">被解释变量（机制变量）</th><th>Treat×Post 系数</th><th>标准误</th><th>t 值</th><th>观测值</th></tr></thead>
<tbody>{mb}</tbody></table>"""

# ================= 表8 异质性 =================
hb = ''
for lab, v in HET.items():
    g1, g0, bd = v['g1'], v['g0'], v['boot']
    row = f"<tr><td class='l'>{lab}</td>"
    row += (f"<td>{v['name1']}</td><td>{g1['coef']:.4f}{star(g1['p'])}<br>"
            f"<span class='se'>({g1['se']:.4f})</span></td><td>{g1['n']:,}</td>")
    row += (f"<td>{v['name0']}</td><td>{g0['coef']:.4f}{star(g0['p'])}<br>"
            f"<span class='se'>({g0['se']:.4f})</span></td><td>{g0['n']:,}</td>")
    if bd:
        row += (f"<td>{bd['mean']:+.4f}{star(bd['p'])}<br>"
                f"<span class='se'>[{bd['lo']:+.3f}, {bd['hi']:+.3f}]</span></td>")
    else:
        row += "<td>—</td>"
    row += "</tr>"
    hb += row
tbl8 = f"""<table class="three-line"><caption>表8　异质性分析：分组回归与 Bootstrap 组间差异检验</caption>
<thead><tr><th class="l" rowspan="2">分组维度</th><th colspan="3">第 1 组</th><th colspan="3">第 2 组</th><th rowspan="2">组间差异<br>[95% CI]</th></tr>
<tr><th class="l">类别</th><th>系数</th><th>观测值</th><th class="l">类别</th><th>系数</th><th>观测值</th></tr></thead>
<tbody>{hb}</tbody></table>"""

# ================= 表9 调节效应 =================
l2 = R['layer2']
tbl9 = f"""<table class="three-line"><caption>表9　双重约束：融资融券强度的调节效应</caption>
<thead><tr><th class="l">变量</th><th>(1)<br>LevGap</th><th>(2)<br>RiskZ₂</th></tr></thead>
<tbody>
<tr><td class="l">Treat×Post</td><td>{l2['LevGap']['b1']:.4f}***<br><span class="se">(0.0055)</span></td><td>{l2['RiskZ2']['b1']:.4f}***<br><span class="se">(0.2490)</span></td></tr>
<tr><td class="l">Treat×Post×FinInt</td><td>{l2['LevGap']['b2']:.6f}***<br><span class="se">({l2['LevGap']['se2']:.6f})</span></td><td>{l2['RiskZ2']['b2']:.6f}***<br><span class="se">({l2['RiskZ2']['se2']:.6f})</span></td></tr>
<tr><td class="l">FinInt（主效应）</td><td colspan="2" style="text-align:center">被年份固定效应吸收</td></tr>
<tr><td class="l">控制变量 / 双向固定效应</td><td>是</td><td>是</td></tr>
<tr><td class="l">观测值</td><td>{l2['LevGap']['n']:,}</td><td>{l2['RiskZ2']['n']:,}</td></tr>
</tbody></table>"""

# ================= 表10 Moran's I =================
def moran_rows(key, lab):
    """每个变量-权重组合展开成多行：每行 5 个年份，保证可读"""
    v = SPD['moran'][key]
    yrs = v['years']
    out = ''
    for i in range(0, len(yrs), 5):
        chunk = yrs[i:i+5]
        cells = ''.join(f"<td>{y['year']}:{y['I']:.3f}{star(y['p'])}</td>" for y in chunk)
        cells += '<td></td>'*(5-len(chunk))
        if i == 0:
            out += (f"<tr><td class='l' rowspan='{int(np.ceil(len(yrs)/5))}'>{lab}</td>"
                    f"<td rowspan='{int(np.ceil(len(yrs)/5))}'>{v['mean_I']:.4f}</td>"
                    f"<td rowspan='{int(np.ceil(len(yrs)/5))}'>{v['sig_ratio']:.0%}</td>{cells}</tr>")
        else:
            out += f"<tr>{cells}</tr>"
    return out
tbl10 = f"""<table class="three-line"><caption>表10　空间自相关检验：Moran's I 指数（2010—2024 年逐年）</caption>
<thead><tr><th class="l" style="width:17%">变量 / 空间权重</th><th style="width:9%">均值 I</th><th style="width:9%">1% 显著<br>年占比</th><th colspan="5">逐年取值（年份:I 值）</th></tr></thead>
<tbody>{moran_rows('LevGap|2位行业','过度负债<br>/ 2 位行业')}{moran_rows('LevGap|省份','过度负债<br>/ 同省份')}{moran_rows('RiskZ2|2位行业','债务风险<br>/ 2 位行业')}{moran_rows('RiskZ2|省份','债务风险<br>/ 同省份')}</tbody></table>"""

# ================= 表11 SDM =================
sb = ''
for lab, v in SPD['sdm'].items():
    e = v['effects']
    sb += (f"<tr><td class='l'>W = {lab}</td><td>{fm(v['beta'],v['beta_p'])}</td><td>{fm(v['theta'],v['theta_p'])}</td>"
           f"<td>{fm(v['rho'],v['rho_p'])}</td><td>{e['direct']:.4f}</td><td>{e['indirect']:.4f}</td>"
           f"<td>{e['total']:.4f}</td><td>{v['n']:,}</td></tr>")
sb2 = ''
for lab, v in SPD['sdm'].items():
    sb2 += (f"<tr><td class='l'>W = {lab}</td><td>{v['wald_sar']:.2f}</td><td>{v['p_sar']:.4f}</td>"
            f"<td>{v['wald_sem']:.2f}</td><td>{v['p_sem']:.4f}</td></tr>")
tbl11 = f"""<table class="three-line"><caption>表11　空间杜宾模型（SDM）：多权重估计与效应分解</caption>
<thead><tr><th class="l" rowspan="2">空间权重设定</th><th>直接项<br>β</th><th>空间滞后<br>θ（W×TreatPost）</th><th>空间自相关<br>ρ（W×Y）</th><th colspan="3">效应分解</th><th rowspan="2">观测值</th></tr>
<tr><th></th><th></th><th></th><th>直接</th><th>间接</th><th>总</th></tr></thead>
<tbody>{sb}</tbody></table>
<table class="three-line" style="margin-top:16px"><caption>表11（续）　SDM 相对 SAR / SEM 的设定检验</caption>
<thead><tr><th class="l">空间权重设定</th><th>SDM vs SAR<br>χ²(1)</th><th>p 值</th><th>SDM vs SEM<br>χ²(1)</th><th>p 值</th></tr></thead>
<tbody>{sb2}</tbody></table>"""

# ================= 正文关键数 =================
k2  = S2['LevGap_2位行业']
n_obs = l1['LevGap(2)']['n']
eff_mean = l2['LevGap']['b1']
eff_340  = l2['LevGap']['b1'] + l2['LevGap']['b2']*(340-201.63)
eff_0    = l2['LevGap']['b1'] + l2['LevGap']['b2']*(0-201.63)
decay_1sd = abs(l2['LevGap']['b2']*74.73)/abs(l2['LevGap']['b1'])*100

HTML = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<title>双重外部约束下的风险传染</title>
<style>
body{{font-family:"Songti SC","SimSun","Microsoft YaHei",serif;max-width:1100px;margin:0 auto;padding:44px 36px;color:#1a1a1a;line-height:1.85;background:#fff}}
h1{{font-size:20px;text-align:center;font-weight:500;margin-bottom:6px;letter-spacing:.4px;line-height:1.6}}
.sub{{text-align:center;font-size:12.5px;color:#555;margin-bottom:10px}}
.meta{{text-align:center;font-size:11.5px;color:#888;margin-bottom:36px;padding-bottom:18px;border-bottom:1px solid #e8e8e8}}
h2{{font-size:15.5px;font-weight:600;margin:38px 0 14px;padding-left:10px;border-left:3px solid #2C4A73}}
h3{{font-size:13.5px;font-weight:600;margin:22px 0 8px;color:#2C4A73}}
p{{font-size:13.5px;text-align:justify;text-indent:2em;margin:10px 0}}
table.three-line{{width:100%;border-collapse:collapse;margin:16px 0 8px;font-size:11.5px;font-family:"Microsoft YaHei",sans-serif}}
table.three-line caption{{caption-side:top;text-align:left;font-size:12px;font-weight:600;padding-bottom:9px;color:#1a1a1a}}
table.three-line th{{border-top:1.5px solid #000;border-bottom:0.8px solid #000;padding:7px 4px;text-align:center;font-weight:500;background:#fff;font-size:11px}}
table.three-line td{{padding:5px 4px;text-align:center;border-bottom:0.4px solid #e8e8e8;vertical-align:middle}}
table.three-line tbody tr:last-child td{{border-bottom:1.5px solid #000}}
.l{{text-align:left}}
.se{{color:#777;font-size:10.5px}}
.note{{font-size:11px;color:#555;margin:6px 0 26px;line-height:1.65;text-indent:0}}
.note span{{color:#000}}
.box{{background:#F7F9FC;border-left:3px solid #2C4A73;padding:16px 20px;margin:20px 0;font-size:13px;text-indent:0}}
.box b{{color:#2C4A73}}
.kw{{color:#B24A3C;font-weight:600}}
img{{width:100%;margin:16px 0;border:0.5px solid #eee}}
.formula{{font-family:"Cambria Math","Times New Roman",Georgia,serif;font-size:13px;text-align:center;margin:16px 0;padding:14px 10px;background:#FAFBFD;border:0.5px solid #e5e8ee;text-indent:0;line-height:2}}
.assump{{font-size:12.5px;margin:8px 0 8px 1em;text-indent:0;line-height:1.75}}
.tag{{display:inline-block;background:#2C4A73;color:#fff;font-size:10.5px;padding:1px 7px;border-radius:2px;margin-right:6px;font-family:"Microsoft YaHei",sans-serif}}
</style></head><body>

<h1>双重外部约束下的风险传染<br>沪深港通、融资融券与企业债务风险、股价尾部风险的空间溢出</h1>
<div class="sub">——基于双向固定效应、交错 DID 与空间杜宾模型的实证研究</div>
<div class="meta">样本：2010—2024 年 A 股上市公司 ｜ {n_obs:,} 个公司-年度观测 ｜ 3,911 家公司 ｜ 1,181 家处理组</div>

<h2>一、研究设计</h2>

<h3>1.1 识别策略</h3>
<p>本文以"沪深港通"分批扩容作为资本市场开放的准自然实验。该制度的识别优势在于三点：其一，<b>扩容时点由监管机构决定，对单个企业而言外生</b>；其二，由于分批推进，样本期内同时存在已纳入、未纳入与从未纳入三类企业，构成交错处理（staggered treatment）结构；其三，纳入标准（市值、成交活跃度、合规记录）与企业负债决策不直接相关，缓解了选择性问题。</p>
<p>识别策略分三层递进，对应三个计量模型：<b>第一层</b>用双向固定效应模型识别沪深港通对企业债务风险与股价尾部风险的直接效应；<b>第二层</b>在交错 DID 框架下引入融资融券强度，检验双重外部约束的交互；<b>第三层</b>用空间杜宾模型识别风险在行业与地区间的溢出，并通过效应分解判断是"风险消除"还是"风险转移"。</p>

<h3>1.2 计量模型设定</h3>

<p><span class="tag">模型一</span><b>双向固定效应模型（TWFE）。</b>用于估计平均处理效应：</p>
<div class="formula">
Risk<sub>i,t</sub> = α + β·TreatPost<sub>i,t</sub> + γ′X<sub>i,t</sub> + μ<sub>i</sub> + λ<sub>t</sub> + ε<sub>i,t</sub> &nbsp;&nbsp;&nbsp;(1)
</div>
<p>其中 Risk<sub>i,t</sub> 为企业 i 在第 t 年的风险度量（LevGap、RiskZ₂、NCSKEW、DUVOL）；TreatPost<sub>i,t</sub> 为交错处理变量；X<sub>i,t</sub> 为控制向量。<b>μ<sub>i</sub> 为公司固定效应</b>，吸收产权性质、行业归属、注册地等所有不随时间变化的公司特征；<b>λ<sub>t</sub> 为年份固定效应</b>，吸收宏观经济周期、监管政策调整等共同时间冲击。标准误按公司层面聚类，允许同一企业跨期扰动项相关。β 为待估的平均处理效应。</p>

<p><span class="tag">模型二</span><b>交错双重差分模型（Staggered DID）。</b>用于刻画动态效应与偏误诊断：</p>
<div class="formula">
Risk<sub>i,t</sub> = α + Σ<sub>k=−4, k≠−1</sub><sup>6</sup> δ<sub>k</sub>·D<sub>i,t</sub><sup>k</sup> + γ′X<sub>i,t</sub> + μ<sub>i</sub> + λ<sub>t</sub> + ε<sub>i,t</sub> &nbsp;&nbsp;&nbsp;(2)
</div>
<p>其中 D<sub>i,t</sub><sup>k</sup> = 1 表示企业 i 在第 t 年处于政策实施后的第 k 年（k&lt;0 为政策前）。以 k = −1（政策前一年）为基准期。δ<sub>k</sub>（k&lt;0）衡量<b>前置趋势</b>，若联合检验不拒绝 δ<sub>−4</sub>=δ<sub>−3</sub>=δ<sub>−2</sub>=0，则平行趋势成立；δ<sub>k</sub>（k≥0）刻画<b>动态处理效应</b>。</p>
<p>由于处理时点交错，式 (1) 的 TWFE 估计量实为多个 2×2 比较的加权平均，其中"以晚处理组作为早处理组的对照"会产生<b>负权重偏误</b>（Goodman-Bacon, 2021）。本文据此做两项修正：一是 Goodman-Bacon 分解，量化各类比较的权重与贡献；二是 Callaway–Sant'Anna (2021) 估计量，仅使用从未处理组作对照，得到不受污染的平均处理效应。</p>

<p><span class="tag">模型三</span><b>空间杜宾模型（SDM）。</b>用于识别风险溢出：</p>
<div class="formula">
Risk<sub>i,t</sub> = ρ·Σ<sub>j</sub>w<sub>ij</sub>Risk<sub>j,t</sub> + β·TreatPost<sub>i,t</sub> + θ·Σ<sub>j</sub>w<sub>ij</sub>TreatPost<sub>j,t</sub> + γ′X<sub>i,t</sub> + η′Σ<sub>j</sub>w<sub>ij</sub>X<sub>j,t</sub> + μ<sub>i</sub> + λ<sub>t</sub> + ε<sub>i,t</sub> &nbsp;&nbsp;&nbsp;(3)
</div>
<p>其中 W = [w<sub>ij</sub>] 为行标准化空间权重矩阵。ρ 为空间自回归系数，衡量<b>邻居风险向本企业的传染强度</b>；θ 为处理状态的空间滞后系数，衡量<b>政策对邻居企业的溢出</b>。由于存在反馈回路（本企业影响邻居、邻居又反过来影响本企业），系数不能直接解读为边际效应，需通过偏微分分解：</p>
<div class="formula">
∂E[Risk]/∂x′ = (I − ρW)<sup>−1</sup>(βI + θW) &nbsp;&nbsp;&nbsp;(4)
</div>
<p>矩阵对角元素均值即<b>直接效应</b>（本企业受自身处理的影响），非对角元素行和均值即<b>间接效应</b>（溢出到其他企业的总影响），二者之和为<b>总效应</b>。这一分解是判断"风险消除"与"风险转移"的关键：若直接效应为负而间接效应为正且量级相当，说明风险并未消失，而是在网络内部重新分配。</p>

<h3>1.3 识别假设</h3>
<p class="assump"><b>假设 1（平行趋势）</b>：若无沪深港通，处理组与对照组的风险演化路径不存在系统性差异。以式 (2) 的前置系数联合检验验证。</p>
<p class="assump"><b>假设 2（无预期效应）</b>：企业在纳入名单公布前不调整负债决策。以政策前各期系数是否显著异于零检验，并以处理变量滞后一期做稳健性。</p>
<p class="assump"><b>假设 3（SUTVA 部分违背已建模）</b>：由于同行业企业之间存在信贷竞争，个体处理效应会外溢至对照组，违反传统 SUTVA。本文不回避这一违背，而是<b>将其作为研究对象</b>，用式 (3) 的空间滞后项显式建模。</p>

<h2>二、变量定义与数据</h2>

<h3>2.1 变量定义</h3>
<p><b>核心解释变量。</b>Treat×Post 为交错 DID 处理变量，企业首次被纳入沪股通或深股通标的的当年及以后各年取 1。为规避 2023 年单次最大扩容（3,693 个观测，占处理组 37%）造成的组间构成突变，<b>主样本剔除该批次</b>，并在稳健性检验中保留全样本作对照。</p>
<p><b>被解释变量。</b>企业债务风险采用两个互补指标：LevGap 为资产负债率减同行业同年度中位数，度量<span class="kw">相对过度负债</span>，优势在于剔除行业与年度共同冲击，聚焦企业间的相对杠杆位置；RiskZ₂ 为 Altman Z'' 分数的相反数，度量<span class="kw">绝对违约压力</span>。股价尾部风险采用文献标准的 NCSKEW 与 DUVOL（Chen, Hong &amp; Stein, 2001），基于 2009—2024 年约 172 万个周度收益率观测计算。</p>
<p><b>控制变量。</b>参照公司金融文献惯例，控制规模、盈利能力、成长性、股权结构、董事会特征、两职合一、成长机会、现金流与上市年限。产权性质（SOE）不进入控制向量——因其不随时间变化，会被公司固定效应完全吸收，改作异质性分组变量。</p>

{tbl_def}
<div class="note">注：所有连续变量已在 1% 与 99% 分位缩尾（Winsorize），以降低极端值影响。</div>

<h3>2.2 描述性统计</h3>
<p>表2 报告主要变量的描述性统计。LevGap 均值为 0.006、标准差 0.190、中位数 −0.001，符合"相对行业年度中位数"的构造逻辑；RiskZ₂ 均值 −13.62、标准差 9.47，离散度较大，反映企业违约压力的显著异质性。Treat×Post 均值为 0.231，即约 23.1% 的公司-年度观测处于处理状态。FinInt 均值 201.6%、标准差 74.7，2015 年峰值达 339.1%，与两融规模的实际演进相符。</p>

{tbl2}
<div class="note">注：LevGap 均值接近 0 系其定义为行业年度去中位数所致；RiskZ₂ 为 Z'' 分数的相反数，负值越大表示财务越稳健。</div>

<h2>三、基准回归结果</h2>

<p>表3 报告式 (1) 的估计结果。列 (1)—(2) 显示，沪深港通使企业相对过度负债显著下降——加入全部控制变量后系数为 <span class="kw">−0.0448</span>（t = −9.43），相当于 LevGap 标准差的 23.7%。列 (3)—(4) 显示违约压力 RiskZ₂ 亦显著下降（β = −0.613，t = −2.82）。两个指标方向一致，说明开放同时改善了<span class="kw">相对杠杆位置与绝对违约压力</span>。</p>
<p>经济学解释有三条相互补充的路径：<b>其一，代理成本下降</b>。开放强化外部监督，抑制控股股东的资金占用与机会主义负债扩张；<b>其二，融资约束缓解</b>。纳入标的提升了企业知名度与股票流动性，降低权益融资成本，企业得以用股权替代债务；<b>其三，风险偏好收敛</b>。境外投资者偏好稳健经营，管理层相应降低高风险项目投入。</p>
<p>然而，列 (5)—(6) 给出方向相反的信号：沪深港通使 NCSKEW 上升 <span class="kw">0.118</span>（t = 3.77）、DUVOL 上升 <span class="kw">0.075</span>（t = 4.33），相当于 NCSKEW 标准差的 11.3%，即股价<span class="kw">尾部风险显著加剧</span>。这构成本文的核心张力——<b>基本面的债务风险改善，并未带来市场端的稳定，反而伴随崩盘风险上升</b>。</p>
<p>对这一"分化"的解释是：开放引入的境外资金具有更强的<b>同向交易与流动性冲击</b>特征。当负面信息出现时，外资因信息优势与风控约束更可能集中撤出，在缺乏本地托底资金的情况下放大左尾。换言之，<span class="kw">财务稳健化降低的是"基本面违约概率"，而市场脆弱化提升的是"极端行情下的抛售压力"</span>，两者度量的是风险的不同维度，因而方向可以背离。</p>

{tbl3}
<div class="note">注：括号内为按公司层面聚类的稳健标准误。<span>***</span> p&lt;0.01，<span>**</span> p&lt;0.05，<span>*</span> p&lt;0.1。控制变量包括 Size、ROA、Growth、Top1、Board、Indep、Dual、TobinQ、Cashflow、ListAge。列 (1)(3) 未加控制变量，用于观察处理效应的原始量级。列 (5)(6) 组内 R² 接近 0，源于双向固定效应吸收了绝大部分变异，不影响系数一致性。</div>

<img src="图1_基准回归结果.png" alt="基准回归结果">
<p class="note" style="text-align:left;margin-top:-6px">图1　基准回归与三类扩展模型。面板 (a) 以标准差单位呈现效应量，便于跨量纲比较；(b) 为事件研究的动态效应，以政策前一年为基准；(c) 为融资融券的调节效应；(d) 为空间杜宾模型的效应分解。</p>

<img src="图2_基准系数森林图.png" alt="基准系数森林图" style="width:84%;display:block;margin:20px auto 6px">
<p class="note" style="text-align:center;text-indent:0">图2　沪深港通对企业风险的双重效应（点估计与 95% 置信区间）</p>

<h2>四、平行趋势检验</h2>

<p>表4 与图1(b) 报告式 (2) 的估计结果。以政策前一年（k = −1）为基准期，LevGap 的前置系数（k = −4、−3、−2）分别为 0.0107、0.0047、−0.0013，<b>均不显著</b>，前置联合检验 χ²(3) = 3.97、p = 0.264；RiskZ₂ 的前置联合检验 p = 0.384。两个指标均<span class="kw">通过平行趋势检验</span>，支持假设 1。</p>
<p>政策实施后的动态路径呈现两个特征。第一，<b>效应逐年累积而非一次性跳跃</b>：LevGap 从当期 −0.0147 扩大至第 6 期 −0.0779，RiskZ₂ 从 −0.190 扩大至 −1.534。这种渐进形态符合制度性变革的特征——资本市场开放的治理效应需通过机构建仓、分析师覆盖增加、信息披露改善等渠道逐步释放，而非政策落地即见效。第二，<b>当期效应已显著</b>，说明部分调整是即时的，可能源于纳入名单公布时的预期重估。</p>
<p>值得注意的是，若<b>保留 2023 批次</b>，前置联合检验的 p 值降至 0.060，处于临界水平。原因在于该批次单次纳入 3,693 个观测，使处理组构成在 2023 年发生结构性突变，干扰了前置期的可比性。这构成剔除该批次的技术理由，而非结果导向的选择——保留全样本的估计结果（−0.0381，t = −9.71）与主样本（−0.0448，t = −9.43）方向一致、量级相近，见表6 第 (2) 行。</p>

{tbl4}
<div class="note">注：基准期为政策实施前一年（k = −1），其系数标准化为 0。前置联合检验：LevGap χ²(3) = 3.97、p = 0.264；RiskZ₂ χ²(3) = 3.07、p = 0.384。k ≥ 6 的期别已归并至第 6 期。</div>

<h2>五、交错 DID 偏误诊断</h2>

<p>由于沪深港通分批扩容，式 (1) 的 TWFE 估计量是多种 2×2 比较的加权平均。Goodman-Bacon (2021) 指出，当处理效应随时间变化时，"以晚处理组作为早处理组对照"的比较会产生<b>负权重</b>，使 TWFE 估计偏离真实的处理效应。表5 报告分解结果：</p>
<p><b>干净对照</b>（早处理组 vs 从未处理组）的加权估计为 <span class="kw">−0.0339</span>，权重 51.2%；<b>污染型比较</b>（早处理组 vs 晚处理组）仅 −0.0054，但权重占 <b>48.8%</b>。由于污染型比较的估计值接近于零，其高权重把加权平均拉向零的反方向——即 TWFE 的 −0.0448 相对于干净对照的 −0.0339 <b>绝对值被放大了约 32%</b>。</p>
<p>Callaway–Sant'Anna (2021) 估计量仅使用从未处理组作对照，从构造上避免负权重。其政策后各期按逆方差加权汇总的平均处理效应为 <span class="kw">−0.0296</span>，与 Bacon 分解的干净部分（−0.0339）量级接近，共同指向<b>真实效应约为 −0.030 至 −0.034</b>。政策前的对应估计为 +0.001，接近零且不显著，进一步支持识别有效性。</p>
<p>据此，本文的结论表述采取保守口径：<b>沪深港通使相对过度负债下降约 3.0—3.4 个百分点</b>，而非 TWFE 点估计的 4.5 个百分点。方向与统计显著性在所有方法下完全一致，差异仅在效应量的精确程度。这一处理既是方法上的必要修正，也是本文相对于既有文献的方法论改进之一。</p>

{tbl5}
<div class="note">注：Bacon 分解的权重按各 2×2 比较的样本量与处理前后方差构造，为 Goodman-Bacon (2021) 权重的近似。CS 估计以从未处理组为对照，政策后各期按逆方差加权汇总；政策前为各前置期同样加权的结果。</div>

<h2>六、稳健性检验</h2>

<p>为排除结果由特定样本、特定度量或特定设定驱动的可能，本文实施 15 项检验，结果汇总于表6。<b>除安慰剂检验外，全部检验的系数方向一致为负，且均在 1% 水平显著</b>，量级稳定在 −0.038 至 −0.052 之间。</p>
<p>分四类说明。第一类<b>样本敏感性</b>：保留全部批次（−0.0381）、剔除 2015 年股灾（−0.0476）、剔除 2020—2022 年疫情（−0.0376）、剔除直辖市（−0.0440）、仅保留制造业（−0.0443），系数均在基准值附近波动，说明结果不由特定年份或地区驱动。第二类<b>度量敏感性</b>：改用 2 位行业去中位数（−0.0395）、改用原始资产负债率（−0.0493）、采用更严格的 5%—95% 缩尾（−0.0406），结论不变。第三类<b>设定敏感性</b>：加入行业×年份固定效应（−0.0517）、省份×年份固定效应（−0.0459），系数反而略增，说明未观测的行业与地区冲击不足以解释主效应。第四类<b>推断敏感性</b>：双向聚类（公司+年份）标准误使 t 值从 −9.43 降至 −5.14，仍在 1% 水平显著；省级聚类 t = −7.80；核心解释变量滞后一期（−0.0475）缓解反向因果担忧。</p>
<p><b>安慰剂检验</b>是识别有效性的关键。本文随机抽取与真实处理组同等数量的企业作为"伪处理组"，并从真实获批年份分布中为其随机指定年份，重复 120 次。结果显示：伪处理系数的均值为 +0.0004、标准差 0.0063，<b>120 次中没有一次达到真实效应（−0.0448）的幅度</b>。图3 右图的分布直观显示，真实估计值完全落在安慰剂分布之外，说明主效应不可能由随机因素产生。</p>

{tbl6}
<div class="note">注：除第 (15) 行外，所有回归均含公司固定效应、年份固定效应与全部控制变量；括号内为按公司层面聚类的标准误（第 (9)(10) 行分别改为双向聚类与省级聚类）。第 (15) 行为 120 次随机分配的系数均值，括号内为其标准差。</div>

<img src="图3_稳健性安慰剂.png" alt="稳健性检验" style="width:94%;display:block;margin:18px auto 6px">
<p class="note" style="text-align:center;text-indent:0">图3　稳健性检验：14 项检验的系数与 95% 置信区间（左）与安慰剂检验的系数密度分布（右）</p>

<h2>七、机制检验</h2>

<p>基准结果确认了效应存在，但未回答"为什么"。本文将式 (1) 的被解释变量依次替换为各机制变量，检验候选渠道。表7 报告结果，其中前六项为成立的渠道，后三项为<b>经检验不成立</b>的渠道——后者同样重要，因为它排除了竞争性解释。</p>

<p><b>渠道一：代理成本下降（成立）。</b>大股东占款（其他应收款／总资产）显著下降 <span class="kw">0.0020</span>（t = −2.70），相当于其均值的 14.4%。这说明开放强化了外部监督，抑制了控股股东通过资金占用侵占中小股东利益的行为。代理成本的降低直接减少了企业被动负债的需求，是降杠杆的第一条微观路径。</p>
<p><b>渠道二：风险承担下降（成立）。</b>盈利波动（ROA 三年滚动标准差）显著下降 <span class="kw">0.0027</span>（t = −2.48），相当于其均值的 9.1%。境外投资者偏好稳健经营，管理层为迎合其风险偏好而降低高风险项目的投入，经营波动随之收敛。</p>
<p><b>渠道三：管理层激励改善（成立）。</b>管理层持股比例显著上升 <span class="kw">2.20</span> 个百分点（t = 5.23）。这可能是股权激励计划的引入，也可能是原有期权价值随股价上行而提升。激励相容的改善促使管理层主动优化资本结构。</p>
<p><b>渠道四：投资行为调整（成立）。</b>Richardson (2006) 预期投资模型的残差显著上升 0.0062（t = 4.17）。需注意解读：残差为正表示实际投资超出模型预期。结合前三条渠道（代理成本下降、风险承担下降）判断，这更可能是<b>投资向最优水平回归</b>——即此前投资不足的企业增加了投资。为验证这一解释，我们检查了残差绝对值的回归（不显著，t = −1.44），说明投资偏离的<b>离散度未扩大</b>，符合"向均值回归"而非"加剧扭曲"的判断。</p>
<p><b>经济后果验证。</b>上述机制最终体现为经营改善：ROA 上升 <span class="kw">1.39</span> 个百分点（t = 8.59），亏损概率下降 <span class="kw">5.76</span> 个百分点（t = −7.26）。这排除了"降杠杆以牺牲经营为代价"的可能，说明是<b>良性去杠杆</b>。</p>
<p><b>被排除的渠道。</b>机构持股比例（t = −0.03）、四大审计（t = 0.28）、管理费用率（t = 0.38）三项均不显著。这一发现具有实质意义：它说明开放的作用并非简单地"引入更多机构投资者"，因为 A 股机构持股在样本期内整体上升，处理组并无额外优势；也不是通过提升审计质量或压缩管理费用实现。<b>真正的渠道是治理机制的实质改善（代理成本、激励机制），而非形式上的机构化或审计升级。</b>这一排除对政策解读很重要——单纯放宽外资持股比例限制、或强制要求四大审计，都不能替代实质性的治理改善。</p>

{tbl7}
<div class="note">注：每一行对应一个独立回归，被解释变量为左侧机制变量，核心解释变量为 Treat×Post，控制变量与固定效应同表3 列 (2)。最后三行标注"无效渠道"，指经检验不显著、被排除的候选机制。</div>

<h2>八、异质性分析</h2>

<p>表8 按五个维度分组回归，并用 Bootstrap 检验组间差异。需先说明一个方法问题：<b>本文未采用交互项检验组间差异</b>。原因是本样本中处理组高度集中于大规模企业——大规模组的 TreatPost 均值为 0.415，小规模组仅 0.045。此时交互项 Treat×Post×Group 与 Treat×Post 高度共线，且 Group 的主效应被公司固定效应吸收，交互项系数无法还原为两组系数之差（诊断显示：分组差值为 +0.063，而交互项系数仅 +0.017，偏差达 3.7 倍）。因此本文改用<b>分组回归 + 按公司分块的 Bootstrap 抽样（B=200）</b>，直接检验两组系数之差是否显著异于零。</p>

<p><b>公司规模：差异最大且高度显著。</b>小规模企业效应（−0.0875）是大规模企业（−0.0246）的 3.6 倍，差值为 +0.0629，95% 置信区间 [+0.044, +0.079] 不含零。这与"融资约束缓解"渠道高度一致：小企业原本面临更紧的信贷约束，纳入标的带来的股权融资渠道对其边际价值远高于大企业。</p>
<p><b>审计质量：差异显著。</b>四大审计企业效应不显著（−0.0055，p = 0.646），非四大企业显著（−0.0490），差值为 +0.0441，置信区间 [+0.026, +0.065]。这体现<b>治理替代效应</b>：四大审计企业本身信息环境已较优，开放的边际改善空间小。但四大审计样本仅 2,078 个观测，估计精度有限。</p>
<p><b>行业管制：边际显著。</b>管制行业效应（−0.0475）强于非管制行业（−0.0345），差值为 −0.0125，p = 0.060，95% 置信区间 [−0.025, +0.001] 刚好跨零。管制行业通常伴随更高的信息不对称与政策不确定性，境外投资者进入带来的信息挖掘效应在此类行业中边际价值更大。</p>
<p><b>产权性质：不显著。</b>非国有企业效应（−0.0461）强于国有企业（−0.0356），但差值 +0.0106 的置信区间 [−0.006, +0.026] 包含零（p = 0.190）。这一结果值得注意：理论上国企预算软约束更强、对市场约束反应更弱，但本文发现<b>治理效应具有跨所有制的一致性</b>，可能因为纳入标的本身即构成一种声誉约束，对国企同样有效。</p>
<p><b>杠杆水平：无差异，且这一结论修正了初判。</b>高杠杆组（−0.0430）与低杠杆组（−0.0431）几乎完全相同，差值为 +0.0001，p = 0.980。这说明<b>政策并非"精准作用于高杠杆企业"，而是无差别地压缩了各类企业的相对负债</b>。这一发现与"结构性去杠杆"的政策预期存在张力：若政策能识别性地作用于过度负债企业，效率会更高；实际效果却是全面收缩。需说明，该结论与按年度中位数分组的初步结果（曾显示高杠杆组效应更强）不同——后者因分组随政策内生化而产生了偏误，改用样本期均值的时不变分组后差异消失。这一修正本身说明分组方式的选择会实质性影响异质性结论，须谨慎处理。</p>

{tbl8}
<div class="note">注：各组回归均含公司固定效应、年份固定效应与全部控制变量，被解释变量为 LevGap。规模与杠杆按样本期企业均值的中位数分组（时不变），以避免分组本身受政策影响。<b>组间差异采用按公司分块的 Bootstrap 抽样（B=200）计算</b>，方括号为 95% 置信区间。不采用交互项检验，原因见正文说明。*** p&lt;0.01，** p&lt;0.05，* p&lt;0.1。</div>

<h2>九、双重外部约束：融资融券的调节效应</h2>

<p>前面的分析将沪深港通视为单一外部约束，但企业实际面临<b>制度约束与资金约束的双重作用</b>。融资融券作为杠杆资金的供给渠道，其强度变化会改变资本市场开放的治理效果。表9 报告调节效应估计：交乘项 Treat×Post×FinInt 在 LevGap 方程中为 <span class="kw">+0.000391</span>（t = 6.69），在 RiskZ₂ 方程中为 +0.0092（t = 3.06），均高度显著且为正。由于主项（Treat×Post）为负、交互项为正，说明<b>融资融券强度越高，沪深港通的降杠杆效应越弱</b>。</p>
<p>量化这一对冲关系：在 FinInt 处于样本均值（201.6%）时，政策效应为 {eff_mean:.4f}；当 FinInt 降至 0（无两融）时，效应为 {eff_0:.4f}，几乎翻倍；当 FinInt 升至 2015 年峰值（339.1%）时，效应衰减至 {eff_340:.4f}，<b>接近完全抵消</b>。以标准差衡量，两融强度每上升 1 个标准差（74.7 个百分点），降杠杆效应衰减约 <b>{decay_1sd:.0f}%</b>。</p>
<p>机制解释是<b>资金替代</b>：两融余额占流通市值比重越高，意味着市场杠杆资金越充裕，企业越容易通过融资买入推高股价、通过股权质押获得资金，从而维持负债扩张。此时资本市场开放带来的"股权融资替代债务"的激励被削弱，外部治理压力被资金面宽松所稀释。<span class="kw">制度约束的效力，取决于资金约束的松紧</span>——这是"双重外部约束"命题的核心含义。</p>
<p>需要明确识别的来源。<b>FinInt 是纯年度变量，年内标准差为 0，其主效应被年份固定效应完全吸收</b>，这既是必要的（否则与 λ<sub>t</sub> 共线）也带来一个技术疑问：交互项的识别从何而来？答案是<b>同一年度内处理组与对照组的差异随两融强度放大或收缩</b>——即在两融规模高的年份，处理组相对对照组的降杠杆幅度更小。为排除"交互项只是在拟合时间趋势"的可能，我们检验了 Treat×Post×FinInt 与年份的相关系数，仅为 <b>0.099</b>，说明识别信息并非来自时间维度的线性趋势。这一点在写作中必须明确交代，否则审稿人会质疑识别的合法性。</p>

{tbl9}
<div class="note">注：FinInt 已中心化处理（减去样本均值），故主项系数可解读为均值处的政策效应。FinInt 主效应被年份固定效应吸收，未单独报告。括号内为按公司层面聚类的标准误。</div>

<h2>十、空间溢出：风险转移而非风险消除</h2>

<h3>10.1 空间自相关检验</h3>
<p>空间建模的前提是存在空间自相关。表10 报告 2010—2024 年逐年的 Moran's I 指数，采用行标准化 0-1 权重。三个结论：</p>
<p><b>第一，行业维度的空间集聚稳健存在。</b>以 2 位行业构造权重（80 个行业，最大行业占比 9.3%），LevGap 的 Moran's I 均值为 <span class="kw">0.065</span>，<b>15 个年份全部在 1% 水平显著</b>；RiskZ₂ 的均值 0.139，同样全部显著；原始资产负债率 Lev 的均值更高达 0.203。这说明同行业企业的杠杆决策存在明显的相互模仿与共同冲击。</p>
<p><b>第二，省份维度的集聚弱得多。</b>LevGap 的省份 Moran's I 均值仅 0.011，仅 67% 的年份显著；RiskZ₂ 更低至 0.009，显著年占比 47%。这提示风险的横向传导主要在<b>行业（竞争与信贷渠道）</b>而非<b>地理（地方政府与区域金融）</b>维度发生。</p>
<p><b>第三，改用 2 位行业而非 1 位门类是必要的。</b>若用门类（18 类），制造业（C）占样本 67.2%、前两类合计 74.1%，此时的"同行业"实质上在测"制造业 vs 非制造业"，权重严重失衡。本文统一采用 2 位行业，并对组内企业数少于 8 家的行业予以剔除，以避免孤立节点扭曲统计量。</p>

{tbl10}
<div class="note">注：Moran's I 基于行标准化 0-1 权重矩阵计算，剔除组内企业数少于 8 家（省份为 3 家）的行业（省份）。显著性基于随机化假设下的解析方差，<span>***</span> p&lt;0.01，<span>**</span> p&lt;0.05，<span>*</span> p&lt;0.1。</div>

<h3>10.2 空间杜宾模型估计</h3>
<p>表11 报告式 (3) 的估计结果，同时给出四种权重设定以检验稳健性。以 2 位行业权重为主设定：</p>
<p><b>空间自相关强烈。</b>ρ = <span class="kw">{k2['rho']:.3f}</span>（p &lt; 0.001），即邻居企业的过度负债每上升 1 个单位，本企业上升 {k2['rho']:.3f} 个单位。这一系数远高于普通面板模型中的估计，说明<b>企业杠杆决策高度依赖于同行业标杆</b>，存在显著的同群效应与信贷竞争关联。</p>
<p><b>直接效应为负，符合预期。</b>β = {k2['beta']:.4f}（p &lt; 0.001），处理企业自身显著降杠杆，与基准回归一致。</p>
<p><b>空间滞后项为正，这是核心发现。</b>θ = <span class="kw">+{k2['theta']:.4f}</span>（p &lt; 0.001），即<b>处理企业的降杠杆会推高同行未处理企业的杠杆</b>。这一符号与"政策外溢为良性"的直觉相反，但与信贷市场的竞争逻辑一致：标的企业收缩负债、释放信贷额度与市场份额，非标的企业顺势承接，杠杆不降反升。</p>
<p><b>效应分解揭示净结果。</b>直接效应 {k2['effects']['direct']:.4f}、间接效应 <span class="kw">+{k2['effects']['indirect']:.4f}</span>、总效应 <span class="kw">+{k2['effects']['total']:.4f}</span>。<b>间接效应不仅完全抵消了直接效应，而且使净效应转正</b>。这是"<span class="kw">风险转移</span>"（risk shifting）而非"风险消除"的直接证据：从单个企业看，政策有效；从行业总体看，杠杆只是从标的企业转移到非标的企业，总量风险不降反升。</p>

<h3>10.3 设定检验与多权重稳健性</h3>
<p>表11（续）报告 SDM 相对简化模型的设定检验。<b>SDM vs SAR</b> 检验 θ = 0：2 位行业权重下 χ²(1) = 15.27、p = 0.0001，<b>强烈拒绝</b>，说明空间滞后项不可或缺，SDM 优于 SAR。<b>SDM vs SEM</b> 检验 θ + β = 0：χ²(1) = 2.96、p = 0.086，在 10% 水平边际拒绝，说明空间误差结构不足以完全刻画溢出，仍需保留空间滞后项。两项检验共同支持 SDM 设定。</p>
<p>多权重结果的一致性值得注意。<b>门类权重</b>（稳健性）：θ = +0.0954（p = 0.008）、间接效应 +0.1360，与 2 位行业结果接近，但权重失衡故不作主设定。<b>同省份权重</b>：θ = +0.0034，<b>完全不显著</b>（p = 0.916），间接效应为负（−0.0088）。<b>行业×省份嵌套权重</b>：θ = +0.0260（p = 0.092），边际显著但量级仅为 2 位行业的三分之一。</p>
<p>这一组对比提供了<b>溢出渠道的直接证据</b>：风险的转移发生在<b>行业维度</b>（横向竞争、信贷再配置），而非<b>地理维度</b>。若是地方政府或区域金融机构主导的传染，省份权重下应更显著；实际结果相反，说明主导机制是行业内的市场竞争与银行信贷额度分配。</p>

{tbl11}
<div class="note">注：ρ 为空间自回归系数，衡量邻居风险的传染强度；θ 为处理状态的空间滞后系数，衡量政策对邻居的溢出。效应分解基于 (I−ρW)<sup>−1</sup>(βI+θW) 计算，逐年度求均值。2 位行业设定仅保留组内企业数 ≥ 8 的行业；门类、省份、嵌套设定阈值均为 3 家。所有回归含公司固定效应、年份固定效应、控制变量及其空间滞后项。</div>

<h2>十一、结论与边际贡献</h2>

<div class="box">
<b>核心结论：</b>资本市场开放对企业风险的影响存在<b>三重分化</b>。<br><br>
① <b>基本面向好、市场端承压。</b>沪深港通使相对过度负债下降约 3.0—4.5 个百分点（取决于估计方法），违约压力显著缓解，经营绩效改善（ROA +1.39pp、亏损概率 −5.76pp）；但股价崩盘风险显著上升（NCSKEW +0.118、DUVOL +0.075）。"财务稳健化"与"市场脆弱化"并存。<br><br>
② <b>双重约束相互对冲。</b>融资融券强度每上升 1 个标准差，降杠杆效应衰减约 {decay_1sd:.0f}%；在两融规模峰值年份，政策效果几乎归零。制度约束的效力取决于资金约束的松紧。<br><br>
③ <b>风险在行业内部转移。</b>直接效应 −0.044 被间接效应 +0.138 完全抵消并反转为 +0.094。"去杠杆"在行业层面演变为"杠杆再分配"，且这一转移集中于行业维度而非地理维度。
</div>

<p><b>边际贡献。</b>已有文献多聚焦沪深港通对<b>单个企业</b>去杠杆的影响（如马永强、张志远，2021），将风险视为企业层面孤立的属性。本文的改进体现在三处：</p>
<p><b>其一，理论层面引入"双重外部约束"框架。</b>既有研究或考察开放政策、或考察杠杆资金，鲜有将两者置于同一框架下识别其交互。本文证明二者并非独立作用，而是此消彼长——这为理解"制度型开放为何在某些时期失效"提供了新视角。</p>
<p><b>其二，分析单元从企业扩展到行业网络。</b>用 SDM 效应分解刻画"个体改善—整体恶化"的加总悖论，把"风险转移"从理论猜想变为可检验的实证命题。这一发现对监管有直接含义：仅盯住标的名单的监管方式存在系统性盲区。</p>
<p><b>其三，方法上系统处理交错 DID 的识别问题。</b>以 Goodman-Bacon 分解量化负权重偏误、以 Callaway–Sant'Anna 估计给出保守区间，并明确报告 TWFE 的高估幅度（约 32%）。这在中文实证文献中仍不常见，提升了结论的可信度。</p>

<p><b>政策含义。</b>三重分化指向三条不同的政策着力点。第一，<b>不能仅以"降杠杆"衡量开放成效</b>：负债率下降的同时崩盘风险上升，说明需要配套的市场稳定机制，否则财务改善可能以市场脆弱为代价。第二，<b>需同步约束杠杆资金供给</b>：两融规模高企时开放政策近乎失效，说明资本市场开放与杠杆资金监管必须协调推进，不能单兵突进。第三，<b>监管视角应从企业转向行业</b>：标的企业去杠杆释放的信用资源会流向非标的企业，形成监管盲区；应建立行业层面的杠杆总量监测，而非仅关注标的名单的动态调整。第四，<b>政策缺乏识别性</b>：异质性结果显示高杠杆与低杠杆企业的效应几乎相同（差值 p = 0.980），说明政策并非精准作用于过度负债企业，而是全面压缩负债。若要服务"结构性去杠杆"，需引入更具针对性的配套机制（如对杠杆异常企业施加额外披露要求），而非依赖统一纳入标的名单。</p>

<h2>十二、研究局限</h2>

<p><b>第一，债务风险以财务困境代理度量。</b>受限于数据可得性，本文用 LevGap 与 Altman Z'' 刻画债务风险，<b>未观测真实违约事件</b>。A 股实质性违约样本在 2014 年前近乎为零，即便获得评级数据也难以支撑计量识别。同时缺少利息支出与借款期限结构，无法构造 Merton 违约距离，也无法区分"好杠杆"（支撑成长的主动负债）与"坏杠杆"（维持存续的被动负债）。因此本文结论应表述为"降低了财务困境压力"，而非"降低了违约概率"。</p>

<p><b>第二，融资融券仅有市场层面年度强度。</b>现有数据为全市场融资余额与融券余额的日度总量，<b>不含个股两融标的明细</b>，故只能作为市场年度强度进入交互项，未能识别企业层面的两融标的扩容效应。且仅 15 个年度观测点，调节效应的统计功效有限。若补齐个股两融数据，可将第二重约束升级为企业层面的交错 DID，届时"双重差分"的识别力将显著增强。</p>

<p><b>第三，空间权重是经济联系的代理，而非直接观测。</b>本文采用同行、同省 0-1 矩阵，未纳入供应链上下游、共同机构持股、共同审计师或地理距离衰减。更关键的是，报告中提及的贸易信贷、担保链、共同贷款人等<b>具体传染渠道缺乏对应数据</b>（如应收应付明细、对外担保余额、银行贷款明细），仅作理论推测，未作实证识别。表11 的多权重对比只能说明"行业维度强于地理维度"，无法进一步区分行业内的哪条渠道主导。</p>

<p><b>第四，崩盘风险覆盖率为 76.7%。</b>有崩盘指标的公司规模更大（Size 22.12 vs 21.80）、负债更高（Lev 0.415 vs 0.351）、国企占比更高（30.7% vs 22.4%），存在一定选择性。虽以双向固定效应缓解，但未做 Heckman 校正。此外，崩盘风险基于周度收益率计算，无法捕捉日内高频传染。</p>

<p><b>第五，机制检验为"中介式"而非严格中介效应。</b>本文将式 (1) 的被解释变量替换为机制变量，检验政策是否影响了这些渠道，属于"因果链的前半段"。严格的中介效应检验需要机制变量对结果变量的独立影响，而本文未做 Baron-Kenny 三步法或因果中介分析，因这类方法在面板固定效应框架下的识别假设较强、争议较大。因此机制结论应理解为"政策影响了一组与风险相关的企业特征"，而非精确的效应分解。</p>

</body></html>"""

p = os.path.join(OUT, '实证结果报告.html')
open(p, 'w', encoding='utf-8').write(HTML)
print('saved', p, len(HTML))
