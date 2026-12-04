# 上传步骤说明（UPLOAD_STEPS）

本项目已上传至：**https://github.com/cd-06/1**

账号：`cd-06`　｜　邮箱：`1246691777@qq.com`　｜　默认分支：`main`

---

## 一、仓库结构

上传后仓库内的目录如下：

```
1/
├── README.md                     仓库首页说明：结论、结构、方法与局限
├── .gitignore
├── index.html                    原示例页面（保留）
├── UPLOAD_STEPS.md               ← 本文档：上传与复现步骤
├── github_upload.py              ← 上传脚本（API 方式）
├── 报告与图表/
│   ├── 实证结果报告.html          主交付物：12 章 / 12 表 / 3 图
│   ├── 图1_基准回归结果.png       四联图（基准/动态/调节/空间）
│   ├── 图2_基准系数森林图.png     论文用单图
│   ├── 图3_稳健性安慰剂.png       稳健性 + 安慰剂分布
│   └── 数据支撑度审计清单.md       数据缺口审计
├── 代码/
│   ├── prep_final.py             面板构建
│   ├── crash_fast.py             崩盘风险（NCSKEW/DUVOL）
│   ├── risk_full.py              基准回归 / 调节效应 / 崩盘风险
│   ├── rebuild_bacon.py          Goodman-Bacon 分解 + CS 估计
│   ├── rebuild_event.py          事件研究（平行趋势）
│   ├── build_report.py           生成 HTML 报告
│   ├── robust.py                 15 项稳健性检验
│   ├── mech.py                   机制检验 + 异质性
│   ├── het_fix.py                分组回归 + Bootstrap 差异检验
│   ├── spatial_diag.py           Moran's I + SDM 设定检验
│   ├── sdm_c2.py                 空间杜宾（2 位行业权重）
│   ├── plot_robust.py            图3 绘制
│   └── 风险传染_复现代码.do        Stata 复现代码（498 行）
├── 数据说明/
│   └── 变量字典.md                全部变量定义、构造与数据陷阱
└── 结果数据/
    ├── risk_results.json         基准/调节/崩盘回归结果
    ├── robust.json               稳健性检验结果
    ├── mech.json                 机制与异质性结果
    ├── het_fix.json              Bootstrap 组间差异
    ├── spatial_diag.json         Moran's I 与 SDM 多权重结果
    ├── sdm_c2.json               空间杜宾效应分解
    ├── bacon_levgap.csv          Goodman-Bacon 分解
    ├── cs_levgap.csv             Callaway–Sant'Anna 估计
    ├── event_levgap.csv          事件研究（LevGap）
    ├── event_riskz2.csv          事件研究（RiskZ₂）
    ├── crash.csv                 崩盘风险面板（33,746 公司-年）
    ├── crash_for_stata.dta       Stata 用崩盘数据
    └── margin_for_stata.dta      Stata 用两融数据
```

**未上传**（体积过大，可本地保留或另存网盘）：
- `weekly/`（55MB，3,359 只股票的周度收益率原始数据）
- `panel_final.pkl`（29MB，完整分析面板）
- `panel.pkl` / `panel2.pkl` / `panel3.pkl`（中间面板）

---

## 二、上传步骤（逐个执行）

### 方式 A：Web 页面上传（最直观，适合少量文件）

1. 浏览器打开 https://github.com/cd-06/1
2. 点击页面中部 **Add file** → **Upload files**
3. 把 `报告与图表`、`代码`、`结果数据` 三个文件夹**整个拖入**虚线框
   - 注意：GitHub 网页支持拖拽文件夹，会自动保留目录结构
   - 单次上传上限 100 个文件 / 单文件 25MB，本项目 29 个文件、合计 3.94MB，一次即可
4. 页面下方 **Commit changes** 区域填写：
   - 标题：`上传实证研究项目：双重外部约束下的风险传染`
   - 描述：`报告 11 表 3 图 + Python/Stata 代码 + 结果数据`
5. 确认提交分支为 **main**，点击绿色 **Commit changes**
6. 等待进度条完成，刷新页面即可看到目录

### 方式 B：命令行 git（推荐，可版本管理）

