#!/usr/bin/env python3
"""ExitLens — a Solana long-tail token due-diligence agent.

Data: CoinGecko API (onchain / GeckoTerminal endpoints). Every number in the
memo comes from an API response field; the agent only does arithmetic on
those fields (ratios, constant-product slippage estimates) and says so.
"""
import json, os, sys, urllib.request, urllib.error
from datetime import datetime, timezone

DEMO_BASE = "https://api.coingecko.com/api/v3"
PRO_BASE = "https://pro-api.coingecko.com/api/v3"

GT_BASE = "https://api.geckoterminal.com/api/v2"  # CoinGecko's onchain product, public

def _get(url, headers):
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)

def fetch(path):
    """path is the CoinGecko onchain path, e.g. /onchain/networks/solana/..."""
    key = os.environ.get("COINGECKO_API_KEY", "").strip()
    plan = os.environ.get("COINGECKO_PLAN", "demo").strip().lower()
    headers = {"Accept": "application/json", "User-Agent": "ExitLens/0.1"}
    if key:
        base = PRO_BASE if plan == "pro" else DEMO_BASE
        headers["x-cg-pro-api-key" if plan == "pro" else "x-cg-demo-api-key"] = key
        return _get(base + path, headers)
    # No key: same onchain dataset via GeckoTerminal's public API.
    return _get(GT_BASE + path.replace("/onchain", "", 1), headers)

def fnum(v, default=0.0):
    try: return float(v)
    except (TypeError, ValueError): return default

def analyse_pools(pools, sell_usd=1000.0):
    """pools: list of attribute dicts from the onchain pools endpoint."""
    rows = []
    total_liq = sum(fnum(p.get("reserve_in_usd")) for p in pools)
    for p in pools:
        liq = fnum(p.get("reserve_in_usd"))
        vol = fnum((p.get("volume_usd") or {}).get("h24"))
        chg = fnum((p.get("price_change_percentage") or {}).get("h24"))
        # constant-product estimate: selling S into reserve R (one side ~R/2)
        side = liq / 2 if liq else 0
        slip = (sell_usd / (side + sell_usd) * 100) if side else None
        rows.append({
            "name": p.get("name", "?"), "address": p.get("address", ""),
            "liquidity_usd": liq, "volume_24h_usd": vol,
            "price_change_24h_pct": chg,
            "vol_liq_ratio": (vol / liq) if liq else None,
            "liq_share_pct": (liq / total_liq * 100) if total_liq else None,
            "est_slippage_pct_for_sell": slip,
            "created_at": p.get("pool_created_at"),
        })
    rows.sort(key=lambda r: -r["liquidity_usd"])
    flags = []
    if total_liq < 10000: flags.append(f"Total liquidity ${total_liq:,.0f} is thin (<$10k).")
    if rows and rows[0]["liq_share_pct"] and rows[0]["liq_share_pct"] > 80:
        flags.append(f"{rows[0]['liq_share_pct']:.0f}% of liquidity sits in one pool — single point of failure.")
    if rows and rows[0]["est_slippage_pct_for_sell"] is not None and rows[0]["est_slippage_pct_for_sell"] > 5:
        flags.append(f"Estimated slippage selling ${sell_usd:,.0f} in the deepest pool exceeds 5%.")
    hot = [r for r in rows if r["vol_liq_ratio"] and r["vol_liq_ratio"] > 3]
    if hot: flags.append("24h volume is >3x liquidity in at least one pool — churn/wash-trading risk, verify before trusting volume.")
    return {"total_liquidity_usd": total_liq, "pools": rows, "flags": flags}

def memo(token_address, sell_usd=1000.0, data=None):
    if data is None:
        data = fetch(f"/onchain/networks/solana/tokens/{token_address}/pools")
    pools = [d.get("attributes", {}) for d in data.get("data", [])]
    a = analyse_pools(pools, sell_usd)
    lines = [f"# ExitLens memo — Solana token `{token_address}`",
             f"Generated {datetime.now(timezone.utc).isoformat()} · Data: CoinGecko API (onchain pools)",
             f"\n**Total DEX liquidity:** ${a['total_liquidity_usd']:,.0f} across {len(a["pools"])} pool(s) (first API page)",
             f"**Exit test:** selling ${sell_usd:,.0f} (constant-product estimate, not a quote)\n"]
    for r in a["pools"][:8]:
        slip = f"{r['est_slippage_pct_for_sell']:.2f}%" if r["est_slippage_pct_for_sell"] is not None else "n/a"
        vl = f"{r['vol_liq_ratio']:.2f}" if r["vol_liq_ratio"] is not None else "n/a"
        lines.append(f"- **{r['name']}** · liq ${r['liquidity_usd']:,.0f} · vol24h ${r['volume_24h_usd']:,.0f} · "
                     f"vol/liq {vl} · Δ24h {r['price_change_24h_pct']:+.1f}% · est. slippage {slip}")
    lines.append("\n**Risk flags**")
    lines += [f"- {x}" for x in a["flags"]] or ["- None triggered by the current rules. That is not a safety guarantee."]
    lines.append("\nNot financial advice. Verify mint/freeze authority and holders before any trade.")
    return "\n".join(lines), a

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: agent.py <solana-token-address> [sell_usd]"); sys.exit(2)
    sell = float(sys.argv[2]) if len(sys.argv) > 2 else 1000.0
    try:
        text, _ = memo(sys.argv[1], sell)
        print(text)
    except urllib.error.HTTPError as e:
        print(f"CoinGecko API error {e.code}: {e.reason}. Set COINGECKO_API_KEY (demo key is free) if rate-limited.")
        sys.exit(1)
