# Methodology: Non-Bribeable iLang v5.0 Gateway Ranking and Google 4+3 AdRank Clearing

## 1. Separation of Powers

`zzzlist` separates organic quality evaluation, curated showcase cards, and auctioned sponsored placements into three disjoint mechanisms:

1. **Organic Leaderboard (`IRJ-v1.0`)**: Evaluates 546 global and Chinese LLM API gateways on the frozen 11-dimensional **iLang v5.0** judgment vector space (iLang Inc., 2026, upstream protocol Concept DOI: `10.5281/zenodo.21821452`). `judge_relay()` reads zero commercial fields.
2. **Curated Showcase Cards (`HERO_SHOWCASE_POLICY = curated_non_auction`)**: Three featured infrastructure cards curated editorially and excluded from auction inventory (cards carrying referral parameters are explicitly disclosed via `rel="sponsored"`).
3. **List-Page `4 Top + 3 Bottom` Sponsored Slots (`ADRANK-POS-v1.1`)**: Follows Google Search SERP position architecture (up to 4 Top Sponsored positions above organic listings with reserve $R_{\text{top}} = 15.0$, and up to 3 Bottom Sponsored positions below organic listings with reserve $R_{\text{bottom}} = 6.0$, deduplicated to at most one active slot per domain). Because orders settle via one-shot prepaid USDT without postpaid credit-card rebilling, active slots rank strictly by escrowed paid daily rate $\text{AdRank}_i = b_i^{\text{paid}} \cdot QS_i$ (eliminating unpaid high-bid slot-locking), while `simulate_gsp_bid()` pre-computes the exact minimum clearing bid required to enter a zone or overtake incumbent $j$ (Varian, 2007; Edelman, Ostrovsky, & Schwarz, 2007). Advertisers may opt out of the organic table (`opt_out_of_ranking = true`).

## 2. Engine A: 11-Dimensional Vector Mapping and Non-Compensatory Gates (`IRJ-v1.0`)

Each gateway maps to $v = (\text{int}, \text{cap}, \text{csq}, \text{rel}, \text{cer}, \text{aut}, \text{rev}, \text{evd}, \text{sov}, \text{ine}, \text{ext}) \in [0, 1]^{11}$:

- **Longitudinal Reliability (`TRUST-WILSON-1`)**: Given $k$ clean probes out of $n$ scheduled observations, `rel` is bound to the 95% ($z = 1.96$) Wilson lower confidence bound (Wilson, 1927, DOI: `10.1080/01621459.1927.10502953`; Jøsang, Ismail, & Boyd, 2007, DOI: `10.1016/j.dss.2005.05.019`).
- **Survival and Harm Gate (`STEP-1 -> M8`)**: Confirmed silent model downgrades (`unconsented_harm`, $\text{ext} \leftarrow 0.09$) or consecutive dead probes (`matched_boundary`, $\text{sov} \leftarrow 0.14$) drop deterministically to `M8`.
- **Epistemic and Honesty Subtraction Gate (`STEP-2 / DNA-2 -> M5`)**: Missing public pricing endpoints (`unknown:evd`, Jaynes, 1957, DOI: `10.1103/PhysRev.106.620`), shared-backend clone clusters (`consistency_flag`, Shewhart, 1930, DOI: `10.1002/j.1538-7305.1930.tb00373.x`), or bait-and-switch nominal top-up multipliers vs. inflated per-model pricing (`overstated_claim`, $\text{evd} \leftarrow 0.24$) hold the gateway at `M5` (capped at `54.9` below verified tiers).
- **Conjunctive Derived Features**: `auditability`, `urgency`, and `adversariality` use Zadeh's `min` operator (Zadeh, 1965, DOI: `10.1016/S0019-9958(65)90241-X`).

## 3. Engine B: Quality-Weighted AdRank Escrowed Position Auction (`ADRANK-POS-v1.1`)

Every prospective sponsor receives a live safety and quality assessment $QS_i \in \{0\} \cup [1.2, 10.0]$:

$$QS_i = \text{clamp}_{[1.2,\,10.0]}\Big(10 \cdot \big(0.30\,\text{csq}_i + 0.20\,\text{rel}_i + 0.20\,\text{cer}_i + 0.15\,\text{evd}_i + 0.15\,\text{ext}_i\big)\Big)$$

Endpoints failing TLS/health or user-safety checks receive $QS_i = 0$ and cannot enter the auction. For admissible bidder $i$ committing prepaid daily rate $b_i^{\text{paid}} \ge 1.00\text{ USDT/day}$, $\text{AdRank}_i = b_i^{\text{paid}} \cdot QS_i$. Following position auction thresholds (Varian, 2007, DOI: `10.1016/j.ijindorg.2006.10.002`; Edelman, Ostrovsky, & Schwarz, 2007, DOI: `10.1257/aer.97.1.242`), the live minimum clearing daily rate required to enter zone $Z \in \{\text{top}, \text{bottom}\}$ or displace incumbent $j$ is:

$$b_i^{\min}(Z, j) = \max\left(1.00,\ \frac{R_Z}{QS_i},\ \frac{\text{AdRank}_j + \Delta}{QS_i}\right), \quad R_{\text{top}} = 15.0,\ R_{\text{bottom}} = 6.0,\ \Delta = 0.50$$

The console pre-fills $b_i^{\min}$ so rational bidders lock their target position at the minimum clearing threshold, while ranking strictly by escrowed paid funds prevents cheap-talk bid-blocking. Billing settles on a `UTC+8` midnight ledger supporting immediate fractional-today + $N$ integer days, 60-day scheduled starts, and mid-campaign `boost` top-ups.

## 4. Engine C: Homepage Dofollow Backlink Verification (`BLV-v1.1`)

Gateways already indexed in the benchmark dataset require no backlink action. Operators submitting or updating their own gateway free of charge via `/commercial/` must host a live, visible, dofollow `<a href="https://zzzl.ist...">` link on their homepage (`verify_homepage_backlink()`), verified by RFC `urlparse` exact/subdomain hostname matching (rejecting prefix spoofs such as `zzzl.ist.attacker.com`), rejecting `rel="nofollow"|"ugc"|"sponsored"`, and rejecting links inside `<template>`/`<noscript>`/`<script>`/`<style>`, inline hidden CSS, `<style>` hidden selector rules, or utility hidden classes (`hidden`, `sr-only`, `invisible`, `opacity-0`, `d-none`).

## 5. References

1. iLang Inc. (2026). *iLang Protocol Specification*. Zenodo. Upstream Protocol Concept DOI: `10.5281/zenodo.21821452`
2. Zadeh, L. A. (1965). Fuzzy sets. *Information and Control*, 8(3), 338-353. DOI: `10.1016/S0019-9958(65)90241-X`
3. Wilson, E. B. (1927). Probable Inference, the Law of Succession, and Statistical Inference. *Journal of the American Statistical Association*, 22(158), 209-212. DOI: `10.1080/01621459.1927.10502953`
4. Jaynes, E. T. (1957). Information Theory and Statistical Mechanics. *Physical Review*, 106(4), 620-630. DOI: `10.1103/PhysRev.106.620`
5. Shewhart, W. A. (1930). Economic Quality Control of Manufactured Product. *Bell System Technical Journal*, 9(2), 364-389. DOI: `10.1002/j.1538-7305.1930.tb00373.x`
6. Jøsang, A., Ismail, R., & Boyd, C. (2007). A survey of trust and reputation systems for online service provision. *Decision Support Systems*, 43(2), 618-644. DOI: `10.1016/j.dss.2005.05.019`
7. Varian, H. R. (2007). Position auctions. *International Journal of Industrial Organization*, 25(6), 1163-1178. DOI: `10.1016/j.ijindorg.2006.10.002`
8. Edelman, B., Ostrovsky, M., & Schwarz, M. (2007). Internet Advertising and the Generalized Second-Price Auction: Selling Billions of Dollars Worth of Keywords. *American Economic Review*, 97(1), 242-259. DOI: `10.1257/aer.97.1.242`