> 前提：`github.com:443` 可访问。本机当前网络环境下该端口被阻断，
> 若在你的个人电脑上操作则通常正常。

```bash
# 1. 进入本地项目目录
cd "C:/Users/12466/WorkBuddy/金融大数据/_upload"

# 2. 初始化仓库
git init
git branch -M main

# 3. 配置身份（首次使用需执行）
git config user.name  "cd-06"
git config user.email "1246691777@qq.com"

# 4. 关联远程仓库
git remote add origin https://github.com/cd-06/1.git

# 5. 拉取远程已有内容（仓库里已有 README.md 等文件，必须先合并）
git pull origin main --allow-unrelated-histories

# 6. 添加全部文件到暂存区
git add .

# 7. 查看将要提交的内容（确认无误再提交）
git status

# 8. 提交
git commit -m "上传实证研究项目：双重外部约束下的风险传染"

# 9. 推送
git push -u origin main
```

**第 9 步会要求认证**，两种方式任选：

- **HTTPS + 令牌（推荐）**
  1. 打开 https://github.com/settings/tokens → **Generate new token (classic)**
  2. 勾选 `repo` 权限，有效期按需选择，生成后**立即复制**（只显示一次）
  3. 推送时 Username 填 `cd-06`，Password 粘贴刚复制的令牌
- **SSH 密钥**
  ```bash
  ssh-keygen -t ed25519 -C "1246691777@qq.com"
  # 将 ~/.ssh/id_ed25519.pub 内容粘贴到
  # https://github.com/settings/keys → New SSH key
  git remote set-url origin git@github.com:cd-06/1.git
  ```

### 方式 C：API 脚本（本机网络受限时的替代方案）

本机实测：`github.com:443` 的 git 传输返回 `CONNECT tunnel failed, 502`，
`github.com:22` 超时；仅 `api.github.com` 可达（成功率约 50%，需重试）。
因此 `git push` 无法走通，改用 GitHub REST API 上传。

```bash
# 1. 生成令牌（同方式 B 的 HTTPS 部分，勾选 repo 权限）

# 2. 设置环境变量（Windows PowerShell）
$env:GITHUB_TOKEN = "ghp_你的令牌"

# 3. 先演练，确认文件清单
python github_upload.py --dry-run

# 4. 正式上传
python github_upload.py
```

脚本执行流程（Git Data API）：
1. 读取 `main` 分支当前 head
2. 逐个文件创建 blob（base64 编码）
3. 基于 `base_tree` 构建新 tree（**保留**仓库原有文件）
4. 创建 commit，父提交为当前 head
5. 更新 `refs/heads/main` 指向新 commit

成功后会输出：`完成：https://github.com/cd-06/1/tree/main`

---

## 三、上传后验证

### 本次上传结果（已完成）

| 项目 | 结果 |
|---|---|
| 提交 | `055b5ecb`（父提交 `5f0cade6`） |
| 时间 | 2026-12-04 19:57（北京时间） |
| 文件 | 35 个新增，合计 3.98 MB；仓库总文件 37 个 |
| 原有文件 | `README.md`（已被新版覆盖）、`.gitignore`、`index.html` 均保留 |
| 校验 | `结果数据/risk_results.json` 中 `layer1.LevGap.coef = -0.044807`，与正文 −0.0448 一致 |

### 人工复核步骤

1. 打开 https://github.com/cd-06/1
2. 确认能看到 `报告与图表`、`代码`、`数据说明`、`结果数据` 四个目录
3. 点击 `报告与图表/实证结果报告.html` → 右上角 **Download** 下载后本地打开
   （GitHub 不直接渲染 HTML，需下载；图片为相对路径，需与同目录的 PNG 一起下载）
4. 抽查 `结果数据/risk_results.json`，确认 `layer1.LevGap(2).coef` 为 `-0.04481`

---

## 四、复现步骤（按顺序）

### 4.1 环境要求

| 项目 | 版本 |
|---|---|
| Python | 3.11+ |
| pandas / numpy / scipy | 最新稳定版 |
| linearmodels | 6.0+（面板固定效应） |
| statsmodels | 0.14+ |
| matplotlib | 3.7+ |
| Stata | 16+（可选，用于交叉验证） |

```bash
pip install pandas numpy scipy linearmodels statsmodels matplotlib
```

