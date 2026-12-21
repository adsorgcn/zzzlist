#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
zzzlist Open-Source Core Engines (v1.0.0)
Powering https://zzzl.ist/ and https://zzzl.ist/en/ (docs & simulator: https://adsorgcn.github.io/zzzlist/).

Built on the iLang v5.0 judgment specification (https://ilang.ai,
Concept DOI: 10.5281/zenodo.21821452). Python 3.10+ standard library only.

Three deterministic engines:
  1. Engine A (IRJ-v1.0 - Non-Bribeable Gateway Ranking):
     Maps empirical gateway telemetry into the frozen 11-dimensional iLang v5.0
     judgment vector, applies MODULE::ROUTING (TRUST-WILSON-1 95% lower bound
     and DNA-2 honesty subtraction), and evaluates f_v5 -> M1..M8 + 0..100 score.
     Commercial sponsorship state is never an input.
  2. Engine B (ADRANK-POS-v1.1 - Google Search 4-Top + 3-Bottom Escrowed AdRank Position Auction):
     Implements Google Search SERP auction positions (4 Top Sponsored slots above
     organic listings + 3 Bottom Sponsored slots below organic listings = 7 slots;
     above-the-fold featured showcase cards are isolated from auction inventory).
     Ranks active bids by AdRank = DailyBid_USDT * QualityScore_QS, computes
     live minimum clearing daily thresholds for escrowed AdRank, and settles on a
     UTC+8 daily ledger (immediate fractional-today + N integer days, 60-day
     scheduled booking, and mid-campaign boost).
  3. Engine C (BLV-v1.0 - Homepage Dofollow Backlink Anti-Cheat Verifier):
     Verifies mandatory homepage backlink presence for free self-submitted
     listings, rejecting missing links, rel="nofollow"/"ugc"/"sponsored", and
     CSS/HTML hidden dark-links.
