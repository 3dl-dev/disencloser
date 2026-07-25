#!/usr/bin/env python3
"""Poke at Stage 0: parameter sweeps over the deterministic substrate.

No LLMs. Understand what the mechanism *does* with compliant (scripted) agents
before letting free agents loose on it. Because commons policy consumes no rng,
the frozen market is a byte-identical baseline across every commons config in a
given sweep — so differences are pure policy, not luck.

    python sweep.py
"""
from statistics import mean

from disencloser.build import build_two_economy
from disencloser.sovereignty import CommonsPolicy

TICKS, WARM, N, SEED = 200, 50, 60, 1


def avg(w, econ, metric):
    return mean(s[econ][metric] for s in w.history[WARM:])


def run(policy, hoarder_frac=0.4):
    w = build_two_economy(policy, N, SEED, hoarder_frac=hoarder_frac)
    w.run(TICKS)
    return w


def sweep_demurrage():
    print("\n=== Demurrage sweep  (issuance=0, dividend=on, hoarders=40%) ===")
    print("    isolates pure demurrage->dividend recycling of idle currency\n")
    base = run(CommonsPolicy.off(), 0.4)
    print(f"  market baseline:  need_sat={avg(base,'market','need_satisfaction'):.3f}"
          f"  gini={avg(base,'market','gini'):.3f}"
          f"  vel={avg(base,'market','velocity'):.3f}\n")
    print(f"  {'delta':>6}{'sat':>8}{'gini':>8}{'vel':>8}{'Δsat':>9}{'Δgini':>9}")
    msat = avg(base, "market", "need_satisfaction")
    mgini = avg(base, "market", "gini")
    for d in (0.0, 0.02, 0.05, 0.10, 0.20, 0.40):
        w = run(CommonsPolicy(issuance=0.0, demurrage=d, dividend=True), 0.4)
        s = avg(w, "commons", "need_satisfaction")
        g = avg(w, "commons", "gini")
        v = avg(w, "commons", "velocity")
        print(f"  {d:>6.2f}{s:>8.3f}{g:>8.3f}{v:>8.3f}{s-msat:>+9.3f}{g-mgini:>+9.3f}")


def sweep_issuance():
    print("\n=== Issuance sweep  (demurrage=0, dividend=off, hoarders=40%) ===")
    print("    isolates pure per-capita money injection\n")
    base = run(CommonsPolicy.off(), 0.4)
    msat = avg(base, "market", "need_satisfaction")
    print(f"  market baseline:  need_sat={msat:.3f}"
          f"  gini={avg(base,'market','gini'):.3f}"
          f"  vel={avg(base,'market','velocity'):.3f}\n")
    print(f"  {'m':>6}{'sat':>8}{'gini':>8}{'vel':>8}{'Δsat':>9}")
    for m in (0.0, 0.5, 1.0, 2.0, 4.0, 8.0):
        w = run(CommonsPolicy(issuance=m, demurrage=0.0, dividend=False), 0.4)
        s = avg(w, "commons", "need_satisfaction")
        g = avg(w, "commons", "gini")
        v = avg(w, "commons", "velocity")
        print(f"  {m:>6.1f}{s:>8.3f}{g:>8.3f}{v:>8.3f}{s-msat:>+9.3f}")


def sweep_hoarders():
    print("\n=== Hoarder-fraction sweep  (full policy: δ=0.1, dividend=on) ===")
    print("    does the commons's advantage scale with how much idle capital")
    print("    there is to mobilize? market shown per row (it changes too)\n")
    policy = CommonsPolicy(issuance=0.0, demurrage=0.1, dividend=True)
    print(f"  {'hoard%':>7}{'C_sat':>8}{'M_sat':>8}{'Δsat':>9}"
          f"{'C_gini':>8}{'M_gini':>8}")
    for hf in (0.0, 0.2, 0.4, 0.6, 0.8):
        w = run(policy, hf)
        cs = avg(w, "commons", "need_satisfaction")
        ms = avg(w, "market", "need_satisfaction")
        cg = avg(w, "commons", "gini")
        mg = avg(w, "market", "gini")
        print(f"  {hf*100:>6.0f}%{cs:>8.3f}{ms:>8.3f}{cs-ms:>+9.3f}"
              f"{cg:>8.3f}{mg:>8.3f}")


def sweep_joint():
    print("\n=== Joint δ × issuance  (dividend=on, hoarders=40%) ===")
    print("    does issuance add welfare on top of demurrage, or only kill")
    print("    velocity? cells show need_sat / velocity\n")
    deltas = (0.0, 0.05, 0.10, 0.20)
    ms = (0.0, 1.0, 2.0, 4.0)
    print("           " + "".join(f"m={m:<11.1f}" for m in ms))
    for d in deltas:
        cells = []
        for m in ms:
            w = run(CommonsPolicy(issuance=m, demurrage=d, dividend=True), 0.4)
            s = avg(w, "commons", "need_satisfaction")
            v = avg(w, "commons", "velocity")
            cells.append(f"{s:.3f}/{v:.3f}")
        print(f"  δ={d:<5.2f}" + "".join(f"{c:<13}" for c in cells))


def sweep_scarcity():
    from disencloser.goods import GoodsProcess
    print("\n=== Goods-scarcity sweep  (full policy δ=0.1, need fixed=10) ===")
    print("    the 0.718 welfare ceiling — is it really a goods constraint?\n")
    policy = CommonsPolicy(issuance=0.0, demurrage=0.1, dividend=True)
    print(f"  {'endow/need':>11}{'C_sat':>8}{'M_sat':>8}{'Δsat':>9}")
    for e in (5.0, 8.0, 10.0, 12.0, 15.0, 20.0):
        goods = GoodsProcess(endowment=e, need=10.0)
        w = build_two_economy(policy, N, SEED, goods=goods, hoarder_frac=0.4)
        w.run(TICKS)
        cs = avg(w, "commons", "need_satisfaction")
        ms = avg(w, "market", "need_satisfaction")
        print(f"  {e/10.0:>10.2f} {cs:>8.3f}{ms:>8.3f}{cs-ms:>+9.3f}")


if __name__ == "__main__":
    sweep_demurrage()
    sweep_issuance()
    sweep_hoarders()
    sweep_joint()
    sweep_scarcity()
