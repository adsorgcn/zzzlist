# -*- coding: utf-8 -*-
import datetime as dt
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import zzzlist_judge as zj
import probe_single_relay as psr


class TestZzzlistEngines(unittest.TestCase):
    def test_selftest(self):
        self.assertEqual(zj._selftest(), 0)

    def test_organic_ranking_zero_ad_influence(self):
        rec = {
            "domain": "clean-gateway.example",
            "age_days": 1100,
            "model_count": 110,
            "families": ["Claude", "GPT", "Gemini", "DeepSeek"],
            "has_public_pricing": True,
            "claude_out_usd": 12.0,
            "gpt_out_usd": 8.0,
            "probes_k": 45,
            "probes_n": 45,
        }
        j1 = zj.judge_relay(rec)
        j2 = zj.judge_relay(dict(rec, is_sponsor=True, daily_bid_usdt=999.0))
        self.assertEqual(j1, j2)

    def test_google_4top_3bottom_gsp_auction(self):
        # Create 6 existing bidders with QS=8.0 and bids 5, 4, 3, 2, 1.5, 1.2
        campaigns = [
            {"campaign_id": f"c{i}", "domain": f"d{i}.example", "daily_bid_usdt": b, "quality_score": 8.0, "total_spent_usdt": b * 7, "created_at_ts": i}
            for i, b in enumerate([5.0, 4.0, 3.0, 2.0, 1.5, 1.2], 1)
        ]
        board = zj.rank_serp_ads(campaigns)
        self.assertEqual(len(board["top"]), 4)      # 5*8=40, 32, 24, 16 all >= 15.0
        self.assertEqual(len(board["bottom"]), 2)   # 1.5*8=12, 1.2*8=9.6 both >= 6.0

        # Compare high-QS veteran vs low-QS newbie trying to enter Top 4 (must beat 4th spot AdRank=16.0)
        vet = {"domain": "vet.example", "age_days": 2000, "model_count": 150, "families": ["Claude", "GPT"], "has_public_pricing": True, "claude_out_usd": 12.0, "probes_k": 60, "probes_n": 60}
        newbie = {"domain": "new.example", "age_days": 7, "model_count": 10, "families": ["GPT"], "has_public_pricing": False, "probes_k": 1, "probes_n": 2}

        now_fixed = dt.datetime(2026, 12, 21, 4, 0, 0, tzinfo=dt.timezone.utc)  # 12:00 UTC+8 -> 0.50 day left
        sim_vet = zj.simulate_gsp_bid(vet, campaigns, extra_days=3, now_utc=now_fixed)
        sim_new = zj.simulate_gsp_bid(newbie, campaigns, extra_days=3, now_utc=now_fixed)

        self.assertEqual(sim_vet["window"]["effective_days"], 3.5)
        self.assertGreater(sim_vet["quality_score"], sim_new["quality_score"])
        self.assertLess(sim_vet["thresholds"]["enter_top4_daily_usdt"], sim_new["thresholds"]["enter_top4_daily_usdt"])

        # Boost check
        self.assertAlmostEqual(zj.compute_boost_daily_bid(2.0, 2.5, 5.0), 4.0)

    def test_homepage_backlink_anticheat(self):
        ok_html = '<footer><a href="https://zzzl.ist/en/" target="_blank">Listed on zzzl.ist</a></footer>'
        self.assertTrue(zj.verify_homepage_backlink(ok_html)["ok"])

        nf_html = '<a href="https://zzzl.ist/" rel="noopener nofollow">zzzl.ist</a>'
        self.assertEqual(zj.verify_homepage_backlink(nf_html)["code"], "nofollow_rejected")

        hid_html = '<div style="visibility:hidden"><a href="https://zzzl.ist/">zzzl.ist</a></div>'
        self.assertEqual(zj.verify_homepage_backlink(hid_html)["code"], "hidden_backlink_rejected")

        miss_html = '<a href="https://example.org/">Other</a>'
        self.assertEqual(zj.verify_homepage_backlink(miss_html)["code"], "missing_backlink")

    def test_ssrf_guard(self):
        for ip in ("127.0.0.1", "10.0.0.8", "192.168.0.1", "169.254.169.254", "100.99.154.5", "::1"):
            self.assertFalse(psr.is_public_ip(ip))
        self.assertTrue(psr.is_public_ip("1.1.1.1"))


if __name__ == "__main__":
    unittest.main()
