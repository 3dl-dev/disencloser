"""Offline institutional-evolution run (scripted policies + stub designer — zero inference).

Seeds a slate of charters spanning the institution-space, lets a free population migrate by
choice, and applies retention-as-fitness selection + variation over generations. Prints where
the surviving charters settle — a pole (re-enacting an encoded framework) or a hybrid neither
pole encoded. This is a FIRST LOOK on scripted agents, NOT a verified result: the scripted
policies are our proxies, not free reasoning agents, and (per the project method) any clean
attractor is a smuggled assumption until an adversarial Workflow and the operator clear it.
"""
import random

from disencloser.integrated_evolution import (
    INSTITUTION_AXES, CharterEcology, FloorSeeker, IncomeSeeker, StubDesigner, seed_charters,
)


def describe(centroid):
    if centroid is None:
        return "no living charters"
    ot, div, rto = centroid["owner_take"], centroid["dividend_rate"], centroid["rent_to_owners_frac"]
    percap, tbr = centroid["percap"], centroid["tax_base_revenue_frac"]
    has_floor = div > 0.03 or percap > 10
    if ot < 0.1 and rto < 0.2 and has_floor:
        pole = "COMMONS-like pole (low extraction, socialized, floored)"
    elif ot > 0.4 and rto > 0.6 and not has_floor:
        pole = "TECHNOFEUDAL-like pole (high extraction, rentier, no floor)"
    else:
        pole = "HYBRID interior (neither pole — extraction WITH a floor / socialized rent)"
    return f"{pole}; robust-tax={tbr:.2f}"


def run(seed=0, n_agents=20, n_random=5, generations=12, ticks=30, het=0.4):
    rng = random.Random(seed)
    charters = seed_charters(rng, n_random=n_random)
    eco = CharterEcology(charters, rng, heterogeneity=het)
    policies = [FloorSeeker, IncomeSeeker]           # a mixed population of dispositions
    for i in range(n_agents):
        eco.place(f"a{i}", eco.charters[i % len(eco.charters)], policy=policies[i % 2]())
    eco.assign_all_owners()
    designer = StubDesigner()

    print(f"seed={seed} agents={n_agents} charters={len(charters)} "
          f"gens={generations} ticks/gen={ticks} h={het}\n")
    for g in range(generations):
        snap = eco.run_generation(ticks)
        top = snap["charters"][0]
        c = snap["centroid"]
        print(f"gen {g:2d} | live={sum(1 for r in snap['charters'] if r['alive'])} "
              f"| top c={top['charter']} pop={top['population']} ot={top['point']['owner_take']:.2f} "
              f"floor={top['min_wealth']:.0f} gini={top['gini']} "
              f"| centroid ot={c['owner_take']:.2f} div={c['dividend_rate']:.2f} "
              f"rto={c['rent_to_owners_frac']:.2f} tbr={c['tax_base_revenue_frac']:.2f} "
              f"pc={c['percap']:.0f}")
        eco.select_and_vary(min_pop=2, designer=designer, founders=3)

    final = eco.snapshot()
    assert eco.check_flow(), "flow conservation broken"
    print("\n=== ATTRACTOR (population-weighted centroid over living charters) ===")
    c = final["centroid"]
    for k in list(INSTITUTION_AXES) + ["n_owners"]:
        print(f"  {k:24s} {c[k]}")
    print(f"\n  -> {describe(c)}")
    print(f"  culls={len(eco.culls)} spawns={len(eco.spawns)} "
          f"(via designer={sum(1 for s in eco.spawns if s['via']=='designer')}, "
          f"mutation={sum(1 for s in eco.spawns if s['via']=='mutation')})")
    print(f"  flow_conserved={eco.check_flow()}")
    return eco


if __name__ == "__main__":
    run()
