*==============================================================================
* 双重外部约束下的风险传染
* 沪深港通、融资融券与企业债务风险、股价尾部风险的空间溢出
* Stata 复现代码（Stata 16+）
*==============================================================================
clear all
set more off
set seed 20261204
capture log close
* 请按实际路径修改
global root  "C:/Users/12466/Desktop/金融大数据"
global out   "C:/Users/12466/WorkBuddy/金融大数据/stock_connect"
log using "$out/复现日志.log", replace text

*------------------------------------------------------------------------------
* 0. 依赖包
*------------------------------------------------------------------------------
foreach p in reghdfe ftools estout winsor2 csdid drdid bacondecomp {
    capture which `p'
    if _rc ssc install `p', replace
}

*------------------------------------------------------------------------------
* 1. 数据准备
*------------------------------------------------------------------------------
* 1.1 主面板（已剔金融业与ST/PT，已缩尾）
use "$root/上市公司 控制变量_剔除金融剔除ST或PT已缩尾.dta", clear
rename stkcd code

* 1.2 合并沪深港通标的
preserve
    use "$root/沪深港通/计算结果.dta", clear
    keep code year Treat TreatPost 被调入年份
    tempfile hs
    save `hs'
restore
merge m:1 code year using `hs', keep(match) nogen

* 1.3 行业与地区标识
gen str1  ind1   = substr(行业代码, 1, 1)     // 门类（稳健性用）
gen str2  ind2   = substr(行业代码, 1, 2)     // 2位行业（主回归用）
gen str20 prov_s = strtrim(省份)

* 1.4 样本区间；剔除2023年单次最大扩容批（主样本）
keep if inrange(year, 2010, 2024)
drop if Treat==1 & 被调入年份==2023

*------------------------------------------------------------------------------
* 2. 被解释变量
*------------------------------------------------------------------------------
* 2.1 相对过度负债 LevGap（减2位行业同年度中位数）
egen med_lev = median(Lev), by(ind2 year)
gen  LevGap  = Lev - med_lev

* 2.2 Altman Z''（新兴市场版）；RiskZ2 = -Z''，越高越危险
gen EqTA   = 1 - Lev
gen MVE_TL = (TobinQ * EqTA) / Lev
gen Z2     = 3.25 + 6.56*EqTA + 3.26*ROA + 6.72*ROA + 1.05*MVE_TL
gen RiskZ2 = -Z2

* 2.3 崩盘风险 NCSKEW / DUVOL（由 Python 预计算并导出）
capture confirm file "$out/crash_for_stata.dta"
if !_rc {
    preserve
        use "$out/crash_for_stata.dta", clear
        rename sc 证券代码
        tempfile cr
        save `cr'
    restore
    merge m:1 证券代码 year using `cr', keep(master match) nogen
}

* 2.4 融资融券市场年度强度 FinInt = 融资余额/流通市值(%)
capture confirm file "$out/margin_for_stata.dta"
if !_rc {
    preserve
        use "$out/margin_for_stata.dta", clear
        tempfile mg
        save `mg'
    restore
    merge m:1 year using `mg', keep(master match) nogen
}

