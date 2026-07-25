#!/usr/bin/env python3
"""Control experiment: is worker retention RATIONAL or a pro-commons prior?

Sweep the market's attractiveness (via productivity) from below to above the
commons floor (~156), holding a real ladder fixed (mobility 0.1). If retention is
a step function — ~0 when the market pays less than the commons, ~1 when it pays
more — the agents follow the money (rational). If retention stays ~0 even when
the market pays 3x more, they carry an anti-market prior (a confound).

Offline (no-migration) worker averages for reference: prod14≈58, prod18≈130,
prod22≈210, prod30≈451, vs commons floor ≈156. Streams to
docs/attractiveness_sweep.json.
"""
import json
import sys

from disencloser.integrated_search import run_config

# (productivity, owner_take) -> offline worker_mean, spanning the commons floor
REGIMES = [(14, 0.35, 58), (18, 0.35, 130), (22, 0.35, 210), (30, 0.30, 451)]
SEEDS = [1, 2]
POPULATIONS = (4, 6, 2)
TICKS = 12
HETEROGENEITY = 0.5
MOBILITY = 0.0           # ladder OFF — isolate "do agents follow the income flow?"
MODEL = "claude-sonnet-4-6"
OUT = "docs/attractiveness_sweep2.json"   # income-flow observation (post-bias-fix)


def main():
    results = []
    for prod, ot, wm_ref in REGIMES:
        for s in SEEDS:
            print(f"[run] prod={prod} (worker≈{wm_ref} vs floor≈156) seed={s} ...", flush=True)
            r = run_config({}, dict(productivity=prod, owner_take=ot, base_rent=1.0,
                                    public_goods_cost=0.3, mobility_rate=MOBILITY),
                           POPULATIONS, TICKS, s, MODEL, f"attr-p{prod}-s{s}",
                           budget_usd=2.0, max_workers=8, heterogeneity=HETEROGENEITY)
            r["productivity"], r["worker_mean_ref"], r["seed"] = prod, wm_ref, s
            results.append(r)
            json.dump(results, open(OUT, "w"), indent=1)
            print(f"   worker≈{wm_ref} vs floor≈156 -> worker_retention="
                  f"{r['worker_retention']} market {r['market_start']}->"
                  f"{r['market_end']} valid={r['valid_frac']} ${r['spent_usd']}",
                  flush=True)
    print(f"DONE {len(results)} runs ~${sum(r['spent_usd'] for r in results):.2f} "
          f"-> {OUT}", flush=True)


if __name__ == "__main__":
    sys.exit(main())
