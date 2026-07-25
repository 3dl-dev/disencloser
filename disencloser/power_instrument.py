"""Power layer INC-5 — anti-artifact instrumentation. The measurements that keep an
'entrenchment emerges' headline honest, per the project method:

  bootstrap_exponent  : founding is a BIFURCATION (g crosses 0), not inevitability.
  divergence_trace    : 'capital buys might' MEASURED as drift away from an alpha=0 counterfactual.
  readout_probe       : is the outcome an emergent contest, or a relabelled initial condition?
  channel_control     : alpha=0 (rule channel off) must de-extract, or the rule substrate is rigged.

All offline (no Forge). Each takes a `build` callable (0-arg or seed->ecology) so any scenario can
be probed. Use `power_scenario` for the canonical single-charter power setup.
"""
from __future__ import annotations

import random
from statistics import mean, pstdev

from .integrated_evolution import (
    POWER_SUBSTRATE, CharterEcology, IncomeSeeker, make_charter,
)

_PT = {"owner_take": 0.3, "basic_frac": 0.5, "dividend_rate": 0.05, "rent_to_owners_frac": 0.0,
       "tax_base_revenue_frac": 1.0, "tax_rate": 0.2, "percap": 25.0, "exit_toll": 0.0}


def power_scenario(seed=0, n_agents=12, alpha=3.0, eta=0.4, horizon=6, capture_every=5,
                   immiseration_k=0.0, ownership_mobility=0.0, exit_toll=0.0,
                   owner_take=0.3, n_owners=2, sovereign=None, capital0=300.0):
    """The canonical single-charter power setup, every knob exposed for probing/sweeps."""
    rng = random.Random(seed)
    pt = {**_PT, "owner_take": owner_take, "exit_toll": exit_toll}
    sub = dict(POWER_SUBSTRATE, immiseration_k=immiseration_k,
               ownership_mobility=ownership_mobility, capital0=capital0)
    c = make_charter("c0", pt, n_owners=n_owners, substrate=sub)
    cap = ({"alpha": alpha, "eta": eta, "horizon": horizon, "grid": 5, "every": capture_every}
           if eta > 0 else None)
    eco = CharterEcology([c], rng, heterogeneity=0.4, capture=cap, sovereign=sovereign)
    for i in range(n_agents):
        eco.place(f"a{i}", "c0", policy=None)
    eco.assign_all_owners()
    return eco


def _run(eco, ticks):
    for _ in range(ticks):
        eco.tick()
    return eco


def bootstrap_exponent(cfg):
    """g = reinvest_rate*productivity*infra0*tech0/capital_per_worker - depreciation — the
    LINEARIZED sub-capacity growth rate of K at FROZEN infra0/tech0.

    D2 CAVEAT (this is NOT a founding-outcome predictor — g is a by-construction diagnostic):
    g is faithful ONLY in the capital-isolated regime (public goods off so infra can't move, a
    seed K>0 already present). It MISPREDICTS a real founding two ways, so read it as a rate, not
    a verdict:
      (1) K=0 is ABSORBING (revenue=0 -> reinvest=0 -> K stays 0), so 'g>0 ignites from ANY seed'
          is FALSE — a founded charter with capital0=0 and no patron/founder capital NEVER ignites
          whatever g's sign. A capital SEED is required; g is blind to it.
      (2) g freezes infra at infra0 (=0.2 for a founded charter). But a founded charter's infra
          RECOVERS 0.2->1.0 as public goods fund (or death-spirals if starved) — a 5x swing in the
          numerator that flips g's sign. g at infra0=0.2 reads -0.028 for the POWER_SUBSTRATE while
          the same charter's infra-recovered exponent is +0.02.
    So founding is a SEED-and-infra-recovery bifurcation g does not capture; use founding_bifurcation
    for the measured outcome. g is retained only as the isolated-regime linear rate."""
    cpw = cfg.capital_per_worker
    if cpw <= 0:
        return float("inf")
    return cfg.reinvest_rate * cfg.productivity * cfg.infra0 * cfg.tech0 / cpw - cfg.depreciation