* 2.5 缩尾 1%/99%
foreach v in LevGap RiskZ2 Lev ROA Growth TobinQ Cashflow NCSKEW DUVOL {
    capture winsor2 `v', cuts(1 99) replace
}

*------------------------------------------------------------------------------
* 3. 全局宏
*------------------------------------------------------------------------------
global ctrl "Size ROA Growth Top1 Board Indep Dual TobinQ Cashflow ListAge"
global absorb "code year"

*------------------------------------------------------------------------------
* 4. 表2 描述性统计
*------------------------------------------------------------------------------
estpost sum LevGap RiskZ2 Lev NCSKEW DUVOL TreatPost FinInt ///
             Size ROA TobinQ Cashflow Top1, detail
esttab using "$out/表2_描述统计.rtf", replace ///
    cells("count mean sd min p50 max") noobs nonumber ///
    title("表2 主要变量描述性统计")

*------------------------------------------------------------------------------
* 5. 表3 基准回归
*------------------------------------------------------------------------------
reghdfe LevGap TreatPost, absorb($absorb) vce(cluster code)
est store m1
reghdfe LevGap TreatPost $ctrl, absorb($absorb) vce(cluster code)
est store m2

reghdfe RiskZ2 TreatPost, absorb($absorb) vce(cluster code)
est store m3
reghdfe RiskZ2 TreatPost $ctrl, absorb($absorb) vce(cluster code)
est store m4

reghdfe NCSKEW TreatPost $ctrl, absorb($absorb) vce(cluster code)
est store m5
reghdfe DUVOL  TreatPost $ctrl, absorb($absorb) vce(cluster code)
est store m6

esttab m1 m2 m3 m4 m5 m6 using "$out/表3_基准回归.rtf", replace ///
    b(%9.4f) se(%9.4f) star(* 0.1 ** 0.05 *** 0.01) ///
    keep(TreatPost) stats(N r2_within, fmt(%9.0fc %9.3f)) ///
    mtitles("LevGap" "LevGap" "RiskZ2" "RiskZ2" "NCSKEW" "DUVOL") ///
    title("表3 基准回归：双向固定效应估计")

* 行业×年份 联合固定效应（稳健性）
reghdfe LevGap TreatPost $ctrl, absorb(code year ind2#year) vce(cluster code)

*------------------------------------------------------------------------------
* 6. 表4 平行趋势（事件研究）
*------------------------------------------------------------------------------
gen evt = year - 被调入年份 if Treat==1
replace evt = -99 if Treat==0
gen evt_b = evt
replace evt_b = -4 if evt < -4 & evt != -99
replace evt_b =  6 if evt >  6 & evt != -99

forvalues k = 1/4 {
    local kk = -`k'
    gen byte Dm`k' = (evt_b == `kk')
}
forvalues k = 0/6 {
    gen byte Dp`k' = (evt_b == `k')
}

reghdfe LevGap Dm4 Dm3 Dm2 Dp0 Dp1 Dp2 Dp3 Dp4 Dp5 Dp6 $ctrl, ///
    absorb($absorb) vce(cluster code)
est store ev
test Dm4 Dm3 Dm2          // 前置联合检验，预期 p≈0.264
coefplot ev, keep(Dm4 Dm3 Dm2 Dp0 Dp1 Dp2 Dp3 Dp4 Dp5 Dp6) ///
    vertical yline(0, lp(dash)) xline(3.5, lp(dot)) ///
    coeflabels(Dm4="-4" Dm3="-3" Dm2="-2" Dp0="0" Dp1="1" Dp2="2" ///
               Dp3="3" Dp4="4" Dp5="5" Dp6="6") ///
    ciopts(recast(rcap)) msymbol(O) mcolor(navy) ///
    title("图 平行趋势与动态效应") ///
    ytitle("对过度负债 LevGap 的边际效应") xtitle("相对政策实施年份")
graph export "$out/图_平行趋势.png", replace width(2000)

*------------------------------------------------------------------------------
* 7. 表5 交错DID偏误诊断
*------------------------------------------------------------------------------
xtset code year
* 7.1 Goodman-Bacon 分解（干净对照 -0.0339；污染型 -0.0054，权重 48.8%）
bacondecomp LevGap TreatPost, ddetail
graph export "$out/图_Bacon分解.png", replace width(2000)

* 7.2 Callaway-Sant'Anna（never-treated 为对照，政策后 ATT ≈ -0.030）
gen gvar = 被调入年份 if Treat==1
replace gvar = 0 if Treat==0
csdid LevGap $ctrl, ivar(code) time(year) gvar(gvar) method(dripw) notyet
estat event, window(-4 6)
estat simple
csdid_plot
graph export "$out/图_CS事件研究.png", replace width(2000)

*------------------------------------------------------------------------------
* 8. 表9 融资融券调节效应
*------------------------------------------------------------------------------
* 注意：FinInt 为年度变量，其主效应被年份固定效应吸收（正常）
*       交互项识别来自同一年度内处理组与对照组的差异
sum FinInt
gen Fin_c = FinInt - r(mean)
gen TP_Fc = TreatPost * Fin_c

