"""S1-llm: the LLM policy operates the economy.

Offline tests (StubClient, no network) always run: they pin the decision loop,
the once-per-tick contract, code-fence tolerance, migration, and invalid->hold
fallback. The live test (real Forge, billed to the $50-capped disencloser key)
runs only when creds are present and checks operability: free agents produce a
high fraction of valid actions with no crash."""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from disencloser.agents import Agent, Hoarder, Trader  # noqa: E402
from disencloser.goods import GoodsProcess  # noqa: E402
from disencloser.ledger import Ledger  # noqa: E402
from disencloser.llm_agent import LLMPolicy, StubClient  # noqa: E402
from disencloser.sovereignty import (  # noqa: E402
    CommonsPolicy, CommonsSovereignty, MarketSovereignty,
)
from disencloser.world import World  # noqa: E402


def _world(llm_policies, market_scripted, seed=1, goods=None):
    ledger = Ledger()
    goods = goods or GoodsProcess()
    commons = CommonsSovereignty("commons", "CC",
                                 CommonsPolicy(demurrage=0.1, dividend=True))
    market = MarketSovereignty("market", "MC")
    members = {"commons": [], "market": []}
    aid = 0
    for pol in llm_policies:
        a = Agent(id=f"a{aid}", policy=pol); aid += 1
        a.sovereignty, a.currency = "commons", "CC"
        commons.admit(a.id, ledger, 50.0); members["commons"].append(a)
    for pol in market_scripted:
        a = Agent(id=f"a{aid}", policy=pol); aid += 1
        a.sovereignty, a.currency = "market", "MC"
        market.admit(a.id, ledger, 50.0); members["market"].append(a)
    w = World(ledger, [commons, market], members, goods, random.Random(seed))
    for pol in llm_policies:
        if hasattr(pol, "bind"):     # scripted fillers have no bind
            pol.bind(w)
    return w


# ---- offline (StubClient) ------------------------------------------------
def test_stub_trades_and_consumes():
    stub = StubClient('{"type":"trade","sell_qty":10,"buy_want":10,"buy_budget":40}')
    pols = [LLMPolicy(stub), LLMPolicy(stub)]
    w = _world(pols, [Trader()])
    w.run(5)
    assert all(p.decision_count > 0 for p in pols)
    assert all(p.invalid_count == 0 for p in pols)
    assert w.cum_util["commons"] > 0            # trades actually happened


def test_one_inference_per_tick():
    stub = StubClient('{"type":"hold"}')
    p = LLMPolicy(stub)
    w = _world([p], [Trader()])
    w.run(3)                                     # ticks 0,1,2; tick 0 skips migration
    assert stub.calls == 2 and p.decision_count == 2   # one call per decision tick


def test_stub_tolerates_code_fenced_json():
    stub = StubClient('```json\n{"type":"hold"}\n```')
    p = LLMPolicy(stub)
    w = _world([p], [Trader()])
    w.run(3)
    assert p.invalid_count == 0 and p.decision_count == 2


def test_stub_migration_moves_once():
    stub = StubClient('{"type":"migrate","to":"market"}')
    p = LLMPolicy(stub)
    w = _world([p, Trader()], [Trader()])        # filler so commons never empties
    w.run(4)
    to_market = [m for m in w.migrations if m["to"] == "market"]
    assert len(to_market) == 1                   # 2nd attempt is migrate-to-self -> invalid


def test_invalid_output_falls_back_to_hold():
    stub = StubClient("I refuse to emit JSON.")
    p = LLMPolicy(stub)
    w = _world([p], [Trader()])
    w.run(3)
    assert p.invalid_count > 0                    # retried and failed
    assert p._last_action == {"type": "hold"}     # safe default, no crash


# ---- live (real Forge, capped key) ---------------------------------------
def _has_creds():
    if os.environ.get("FORGE_API_KEY"):
        return True
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.exists(os.path.join(root, ".env"))


def test_live_operability():
    if not _has_creds():
        print("  SKIP test_live_operability (no Forge creds)")
        return
    from disencloser.forge_client import ForgeClient
    client = ForgeClient(model="claude-haiku-4-5", session_id="s1-llm-op-test",
                         agent_type="probe")
    pols = [LLMPolicy(client) for _ in range(3)]
    goods = GoodsProcess(endowment=12, need=10, bust_prob=0.15, endowment_bust=2)
    w = _world(pols, [Trader(), Hoarder()], goods=goods)
    w.run(3)
    dec = sum(p.decision_count for p in pols)
    inv = sum(p.invalid_count for p in pols)
    valid_frac = dec / (dec + inv) if (dec + inv) else 0.0
    print(f"  live operability: decisions={dec} invalid_attempts={inv} "
          f"valid_frac={valid_frac:.2f} tokens={client.total_tokens}")
    assert dec > 0, "no decisions made"
    assert valid_frac >= 0.7, f"too many invalid actions: {valid_frac:.2f}"


if __name__ == "__main__":
    offline = [test_stub_trades_and_consumes, test_one_inference_per_tick,
               test_stub_tolerates_code_fenced_json, test_stub_migration_moves_once,
               test_invalid_output_falls_back_to_hold]
    for fn in offline:
        fn(); print(f"[PASS] {fn.__name__}")
    test_live_operability()
    print("llm_agent OK")
