# -*- coding: utf-8 -*-
"""
通过 GitHub REST API 上传文件（Git Data API，一次提交多个文件）
=========================================================
为何不用 git push：
  本机网络环境中 github.com:443 的 git 传输被阻断（CONNECT 502），
  github.com:22 超时；仅 api.github.com 可达。
  故改用 Git Data API：创建 blob → 构建 tree → 创建 commit → 更新 ref。

用法：
  set GITHUB_TOKEN=ghp_xxx
  python github_upload.py            # 正式上传
  python github_upload.py --dry-run  # 仅演练，不写入
"""
import os, sys, json, base64, time, mimetypes, argparse
import urllib.request, urllib.error

OWNER = 'cd-06'
REPO  = '1'
BRANCH = 'main'
LOCAL = r'C:/Users/12466/WorkBuddy/金融大数据/_upload'
API = 'https://api.github.com'
PROXY = 'http://127.0.0.1:59750'

TOKEN = os.environ.get('GITHUB_TOKEN', '').strip()

def req(method, path, data=None, retries=6):
    """带重试的 API 请求（网络时通时断，需多次尝试）"""
    url = f'{API}{path}'
    body = json.dumps(data).encode('utf-8') if data is not None else None
    headers = {
        'Accept': 'application/vnd.github+json',
        'Authorization': f'Bearer {TOKEN}',
        'X-GitHub-Api-Version': '2022-11-28',
        'User-Agent': 'wb-uploader',
    }
    if body: headers['Content-Type'] = 'application/json'
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({'http': PROXY, 'https': PROXY}))
    last = None
    for i in range(retries):
        try:
            r = urllib.request.Request(url, data=body, headers=headers, method=method)
            with opener.open(r, timeout=45) as resp:
                raw = resp.read().decode('utf-8')
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            detail = e.read().decode('utf-8', 'ignore')[:300]
            # 4xx 除 429 外不重试
            if 400 <= e.code < 500 and e.code != 429:
                raise RuntimeError(f'HTTP {e.code}: {detail}')
            last = f'HTTP {e.code}: {detail}'
        except Exception as e:
            last = f'{type(e).__name__}: {e}'
        time.sleep(1.5 * (i + 1))
    raise RuntimeError(f'{method} {path} 失败（重试 {retries} 次）：{last}')

def collect(root):
    """收集待上传文件，返回 [(repo_path, abs_path)]"""
    out = []
    for dirpath, _, files in os.walk(root):
        for fn in files:
            ap = os.path.join(dirpath, fn)
            rel = os.path.relpath(ap, root).replace('\\', '/')
            out.append((rel, ap))
    return sorted(out)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()

    if not TOKEN and not args.dry_run:
        print('缺少 GITHUB_TOKEN 环境变量'); sys.exit(1)

    files = collect(LOCAL)
    total = sum(os.path.getsize(p) for _, p in files)
    print(f'待上传 {len(files)} 个文件，合计 {total/1024/1024:.2f} MB\n')

    if args.dry_run:
        for rel, p in files:
            print(f'  {os.path.getsize(p)/1024:8.1f}KB  {rel}')
        print('\n[dry-run] 未写入任何内容'); return

    # 1. 取分支当前 head
    print('[1/5] 读取分支 head ...')
    ref = req('GET', f'/repos/{OWNER}/{REPO}/git/ref/heads/{BRANCH}')
    head_sha = ref['object']['sha']
    print(f'      head = {head_sha[:10]}')

    commit = req('GET', f'/repos/{OWNER}/{REPO}/git/commits/{head_sha}')
    base_tree = commit['tree']['sha']
    print(f'      base tree = {base_tree[:10]}')

    # 2. 逐个创建 blob
    print(f'[2/5] 上传 {len(files)} 个 blob ...')
    entries = []
    for i, (rel, p) in enumerate(files, 1):
        with open(p, 'rb') as f:
            content = base64.b64encode(f.read()).decode('ascii')
        blob = req('POST', f'/repos/{OWNER}/{REPO}/git/blobs',
                   {'content': content, 'encoding': 'base64'})
        entries.append({'path': rel, 'mode': '100644', 'type': 'blob', 'sha': blob['sha']})
        print(f'      [{i:2d}/{len(files)}] {rel}  ({os.path.getsize(p)/1024:.0f}KB)')

    # 3. 创建 tree（保留原有文件）
    print('[3/5] 构建 tree ...')
    tree = req('POST', f'/repos/{OWNER}/{REPO}/git/trees',
               {'base_tree': base_tree, 'tree': entries})
    print(f'      tree = {tree["sha"][:10]}')

    # 4. 创建 commit
    print('[4/5] 创建 commit ...')
    msg = ('上传实证研究项目：双重外部约束下的风险传染\n\n'
           '- 报告：实证结果报告.html（11 表 3 图）\n'
           '- 图表：基准回归四联图、系数森林图、稳健性与安慰剂\n'
           '- 代码：Python 分析脚本 + Stata 复现代码\n'
           '- 结果数据：各模型估计结果与辅助数据\n'
           '- 说明：UPLOAD_STEPS.md（上传与复现步骤）')
    new = req('POST', f'/repos/{OWNER}/{REPO}/git/commits',
              {'message': msg, 'tree': tree['sha'], 'parents': [head_sha]})
    print(f'      commit = {new["sha"][:10]}')

    # 5. 更新 ref
    print('[5/5] 更新分支引用 ...')
    req('PATCH', f'/repos/{OWNER}/{REPO}/git/refs/heads/{BRANCH}',
        {'sha': new['sha'], 'force': False})
    print(f'\n完成：https://github.com/{OWNER}/{REPO}/tree/{BRANCH}')

if __name__ == '__main__':
    main()
