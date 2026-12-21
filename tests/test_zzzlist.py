# -*- coding: utf-8 -*-
import datetime as dt
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import zzzlist_judge as zj
import probe_single_relay as psr


class TestZzzlistEngines(unittest.TestCase):
    def test_selftest(self):
        self.assertEqual(zj._selftest(), 0)

    def test_hero_policy_unified(self):
        self.assertEqual(zj.HERO_SHOWCASE_POLICY, "curated_non_auction")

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

    def test_google_4top_3bottom_adrank_auction_and_domain_dedup(self):
        campaigns = [
            {"campaign_id": f"c{i}", "domain": f"d{i}.example", "daily_bid_usdt": b, "quality_score": 8.0, "total_spent_usdt": b * 7, "created_at_ts": i}
            for i, b in enumerate([5.0, 4.0, 3.0, 2.0, 1.5, 1.2], 1)
        ]
        # Inject duplicate lower/higher campaigns for d1.example to assert strict 1-slot-per-domain deduplication
        campaigns.append({"campaign_id": "c1_dup_low", "domain": "d1.example", "daily_bid_usdt": 3.5, "quality_score": 8.0, "total_spent_usdt": 20.0, "created_at_ts": 99})
        campaigns.append({"campaign_id": "c1_dup_high", "domain": "D1.EXAMPLE", "daily_bid_usdt": 6.0, "quality_score": 8.0, "total_spent_usdt": 42.0, "created_at_ts": 100})

        board = zj.rank_serp_ads(campaigns)
        self.assertEqual(len(board["top"]), 4)
        self.assertEqual(len(board["bottom"]), 2)
        all_doms = [x["domain"].lower() for x in board["top"] + board["bottom"]]
        self.assertEqual(len(all_doms), len(set(all_doms)))
        self.assertEqual(board["top"][0]["campaign_id"], "c1_dup_high")

        vet = {"domain": "vet.example", "age_days": 2000, "model_count": 150, "families": ["Claude", "GPT"], "has_public_pricing": True, "claude_out_usd": 12.0, "probes_k": 60, "probes_n": 60}
        newbie = {"domain": "new.example", "age_days": 7, "model_count": 10, "families": ["GPT"], "has_public_pricing": False, "probes_k": 1, "probes_n": 2}

        now_fixed = dt.datetime(2026, 12, 21, 4, 0, 0, tzinfo=dt.timezone.utc)
        sim_vet = zj.simulate_gsp_bid(vet, campaigns, extra_days=3, now_utc=now_fixed)
        sim_new = zj.simulate_gsp_bid(newbie, campaigns, extra_days=3, now_utc=now_fixed)

        self.assertEqual(sim_vet["window"]["effective_days"], 3.5)
        self.assertGreater(sim_vet["quality_score"], sim_new["quality_score"])
        self.assertLess(sim_vet["thresholds"]["enter_top4_daily_usdt"], sim_new["thresholds"]["enter_top4_daily_usdt"])
        self.assertAlmostEqual(zj.compute_boost_daily_bid(2.0, 2.5, 5.0), 4.0)

    def test_homepage_backlink_hostname_and_hidden_anticheat(self):
        ok_html = '<footer><a href="https://zzzl.ist/en/" target="_blank">Listed on zzzl.ist</a></footer>'
        self.assertTrue(zj.verify_homepage_backlink(ok_html)["ok"])

        sub_ok = '<footer><a href="https://www.zzzl.ist/">zzzl.ist</a></footer>'
        self.assertTrue(zj.verify_homepage_backlink(sub_ok)["ok"])

        # Prefix & query-string hostname spoofing must fail with missing_backlink
        spoof1 = '<a href="https://zzzl.ist.attacker.com/">zzzl.ist</a>'
        self.assertEqual(zj.verify_homepage_backlink(spoof1)["code"], "missing_backlink")

        spoof2 = '<a href="https://attacker.com/?url=https://zzzl.ist/">zzzl.ist</a>'
        self.assertEqual(zj.verify_homepage_backlink(spoof2)["code"], "missing_backlink")

        spoof3 = '<a href="javascript://zzzl.ist/%0aalert(1)">zzzl.ist</a>'
        self.assertEqual(zj.verify_homepage_backlink(spoof3)["code"], "missing_backlink")

        nf_html = '<a href="https://zzzl.ist/" rel="noopener nofollow">zzzl.ist</a>'
        self.assertEqual(zj.verify_homepage_backlink(nf_html)["code"], "nofollow_rejected")

        hid_inline = '<div style="visibility:hidden"><a href="https://zzzl.ist/">zzzl.ist</a></div>'
        self.assertEqual(zj.verify_homepage_backlink(hid_inline)["code"], "hidden_backlink_rejected")

        hid_class = '<div class="sr-only"><a href="https://zzzl.ist/">zzzl.ist</a></div>'
        self.assertEqual(zj.verify_homepage_backlink(hid_class)["code"], "hidden_backlink_rejected")

        hid_style_tag = '<style>.sneaky-hide { display: none; }</style><p class="sneaky-hide"><a href="https://zzzl.ist/">zzzl.ist</a></p>'
        self.assertEqual(zj.verify_homepage_backlink(hid_style_tag)["code"], "hidden_backlink_rejected")

        hid_template = '<template><a href="https://zzzl.ist/">zzzl.ist</a></template>'
        self.assertEqual(zj.verify_homepage_backlink(hid_template)["code"], "hidden_backlink_rejected")

        hid_1x1_img = '<a href="https://zzzl.ist/"><img src="/x.gif" width="1" height="1"></a>'
        self.assertEqual(zj.verify_homepage_backlink(hid_1x1_img)["code"], "empty_anchor_rejected")

    def test_ssrf_guard(self):
        blocked = (
            "127.0.0.1",
            "10.0.0.8",
            "192.168.0.1",
            "169.254.169.254",
            "100.99.154.5",
            "::1",
            "::ffff:127.0.0.1",
            "::ffff:10.0.0.8",
            "::ffff:169.254.169.254",
            "::ffff:100.99.154.5",
            "2002:7f00:1::",
        )
        for ip in blocked:
            self.assertFalse(psr.is_public_ip(ip), f"Expected {ip} to be blocked")
        self.assertTrue(psr.is_public_ip("1.1.1.1"))
        self.assertTrue(psr.is_public_ip("2606:4700:4700::1111"))


if __name__ == "__main__":
    unittest.main()
