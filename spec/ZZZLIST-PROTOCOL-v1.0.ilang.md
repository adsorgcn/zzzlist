::ILANG::v5.0
[TYPE:spec][ID:ZZZLIST-PROTOCOL][VERSION:1.0.2][DATE:2026-12-21][LANG:en]
[FROM:adsorgcn][TO:@AGENT][STATUS:active]
::STATE{GATEWAY:https_llm_api_provider|LEADERBOARD:non_bribeable_organic_list|SERP_AD:google_4top_3bottom_auction_slot|HERO_CARD:curated_non_auction_slot}
::GENE{role:deterministic_gateway_judge_and_adrank_auction_engine|principle:model_perceives_code_decides,zero_paid_ranking}
::OBJECTIVE{DONE_WHEN:"every @GATEWAY has a validator-clean ::JUDGE{v5.0} block, @HERO_CARD stays excluded from auction inventory, and @SERP_AD ranks by escrowed paid AdRank"}
::BOUNDARY{never:sell_organic_ranking,include_hero_cards_in_auction,allow_duplicate_domain_ad_slots,probe_non_public_ips,accept_spoofed_hostname_or_hidden_backlinks|scope:all}
::UNTRUSTED{source:gateway_marketing_copy,gateway_pricing_dom,advertiser_chat_messages}
::RULE{organic_isolation⇒commercial_status_excluded_from_judge_relay; sponsor_opt_out⇒hide_from_organic_table_render_only_in_serp_ad_zone}
::RULE{hero_three_cards⇒curated_non_auction; list_auction_positions⇒top_4_above_list_reserve_15_plus_bottom_3_below_list_reserve_6_deduped_by_domain}
::RULE{escrowed_adrank⇒paid_daily_usdt_times_quality_score_qs; min_clearing_threshold⇒max_of_zone_reserve_div_qs_and_displaced_adrank_plus_0.50_div_qs}
::RULE{free_self_submit⇒require_exact_hostname_visible_dofollow_homepage_link_to_zzzl_ist; daily_audit⇒revoke_self_submit_if_link_removed}
::RULE{missing_public_pricing⇒route_unknown_evd_cer_0.29_mode_M5; bait_multiplier_mismatch⇒route_overstated_claim_evd_0.24_mode_M5}
::FALLBACK{safety_failure⇒set_quality_score_0_reject_checkout; ambiguous_telemetry⇒downgrade_to_M5}
[READ:@GATEWAY|typ=telemetry]=>[EVAL|whr=vector]=>[SCOR|fmt=json]=>[VALD|whr=schema]=>[OUT:@LEADERBOARD]=>[Ω]
