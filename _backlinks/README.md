# 每日外链自动发布（免登录目录站）

- 脚本：`_backlinks/backlinks.py`（5 个专用提交器 + 约 90 个免登录目录站池，通用表单自动提交）
- 工作流：`.github/workflows/daily-backlinks.yml`，每天北京时间 09:40 自动跑 `--limit 2`（成功 2 个即止，skipped/failed 不占额度）
- 状态：`_backlinks/logs/backlinks_state.json`，运行时由 Actions 自动提交回 main
- 手动试跑：`python3 _backlinks/backlinks.py --dry-run --limit 0`
- 手动提交单个目录站：`python3 _backlinks/backlinks.py --site terralink`
- 全部目录站跑完后每日安全空跑，不重复提交