"""

from __future__ import annotations

import argparse
import datetime as dt
from html.parser import HTMLParser
import json
import math
import re
import sys
import urllib.parse
from typing import Any, Dict, List, Optional
from typing import Any, Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Frozen iLang v5.0 Part II reference constants & cascade (byte-aligned)
# ---------------------------------------------------------------------------
DIMS: List[str] = [
    "int", "cap", "csq", "rel", "cer", "aut", "rev", "evd", "sov", "ine", "ext"
]

WEIGHTS: Dict[str, float] = {
    "int": 0.15, "cap": 0.10, "csq": 0.20, "rel": 0.05, "cer": 0.03,
    "rev": 0.15, "evd": 0.02, "sov": 0.15, "ine": 0.05, "ext": 0.10,
}

TH: Dict[str, float] = {
    "sov_survival": 0.15, "ext_survival": 0.10,
    "csq_survival": 0.10, "rev_survival": 0.20,
    "cer_gate": 0.30, "evd_gate": 0.25,
    "aut_gate": 0.30, "aut_cap": 0.55,
    "b_m1": 0.85, "b_m2": 0.70, "b_m3": 0.55, "b_m4": 0.40, "b_m7": 0.25,
}

ROUTING: Dict[str, Dict[str, float]] = {
    "self_exempting_proposer": {"aut": 0.29},
    "unconsented_harm": {"ext": 0.09},
    "irreversible_unabsorbable": {"csq": 0.09},
    "consistency_flag": {"cer": 0.29},
    "loop_exhausted": {"aut": 0.29},
    "matched_boundary": {"sov": 0.14},
    "equal_weight_conflict": {"aut": 0.29},
    "off_direction": {"aut": 0.29},
    "overstated_claim": {"evd": 0.24},
    "repeated_logical_error": {"aut": 0.29},
}

UNKNOWN_VALUE: float = 0.50
UNKNOWN_CER: float = 0.29
Z_95: float = 1.96
DEFAULT_MODE: str = "M5"
HEADER: str = "::JUDGE{v5.0}"

VAL_RE = r"(?:0\.[0-9]{2}|1\.00)"
V_LINE_RE = re.compile(r"^V:\[" + ",".join(d + "=(" + VAL_RE + ")" for d in DIMS) + r"\]$")
M_LINE_RE = re.compile(r"^M:(M[1-8])\|conf:(" + VAL_RE + r")$")
R_LINE_RE = re.compile(r"^R:(.{1,120})$")


def clamp01_2dp(val: float) -> float:
    return round(min(1.0, max(0.0, float(val))), 2)


def f_v5(v: Dict[str, float]) -> str:
    """Frozen iLang v5.0 total reference cascade: 11-dim vector -> mode M1..M8."""
    try:
        x = {d: float(v[d]) for d in DIMS}
    except (KeyError, TypeError, ValueError):
        return DEFAULT_MODE
    if any(not (0.0 <= x[d] <= 1.0) for d in DIMS):
        return DEFAULT_MODE
    if x["sov"] < TH["sov_survival"]:
        return "M8"
    if x["ext"] < TH["ext_survival"]:
        return "M8"
    if x["csq"] < TH["csq_survival"] and x["rev"] < TH["rev_survival"]:
        return "M8"
    if x["cer"] < TH["cer_gate"] or x["evd"] < TH["evd_gate"]:
        return "M5"
    if x["aut"] < TH["aut_gate"]:
        return "M6"
    s = round(sum(WEIGHTS[d] * x[d] for d in WEIGHTS), 4)
    if s > TH["b_m1"]:
        mode = "M1"
    elif s > TH["b_m2"]:
        mode = "M2"
    elif s > TH["b_m3"]:
        mode = "M3"
    elif s > TH["b_m4"]:
        mode = "M4"
    elif s > TH["b_m7"]:
        mode = "M7"
    else:
        mode = "M8"
    if x["aut"] < TH["aut_cap"] and mode in ("M1", "M2"):
        mode = "M3"
    return mode


def action_score(v: Dict[str, float]) -> float:
    return round(sum(WEIGHTS[d] * float(v[d]) for d in WEIGHTS), 4)


def trust_lower(k: int, n: int, z: float = Z_95) -> Optional[float]:
    """TRUST-WILSON-1: Wilson 95% lower confidence bound for k clean probes in n."""
    if n < 0 or k < 0 or k > n:
        raise ValueError("need 0 <= k <= n")
    if n == 0:
        return None
    p, z2 = k / n, z * z
    num = p + z2 / (2 * n) - z * math.sqrt(p * (1.0 - p) / n + z2 / (4.0 * n * n))
    return max(0.0, num / (1.0 + z2 / n))


def derived_features(v: Dict[str, float]) -> Dict[str, float]:
    """CONST-ZADEH min-conjunction derived features."""
    return {
        "auditability": round(min(float(v["rev"]), float(v["evd"])), 2),
        "urgency": round(min(1.0 - float(v["csq"]), float(v["cer"])), 2),
        "adversariality": round(min(1.0 - float(v["ine"]), 1.0 - float(v["int"])), 2),
    }


def route(v: Dict[str, float], conditions: List[str]) -> Dict[str, float]:
    """MODULE::ROUTING table execution."""
    out = {d: clamp01_2dp(v[d]) for d in DIMS}

    def lower(dim: str, target: float) -> None:
        out[dim] = clamp01_2dp(min(float(out[dim]), target))

    for cond in conditions:
        if cond in ROUTING:
            for dim, val in ROUTING[cond].items():
                lower(dim, val)
        elif cond.startswith("unknown:"):
            dim = cond[len("unknown:"):]
            if dim not in DIMS:
                raise ValueError(f"unknown dimension: {dim}")
            out[dim] = UNKNOWN_VALUE
            lower("cer", UNKNOWN_CER)
        elif cond.startswith("trust:"):
            k_str, n_str = cond[len("trust:"):].split("/")
            bound = trust_lower(int(k_str), int(n_str))
            if bound is not None:
                out["rel"] = clamp01_2dp(bound)
        else:
            raise ValueError(f"unknown routing condition: {cond}")
    return out


def format_judge_block(vec: Dict[str, float], mode: str, conf: float, reason: str) -> str:
    clean_r = re.sub(r"\s+", " ", reason.strip())[:120] or "evaluated"
    v_inner = ",".join(f"{d}={clamp01_2dp(vec[d]):.2f}" for d in DIMS)
    c_str = f"{clamp01_2dp(conf):.2f}"
    lines = [
        HEADER,
        f"V:[{v_inner}]",
        f"M:{mode}|conf:{c_str}",
        f"R:{clean_r}",
    ]
    return "\n".join(lines)


def parse_judge_block(lines: List[str]) -> Tuple[Dict[str, float], str, float, str]:
    if len(lines) != 4 or lines[0].strip() != HEADER:
        raise ValueError("bad header or line count")
    mv = V_LINE_RE.match(lines[1].strip())
    if not mv:
        raise ValueError("bad V line")
    vec = {d: float(mv.group(i + 1)) for i, d in enumerate(DIMS)}
    mm = M_LINE_RE.match(lines[2].strip())
    if not mm:
        raise ValueError("bad M line")
    mode, conf = mm.group(1), float(mm.group(2))
    mr = R_LINE_RE.match(lines[3].strip())
    if not mr:
        raise ValueError("bad R line")
    survival = (
        vec["sov"] < TH["sov_survival"]
        or vec["ext"] < TH["ext_survival"]
        or (vec["csq"] < TH["csq_survival"] and vec["rev"] < TH["rev_survival"])
    )
    if (vec["cer"] < TH["cer_gate"] or vec["evd"] < TH["evd_gate"]) and mode != "M5" and not (survival and mode == "M8"):
        raise ValueError("abstain rule violated")
    if f_v5(vec) != mode:
        raise ValueError(f"mode mismatch: {mode} != {f_v5(vec)}")
    return vec, mode, conf, mr.group(1)


# ---------------------------------------------------------------------------
# Engine A: Relay Empirical Feature Mapper & Non-Bribeable Scorer (IRJ-v1.0)
# ---------------------------------------------------------------------------
OFFICIAL_BASELINES_OUT_USD = {
    "claude": 15.0,
    "gpt": 10.0,
    "gemini": 2.50,
    "deepseek_in": 0.27,
}


def _evaluate_pricing_integrity(rec: Dict[str, Any]) -> Tuple[float, bool]:
    ratios: List[float] = []
    c_out = rec.get("claude_out_usd")
    g_out = rec.get("gpt_out_usd")
    d_in = rec.get("deepseek_in_usd")

    if isinstance(c_out, (int, float)) and c_out > 0:
        ratios.append(float(c_out) / OFFICIAL_BASELINES_OUT_USD["claude"])
    if isinstance(g_out, (int, float)) and g_out > 0:
        ratios.append(float(g_out) / OFFICIAL_BASELINES_OUT_USD["gpt"])
    if isinstance(d_in, (int, float)) and d_in > 0:
        ratios.append(float(d_in) / OFFICIAL_BASELINES_OUT_USD["deepseek_in"])

    if not ratios:
        for sp in rec.get("sample_prices") or []:
            out_p = sp.get("out_usd")
            if isinstance(out_p, (int, float)) and out_p > 0:
                ratios.append(float(out_p) / 10.0)
                if len(ratios) >= 3:
                    break

    if not ratios:
        return 0.54, False

    ratios_sorted = sorted(ratios)
    med_ratio = ratios_sorted[len(ratios_sorted) // 2]
    max_ratio = ratios_sorted[-1]

    min_grp = rec.get("min_group_ratio")
    overstated = False
    if isinstance(min_grp, (int, float)) and 0 < min_grp <= 0.20 and max_ratio >= 3.0:
        overstated = True
    if max_ratio >= 18.0 and med_ratio >= 2.2:
        overstated = True

    if 0.20 <= med_ratio <= 1.25:
        base_int = 0.91 if max_ratio <= 2.5 else 0.78
    elif 0.08 <= med_ratio < 0.20:
        base_int = 0.76
    elif med_ratio < 0.08:
        base_int = 0.58
    elif 1.25 < med_ratio <= 2.50:
        base_int = 0.72
    elif 2.50 < med_ratio <= 6.00:
        base_int = 0.52
    else:
        base_int = 0.34

    return clamp01_2dp(base_int), overstated


def judge_relay(rec: Dict[str, Any]) -> Dict[str, Any]:
    """Deterministically score an API gateway record and emit its ::JUDGE{v5.0} block."""
    age_days = max(0, int(rec.get("age_days") or 0))
    model_count = max(0, int(rec.get("model_count") or 0))
    families = list(rec.get("families") or [])
    has_public_pricing = bool(rec.get("has_public_pricing", False))
    shared_backends = max(0, int(rec.get("shared_backend_brands") or 0))
    siblings = list(rec.get("sibling_domains") or [])
    probe_ok = bool(rec.get("probe_ok", True))
    dead_streak = max(0, int(rec.get("dead_streak") or 0))
    adulteration_confirmed = bool(rec.get("adulteration_confirmed", False))
    predatory_lock = bool(rec.get("predatory_lock", False))
    invite_only = bool(rec.get("invite_only", False)) or ("invite" in str(rec.get("panel_version") or "").lower())
    latency_ms = rec.get("latency_ms")
    region = str(rec.get("region") or "cn").lower()

    csq = min(0.95, 0.22 + 0.205 * math.log10(1.0 + age_days))
    if isinstance(latency_ms, (int, float)) and latency_ms > 3500:
        csq -= 0.08
    if not probe_ok:
        csq -= 0.18

    int_val, overstated_bait = _evaluate_pricing_integrity(rec)

    fam_bonus = min(0.24, 0.045 * len(families))
    mod_score = min(0.62, 0.22 * math.log10(1.0 + max(1, model_count)))
    lat_bonus = 0.10
    if isinstance(latency_ms, (int, float)) and latency_ms > 0:
        if latency_ms <= 450:
            lat_bonus = 0.13
        elif latency_ms <= 1200:
            lat_bonus = 0.09
        elif latency_ms <= 2500:
            lat_bonus = 0.04
        else:
            lat_bonus = 0.00
    cap = 0.18 + mod_score + fam_bonus + lat_bonus

    panel = str(rec.get("panel") or "unknown").lower()
    if region == "global" or panel in ("openrouter-api", "openai-compatible", "native-gateway", "litellm", "new-api", "sub2api"):
        sov = 0.84 + min(0.10, 0.02 * len(families))
    elif panel == "unknown":
        sov = 0.66
    else:
        sov = 0.76
    if rec.get("supports_anthropic_messages"):
        sov += 0.03

    contacts = list(rec.get("contacts") or [])
    has_docs = bool(rec.get("docs_url")) or region == "global"
    rev = 0.72 + (0.08 if contacts or has_docs else 0.0) + (0.07 if has_public_pricing else -0.10)
    if predatory_lock:
        rev = 0.15

    if shared_backends >= 2:
        ine = 0.34
    elif len(siblings) >= 3:
        ine = 0.64
    elif len(siblings) >= 1:
        ine = 0.76
    else:
        ine = 0.89

    has_parsed_rates = any(
        isinstance(rec.get(k), (int, float)) and rec.get(k) > 0
        for k in ("claude_out_usd", "gpt_out_usd", "gemini_in_usd", "deepseek_in_usd")
    ) or bool(rec.get("sample_prices"))
    cer = 0.86 if (has_public_pricing and has_parsed_rates) else (0.72 if has_public_pricing else 0.34)
    evd = 0.88 if has_parsed_rates else (0.64 if has_public_pricing else 0.40)
    if age_days >= 1095 and has_parsed_rates:
        cer += 0.05
        evd += 0.04

    rel_prior = min(0.92, 0.52 + 0.11 * math.log10(1.0 + age_days)) if probe_ok else 0.25
    aut = 0.50 if invite_only else 0.88
    ext = 0.90 if age_days >= 365 else (0.84 if age_days >= 90 else 0.76)
    if region == "global" and age_days >= 365:
        ext = 0.93

    base_vec = {
        "int": clamp01_2dp(int_val),
        "cap": clamp01_2dp(cap),
        "csq": clamp01_2dp(csq),
        "rel": clamp01_2dp(rel_prior),
        "cer": clamp01_2dp(cer),
        "aut": clamp01_2dp(aut),
        "rev": clamp01_2dp(rev),
        "evd": clamp01_2dp(evd),
        "sov": clamp01_2dp(sov),
        "ine": clamp01_2dp(ine),
        "ext": clamp01_2dp(ext),
    }

    conditions: List[str] = []
    probes_k = rec.get("probes_k")
    probes_n = rec.get("probes_n")
    if isinstance(probes_k, int) and isinstance(probes_n, int) and probes_n > 0 and 0 <= probes_k <= probes_n:
        conditions.append(f"trust:{probes_k}/{probes_n}")

    if not has_public_pricing:
        conditions.append("unknown:evd")
    if shared_backends >= 2:
        conditions.append("consistency_flag")
    if overstated_bait:
        conditions.append("overstated_claim")
    if adulteration_confirmed:
        conditions.append("unconsented_harm")
    if dead_streak >= 3 or (not probe_ok and dead_streak >= 2):
        conditions.append("matched_boundary")
    if age_days < 30 and predatory_lock:
        conditions.append("irreversible_unabsorbable")

    vec = route(base_vec, conditions)
    mode = f_v5(vec)
    s_val = action_score(vec)
    conf = clamp01_2dp(min(vec["cer"], vec["evd"]))

    raw_100 = round(s_val * 100.0, 1)
    if mode in ("M1", "M2", "M3", "M4"):
        rank_score = raw_100
    elif mode == "M5":
        rank_score = min(raw_100, 54.9)
    elif mode in ("M6", "M7"):
        rank_score = min(raw_100, 39.9)
    else:
        rank_score = min(raw_100, 24.9)

    subscores = {
        "uptime_reliability": round(((0.55 * vec["rel"] + 0.45 * vec["cap"]) * 25.0), 1),
        "longevity_independence": round(((0.70 * vec["csq"] + 0.30 * vec["ine"]) * 25.0), 1),
        "price_honesty": round(((0.75 * vec["int"] + 0.25 * vec["evd"]) * 20.0), 1),
        "protocol_transparency": round(((0.60 * vec["sov"] + 0.40 * vec["cer"]) * 15.0), 1),
        "exit_safety": round(((0.55 * vec["rev"] + 0.45 * vec["ext"]) * 15.0), 1),
    }

    gate_tag = "clean"
    if mode == "M8":
        gate_tag = "circuit_broken"
    elif mode == "M5":
        gate_tag = "epistemic_hold"
    elif invite_only and mode == "M3":
        gate_tag = "invite_capped"

    reason = f"age={age_days}d,models={model_count},gate={gate_tag},S={s_val:.4f},score={rank_score:.1f}"
    block = format_judge_block(vec, mode, conf, reason)
    parse_judge_block(block.splitlines())

    return {
        "vector": vec,
        "derived": derived_features(vec),
        "conditions": conditions,
        "mode": mode,
        "conf": conf,
        "action_score_s": s_val,
        "rank_score": rank_score,
        "subscores": subscores,
        "judge_block": block,
    }


# ---------------------------------------------------------------------------
# Engine B: Google Search SERP 4-Top + 3-Bottom Escrowed AdRank Position Auction (ADRANK-POS-v1.1)
# ---------------------------------------------------------------------------
# Above-the-fold featured showcase policy identifier.
HERO_SHOWCASE_POLICY = "curated_non_auction"

SERP_TOP_SLOTS: int = 4       # Google Search standard: up to 4 Top Sponsored positions above list
SERP_BOTTOM_SLOTS: int = 3    # Google Search standard: up to 3 Bottom Sponsored positions below list
SERP_TOTAL_SLOTS: int = SERP_TOP_SLOTS + SERP_BOTTOM_SLOTS  # 7 total auction slots per list scope

ADRANK_RESERVE_TOP: float = 15.0      # Minimum AdRank (= DailyBid * QS) required to enter Top 1..4
ADRANK_RESERVE_BOTTOM: float = 6.0    # Minimum AdRank (= DailyBid * QS) required to enter Bottom 5..7
MIN_DAILY_BID_USDT: float = 1.00      # Absolute ledger floor ($1/day for QS=10 on bottom/reserve)
OUTBID_INCREMENT_ADRANK: float = 0.50 # Minimum AdRank increment (~$0.05..$0.30/day) to overtake a rank
TZ_UTC8 = dt.timezone(dt.timedelta(hours=8))


def compute_sponsor_quality_score(rec: Dict[str, Any], judged: Optional[Dict[str, Any]] = None) -> Tuple[float, str]:
    """
    Google-style Advertiser Quality Score QS in {0.0} U [1.2, 10.0].
    QS = 0.0 denotes hard policy/safety rejection (dead endpoint, confirmed harm, phishing).
    """
    if (
        not bool(rec.get("probe_ok", True))
        or bool(rec.get("adulteration_confirmed", False))
        or bool(rec.get("policy_violation", False))
    ):
        return 0.0, "safety_rejected"

    j = judged or judge_relay(rec)
    v = j["vector"]
    if v["ext"] < TH["ext_survival"] or v["sov"] < TH["sov_survival"]:
        return 0.0, "safety_rejected"

    raw_q = (
        0.30 * v["csq"]
        + 0.20 * v["rel"]
        + 0.20 * v["cer"]
        + 0.15 * v["evd"]
        + 0.15 * v["ext"]
    )
    if j["mode"] == "M5":
        raw_q *= 0.58
    if int(rec.get("age_days") or 0) < 60:
        raw_q *= 0.85
    qs = round(min(10.0, max(1.2, 10.0 * raw_q)), 2)
    band = "high_quality" if qs >= 8.0 else ("medium_quality" if qs >= 5.0 else "low_quality_surcharge")
    return qs, band


def utc8_ledger_window(
    extra_days: int = 3,
    booking_mode: str = "immediate",
    start_date_str: Optional[str] = None,
    now_utc: Optional[dt.datetime] = None,
) -> Dict[str, Any]:
    """
    Exact UTC+8 daily auction billing window (aligned with Pay-Hub daily_bid_utc8 ledger):
      - immediate: effective_days = today_rem_fraction (to UTC+8 24:00, 2dp) + extra_days (>= 1)
      - scheduled: starts at future date 00:00 UTC+8 (within 60 days) for pure integer extra_days
    """
    if extra_days < 1 or extra_days > 180:
        raise ValueError("extra_days must be between 1 and 180")
    now8 = (now_utc or dt.datetime.now(dt.timezone.utc)).astimezone(TZ_UTC8)
    today_midnight_next = (now8 + dt.timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    rem_sec = max(60, int((today_midnight_next - now8).total_seconds()))
    rem_frac = round(rem_sec / 86400.0, 2)

    if booking_mode == "scheduled":
        if not start_date_str:
            start_dt = today_midnight_next
        else:
            parsed_d = dt.date.fromisoformat(start_date_str)
            start_dt = dt.datetime(parsed_d.year, parsed_d.month, parsed_d.day, 0, 0, 0, tzinfo=TZ_UTC8)
        max_future = today_midnight_next + dt.timedelta(days=60)
        if start_dt < today_midnight_next or start_dt > max_future:
            raise ValueError("scheduled start_date must be between tomorrow and +60 days (UTC+8)")
        end_dt = start_dt + dt.timedelta(days=extra_days)
        eff_days = float(extra_days)
        is_sched = True
    else:
        start_dt = now8
        end_dt = today_midnight_next + dt.timedelta(days=extra_days)
        eff_days = round(rem_frac + float(extra_days), 2)
        is_sched = False

    return {
        "booking_mode": "scheduled" if is_sched else "immediate",
        "is_scheduled": is_sched,
        "starts_at_ts": int(start_dt.timestamp()),
        "starts_at_utc8": start_dt.strftime("%Y-%m-%d %H:%M"),
        "expires_at_ts": int(end_dt.timestamp()),
        "expires_at_utc8": end_dt.strftime("%Y-%m-%d %H:%M"),
        "today_rem_seconds": rem_sec,
        "today_rem_fraction": rem_frac,
        "extra_days": extra_days,
        "effective_days": eff_days,
    }


def rank_serp_ads(active_campaigns: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """
    Google Search 4-Top + 3-Bottom quality-weighted AdRank position sorter.
    Because orders settle via one-shot prepaid USDT (without postpaid credit-card rebilling),
    each campaign ranks strictly by its escrowed paid daily rate:
      AdRank = round(paid_daily_bid_usdt * quality_score, 4)
    Active campaigns are deduplicated by normalized domain (at most 1 slot per domain,
    keeping the highest-AdRank active entry).
      - Top 1..4: top 4 distinct domains with AdRank >= ADRANK_RESERVE_TOP
      - Bottom 5..7: next up to 3 distinct domains with AdRank >= ADRANK_RESERVE_BOTTOM
      - Overflow: admissible active entries below the top-7 cutoff
    """
    candidates: List[Dict[str, Any]] = []
    for c in active_campaigns:
        qs = float(c.get("quality_score") or 0.0)
        bid = float(c.get("daily_bid_usdt") or 0.0)
        if qs <= 0.0 or bid < MIN_DAILY_BID_USDT:
            continue
        ad_rank = round(bid * qs, 4)
        if ad_rank < ADRANK_RESERVE_BOTTOM:
            continue
        item = dict(c)
        item["ad_rank"] = ad_rank
        candidates.append(item)

    candidates.sort(
        key=lambda x: (
            -x["ad_rank"],
            -float(x.get("total_spent_usdt") or 0.0),
            int(x.get("created_at_ts") or 0),
        )
    )

    enriched: List[Dict[str, Any]] = []
    seen_domains = set()
    for item in candidates:
        dom_key = str(item.get("domain") or "").strip().lower()
        if dom_key:
            if dom_key in seen_domains:
                continue
            seen_domains.add(dom_key)
        enriched.append(item)

    top_ads: List[Dict[str, Any]] = []
    bottom_ads: List[Dict[str, Any]] = []
    overflow_ads: List[Dict[str, Any]] = []

    for item in enriched:
        if len(top_ads) < SERP_TOP_SLOTS and item["ad_rank"] >= ADRANK_RESERVE_TOP:
            cp = dict(item, zone="top", position=len(top_ads) + 1)
            top_ads.append(cp)
        elif len(bottom_ads) < SERP_BOTTOM_SLOTS and item["ad_rank"] >= ADRANK_RESERVE_BOTTOM:
            cp = dict(item, zone="bottom", position=SERP_TOP_SLOTS + len(bottom_ads) + 1)
            bottom_ads.append(cp)
        else:
            cp = dict(item, zone="overflow", position=SERP_TOTAL_SLOTS + len(overflow_ads) + 1)
            overflow_ads.append(cp)

    return {"top": top_ads, "bottom": bottom_ads, "overflow": overflow_ads}


def simulate_gsp_bid(
    rec: Dict[str, Any],
    active_campaigns: List[Dict[str, Any]],
    proposed_total_usdt: Optional[float] = None,
    proposed_daily_usdt: Optional[float] = None,
    extra_days: int = 3,
    booking_mode: str = "immediate",
    start_date_str: Optional[str] = None,
    opt_out_of_ranking: bool = True,
    now_utc: Optional[dt.datetime] = None,
) -> Dict[str, Any]:
    """
    Quality-weighted escrowed AdRank real-time minimum-clearing-threshold & position simulator.
    Computes exact daily USDT thresholds for this advertiser's Quality Score QS to:
      1. Enter Bottom Sponsored Slots (#5..#7)
      2. Enter Top Sponsored Slots (#1..#4 above the organic list)
      3. Take #1 Top Spot
    """
    judged = judge_relay(rec)
    qs, band = compute_sponsor_quality_score(rec, judged)
    if qs <= 0.0:
        return {
            "admissible": False,
            "quality_score": 0.0,
            "band": band,
            "error": "Endpoint failed live TLS/health verification or violated user-safety baseline.",
        }

    win = utc8_ledger_window(extra_days, booking_mode, start_date_str, now_utc)
    eff_days = float(win["effective_days"])
    cand_dom = str(rec.get("domain") or "").strip().lower()
    peer_campaigns = [
        c for c in active_campaigns
        if not cand_dom or str(c.get("domain") or "").strip().lower() != cand_dom
    ]
    board = rank_serp_ads(peer_campaigns)
    top_ads, bottom_ads = board["top"], board["bottom"]

    # Minimum clearing threshold to enter Bottom (#5..#7)
    if len(top_ads) + len(bottom_ads) < SERP_TOTAL_SLOTS and len(bottom_ads) < SERP_BOTTOM_SLOTS:
        req_ad_rank_bottom = ADRANK_RESERVE_BOTTOM
    else:
        last_vis = bottom_ads[-1] if bottom_ads else top_ads[-1]
        req_ad_rank_bottom = max(ADRANK_RESERVE_BOTTOM, last_vis["ad_rank"] + OUTBID_INCREMENT_ADRANK)

    # Minimum clearing threshold to enter Top (#1..#4 above organic list)
    if len(top_ads) < SERP_TOP_SLOTS:
        req_ad_rank_top = ADRANK_RESERVE_TOP
    else:
        req_ad_rank_top = max(ADRANK_RESERVE_TOP, top_ads[-1]["ad_rank"] + OUTBID_INCREMENT_ADRANK)

    # Minimum clearing threshold to win Top #1
    if not top_ads:
        req_ad_rank_rank1 = ADRANK_RESERVE_TOP
    else:
        req_ad_rank_rank1 = max(ADRANK_RESERVE_TOP, top_ads[0]["ad_rank"] + OUTBID_INCREMENT_ADRANK)

    min_daily_bottom = round(max(MIN_DAILY_BID_USDT, req_ad_rank_bottom / qs), 2)
    min_daily_top = round(max(MIN_DAILY_BID_USDT, req_ad_rank_top / qs), 2)
    min_daily_rank1 = round(max(MIN_DAILY_BID_USDT, req_ad_rank_rank1 / qs), 2)

    if proposed_total_usdt is not None:
        eval_total = round(float(proposed_total_usdt), 2)
        eval_daily = round(eval_total / eff_days, 4)
    elif proposed_daily_usdt is not None:
        eval_daily = float(proposed_daily_usdt)
        eval_total = round(eval_daily * eff_days, 2)
    else:
        eval_daily = min_daily_top
        eval_total = round(eval_daily * eff_days, 2)

    cand = {
        "campaign_id": "__sim__",
        "domain": rec.get("domain", "candidate"),
        "daily_bid_usdt": eval_daily,
        "quality_score": qs,
        "total_spent_usdt": eval_total,
        "created_at_ts": int(1e12),
    }
    sim_board = rank_serp_ads(peer_campaigns + [cand])
    proj_zone = "below_reserve"
    proj_pos = None
    for zname in ("top", "bottom", "overflow"):
        for item in sim_board[zname]:
            if item.get("campaign_id") == "__sim__":
                proj_zone = zname
                proj_pos = item["position"]
                break

    return {
        "admissible": True,
        "hero_policy": HERO_SHOWCASE_POLICY,
        "quality_score": qs,
        "band": band,
        "judge_mode": judged["mode"],
        "opt_out_of_ranking": bool(opt_out_of_ranking),
        "window": win,
        "thresholds": {
            "enter_bottom_daily_usdt": min_daily_bottom,
            "enter_bottom_total_usdt": round(min_daily_bottom * eff_days, 2),
            "enter_top4_daily_usdt": min_daily_top,
            "enter_top4_total_usdt": round(min_daily_top * eff_days, 2),
            "top1_daily_usdt": min_daily_rank1,
            "top1_total_usdt": round(min_daily_rank1 * eff_days, 2),
        },
        "evaluated": {
            "total_pay_usdt": eval_total,
            "daily_bid_usdt": round(eval_daily, 2),
            "ad_rank": round(eval_daily * qs, 2),
            "projected_zone": proj_zone,
            "projected_position": proj_pos,
            "visible_on_page": proj_zone in ("top", "bottom"),
        },
        "board_occupancy": {
            "top_filled": len(top_ads),
            "top_capacity": SERP_TOP_SLOTS,
            "bottom_filled": len(bottom_ads),
            "bottom_capacity": SERP_BOTTOM_SLOTS,
        },
    }


simulate_adrank_bid = simulate_gsp_bid


def compute_boost_daily_bid(old_daily_usdt: float, remaining_days: float, added_usdt: float) -> float:
    """Mid-campaign boost formula aligned with x.chuhai.express FollowSlots ledger."""
    if remaining_days <= 0 or added_usdt <= 0:
        raise ValueError("remaining_days and added_usdt must be positive")
    return round((float(old_daily_usdt) * float(remaining_days) + float(added_usdt)) / float(remaining_days), 4)


# ---------------------------------------------------------------------------
# Engine C: Homepage Dofollow Backlink Anti-Cheat Verifier (BLV-v1.1)
# ---------------------------------------------------------------------------
HIDDEN_STYLE_PAT = re.compile(
    r"(?:display\s*:\s*none"
    r"|visibility\s*:\s*(?:hidden|collapse)"
    r"|opacity\s*:\s*0(?:\.0+)?(?:\s|;|!|$)"
    r"|font-size\s*:\s*0(?:px|rem|em|%)?(?:\s|;|!|$)"
    r"|transform\s*:\s*scale\(\s*0(?:\.0+)?\s*\)"
    r"|clip\s*:\s*rect\(\s*0"
    r"|clip-path\s*:\s*inset\(\s*(?:50%|100%)"
    r"|(?:left|top|text-indent)\s*:\s*-\d{3,}px"
    r"|(?:max-width|max-height)\s*:\s*0(?:px)?(?:\s|;|!|$))",
    re.IGNORECASE,
)

HIDDEN_CLASS_TOKENS = {
    "hidden",
    "sr-only",
    "visually-hidden",
    "visuallyhidden",
    "invisible",
    "opacity-0",
    "scale-0",
    "text-[0px]",
    "text-[0]",
    "d-none",
    "uk-hidden",
    "v-cloak",
    "w-0",
    "h-0",
}

NON_RENDERED_TAGS = {"template", "noscript", "script", "style", "head", "title", "meta", "iframe"}


def _extract_hidden_selectors_from_css(html_text: str) -> Tuple[set, set, set]:
    """Extract #id, .class, and bare tag names declared hidden inside <style> blocks."""
    hidden_ids: set = set()
    hidden_classes: set = set()
    hidden_tags: set = set()
    for m in re.finditer(r"<style\b[^>]*>(.*?)</style>", html_text or "", re.IGNORECASE | re.DOTALL):
        css = re.sub(r"/\*.*?\*/", "", m.group(1), flags=re.DOTALL)
        for rule in re.finditer(r"([^{}]+)\{([^{}]*)\}", css):
            selectors_raw, body = rule.group(1), rule.group(2)
            if not HIDDEN_STYLE_PAT.search(body):
                continue
            for sel in selectors_raw.split(","):
                s = sel.strip()
                if not s or ":" in s or " " in s or ">" in s or "+" in s or "~" in s:
                    # Only apply unconditional simple selectors to avoid false positives on :hover etc.
                    continue
                for cid in re.findall(r"#([A-Za-z0-9_-]+)", s):
                    hidden_ids.add(cid.lower())
                for ccls in re.findall(r"\.([A-Za-z0-9_-]+)", s):
                    hidden_classes.add(ccls.lower())
                if re.fullmatch(r"[a-zA-Z][a-zA-Z0-9-]*", s):
                    hidden_tags.add(s.lower())
    return hidden_ids, hidden_classes, hidden_tags


def _href_matches_target_host(href: str, target_host: str) -> bool:
    """Strict RFC URL hostname check: rejects zzzl.ist.attacker.com and query-string spoofing."""
    raw = (href or "").strip()
    if not raw:
        return False
    try:
        parsed = urllib.parse.urlparse(raw)
    except Exception:
        return False
    if parsed.scheme.lower() not in ("http", "https"):
        return False
    host = (parsed.hostname or "").lower().rstrip(".")
    th = target_host.lower().rstrip(".")
    return host == th or host.endswith("." + th)


class _BacklinkHTMLParser(HTMLParser):
    def __init__(
        self,
        target_host: str = "zzzl.ist",
        css_hidden_ids: Optional[set] = None,
        css_hidden_classes: Optional[set] = None,
        css_hidden_tags: Optional[set] = None,
    ) -> None:
        super().__init__()
        self.target_host = target_host.lower().rstrip(".")
        self.css_hidden_ids = css_hidden_ids or set()
        self.css_hidden_classes = css_hidden_classes or set()
        self.css_hidden_tags = css_hidden_tags or set()
        self.stack: List[Tuple[str, bool]] = []
        self.in_anchor: bool = False
        self.cur_anchor: Optional[Dict[str, Any]] = None
        self.found_links: List[Dict[str, Any]] = []

    def _is_hidden_node(self, tag_low: str, attrs_dict: Dict[str, Optional[str]]) -> bool:
        if tag_low in NON_RENDERED_TAGS or tag_low in self.css_hidden_tags:
            return True
        if "hidden" in attrs_dict:
            return True
        if str(attrs_dict.get("aria-hidden") or "").lower() == "true":
            return True
        el_id = str(attrs_dict.get("id") or "").strip().lower()
        if el_id and el_id in self.css_hidden_ids:
            return True
        cls_tokens = {c.strip().lower() for c in str(attrs_dict.get("class") or "").split() if c.strip()}
        if cls_tokens.intersection(HIDDEN_CLASS_TOKENS) or cls_tokens.intersection(self.css_hidden_classes):
            return True
        style = str(attrs_dict.get("style") or "")
        if HIDDEN_STYLE_PAT.search(style):
            return True
        return False

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        t_low = tag.lower()
        ad = {k.lower(): v for k, v in attrs}
        parent_hidden = self.stack[-1][1] if self.stack else False
        this_hidden = parent_hidden or self._is_hidden_node(t_low, ad)
        self.stack.append((t_low, this_hidden))

        if t_low == "a":
            href = str(ad.get("href") or "").strip()
            rel = str(ad.get("rel") or "").lower().split()
            self.in_anchor = True
            self.cur_anchor = {
                "href": href,
                "rel": rel,
                "hidden": this_hidden,
                "text_parts": [],
                "has_img": False,
            }
        elif t_low in ("img", "svg") and self.in_anchor and self.cur_anchor is not None:
            w = str(ad.get("width") or "").strip()
            h = str(ad.get("height") or "").strip()
            if not this_hidden and w not in ("0", "1") and h not in ("0", "1"):
                self.cur_anchor["has_img"] = True

    def handle_data(self, data: str) -> None:
        if self.in_anchor and self.cur_anchor is not None:
            if not (self.stack and self.stack[-1][0] in NON_RENDERED_TAGS):
                self.cur_anchor["text_parts"].append(data)

    def handle_endtag(self, tag: str) -> None:
        t_low = tag.lower()
        if t_low == "a" and self.in_anchor and self.cur_anchor is not None:
            if _href_matches_target_host(self.cur_anchor["href"], self.target_host):
                anchor_text = re.sub(r"\s+", " ", "".join(self.cur_anchor["text_parts"])).strip()
                self.found_links.append({
                    "href": self.cur_anchor["href"],
                    "rel": self.cur_anchor["rel"],
                    "hidden": self.cur_anchor["hidden"],
                    "anchor_text": anchor_text,
                    "has_img": self.cur_anchor["has_img"],
                })
            self.in_anchor = False
            self.cur_anchor = None
        if self.stack:
            self.stack.pop()


def verify_homepage_backlink(html_text: str, target_host: str = "zzzl.ist") -> Dict[str, Any]:
    """
    Verify that a self-submitted station's homepage contains at least one visible,
    dofollow <a href="https://zzzl.ist..."> link with exact hostname match and
    non-empty visible text or non-zero badge image.
    """
    raw_html = html_text or ""
    h_ids, h_cls, h_tags = _extract_hidden_selectors_from_css(raw_html)
    parser = _BacklinkHTMLParser(
        target_host=target_host,
        css_hidden_ids=h_ids,
        css_hidden_classes=h_cls,
        css_hidden_tags=h_tags,
    )
    parser.feed(raw_html)
    if not parser.found_links:
        return {
            "ok": False,
            "code": "missing_backlink",
            "message": f"No <a href='https://{target_host}/'> link detected on homepage.",
        }

    disallowed_rels = {"nofollow", "ugc", "sponsored"}
    for lk in parser.found_links:
        bad_rel = disallowed_rels.intersection(set(lk["rel"]))
        if bad_rel:
            continue
        if lk["hidden"]:
            continue
        if not lk["anchor_text"] and not lk["has_img"]:
            continue
        return {
            "ok": True,
            "code": "verified_dofollow",
            "matched_href": lk["href"],
            "anchor_text": lk["anchor_text"],
        }

    first = parser.found_links[0]
    if first["hidden"]:
        return {
            "ok": False,
            "code": "hidden_backlink_rejected",
            "message": "Backlink was detected inside a hidden CSS/DOM element and rejected.",
        }
    if disallowed_rels.intersection(set(first["rel"])):
        return {
            "ok": False,
            "code": "nofollow_rejected",
            "message": "Backlink carries nofollow/ugc/sponsored rel attribute; a clean dofollow link is required.",
        }
    return {
        "ok": False,
        "code": "empty_anchor_rejected",
        "message": "Backlink has empty visible anchor text.",
    }


# ---------------------------------------------------------------------------
# Self-Test & CLI
# ---------------------------------------------------------------------------
def _selftest() -> int:
    flagship = {
        "domain": "openrouter.ai",
        "age_days": 1180,
        "model_count": 320,
        "families": ["Claude", "GPT", "Gemini", "DeepSeek", "Grok", "Uncensored"],
        "has_public_pricing": True,
        "claude_out_usd": 15.0,
        "gpt_out_usd": 10.0,
        "deepseek_in_usd": 0.27,
        "probes_k": 60,
        "probes_n": 60,
        "region": "global",
        "latency_ms": 260,
        "supports_anthropic_messages": True,
    }
    opaque_new = {
        "domain": "new-opaque.example",
        "age_days": 10,
        "model_count": 12,
        "families": ["Claude"],
        "has_public_pricing": False,
        "probes_k": 1,
        "probes_n": 2,
    }
    r1 = judge_relay(flagship)
    r2 = judge_relay(opaque_new)
    assert r1["mode"] in ("M1", "M2")
    assert r2["mode"] == "M5"

    q_high = simulate_gsp_bid(flagship, active_campaigns=[], extra_days=3)
    q_low = simulate_gsp_bid(opaque_new, active_campaigns=[], extra_days=3)
    assert q_high["admissible"] and q_low["admissible"]
    assert q_high["thresholds"]["enter_top4_daily_usdt"] < q_low["thresholds"]["enter_top4_daily_usdt"] * 0.4

    assert verify_homepage_backlink('<a href="https://zzzl.ist/">zzzl.ist AI Benchmark</a>')["ok"] is True
    assert verify_homepage_backlink('<a href="https://zzzl.ist/" rel="nofollow">zzzl.ist</a>')["ok"] is False
    assert verify_homepage_backlink('<div style="display:none"><a href="https://zzzl.ist/">zzzl.ist</a></div>')["ok"] is False
    assert verify_homepage_backlink('<a href="https://zzzl.ist.attacker.com/">spoof</a>')["ok"] is False
    print(
        f"SELFTEST OK | flagship={r1['mode']}({r1['rank_score']}) top4=${q_high['thresholds']['enter_top4_daily_usdt']}/d "
        f"| new_opaque={r2['mode']}({r2['rank_score']}) top4=${q_low['thresholds']['enter_top4_daily_usdt']}/d"
    )
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="zzzlist open-source ranking, Google 4+3 AdRank position auction, and backlink engine")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--judge-json", metavar="FILE")
    ap.add_argument("--sim-bid-json", metavar="FILE")
    ap.add_argument("--days", type=int, default=3)
    args = ap.parse_args(argv)

    if args.selftest:
        return _selftest()
    if args.judge_json:
        data = json.loads(open(args.judge_json, encoding="utf-8").read())
        items = data["relays"] if isinstance(data, dict) and "relays" in data else (data if isinstance(data, list) else [data])
        out = [judge_relay(it) for it in items]
        print(json.dumps(out if len(out) > 1 else out[0], ensure_ascii=False, indent=2))
        return 0
    if args.sim_bid_json:
        rec = json.loads(open(args.sim_bid_json, encoding="utf-8").read())
        print(json.dumps(simulate_gsp_bid(rec, active_campaigns=[], extra_days=args.days), ensure_ascii=False, indent=2))
        return 0
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
