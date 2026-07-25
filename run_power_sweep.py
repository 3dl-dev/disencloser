"""Power layer INC-6 — a compact phase sweep over the capture-vs-brake plane (alpha x
immiseration_k) PLUS the founding survival region (patron x reinvest x migration). Offline, no
Forge. A FIRST surface, NOT a verified finding — routes through the adversarial-verification
Workflow before any headline.

REPORTING DISCIPLINE (D4): owner_take under capture is a CHAOTIC time series, not a point — at
ticks=50 the immiseration brake is UNDERSTATED (see the trajectory row). We report owner_take
sampled across horizons, and check_flow() is asserted every tick (a value pump would break it).
Founding is reported as a REGION (empty included), never a single scenario — it is construction-
sensitive in both directions (a capital seed AND the migration regime both flip the outcome).
"""
import json

from disencloser.power_instrument import founding_region, power_scenario

HORIZONS = (50, 100, 200)


def cell(alpha, imm, horizons=HORIZONS, seeds=(0, 1)):
    """Run each seed to the longest horizon, sampling owner_take/gini at each checkpoint. check_flow
    is asserted every tick — capture must never touch the shared ledger (a break = a value pump)."""
    last = max(horizons)
    acc = {h: {"ot": [], "gini": [], "mw": []} for h in horizons}
    for s in seeds:
        eco = power_scenario(seed=s, alpha=alpha, eta=0.5, capture_every=5,
                             immiseration_k=imm, owner_take=0.3)
        for t in range(1, last + 1):
            eco.tick()
            assert eco.check_flow(), (alpha, imm, s, t)
            if t in acc:
                e = eco.econ["c0"]
                m = e.metrics()
                acc[t]["ot"].append(e.cfg.owner_take)
                acc[t]["gini"].append(m["gini"])
                acc[t]["mw"].append(m["mean_wealth"])
    out = {}
    for h in horizons:
        a = acc[h]
        out[h] = {"owner_take": round(sum(a["ot"]) / len(a["ot"]), 3),
                  "gini": round(sum(a["gini"]) / len(a["gini"]), 3),
                  "mean_wealth": round(sum(a["mw"]) / len(a["mw"]), 1)}
    return out


def main():
    alphas = [0.0, 1.0, 2.0, 4.0]
    imms = [0.0, 0.05, 0.1, 0.2]
    grid = {}
    for a in alphas:
        for k in imms:
            grid[f"a{a}_k{k}"] = cell(a, k)

    long = max(HORIZONS)
    print(f"owner_take (capture level) at ticks={long} over alpha x immiseration_k:")
    print("  a\\k  " + "  ".join(f"{k:>6.2f}" for k in imms))
    for a in alphas:
        print(f"  {a:>4.1f} " + "  ".join(
            f"{grid[f'a{a}_k{k}'][long]['owner_take']:>6.3f}" for k in imms))

    print(f"\ngini at ticks={long} over alpha x immiseration_k:")
    print("  a\\k  " + "  ".join(f"{k:>6.2f}" for k in imms))
    for a in alphas:
        print(f"  {a:>4.1f} " + "  ".join(
            f"{grid[f'a{a}_k{k}'][long]['gini']:>6.3f}" for k in imms))

    # the brake is a CHAOTIC time series — a single ticks=50 snapshot MISREPRESENTS it (D4/lower-sev).
    print("\nowner_take TRAJECTORY (why a single horizon is dishonest), alpha=4:")
    print("  k      " + "  ".join(f"t={h:<4d}" for h in HORIZONS))
    for k in imms:
        row = grid[f"a4.0_k{k}"]
        print(f"  {k:>4.2f}   " + "  ".join(f"{row[h]['owner_take']:>5.3f} " for h in HORIZONS))

    # founding survival REGION (D4): report the region, empty included — not a single 'founding fails'.
    print("\nfounding survival region (patron x reinvest x migration):")
    reg = founding_region(patrons=[0.0, 100.0, 300.0], reinvests=[0.08, 0.15, 0.25])
    print(f"  survival fraction = {reg['survival_fraction']}  ({reg['n_survive']}/{reg['n']} cells)")
    for mig in (False, True):
        surv = [c for c in reg["cells"] if c["migration"] is mig and c["survives"]]
        print(f"  migration={mig!s:5}: {len(surv)} survive "
              f"(patrons {sorted({c['patron'] for c in surv}) or 'none'})")

    out = {"horizons": list(HORIZONS), "alphas": alphas, "imms": imms, "grid": grid,
           "founding_region": reg}
    json.dump(out, open("docs/power_sweep.json", "w"), indent=1)
    print("\nsaved docs/power_sweep.json")

    # HONEST READ (no single-scenario founding claim; the brake is reported as a trajectory):
    print("\nread:")
    print(f"  - capture rises with alpha (alpha=0 is the democracy control, owner_take ~ n_owners/n=0.167).")
    print(f"  - the immiseration brake is CHAOTIC and only bites over long horizons — the ticks=50 "
          f"snapshot understates it; see the trajectory rows, not a single number.")
    print(f"  - founding is CONSTRUCTION-SENSITIVE, not doomed: a zero seed deadlocks (K=0 absorbing) "
          f"but a patron-seeded charter survives WITHOUT migration; under myopic IncomeSeeker "
          f"migration the founded polity empties out regardless of capital. Which way founding goes "
          f"depends on the seed AND the migration regime — the migration collapse is itself a scripted-"
          f"proxy artifact (forward-looking founders are the LLM phase), so no single scenario is the finding.")


if __name__ == "__main__":
    main()