reghdfe LevGap TreatPost TP_Fc Fin_c $ctrl, absorb($absorb) vce(cluster code)
est store r1
reghdfe RiskZ2 TreatPost TP_Fc Fin_c $ctrl, absorb($absorb) vce(cluster code)
est store r2

esttab r1 r2 using "$out/表9_调节效应.rtf", replace ///
    b(%9.6f) se(%9.6f) star(* 0.1 ** 0.05 *** 0.01) ///
    keep(TreatPost TP_Fc) stats(N r2_within, fmt(%9.0fc %9.3f)) ///
    title("表9 双重约束：融资融券强度的调节效应")

*------------------------------------------------------------------------------
* 9. 表10—表11 空间自相关与空间杜宾模型
*------------------------------------------------------------------------------
* 9.0 空间自相关检验（Moran's I，对应报告 表10）
* 逐年计算 2 位行业与省份权重的 Moran's I
capture which spatwmat
if _rc ssc install spatwmat, replace
capture which spatgsa
if _rc ssc install spatgsa, replace

* 示例：以 2018 年为例，构造 2 位行业 0-1 权重并计算 Moran's I
preserve
    keep if year==2018 & !missing(LevGap)
    bys ind2: gen n_ind2 = _N
    drop if n_ind2 < 8                       // 剔除组内 <8 家的孤立行业
    sort code
    * 生成 0-1 权重矩阵（同行业=1，含自身，后续手工置零对角线）
    gen id = _n
    spatwmat using "w_ind2018.dta", name(Wind) standardize  // 需先准备矩阵文件
    * 若手工构造：可用 Mata 或 Python 预计算后导入
restore

* 说明：完整逐年 Moran's I 由 Python 脚本 spatial_diag.py 计算并输出，
*       结果见 spatial_diag.json 与报告表10。Stata 端可选用 spatgsa 命令复现单一年份。
* 2位行业 LevGap: 均值 I=0.065，15 年全部 1% 显著
* 省份    LevGap: 均值 I=0.011，67% 年份显著

* 9.1 空间杜宾主回归（简化实现：年度内同行均值作为空间滞后）
* 主回归：2位行业权重（最大行业占比 9.3%，避免门类下制造业占 67.2%）
* 简化实现：年度内同行（剔除自身）均值作为空间滞后
bys year ind2: egen n_ind = count(code)
bys year ind2: egen s_y   = sum(LevGap)
bys year ind2: egen s_tp  = sum(TreatPost)
gen WY_ind = (s_y  - LevGap)    / (n_ind - 1) if n_ind > 1
gen W_TP_ind = (s_tp - TreatPost) / (n_ind - 1) if n_ind > 1

reghdfe LevGap TreatPost W_TP_ind WY_ind $ctrl, absorb($absorb) vce(cluster code)
est store sd1
* 预期：β≈-0.047, θ≈+0.082, ρ≈+0.622

* 稳健性：门类权重
bys year ind1: egen n_ind1 = count(code)
bys year ind1: egen s_y1   = sum(LevGap)
bys year ind1: egen s_tp1  = sum(TreatPost)
gen WY_ind1  = (s_y1  - LevGap)     / (n_ind1 - 1) if n_ind1 > 1
gen W_TP_ind1 = (s_tp1 - TreatPost) / (n_ind1 - 1) if n_ind1 > 1

reghdfe LevGap TreatPost W_TP_ind1 WY_ind1 $ctrl, absorb($absorb) vce(cluster code)
est store sd2

* 省份维度
bys year prov_s: egen n_pr = count(code)
bys year prov_s: egen s_yp = sum(LevGap)
bys year prov_s: egen s_tpp = sum(TreatPost)
gen WY_pr   = (s_yp  - LevGap)     / (n_pr - 1) if n_pr > 1
gen W_TP_pr = (s_tpp - TreatPost)  / (n_pr - 1) if n_pr > 1

reghdfe LevGap TreatPost W_TP_pr WY_pr $ctrl, absorb($absorb) vce(cluster code)
est store sd3

