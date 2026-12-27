# -*- coding: utf-8 -*-
"""把 sites/<key> 的构建产物与共享 _build 装配成可推送的 Git 仓库目录 repos/<repo>/。"""
import os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import site_defs as D

WORKFLOW = '''name: Daily auto publish (10 articles)

on:
  schedule:
    # 每天 00:20 UTC = 北京时间 08:20，由 GitHub 服务器执行，不依赖本机/云电脑/豆包
    - cron: '20 0 * * *'
  workflow_dispatch:
  push:
    paths:
      - '_build/daily.trigger'

permissions:
  contents: write

concurrency:
  group: daily-auto-{key}
  cancel-in-progress: false

jobs:
  publish:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0

      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'

      - name: Install build dependencies
        run: pip install --quiet pillow reportlab

      - name: Generate 10 articles and rebuild site
        run: |
          DATE=$(TZ=Asia/Shanghai date +%F)
          python3 _build/daily_gen.py --site {key} --date "$DATE"
          python3 _build/build.py --site {key}

      - name: Commit and push main
        run: |
          git config user.name "nhpwr-bot"
          git config user.email "actions@users.noreply.github.com"
          git add -A
          if git diff --cached --quiet; then echo "no changes"; else git commit -m "content(daily): $(TZ=Asia/Shanghai date +%F) auto publish" && git push; fi

      - name: Deploy dist to gh-pages (GitHub Pages)
        run: |
          rm -rf dist && mkdir -p dist
          rsync -a --exclude='.git' --exclude='dist' --exclude='_build' --exclude='.github' --exclude='.gitignore' --exclude='README.md' ./ dist/
          echo "{domain}" > dist/CNAME
          touch dist/.nojekyll
          cd dist
          git init -q -b gh-pages
          git config user.name "nhpwr-bot"
          git config user.email "actions@users.noreply.github.com"
          git add -A
          git commit -q -m "deploy: $(TZ=Asia/Shanghai date '+%F %T')"
          git push -f -q "https://x-access-token:${{ secrets.GITHUB_TOKEN }}@github.com/${{ github.repository }}.git" gh-pages
          echo "deployed $(git ls-files | wc -l) files to gh-pages"

      - name: Push new URLs to IndexNow
        env:
          INDEXNOW_KEY: {ikey}
          SITE_HOST: {domain}
          BASE_URL: https://{domain}
        run: |
          DATE=$(TZ=Asia/Shanghai date +%F)
          python3 _build/daily_publish.py --site {key} --date "$DATE" | tee out.log
          URLS=$(grep '^PUBLISHED=' out.log | head -1 | cut -d= -f2-)
          python3 - "$DATE" "$URLS" <<'PY'
          import json, sys, datetime
          json.dump({'last_date': sys.argv[1], 'published': sys.argv[2].split(), 'run_at_utc': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'runner': 'github-actions'}, open('_build/last_run.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
          PY
          rm -f out.log
'''

def main():
    repos_root = os.path.join(ROOT, "repos")
    os.makedirs(repos_root, exist_ok=True)
    for key in D.SITE_ORDER:
        meta = D.SITES[key]
        repo = meta["repo"]
        src_site = os.path.join(ROOT, "sites", key)
        dst = os.path.join(repos_root, repo)
        if os.path.exists(dst):
            shutil.rmtree(dst)
        shutil.copytree(src_site, dst)
        # 拷贝生成器源码
        b_dst = os.path.join(dst, "_build")
        os.makedirs(b_dst, exist_ok=True)
        for fn in os.listdir(HERE):
            if fn.endswith(".py"):
                shutil.copy2(os.path.join(HERE, fn), os.path.join(b_dst, fn))
            elif fn.endswith(".json") and (fn in ("plans.json", "source_products.json", "source_solutions.json") or fn == f"posts_extra_{key}.json"):
                shutil.copy2(os.path.join(HERE, fn), os.path.join(b_dst, fn))
        shutil.copytree(os.path.join(HERE, "assets_base"), os.path.join(b_dst, "assets_base"), dirs_exist_ok=True)
        # 工作流
        wf_dir = os.path.join(dst, ".github", "workflows")
        os.makedirs(wf_dir, exist_ok=True)
        open(os.path.join(wf_dir, "daily-auto.yml"), "w", encoding="utf-8").write(
            WORKFLOW.replace("{key}", key).replace("{domain}", meta["domain"]).replace("{ikey}", meta["indexnow_key"]))
        open(os.path.join(dst, ".gitignore"), "w", encoding="utf-8").write("__pycache__/\n*.pyc\ndist/\n.DS_Store\n_build/.daily_tmp*\n")
        # 占位触发文件
        open(os.path.join(b_dst, "daily.trigger"), "w").write("")
        print("assembled", repo, "files", sum(len(f) for _, _, f in os.walk(dst)))

if __name__ == "__main__":
    main()
