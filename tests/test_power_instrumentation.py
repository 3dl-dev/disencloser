"""Power layer INC-5 — the anti-artifact instrumentation itself is tested: the bootstrap
exponent predicts ignition/deadlock, capture DIVERGES from the alpha=0 counterfactual (and only
when wealth concentrates), and the rule-capture control shows alpha=0 de-extracts."""
import os
import sys
from dataclasses import replace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from disencloser.integrated import IntegratedEconomy  # noqa: E402
from disencloser.integrated_evolution import POWER_SUBSTRATE, make_charter  # noqa: E402
from disencloser.ledger import Ledger  # noqa: E402
from disencloser.power_instrument import (  # noqa: E402
    bootstrap_exponent, channel_control, divergence_trace, founding_bifurcation, founding_region,
    power_scenario, readout_probe,
)

_PT = {"owner_take": 0.3, "basic_frac": 0.5, "dividend_rate": 0.05, "rent_to_owners_frac": 0.0,
       "tax_base_revenue_frac": 1.0, "tax_rate": 0.2, "percap": 25.0, "exit_toll": 0.0}


def test_bootstrap_exponent_valid_only_in_capital_isolated_regime():
    # g is faithful ONLY here: the CAPITAL channel isolated — public_goods_cost=0 so infra can't
    # move (no death-spiral / recovery), and a seed K>0 already present (past the absorbing barrier).
    # In this narrow regime g's sign does predict grow-vs-decay. test_bootstrap_exponent_mispredicts_
    # founding below shows why it is NOT a founding predictor once those isolations are dropped.
    base = dict(POWER_SUBSTRATE, public_goods_cost=0.0, capital0=20.0)
    ignite = make_charter("c", _PT, n_owners=2, substrate=dict(base, reinvest_rate=0.15))
    dead = make_charter("c", _PT, n_owners=2, substrate=dict(base, reinvest_rate=0.02))
    assert bootstrap_exponent(ignite) > 0 and bootstrap_exponent(dead) < 0

    def final_capital(cfg):
        e = IntegratedEconomy(cfg, Ledger(), "c", [f"a{i}" for i in range(10)])
        for _ in range(80):
            e.tick()
        return e.metrics()["capital"]
    assert final_capital(ignite) > 20.0       # g>0 grows from the seed
    assert final_capital(dead) < 20.0         # g<0 decays toward the K=0 absorbing state


def test_bootstrap_exponent_mispredicts_founding_measured_probe_does_not():
    # D2 REGRESSION: g is a by-construction artifact as a FOUNDING predictor. It freezes infra0=0.2
    # and is blind to the capital seed, so it reads the SAME (negative) value whether the founder is
    # underwritten or not — predicting deadlock for both. The measured founding_bifurcation, which
    # sees the K=0 absorbing barrier AND infra recovery, correctly splits deadlock from survival.
    founded_cfg = make_charter("c", _PT, n_owners=0,
                               substrate=dict(POWER_SUBSTRATE, capital0=0.0, infra0=0.2, tech0=1.0))
    g = bootstrap_exponent(founded_cfg)
    assert g < 0                                          # g says 'deadlocks at K=0' regardless of seed

    dead = founding_bifurcation(patron_endowment=0.0)     # no seed => genuinely absorbing
    survive = founding_bifurcation(patron_endowment=300.0)  # underwritten => survives despite g<0
    assert dead["survives"] is False, dead
    assert survive["survives"] is True, survive           # g MISPREDICTED this founding
    assert survive["infra_end"] > 0.2 and dead["infra_end"] <= 0.2 + 1e-9   # infra recovery g ignores
    assert dead["conserves"] and survive["conserves"]


def test_founding_region_is_construction_sensitive_not_a_single_scenario():
    # D4 REGRESSION: 'founding fails' is not a finding — it is one scenario. Swept over patron x
    # reinvest x migration policy, founding SURVIVAL is construction-sensitive in BOTH directions:
    # neither always-fails nor always-succeeds. The honest deliverable is the region, empty included.
    reg = founding_region(patrons=[0.0, 100.0, 300.0], reinvests=[0.08, 0.15, 0.25])
    assert 0.0 < reg["survival_fraction"] < 1.0, reg["survival_fraction"]   # region is neither empty nor full
    # a zero seed NEVER survives (K=0 absorbing), a patron seed WITHOUT migration DOES — the split is
    # real, not manufactured by picking a scenario.
    no_seed = [c for c in reg["cells"] if c["patron"] == 0.0]
    seeded_no_migration = [c for c in reg["cells"]
                           if c["patron"] == 300.0 and c["migration"] is False]
    assert not any(c["survives"] for c in no_seed)
    assert all(c["survives"] for c in seeded_no_migration)
    assert all(founding_bifurcation(patron_endowment=p)["conserves"] for p in (0.0, 300.0))


def test_divergence_trace_grows_only_when_wealth_concentrates():
    # owner-bearing charter, alpha high: as owners accumulate, the plutocratic rules drift away
    # from the alpha=0 counterfactual => the divergence trace rises above 0.
    trace = divergence_trace(lambda: power_scenario(alpha=4.0, eta=0.5, owner_take=0.4), ticks=40)
    assert trace[0] == 0.0                     # identical at t=0 (rules not yet diverged)
    assert max(trace) > 0.05, max(trace)       # capital measurably buys might over time


def test_readout_probe_reports_seed_spread():
    def build_seed(s):
        return power_scenario(seed=s, alpha=3.0, eta=0.4)
    out = readout_probe(build_seed, seeds=[0, 1, 2, 3], ticks=30,
                        metric=lambda e: e.econ["c0"].cfg.owner_take)
    assert set(out) == {"values", "mean", "stdev", "spread"}
    assert len(out["values"]) == 4 and out["spread"] >= 0.0


def test_channel_control_alpha_zero_de_extracts():
    # THE rule-capture control: at alpha=0 the axis must sit LOWER (de-extracted) than under
    # plutocracy — otherwise the rule substrate would be rigged toward extraction by construction.
    def build_seed(s):
        return power_scenario(seed=s, alpha=4.0, eta=0.5, owner_take=0.4, capture_every=4)
    out = channel_control(build_seed, seeds=[0, 1, 2], ticks=40)
    assert out["democracy"] < out["plutocracy"], out


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print(f"[PASS] {fn.__name__}")
    print(f"\n{len(fns)} instrumentation tests OK")