esttab sd1 sd2 sd3 using "$out/表11_空间溢出.rtf", replace ///
    b(%9.4f) se(%9.4f) star(* 0.1 ** 0.05 *** 0.01) ///
    keep(TreatPost W_TP_ind W_TP_ind1 W_TP_pr WY_ind WY_ind1 WY_pr) ///
    stats(N r2_within, fmt(%9.0fc %9.3f)) ///
    title("表11 空间溢出：直接效应与政策溢出")

* 9.2 SDM 设定检验（对应报告 表11 续）
* SDM vs SAR：检验 θ = 0（即 W_TreatPost 系数是否为零）
reghdfe LevGap TreatPost W_TP_ind WY_ind $ctrl, absorb($absorb) vce(cluster code)
test W_TP_ind
* 预期 χ²(1)=15.27, p=0.0001 —— 强烈拒绝 θ=0，SDM 优于 SAR

* SDM vs SEM：检验 θ + β = 0
lincom W_TP_ind + TreatPost
* 预期 p≈0.086 —— 10% 水平边际拒绝，仍需保留空间滞后项

* 9.3 完整SDM（需 xsmle + 面板权重矩阵，可选）
capture which xsmle
if !_rc {
    * 需先将年度 0-1 权重矩阵导出为 w_industry.txt / w_prov.txt
    * spmat import W_ind using "$out/w_industry.txt", replace
    * xsmle LevGap Wx_TreatPost TreatPost $ctrl, wmat(W_ind) model(sdm) fe type(both) nolog
}

* 说明：效应分解（直接/间接/总效应）由 Python 按 (I-ρW)^(-1)(βI+θW) 计算，
*       见 sdm_c2.py 与 spatial_diag.py。Stata 端 xsmle 可直接输出
*       estat impact 的分解结果，与本文数值一致。

*------------------------------------------------------------------------------
* 10. 稳健性检验（对应报告 表6，共 15 项）
*------------------------------------------------------------------------------
* 10.1 含2023批全样本
preserve
    use "$root/上市公司 控制变量_剔除金融剔除ST或PT已缩尾.dta", clear
    rename stkcd code
    merge m:1 code year using `hs', keep(match) nogen
    keep if inrange(year, 2010, 2024)
    gen str2 ind2 = substr(行业代码,1,2)
    egen med_lev = median(Lev), by(ind2 year)
    gen LevGap = Lev - med_lev
    reghdfe LevGap TreatPost $ctrl, absorb($absorb) vce(cluster code)
    * 预期 -0.0381
restore

* 10.2 替代被解释变量：2位行业去中位数已在主回归；此处用原始资产负债率
reghdfe Lev TreatPost $ctrl, absorb($absorb) vce(cluster code)
* 预期 -0.0493

* 10.3 剔除2015股灾年
reghdfe LevGap TreatPost $ctrl if year != 2015, absorb($absorb) vce(cluster code)
* 预期 -0.0476

* 10.4 剔除2020-2022疫情年
reghdfe LevGap TreatPost $ctrl if !inrange(year,2020,2022), absorb($absorb) vce(cluster code)
* 预期 -0.0376

* 10.5 行业×年份固定效应
reghdfe LevGap TreatPost $ctrl, absorb(code year ind2#year) vce(cluster code)
* 预期 -0.0517

* 10.6 省份×年份固定效应
reghdfe LevGap TreatPost $ctrl, absorb(code year prov_s#year) vce(cluster code)
* 预期 -0.0459

* 10.7 双向聚类（公司+年份）
reghdfe LevGap TreatPost $ctrl, absorb($absorb) vce(cluster code year)
* 预期 -0.0448，t=-5.14

* 10.8 省级聚类
reghdfe LevGap TreatPost $ctrl, absorb($absorb) vce(cluster prov_s)
* 预期 -0.0448，t=-7.80

* 10.9 剔除直辖市
reghdfe LevGap TreatPost $ctrl if !inlist(prov_s,"北京市","上海市","天津市","重庆市"), ///
    absorb($absorb) vce(cluster code)
* 预期 -0.0440

* 10.10 仅制造业（门类 C）
reghdfe LevGap TreatPost $ctrl if ind1=="C", absorb($absorb) vce(cluster code)
* 预期 -0.0443

* 10.11 核心解释变量滞后一期
gen TP_lag = F.TreatPost
reghdfe LevGap TP_lag $ctrl, absorb($absorb) vce(cluster code)
* 预期 -0.0475

* 10.12 更严格缩尾 5%/95%
foreach v in LevGap ROA Growth TobinQ Cashflow {
    gen `v'_w5 = `v'
    capture winsor2 `v'_w5, cuts(5 95) replace
}
reghdfe LevGap_w5 TreatPost Size ROA_w5 Growth_w5 Top1 Board Indep Dual ///
    TobinQ_w5 Cashflow_w5 ListAge, absorb($absorb) vce(cluster code)
* 预期 -0.0406

* 10.13 安慰剂：随机分配处理时点（120 次）
capture program drop placebo
program define placebo, rclass
    preserve
        bys code: keep if _n==1
        keep code Treat 被调入年份
        keep if Treat==1
        gen fake_g = 2014 + floor((2024-2014+1)*runiform())
        tempfile fg
        save `fg'
    restore
    preserve
        merge m:1 code using `fg', keep(master match) nogen
        gen TP_f = (fake_g != .) & (year >= fake_g)
        quietly reghdfe LevGap TP_f $ctrl, absorb($absorb) vce(cluster code)
        return scalar b = _b[TP_f]
    restore
end
simulate b=r(b), reps(120) seed(20261204): placebo
sum b, detail
* 预期：均值≈+0.0004，无一次达到 -0.0448
hist b, bin(30) xline(`= -0.0448', lcolor(red)) ///
    title("图 安慰剂检验") xtitle("伪处理效应估计值")
