"""Stage 2 increment 2: two jurisdictions, asymmetric faithful migration, and the
real worker→owner mobility ladder."""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from disencloser.integrated import EconomyConfig  # noqa: E402
from disencloser.integrated_world import (  # noqa: E402
    Dreamer, IntegratedWorld, RationalFloorSeeker, Stayer,
)


def _world(seed=1, commons_kw=None, market_kw=None, conversion_rate=1.0):
    c = EconomyConfig.commons(**(commons_kw or {}))
    m = EconomyConfig.technofeudal(**(market_kw or {}))
    return IntegratedWorld(c, m, random.Random(seed), conversion_rate)


def test_exit_is_asymmetric_and_faithful():
    w = _world()
    w.place("x", "commons", "member", policy=Stayer())
    assert w.ledger.balance("CC", "x") == 50.0     # PerCap grant on commons entry
    w.tick_no = 1
    w._migrate("x", "market")
    assert w.agent_jur["x"] == "market"
    assert w.market.role["x"] == "worker"          # land PROPERTYLESS, not owner
    assert "x" not in w.commons.role               # forfeited the member share
    assert abs(w.ledger.balance("MC", "x") - 50) < 1e-9   # kept liquid wealth
    assert w.ledger.balance("CC", "x") == 0
    w._migrate("x", "commons")
    assert w.commons.role["x"] == "member"         # re-enter with a share
    assert abs(w.ledger.balance("CC", "x") - 50) < 1e-9   # but NO second PerCap
    assert w.check_flow()


def test_mobility_ladder_promotes_only_when_real():
    w = _world(market_kw={"mobility_rate": 0.5})
    for i in range(6):
        w.place(f"w{i}", "market", "worker")
    w.place("o0", "market", "owner")
    w.run(6)
    assert len(w.promotions) > 0                   # a real ladder promotes workers

    w0 = _world(market_kw={"mobility_rate": 0.0})
    for i in range(6):
        w0.place(f"w{i}", "market", "worker")
    w0.place("o0", "market", "owner")
    w0.run(6)
    assert len(w0.promotions) == 0                 # a pure lie promotes nobody


def test_rational_agent_flees_technofeudalism():
    w = _world(market_kw={"mobility_rate": 0.0})
    for i in range(6):
        w.place(f"c{i}", "commons", "member")
    for i in range(4):
        w.place(f"m{i}", "market", "worker", policy=RationalFloorSeeker())
    w.place("o0", "market", "owner")
    w.place("o1", "market", "owner")
    w.run(8)
    assert [m for m in w.migrations if m["to"] == "commons"], "no one fled to the floor"


def test_dreamer_chases_ownership():
    w = _world()
    w.place("d", "commons", "member", policy=Dreamer())
    for i in range(4):
        w.place(f"c{i}", "commons", "member")
    w.run(4)
    assert w.agent_jur["d"] == "market"            # left the floor to chase the dream


def test_world_flow_conservation_under_migration():
    w = _world(market_kw={"mobility_rate": 0.2})
    for i in range(5):
        w.place(f"c{i}", "commons", "member", policy=RationalFloorSeeker())
    for i in range(5):
        w.place(f"m{i}", "market", "worker", policy=Dreamer())
    w.place("o0", "market", "owner")
    w.run(10)
    assert w.check_flow(), "currency not conserved across migration + mobility"


def test_gini_floats_not_pinned():
    # with homogeneous agents the commons is trivially gini-0; with agent
    # heterogeneity, inequality EMERGES from the simulated reality (compressed by
    # the equal basic/dividend, but not pinned to zero).
    def commons_gini(h):
        w = IntegratedWorld(EconomyConfig.commons(),
                            EconomyConfig.technofeudal(mobility_rate=0.0),
                            random.Random(1), heterogeneity=h)
        for i in range(10):
            w.place(f"c{i}", "commons", "member")
        w.place("o0", "market", "owner")
        for i in range(6):
            w.place(f"w{i}", "market", "worker")
        w.run(40)
        return w.commons.metrics()["gini"]
    assert commons_gini(0.0) == 0.0        # homogeneous baseline
    assert commons_gini(0.8) > 0.02        # diversity -> gini floats, not pinned


def test_conservation_holds_at_any_conversion_rate():
    # regression: world check_flow must account for the migration/conversion delta,
    # so it stays true even when leaving is not a 1:1 currency swap.
    for cr in (0.5, 1.0, 2.0):
        w = _world(market_kw={"mobility_rate": 0.1}, conversion_rate=cr)
        for i in range(4):
            w.place(f"c{i}", "commons", "member", policy=RationalFloorSeeker())
        for i in range(4):
            w.place(f"m{i}", "market", "worker", policy=Dreamer())
        w.place("o0", "market", "owner")
        w.run(8)
        assert w.check_flow(), f"conservation false-fail at conversion_rate={cr}"


if __name__ == "__main__":
    for fn in (test_exit_is_asymmetric_and_faithful,
               test_mobility_ladder_promotes_only_when_real,
               test_rational_agent_flees_technofeudalism,
               test_dreamer_chases_ownership,
               test_world_flow_conservation_under_migration,
               test_gini_floats_not_pinned,
               test_conservation_holds_at_any_conversion_rate):
        fn()
        print(f"[PASS] {fn.__name__}")
    print("integrated world (inc 2) OK")