### 4.2 执行顺序

```bash
# ① 构建分析面板（需原始 dta + 沪深港通 + crash.csv）
python prep_final.py        # → panel_final.pkl

# ② 基准回归、调节效应、崩盘风险
python risk_full.py         # → risk_results.json

# ③ 交错 DID 偏误诊断
python rebuild_bacon.py     # → bacon_levgap.csv / cs_levgap.csv

# ④ 事件研究
python rebuild_event.py     # → event_levgap.csv / event_riskz2.csv

# ⑤ 15 项稳健性检验
python robust.py            # → robust.json / placebo_coefs.npy

# ⑥ 机制与异质性
python mech.py              # → mech.json
python het_fix.py           # → het_fix.json

# ⑦ 空间诊断
python spatial_diag.py      # → spatial_diag.json
python sdm_c2.py            # → sdm_c2.json

# ⑧ 绘图
python plot_robust.py       # → 图3_稳健性安慰剂.png

# ⑨ 生成报告
python build_report.py      # → 实证结果报告.html
```

### 4.3 关键数值核对

跑完后对照下表，确认复现成功：

| 指标 | 数值 | 出处 |
|---|---|---|
| LevGap 基准系数 | −0.0448（t = −9.43） | risk_results.json → layer1 |
| RiskZ₂ 基准系数 | −0.6132（t = −2.82） | 同上 |
| NCSKEW 基准系数 | +0.1183（t = 3.77） | layer3 |
| DUVOL 基准系数 | +0.0751（t = 4.33） | layer3 |
| 平行趋势前置检验 | p = 0.264（LevGap）/ 0.384（RiskZ₂） | event_*.csv |
| Bacon 干净对照 | −0.0339 | bacon_levgap.csv |
| CS 政策后 ATT | −0.0296 | cs_levgap.csv（逆方差加权） |
| 空间 ρ（2 位行业） | 0.6222 | sdm_c2.json |
| 空间 θ（2 位行业） | +0.0821 | 同上 |
| 间接效应 | +0.1383 | 同上 |

---

## 五、常见问题

**Q1：`git push` 报 `CONNECT tunnel failed, 502` 或超时？**

本机网络阻断了 `github.com` 的 git 传输（只放行 `api.github.com`）。
改用方式 C 的 API 脚本，或换网络环境（如手机热点）后再试方式 B。

**Q2：`git pull` 报 `unrelated histories`？**

仓库里已有 README.md 等独立历史，必须先加 `--allow-unrelated-histories`：

```bash
git pull origin main --allow-unrelated-histories
```

**Q3：上传后 HTML 里的图片不显示？**

HTML 用相对路径引用 PNG（如 `图1_基准回归结果.png`）。GitHub 不渲染 HTML，
下载后需保证 `实证结果报告.html` 与三张 PNG 在**同一目录**再打开。
或直接看仓库里的 PNG 文件。

**Q4：为什么没上传 `weekly/` 和 `panel_final.pkl`？**

`weekly/` 55MB（3,359 个 CSV）、`panel_final.pkl` 29MB，超出常规仓库的合理体积。
这些是可由 `crash_fast.py` + `prep_final.py` 重新生成的中间数据。
如需完整归档，建议存网盘，或用 Git LFS：

```bash
git lfs install
git lfs track "*.pkl" "weekly/*.csv"
git add .gitattributes
```

**Q5：令牌泄露了怎么办？**

立即到 https://github.com/settings/tokens 删除该令牌并重新生成。
令牌等同于密码，**不要**写进代码或提交到仓库。

---

## 六、本次上传的方法说明

本机网络环境下 `github.com:443` 的 git 传输被阻断（`CONNECT tunnel failed, 502`），
`github.com:22` 连接超时，`ssh.github.com:443` 同样超时；仅 `api.github.com` 可达。
因此采用 **GitHub REST API（Git Data API）** 而非 `git push` 完成上传，
这一方式绕过了 git 的智能 HTTP 协议，只依赖 REST 端点。

上传采用 `base_tree` 增量方式，**不会删除**仓库原有的 `README.md`、`.gitignore`、`index.html`，
新文件与原有文件并存。

---

*生成时间：2026-12-04*
