# zzzlist

[![CI](https://github.com/adsorgcn/zzzlist/actions/workflows/ci.yml/badge.svg)](https://github.com/adsorgcn/zzzlist/actions/workflows/ci.yml)
[![Pages](https://github.com/adsorgcn/zzzlist/actions/workflows/pages.yml/badge.svg)](https://adsorgcn.github.io/zzzlist/)
[![License: MIT](https://img.shields.io/badge/License-MIT-purple.svg)](LICENSE)
[![Built on iLang v5.0](https://img.shields.io/badge/Protocol-iLang%20v5.0-db2777)](https://ilang.ai)
[![iLang Concept DOI](https://img.shields.io/badge/iLang%20DOI-10.5281%2Fzenodo.21821452-blue)](https://doi.org/10.5281/zenodo.21821452)
[![Live Benchmark (EN)](https://img.shields.io/badge/Live%20Benchmark-zzzl.ist%2Fen-9333ea)](https://zzzl.ist/en/)
[![Live Benchmark (ZH)](https://img.shields.io/badge/%E4%B8%AD%E6%96%87%E5%AE%9E%E6%97%B6%E6%A6%9C-zzzl.ist-ec4899)](https://zzzl.ist/)

**Open-source deterministic ranking algorithm, Google Search `4 Top + 3 Bottom` Generalized Second-Price (`GSP`) AdRank payment engine, homepage backlink verifier, and `546`-gateway global evaluation dataset powering [zzzl.ist](https://zzzl.ist/en/).**

- **Live Global English Platform**: [https://zzzl.ist/en/](https://zzzl.ist/en/)
- **Live Simplified Chinese Platform**: [https://zzzl.ist/](https://zzzl.ist/)
- **Open-Source Companion Site & Interactive AdRank Calculator**: [https://adsorgcn.github.io/zzzlist/](https://adsorgcn.github.io/zzzlist/) ([中文伴生站](https://adsorgcn.github.io/zzzlist/zh/))
- **Judgment Layer Foundation**: Built on the **[iLang v5.0](https://ilang.ai)** specification (`Concept DOI: 10.5281/zenodo.21821452`). Zero third-party Python dependencies.

---

## Three Open-Source Deterministic Engines (`src/zzzlist_judge.py`)

### 1. `IRJ-v1.0` · Non-Bribeable 11-Dimensional Gateway Judge
- Evaluates `546` LLM API gateways (`46` overseas global routers + `500` CN-direct relays) across the frozen 11-dimensional iLang vector (`int, cap, csq, rel, cer, aut, rev, evd, sov, ine, ext`), the total-order `f_v5` cascade (`M1..M8`), Wilson 95% lower-bound reliability (`TRUST-WILSON-1`), and `DNA-2` honesty subtraction.
- **Zero paid rank corruption**: `judge_relay()` reads zero commercial fields. Gateways hiding pricing endpoints (`unknown:evd`), sharing cloned backends (`consistency_flag`), or advertising `0.1x` top-up ratios with `>3x` hidden model markups (`overstated_claim`) are held at `M5` (capped at `54.9`). Silent model downgrades or consecutive dead probes trip `M8`.

### 2. `GSP-ADRANK-v1.0` · Google Search `4 Top + 3 Bottom` Sponsored Slot Auction
- **Hero 3 Showcase Cards (`owner_curated_not_for_sale`)**: The 3 above-the-fold editorial cards on `zzzl.ist` are curated directly by the site owner and are never for sale.
- **List-Page `4 Top + 3 Bottom` Auction (`7` Sponsored Slots)**: Mirrors Google Search SERP auction layout:
  - **Top Sponsored Zone (`Slots #1..#4` above the organic list)**: High entry reserve `R_top = 15.0`.
  - **Bottom Sponsored Zone (`Slots #5..#7` below the organic list)**: Standard entry reserve `R_bottom = 6.0`.
- **Generalized Second-Price (`GSP`) Formula** (Varian, 2007; Edelman, Ostrovsky, & Schwarz, 2007):
  - `AdRank = DailyBid_USDT * QualityScore_QS` (`QS` in `[1.2, 10.0]`; failed safety checks get `QS = 0` and cannot bid).
  - Minimum daily USDT bid to enter zone `Z` or overtake incumbent `j`: `max(1.00, R_Z / QS, (AdRank_j + 0.50) / QS)`.
  - High-trust veteran gateways (`QS = 10.0`) enter Top-4 at `1.50 USDT/day` (or Bottom-3 at `1.00 USDT/day`), while brand-new opaque gateways (`QS = 1.5`) pay `10.00+ USDT/day`.
  - Sponsors may check **`opt_out_of_ranking = true`** (default) so their gateway displays exclusively in the Sponsored block without appearing in the organic comparison table.

### 3. `BLV-v1.0` · Mandatory Homepage Backlink Anti-Cheat Verifier
- Gateways discovered autonomously by the benchmark enter the organic index automatically.
- Operators submitting their own gateway free of charge via `/commercial/` must place a visible, dofollow `<a href="https://zzzl.ist/">` link on their homepage (`verify_homepage_backlink()`), rejecting `nofollow`/`ugc`/`sponsored` and hidden CSS (`display:none`, `visibility:hidden`, `opacity:0`, `font-size:0`).

---

## Quick Start & Verification

```bash
git clone https://github.com/adsorgcn/zzzlist.git
cd zzzlist

# Run deterministic assertions and unit tests
python src/zzzlist_judge.py --selftest
python -m unittest discover -s tests -v

# Audit any single HTTPS OpenAI-compatible gateway locally
python src/probe_single_relay.py --base-url https://openrouter.ai --known-age-days 1185
```

---

## Open Dataset (`data/`)

- [`data/relays-index.json`](data/relays-index.json): Sanitized telemetry, effective per-1M USD rates, 11-D vectors, `f_v5` modes, and Quality Scores for all `546` gateways.
- [`data/judgments.txt`](data/judgments.txt): All `546` 4-line `::JUDGE{v5.0}` blocks (100% verified by upstream `ilang_judge_validator.py --check`).

---

## 中文架构说明

`zzzlist` 是全球中英双语大模型 API 中转站评测榜 **[zzzl.ist](https://zzzl.ist/)** 的完整开源算法与公开列表仓库（伴生站：[adsorgcn.github.io/zzzlist/zh/](https://adsorgcn.github.io/zzzlist/zh/)），基于 **[iLang v5.0](https://ilang.ai)** 协议（概念 DOI: `10.5281/zenodo.21821452`）构建：

1. **自然排行榜零买榜（`IRJ-v1.0`）**：`547` 家海内外网关完全按 SSL 首签天数、公开价格接口折算真价、Wilson 95% 置信下界在线率与 `DNA-2` 诚实减法由代码硬算排位。
2. **首屏 3 席自留非卖 + 列表页 Google `4 上 3 下` 自动竞价（`GSP-ADRANK-v1.0`）**：首屏 3 张精选卡由站长自留定义、不参与出售；列表页严格按谷歌搜索广告位标准设置顶部 4 席（`R=15`）与底部 3 席（`R=6`），按 `AdRank = 日均出价 × 质量分 QS` 实时二价竞拍并接入 `UTC+8` 自然日双链 `USDT` 自动收银，支持广告主默认勾选“仅展示广告位，不参与自然排名”。
3. **免费自助收录硬核验首页回链（`BLV-v1.0`）**：非主动收录的新站免费提交时，实时核验其官网首页是否挂有可见且无 `nofollow` 的 `zzzl.ist` 外链，每日复查防撤链。

## Citation & License

See [CITATION.cff](CITATION.cff) and [docs/METHOD.md](docs/METHOD.md). MIT Licensed.
