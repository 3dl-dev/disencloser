"""Power layer INC-0 — the lock-in substrate switches on and founding config becomes DATA.
Byte-identical off-state, the K=0 absorbing state vs capacity_floor bootstrap, incumbent
accumulation, and a founded-from-nothing charter out-produced per-worker from birth."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from disencloser.integrated import EconomyConfig, IntegratedEconomy  # noqa: E402
from disencloser.integrated_evolution import POWER_SUBSTRATE, make_charter  # noqa: E402
from disencloser.ledger import Ledger  # noqa: E402

_PT = {"owner_take": 0.0, "basic_frac": 0.5, "dividend_rate": 0.05, "rent_to_owners_frac": 0.0,
       "tax_base_revenue_frac": 1.0, "tax_rate": 0.2, "percap": 25.0}


def _run(cfg, n=10, ticks=100):
    e = IntegratedEconomy(cfg, Ledger(), "C", [f"a{i}" for i in range(n)])
    e.run(ticks)
    return e


def test_new_fields_default_byte_identical():
    # defaults must reproduce the pre-power behavior exactly: infra/tech start at 1.0 and the
    # capacity formula with capacity_floor=0 is the old min(1, K/(cpw*n)).
    c = EconomyConfig.commons()
    assert (c.infra0, c.tech0, c.capacity_floor) == (1.0, 1.0, 0.0)
    e = IntegratedEconomy(c, Ledger(), "C", ["a0", "a1"])
    assert e.infra == 1.0 and e.tech == 1.0
    m = _run(EconomyConfig.commons()).metrics()
    assert m["gini"] < 0.15 and m["min_wealth"] > 0        # unchanged commons behavior
    assert m["infra"] > 0.9 and m["tech"] == 1.0           # no capital/rd => infra held, tech flat


def test_capacity_floor_zero_is_absorbing_but_floor_bootstraps():
    # K=0 with capital_per_worker>0 and capacity_floor=0 is an ABSORBING state: capacity 0 =>
    # revenue 0 => no reinvest => K stays 0 forever (a propertyless charter cannot bootstrap).
    dead = _run(EconomyConfig.commons(capital0=0.0, capital_per_worker=25.0,
                                      depreciation=0.04, reinvest_rate=0.15, capacity_floor=0.0))
    assert dead.metrics()["capital"] < 1.0, dead.metrics()      # never leaves K=0
    assert dead.metrics()["mean_wealth"] < 30                   # output ~0, agents decay
    # a positive capacity_floor gives labour-productive output => revenue => K bootstraps from 0
    boot = _run(EconomyConfig.commons(capital0=0.0, capital_per_worker=25.0,
                                      depreciation=0.04, reinvest_rate=0.15, capacity_floor=0.3))
    assert boot.metrics()["capital"] > 20, boot.metrics()      # climbed out of zero
    assert boot.check_flow()


def test_incumbent_accumulates_capital_infra_tech():
    # a matured charter on POWER_SUBSTRATE holds capacity ~1, keeps infra funded, and raises
    # tech via R&D over a run — the raw material for path-dependence (lock-in loops A/B/C live).
    inc = _run(make_charter("c0", _PT, n_owners=0, substrate=POWER_SUBSTRATE))
    m = inc.metrics()
    assert m["capital"] > 200, m         # reinvestment sustains the stock against depreciation
    assert m["infra"] > 0.9, m           # public goods keep infrastructure up
    assert m["tech"] > 1.0, m            # innovation accumulated
    assert inc.check_flow()


def test_founded_from_nothing_is_out_produced():
    # identical physics, identical institution point — the ONLY difference is founding state.
    # The founded charter (capital0=0, infra0=0.2) is out-produced per worker from birth, and
    # with capacity_floor=0 it deadlocks; the incumbent thrives. History is the only edge.
    inc = _run(make_charter("c0", _PT, n_owners=0, substrate=POWER_SUBSTRATE))
    founded_sub = dict(POWER_SUBSTRATE, capital0=0.0, infra0=0.2, tech0=1.0)
    founded = _run(make_charter("c1", _PT, n_owners=0, substrate=founded_sub))
    assert founded.metrics()["mean_wealth"] < inc.metrics()["mean_wealth"]   # out-produced
    assert founded.metrics()["capital"] < 1.0                                # deadlocked at K=0
    assert founded.metrics()["infra"] < inc.metrics()["infra"]


def test_validate_bounds_on_new_fields():
    for bad in (EconomyConfig.commons(infra0=0.1),        # below 0.2 floor
                EconomyConfig.commons(infra0=1.5),        # above 1.0
                EconomyConfig.commons(tech0=0.5),         # below 1.0
                EconomyConfig.commons(capacity_floor=1.5)):  # above 1.0
        raised = False
        try:
            bad.validate()
        except ValueError:
            raised = True
        assert raised, f"should reject {bad}"
    # legal edges pass
    EconomyConfig.commons(infra0=0.2, tech0=1.0, capacity_floor=0.0).validate()
    EconomyConfig.commons(infra0=1.0, tech0=3.0, capacity_floor=1.0).validate()


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print(f"[PASS] {fn.__name__}")
    print(f"\n{len(fns)} power-substrate tests OK")
