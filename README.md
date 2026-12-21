# zzzlist

[![CI](https://github.com/adsorgcn/zzzlist/actions/workflows/ci.yml/badge.svg)](https://github.com/adsorgcn/zzzlist/actions/workflows/ci.yml)
[![Pages](https://github.com/adsorgcn/zzzlist/actions/workflows/pages.yml/badge.svg)](https://adsorgcn.github.io/zzzlist/)
[![License: MIT](https://img.shields.io/badge/License-MIT-purple.svg)](LICENSE)
[![Live Benchmark (EN)](https://img.shields.io/badge/Live%20Benchmark-zzzl.ist%2Fen-9333ea)](https://zzzl.ist/en/)
[![Live Benchmark (ZH)](https://img.shields.io/badge/%E4%B8%AD%E6%96%87%E5%AE%9E%E6%97%B6%E6%A6%9C-zzzl.ist-ec4899)](https://zzzl.ist/)

**Open-source ranking code, quality-weighted `4 Top + 3 Bottom` sponsored slot auction engine, homepage backlink verifier, and `547`-gateway evaluation dataset powering [zzzl.ist](https://zzzl.ist/en/).**

- **Live Global English Leaderboard**: [https://zzzl.ist/en/](https://zzzl.ist/en/)
- **Live Simplified Chinese Leaderboard**: [https://zzzl.ist/](https://zzzl.ist/)
- **Uncensored Open-Weight APIs (36)**: [https://zzzl.ist/uncensored-relay/](https://zzzl.ist/uncensored-relay/) · [English](https://zzzl.ist/en/uncensored-llm-api/)
- **Interactive Ad Slot Calculator & Dataset Preview**: [https://adsorgcn.github.io/zzzlist/](https://adsorgcn.github.io/zzzlist/) ([中文版](https://adsorgcn.github.io/zzzlist/zh/))
- **Zero Third-Party Python Dependencies**: Runs on Python 3.10+ standard library only.

---

## Three Open-Source Engines (`src/zzzlist_judge.py`)

### 1. Organic Gateway Scorer (Zero Paid Rankings)
- Evaluates `547` LLM API gateways (`47` overseas global routers + `500` CN-direct relays) from objective public signals: SSL certificate longevity, real per-1M USD effective model pricing vs. official upstream rates, model coverage, and daily probe uptime.
- **Never sells rankings**: `judge_relay()` reads zero commercial or advertising fields. Gateways that hide pricing behind login walls, share cloned backend templates, or advertise cheap top-up promos paired with `>3x` hidden model multipliers are capped below `55` points.

### 2. Quality-Weighted `4 Top + 3 Bottom` Sponsored Slot Auction
- **Above-the-fold featured cards (`curated_non_auction`)**: Excluded from auction inventory.
- **List-Page `4 Top + 3 Bottom` Sponsored Slots**:
  - **Top Sponsored Zone (`Slots #1..#4` above the organic list)**: Entry threshold `15.0`.
  - **Bottom Sponsored Zone (`Slots #5..#7` below the organic list)**: Entry threshold `6.0`.
- **Quality-Weighted Pricing**:
  - Active ads deduplicate per domain and rank by escrowed `PaidDailyUSDT * QualityScore` (`QualityScore` in `[1.2, 10.0]`).
  - Reliable veteran gateways (`QualityScore = 10.0`) enter Top-4 from `1.50 USDT/day` (or Bottom-3 from `1.00 USDT/day`), whereas brand-new opaque gateways (`QualityScore = 1.5`) pay `10.00+ USDT/day`.
  - Sponsors can keep **`opt_out_of_ranking = true`** (default) so their site appears only in the clearly labeled Sponsored block without duplicating in the organic table.

### 3. Homepage Backlink Verifier for Free Self-Submission
- Gateways discovered automatically enter the organic index without manual application.
- Gateway owners submitting a new site free of charge via `/commercial/` place a visible, standard `<a href="https://zzzl.ist/">` link on their homepage (`verify_homepage_backlink()`), checked with exact hostname parsing (blocking `zzzl.ist.attacker.com` spoofs) and anti-hidden-CSS rules.

---

## Quick Start & Local Verification

```bash
git clone https://github.com/adsorgcn/zzzlist.git
cd zzzlist

# Run built-in assertions and unit tests
python src/zzzlist_judge.py --selftest
python -m unittest discover -s tests -v

# Probe and score any single HTTPS OpenAI-compatible gateway locally
python src/probe_single_relay.py --base-url https://openrouter.ai --known-age-days 1316
```

---

## Open Dataset (`data/`)

- [`data/relays-index.json`](data/relays-index.json): Sanitized telemetry, effective per-1M USD prices, sub-scores, and Quality Scores for all `547` gateways.
- [`data/judgments.txt`](data/judgments.txt): Machine-verifiable structured evaluation records for all `547` gateways.

---

## 中文说明

`zzzlist` 是大模型 API 中转站真实比价平台 **[zzzl.ist](https://zzzl.ist/)** 的开源打分代码与公开数据仓库（在线价格计算器：[adsorgcn.github.io/zzzlist/zh/](https://adsorgcn.github.io/zzzlist/zh/)）：

1. **自然排名绝不卖榜**：`547` 家海内外中转站完全按 SSL 真实开站天数、公开接口折算真价与每日连测在线率由代码自动算分。藏价格接口或搞“低价充值配高倍率暗扣”的站点自动卡在 55 分以下。
2. **列表页 4 上 3 下广告位按质量分竞价**：首屏 3 张精选卡不出售；列表页开放顶部 4 席与底部 3 席广告位，同域名唯一去重，按实际到账的 `每日 USDT × 站点质量分` 排位。靠谱老站一天 `1.5 USDT` 起就能上，刚开的新站需付数倍溢价，且支持勾选“仅展示广告位，不参与自然排名”。
3. **新站挂外链免费自助收录**：新开的中转站在官网首页挂上可见且不带 `nofollow` 的 `zzzl.ist` 链接后，即可在 `/commercial/` 页面在线核验秒入库。

## Citation & License

See [CITATION.cff](CITATION.cff) and [docs/METHOD.md](docs/METHOD.md). MIT Licensed.