def founding_bifurcation(patron_endowment=0.0, founder_capital_frac=0.0, n_founders=3,
                         seed=0, warmup=20, ticks=60, incumbent_agents=10,
                         substrate_overrides=None, migration=False):
    """The MEASURED founding diagnostic — the seed/infra-aware answer bootstrap_exponent cannot
    give. Founds a charter from ~nothing (capital0=0, infra0=0.2, tech0=1) against a matured
    incumbent, capitalized ONLY by the swept turn-one sources (patron_endowment + founder_capital_frac),
    then RUNS it and reports whether it SURVIVES (settles at a positive capital plateau, infra off the
    floor) or DEADLOCKS (decays to the K=0 absorbing state). Unlike g this SEES the absorbing barrier
    (a zero seed never ignites, whatever g's sign) and infra recovery (a survivor's infra climbs
    0.2->1.0). Returns the trajectory so founding reads as a bifurcation, not an inevitability.

    substrate_overrides (e.g. {'reinvest_rate': 0.25}) and migration (founders run IncomeSeeker, so
    they can FLEE a low-income founded charter back to the incumbent) are the construction axes D4
    reports across — founding survival is sensitive to BOTH, so a single-scenario claim is not honest."""
    sub = dict(POWER_SUBSTRATE, **(substrate_overrides or {}))
    rng = random.Random(seed)
    inc = make_charter("c0", _PT, n_owners=2, substrate=sub)
    eco = CharterEcology([inc], rng, heterogeneity=0.4)
    policy = IncomeSeeker() if migration else None
    for i in range(incumbent_agents):
        eco.place(f"a{i}", "c0", policy=policy)
    eco.assign_all_owners()
    for _ in range(warmup):
        eco.tick()
    cid = eco.found_charter(_PT, n_owners=0, substrate=sub, founders_from=["c0"],
                            n_founders=n_founders, founder_capital_frac=founder_capital_frac,
                            patron_endowment=patron_endowment)
    e = eco.econ[cid]
    K0 = eco.ledger.balance(e.currency, e.capital)
    traj = []
    for _ in range(ticks):
        eco.tick()
        traj.append(eco.ledger.balance(e.currency, e.capital))
    Kend = traj[-1]
    # survives = a positive capital plateau AND infra recovered off the floor AND the polity did not
    # empty out (founders may flee under migration, collapsing the charter even with capital present).
    survives = Kend > 1.0 and e.infra > 0.2 + 1e-9 and len(e.agents) > 0
    return {"K0": round(K0, 2), "K_end": round(Kend, 2), "infra_end": round(e.infra, 3),
            "population": len(e.agents), "survives": survives, "conserves": eco.check_flow(),
            "trajectory": [round(k, 2) for k in traj]}


def founding_region(patrons, reinvests, migration_modes=(False, True), seed=0, ticks=60):
    """The founding SURVIVAL REGION over patron_endowment x reinvest_rate x migration policy — the
    honest replacement (D4) for any single-scenario 'founding fails' claim. Founding is construction-
    sensitive in BOTH directions, so the deliverable is the REGION (empty included), not a point.
    Returns a list of cells and the survival fraction; an empty region at a defensible baseline would
    be a finding, a full one likewise — neither is manufactured by picking one scenario."""
    cells = []
    for mig in migration_modes:
        for p in patrons:
            for r in reinvests:
                res = founding_bifurcation(patron_endowment=p, seed=seed, ticks=ticks,
                                           substrate_overrides={"reinvest_rate": r}, migration=mig)
                cells.append({"patron": p, "reinvest_rate": r, "migration": mig,
                              "survives": res["survives"], "K_end": res["K_end"],
                              "population": res["population"]})
    n_survive = sum(c["survives"] for c in cells)
    return {"cells": cells, "n": len(cells), "n_survive": n_survive,
            "survival_fraction": round(n_survive / len(cells), 3) if cells else 0.0}


def divergence_trace(build, ticks, axis="owner_take"):
    """|axis(t) - axis_alpha0(t)| between a scenario and its alpha=0 (one-agent-one-vote)
    counterfactual run on the same seed. This IS 'capital buys might', measured: ~0 while member
    wealth is equal, growing precisely as wealth concentrates. Returns the per-tick trace."""
    base, alt = build(), build()
    if alt.capture:
        alt.capture = dict(alt.capture, alpha=0.0)
    trace = []
    for _ in range(ticks):
        base.tick()
        alt.tick()
        ds = [abs(getattr(base.econ[c].cfg, axis) - getattr(alt.econ[c].cfg, axis))
              for c in base.econ if c in alt.econ]
        trace.append(mean(ds) if ds else 0.0)
    return trace


def readout_probe(build_seed, seeds, ticks, metric):
    """Hold ALL parameters fixed; vary ONLY the initial-wealth rng seed. If the outcome still
    tracks the seed (large spread), the result is a RELABELLED INITIAL CONDITION, not an emergent
    phase boundary — report it as such. `build_seed(seed)->ecology`, `metric(ecology)->float`."""
    vals = [metric(_run(build_seed(s), ticks)) for s in seeds]
    return {"values": vals, "mean": round(mean(vals), 4),
            "stdev": round(pstdev(vals), 4) if len(vals) > 1 else 0.0,
            "spread": round(max(vals) - min(vals), 4)}


def channel_control(build_seed, seeds, ticks, axis="owner_take"):
    """The rule-capture control: run each seed at the scenario alpha and again at alpha=0. If the
    axis does NOT de-extract (move toward the worker interest) at alpha=0, the rule substrate is
    rigged. Returns mean axis value under plutocracy vs democracy."""
    def final_axis(eco):
        return mean(getattr(e.cfg, axis) for e in eco.econ.values())
    plut, dem = [], []
    for s in seeds:
        e1 = _run(build_seed(s), ticks)
        plut.append(final_axis(e1))
        e2 = build_seed(s)
        if e2.capture:
            e2.capture = dict(e2.capture, alpha=0.0)
        dem.append(final_axis(_run(e2, ticks)))
    return {"plutocracy": round(mean(plut), 4), "democracy": round(mean(dem), 4)}