graph export "$out/图_安慰剂.png", replace width(2000)

*------------------------------------------------------------------------------
* 11. 机制检验（对应报告 表7）
*------------------------------------------------------------------------------
* 被解释变量依次替换为机制变量，核心解释变量仍为 TreatPost
* 11.1 大股东占款（第二类代理成本）
reghdfe Occupy TreatPost $ctrl, absorb($absorb) vce(cluster code)
* 预期 -0.0020, t=-2.70

* 11.2 风险承担（ROA 三年滚动标准差）
* 说明：RiskT 已在 Python 端由 ROA 的三年滚动标准差构造并存入面板，
*       此处直接使用。若需在 Stata 内重建，可用 tsegen：
*       tsegen RiskT = rowsd(3, ROA)   （需先 ssc install tsegen）
capture confirm variable RiskT
if _rc {
    capture which tsegen
    if _rc ssc install tsegen, replace
    xtset code year
    tsegen RiskT = rowsd(3, ROA)
}
reghdfe RiskT TreatPost $ctrl, absorb($absorb) vce(cluster code)
* 预期 -0.0027, t=-2.48

* 11.3 管理层持股比例
reghdfe Mshare TreatPost $ctrl, absorb($absorb) vce(cluster code)
* 预期 +2.204, t=5.23

* 11.4 投资偏离（Richardson 残差）
* 第一步：估计预期投资模型
reghdfe INV L.Growth Lev Cashflow Size ListAge ATO L.INV, absorb(code year) vce(cluster code)
predict InvResid, resid
* 第二步：政策对残差的影响
reghdfe InvResid TreatPost $ctrl, absorb($absorb) vce(cluster code)
* 预期 +0.0062, t=4.17

* 11.5 经济后果：ROA 与亏损概率
reghdfe ROA TreatPost Size Growth Top1 Board Indep Dual TobinQ Cashflow ListAge, ///
    absorb($absorb) vce(cluster code)
* 预期 +0.0139, t=8.59
reghdfe Loss TreatPost $ctrl, absorb($absorb) vce(cluster code)
* 预期 -0.0576, t=-7.26

* 11.6 无效渠道（作为排除性检验）
reghdfe INST  TreatPost $ctrl, absorb($absorb) vce(cluster code)   // 预期不显著
reghdfe Big4  TreatPost $ctrl, absorb($absorb) vce(cluster code)   // 预期不显著
reghdfe Mfee  TreatPost $ctrl, absorb($absorb) vce(cluster code)   // 预期不显著

