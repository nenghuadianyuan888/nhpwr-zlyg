# zlyg.nhpwr.com · 能华直流远供电源站

- 站点：https://zlyg.nhpwr.com/ （中文） · https://zlyg.nhpwr.com/en/ （English）
- 公司：济南能华机电设备有限公司（NH POWER）
- 结构：仓库根目录为已构建的静态站；`_build/` 为生成器（`python3 _build/build.py --site zlyg` 可整站重建）。
- 每日自动更新：`.github/workflows/daily-auto.yml` 每天北京时间 08:20 生成 10 篇技术文章 → 重建 → 提交 Bing/Google → 部署 gh-pages → IndexNow 推送新 URL。
- 手动立即更新：在 Actions 页触发 `Daily auto publish (10 articles)`，或 `touch _build/daily.trigger` 后推送。
- SEO/GEO/AI：`llms.txt`、`llms-full.txt`、`ai/`、`structured-data.json`、`data/*.json`、`sitemap.xml`、`sitemap-en.xml`、`rss.xml`、`feed.xml`。
- IndexNow key：`zlyg20261227nhpwrindexnow01.txt`
