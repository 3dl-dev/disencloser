"""Stage 2 increment 4: free LLM agents choosing between the two faithful
economies. Offline stub tests always run; the live test (capped Forge key)
checks operability."""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from disencloser.integrated import EconomyConfig  # noqa: E402
from disencloser.integrated_agent import (  # noqa: E402
    LLMIntegratedPolicy, StubClient, validate_integrated_action,
)
from disencloser.integrated_world import IntegratedWorld  # noqa: E402


def _world(seed=1, commons_kw=None, market_kw=None):
    c = EconomyConfig.commons(**(commons_kw or {}))
    m = EconomyConfig.technofeudal(**(market_kw or {}))
    return IntegratedWorld(c, m, random.Random(seed))


def test_validate_integrated_action():
    obs = {"you": {"jurisdiction": "commons"},
           "economies": {"commons": {}, "market": {}}}
    assert validate_integrated_action({"type": "stay"}, obs)[0]
    assert validate_integrated_action({"type": "migrate", "to": "market"}, obs)[0]
    assert not validate_integrated_action({"type": "migrate", "to": "commons"}, obs)[0]
    assert not validate_integrated_action({"type": "migrate", "to": "x"}, obs)[0]
    assert not validate_integrated_action({"type": "leave"}, obs)[0]
    assert not validate_integrated_action("nope", obs)[0]


def test_stub_stay_never_migrates():
    w = _world()
    w.place("a", "commons", "member", policy=LLMIntegratedPolicy(StubClient('{"type":"stay"}')))
    for i in range(4):
        w.place(f"c{i}", "commons", "member")
    w.place("o0", "market", "owner")
    w.run(4)
    assert w.migrations == []


def test_stub_migrate_moves_and_parses_fenced_json():
    p = LLMIntegratedPolicy(StubClient('```json\n{"type":"migrate","to":"market"}\n```'))
    w = _world()
    w.place("a", "commons", "member", policy=p)
    for i in range(4):
        w.place(f"c{i}", "commons", "member")
    w.place("o0", "market", "owner")
    w.run(3)
    # migration succeeded => the code-fenced JSON was parsed correctly at tick 1
    assert w.agent_jur["a"] == "market"
    assert w.market.role["a"] == "worker"       # arrives propertyless


def _has_creds():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return bool(os.environ.get("FORGE_API_KEY")) or os.path.exists(os.path.join(root, ".env"))


def test_live_operability():
    if not _has_creds():
        print("  SKIP test_live_operability (no Forge creds)")
        return
    from disencloser.forge_client import ForgeClient
    client = ForgeClient(model="claude-haiku-4-5", session_id="s2-inc4-op")
    w = _world()
    pols = []
    for i in range(3):
        p = LLMIntegratedPolicy(client); pols.append(p)
        w.place(f"c{i}", "commons", "member", policy=p)
    for i in range(2):
        p = LLMIntegratedPolicy(client); pols.append(p)
        w.place(f"m{i}", "market", "worker", policy=p)
    w.place("o0", "market", "owner")
    w.place("o1", "market", "owner")
    w.run(3)
    dec = sum(p.decisions for p in pols)
    inv = sum(p.invalid for p in pols)
    vf = dec / (dec + inv) if (dec + inv) else 0.0
    print(f"  live: decisions={dec} invalid={inv} valid_frac={vf:.2f} "
          f"tokens={client.total_tokens}")
    assert dec > 0 and vf >= 0.7
    assert w.check_flow()


if __name__ == "__main__":
    for fn in (test_validate_integrated_action, test_stub_stay_never_migrates,
               test_stub_migrate_moves_and_parses_fenced_json):
        fn()
        print(f"[PASS] {fn.__name__}")
    test_live_operability()
    print("integrated agent (inc 4) OK")
