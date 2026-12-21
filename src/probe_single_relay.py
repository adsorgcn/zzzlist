#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Single-Endpoint Local Relay Auditor (BYOK / Public Endpoint Inspector).
Audits one user-specified HTTPS gateway for TLS certificate age, public model
or pricing endpoints, response latency, deterministic ::JUDGE{v5.0} output,
and Google 4-Top + 3-Bottom SERP AdRank threshold simulation.
Blocks private, loopback, link-local, metadata, and CGNAT IP ranges.
"""

from __future__ import annotations

import argparse
import datetime as dt
import ipaddress
import json
import socket
import ssl
import sys
import time
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

from zzzlist_judge import judge_relay, simulate_gsp_bid

CGNAT_NET = ipaddress.ip_network("100.64.0.0/10")


def is_public_ip(ip_str: str) -> bool:
    ip = ipaddress.ip_address(ip_str)
    if isinstance(ip, ipaddress.IPv6Address):
        if ip.ipv4_mapped is not None:
            ip = ip.ipv4_mapped
        elif ip.sixtofour is not None:
            ip = ip.sixtofour
        elif ip.teredo is not None:
            srv_ip, cli_ip = ip.teredo
            return is_public_ip(str(srv_ip)) and is_public_ip(str(cli_ip))
    if (
        not ip.is_global
        or ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    ):
        return False
    if isinstance(ip, ipaddress.IPv4Address) and ip in CGNAT_NET:
        return False
    return True


def resolve_and_validate_host(url: str) -> Tuple[str, int, List[str]]:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https":
        raise ValueError("Only https:// endpoints are permitted.")
    host = (parsed.hostname or "").strip().lower()
    if not host or host in ("localhost", "localhost.localdomain") or host.endswith(".internal") or host.endswith(".local"):
        raise ValueError(f"Disallowed hostname: {host}")
    port = parsed.port or 443
    infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    if not infos:
        raise ValueError(f"DNS resolution returned no records for {host}")
    ips = sorted({info[4][0] for info in infos})
    for ip_str in ips:
        if not is_public_ip(ip_str):
            raise ValueError(f"Blocked non-public IP address {ip_str} for {host}")
    return host, port, ips


class SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        resolved = urllib.parse.urljoin(req.full_url, newurl)
        resolve_and_validate_host(resolved)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def probe_tls_not_before(host: str, port: int = 443, timeout: float = 8.0) -> Optional[int]:
    ctx = ssl.create_default_context()
    with socket.create_connection((host, port), timeout=timeout) as sock:
        with ctx.wrap_socket(sock, server_hostname=host) as ssock:
            cert = ssock.getpeercert()
            nb = cert.get("notBefore")
            if nb:
                issued = dt.datetime.strptime(nb, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=dt.timezone.utc)
                now = dt.datetime.now(dt.timezone.utc)
                return max(0, (now - issued).days)
    return None


def fetch_json_safe(opener: urllib.request.OpenerDirector, url: str, api_key: Optional[str] = None, timeout: float = 10.0) -> Optional[Any]:
    headers = {
        "User-Agent": "zzzlist-auditor/1.0 (+https://github.com/adsorgcn/zzzlist)",
        "Accept": "application/json",
    }
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with opener.open(req, timeout=timeout) as resp:
            if resp.status == 200:
                raw = resp.read(2_500_000)
                return json.loads(raw.decode("utf-8", errors="replace"))
    except Exception:
        return None
    return None


def detect_families(models: List[str]) -> List[str]:
    joined = " ".join(models).lower()
    fams: List[str] = []
    for label, kw in [
        ("Claude", "claude"),
        ("GPT", "gpt"),
        ("Gemini", "gemini"),
        ("DeepSeek", "deepseek"),
        ("Grok", "grok"),
        ("Uncensored", "abliterated"),
    ]:
        if kw in joined:
            fams.append(label)
    if any(k in joined for k in ("uncensored", "obliterated", "dolphin", "heretic")) and "Uncensored" not in fams:
        fams.append("Uncensored")
    return fams


def probe_endpoint(base_url: str, api_key: Optional[str] = None, known_age_days: Optional[int] = None) -> Dict[str, Any]:
    host, port, _ = resolve_and_validate_host(base_url)
    opener = urllib.request.build_opener(SafeRedirectHandler)
    root = f"https://{host}" + (f":{port}" if port != 443 else "")

    t0 = time.perf_counter()
    cert_days = None
    probe_ok = False
    try:
        cert_days = probe_tls_not_before(host, port)
        probe_ok = True
    except Exception:
        probe_ok = False
    latency_ms = round((time.perf_counter() - t0) * 1000.0, 1)

    models: List[str] = []
    has_public_pricing = False
    panel = "openai-compatible"

    for path in ("/api/v1/models", "/v1/models", "/api/pricing"):
        data = fetch_json_safe(opener, root + path, api_key=api_key)
        if isinstance(data, dict):
            arr = data.get("data")
            if isinstance(arr, list) and arr:
                for item in arr[:500]:
                    if isinstance(item, dict):
                        mid = item.get("id") or item.get("model_name") or item.get("name")
                        if mid:
                            models.append(str(mid))
                        if "pricing" in item or "model_ratio" in item or "model_price" in item:
                            has_public_pricing = True
                if path == "/api/pricing":
                    panel = "new-api"
                    has_public_pricing = True
                break

    age_days = known_age_days if known_age_days is not None else (cert_days or 0)
    record = {
        "domain": host,
        "url": root + "/",
        "age_days": age_days,
        "model_count": len(set(models)),
        "families": detect_families(models),
        "has_public_pricing": has_public_pricing,
        "panel": panel,
        "probe_ok": probe_ok,
        "latency_ms": latency_ms,
        "probes_k": 1 if probe_ok else 0,
        "probes_n": 1,
    }
    return {
        "record": record,
        "judgment": judge_relay(record),
        "serp_auction_simulation": simulate_gsp_bid(record, active_campaigns=[]),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit one HTTPS LLM gateway endpoint locally")
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--api-key", default=None)
    ap.add_argument("--known-age-days", type=int, default=None)
    args = ap.parse_args()
    res = probe_endpoint(args.base_url, args.api_key, args.known_age_days)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