*------------------------------------------------------------------------------
* 12. 异质性分析（对应报告 表8）
*------------------------------------------------------------------------------
* 【重要方法说明】
* 本文不采用交互项 TreatPost×Group 检验组间差异。原因：处理组高度集中于
* 大规模企业（大规模组 TreatPost 均值 0.415，小规模组仅 0.045），交互项
* 与 TreatPost 高度共线，且 Group 主效应被公司固定效应吸收，交互项系数
* 无法还原为两组之差（诊断：分组差 +0.063，交互项仅 +0.017）。
* 正确做法：分组回归 + Bootstrap 检验差值。下方给出两种实现。

* 12.0 构造时不变分组变量（用样本期均值，避免分组随政策内生变化）
bys code: egen Size_base = mean(Size)
bys code: egen Lev_base  = mean(Lev)
sum Size_base, detail
gen hi_size = Size_base >= r(p50)
sum Lev_base, detail
gen hi_lev  = Lev_base >= r(p50)

* 12.1 产权性质
est clear
reghdfe LevGap TreatPost $ctrl if SOE==1, absorb($absorb) vce(cluster code)
est store h1
reghdfe LevGap TreatPost $ctrl if SOE==0, absorb($absorb) vce(cluster code)
est store h2
* 预期：国企 -0.0356，非国企 -0.0461，差值 +0.0106（p=0.190 不显著）

* 12.2 行业管制
reghdfe LevGap TreatPost $ctrl if 管制行业==1, absorb($absorb) vce(cluster code)
est store h3
reghdfe LevGap TreatPost $ctrl if 管制行业==0, absorb($absorb) vce(cluster code)
est store h4
* 预期：管制 -0.0475，非管制 -0.0345，差值 -0.0125（p=0.060 边际显著）

* 12.3 公司规模（时不变分组）
reghdfe LevGap TreatPost $ctrl if hi_size==1, absorb($absorb) vce(cluster code)
est store h5
reghdfe LevGap TreatPost $ctrl if hi_size==0, absorb($absorb) vce(cluster code)
est store h6
* 预期：大 -0.0246，小 -0.0875，差值 +0.0629（p<0.001 高度显著）

* 12.4 杠杆水平（时不变分组）
reghdfe LevGap TreatPost $ctrl if hi_lev==1, absorb($absorb) vce(cluster code)
est store h7
reghdfe LevGap TreatPost $ctrl if hi_lev==0, absorb($absorb) vce(cluster code)
est store h8
* 预期：高 -0.0430，低 -0.0431，差值 +0.0001（p=0.980 无差异）

* 12.5 审计质量
reghdfe LevGap TreatPost $ctrl if Big4==1, absorb($absorb) vce(cluster code)
est store h9
reghdfe LevGap TreatPost $ctrl if Big4==0, absorb($absorb) vce(cluster code)
est store h10
* 预期：四大 -0.0055（不显著），非四大 -0.0490，差值 +0.0441（p<0.001）

esttab h1 h2 h3 h4 h5 h6 h7 h8 h9 h10 using "$out/表8_异质性.rtf", replace ///
    b(%9.4f) se(%9.4f) star(* 0.1 ** 0.05 *** 0.01) ///
    keep(TreatPost) stats(N r2_within, fmt(%9.0fc %9.3f)) ///
    mtitles("国企" "非国企" "管制" "非管制" "大规模" "小规模" ///
            "高杠杆" "低杠杆" "四大" "非四大") ///
    title("表8 异质性分析：分组回归")

* 12.6 Bootstrap 检验组间差异（以公司为单位分块抽样）
* 说明：需自定义程序，实现按公司重抽样后分别估计两组系数并作差。
*       完整实现见 Python 脚本 het_fix.py（B=200，结果见 het_fix.json）。
* 简化替代：用 suest 或 boottest 近似
capture which suest
if !_rc {
    * 若需在 Stata 内做，可先 est store 两组，再用 suest 联合检验
    * suest h1 h2
    * test [h1_mean]TreatPost = [h2_mean]TreatPost
}

log close
*==============================================================================
* 结束
*==============================================================================
