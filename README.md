# ExitLens — can you actually exit this Solana token?

A due-diligence agent for long-tail Solana tokens. Give it a token mint
address and a sell size; it pulls every DEX pool for that token from the
CoinGecko API and writes a grounded memo: total liquidity, how concentrated
it is, volume-vs-liquidity churn, 24h move, and an estimated slippage for
your exit size (constant-product arithmetic on the reported reserves,
labelled as an estimate, never a quote). Risk flags fire on thin liquidity,
single-pool concentration, >5% exit slippage, and volume that dwarfs depth.

Built 13 Dec 2026 for the Superteam × CoinGecko "Long Tail" hackathon
(AI Agents track).

## Run it
```bash
cp .env.example .env   # optional: add a free CoinGecko demo key
python3 agent.py <solana-token-mint-address> 1000
python3 tests/test_agent.py
```
No dependencies beyond Python 3.9+ stdlib.

## How CoinGecko API is used
`GET /onchain/networks/solana/tokens/{address}/pools` (demo base
`api.coingecko.com`, pro base with `COINGECKO_PLAN=pro`; with no key it
falls back to the same onchain dataset via GeckoTerminal's public API so a
judge can run it immediately). All figures in the
memo trace to response fields: `reserve_in_usd`, `volume_usd.h24`,
`price_change_percentage.h24`. Data attributed to CoinGecko wherever shown.

## How Solana is used
The agent analyses Solana onchain DEX pools exclusively (network id
`solana`): pool reserves, DEX volume and price action for any SPL token mint.

## Limits
Slippage is a constant-product estimate from aggregate reserve, not a router
quote. It does not check mint/freeze authority or holder concentration yet —
the memo says so. Not financial advice.
