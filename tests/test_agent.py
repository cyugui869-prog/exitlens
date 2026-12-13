import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from agent import analyse_pools, memo

FIXTURE = {"data": [
 {"attributes": {"name": "ABC / SOL", "address": "pool1", "reserve_in_usd": "4000",
   "volume_usd": {"h24": "20000"}, "price_change_percentage": {"h24": "55.0"}}},
 {"attributes": {"name": "ABC / USDC", "address": "pool2", "reserve_in_usd": "1000",
   "volume_usd": {"h24": "100"}, "price_change_percentage": {"h24": "50.0"}}},
]}

def test_flags():
    text, a = memo("FakeMint111", 1000, data=FIXTURE)
    assert a["total_liquidity_usd"] == 5000
    assert any("thin" in x for x in a["flags"])
    assert any("one pool" in x for x in a["flags"])
    assert any("wash" in x for x in a["flags"])
    assert "CoinGecko" in text
    print(text)

if __name__ == "__main__":
    test_flags(); print("OK")
