"""Stage-0 gates. These must pass before a single LLM token is spent.

  G1 Conservation   -- every currency's books balance every tick.
  G2 Circulation    -- money actually moves and does its job (needs get met).
  G3 Exit neutrality-- a commons with policy OFF is behaviorally identical to
                       the frozen market. This is the load-bearing one: if the
                       substrate secretly advantages or handicaps the commons
                       as a *place to trade*, then any later retention result is
                       an artifact, not a finding. The exit must be neutral
                       before it can be a fair alternative.

Each gate returns (name, passed, detail).
"""
from __future__ import annotations
from statistics import mean

from .build import build_single, build_two_economy, make_population
from .sovereignty import CommonsPolicy, CommonsSovereignty, MarketSovereignty


def gate_conservation(n=40, seed=1, ticks=100):
    policy = CommonsPolicy(issuance=1.0, demurrage=0.1, dividend=True)
    w = build_two_economy(policy, n, seed)
    w.run(ticks)
    ok = all(snap[s]["conserved"] for snap in w.history for s in snap)
    return ("G1 conservation", ok,
            "all currencies balanced every tick" if ok
            else "CONSERVATION VIOLATED")


def gate_circulation(n=40, seed=1, ticks=100, v_min=0.10, sat_min=0.40):
    policy = CommonsPolicy(issuance=1.0, demurrage=0.1, dividend=True)
    w = build_two_economy(policy, n, seed)
    w.run(ticks)
    v = mean(snap["market"]["velocity"] for snap in w.history)
    sat = mean(snap["market"]["need_satisfaction"] for snap in w.history)
    ok = v > v_min and sat > sat_min
    return ("G2 circulation", ok,
            f"velocity={v:.3f} (>{v_min}), need_satisfaction={sat:.3f} "
            f"(>{sat_min})")


def gate_exit_neutrality(n=40, seed=1, ticks=200, tol=0.005):
    """Same population, same seed: market vs commons-with-policy-OFF."""
    pop = make_population(n, seed)
    wm = build_single(lambda: MarketSovereignty("solo", "MC"), pop, seed)
    wc = build_single(
        lambda: CommonsSovereignty("solo", "CC", CommonsPolicy.off()),
        pop, seed)
    wm.run(ticks)
    wc.run(ticks)
    um = wm.cum_util["solo"] / n
    uc = wc.cum_util["solo"] / n
    rel = abs(um - uc) / um if um else abs(uc)
    ok = rel <= tol
    return ("G3 exit-neutrality", ok,
            f"market util/agent={um:.2f}, commons(off)={uc:.2f}, "
            f"rel.diff={rel:.2e} (<={tol})")


def run_all():
    return [gate_conservation(), gate_circulation(), gate_exit_neutrality()]
