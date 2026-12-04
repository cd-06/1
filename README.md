# 1

我的第一个 GitHub 代码仓库。

## 目的

跑通 Git 完整流程：本地初始化 → 提交 → 关联远程 → 推送。

## 文件说明

| 文件 | 作用 |
|---|---|
| `README.md` | 项目说明，GitHub 仓库首页自动显示 |
| `.gitignore` | 告诉 Git 哪些文件不要纳入版本控制 |
| `index.html` | 一个示例页面，用来验证流程是否跑通 |

## 常用命令

```bash
git status              # 查看当前改动
git add .               # 把改动加入暂存区
git commit -m "说明"    # 提交
git push                # 推送到 GitHub
```

## 后续

把真实代码放进这个目录后，`git status` 就能看到它们，再 `git add . && git commit -m "..." && git push` 即可。
