#!/usr/bin/env python3
"""Final control: is the residual pro-commons premium VALUES or bias?

Same attractiveness sweep (income-flow observation, ladder off), but agents are
told to maximize ONLY their own personal wealth (selfish=True). Compare the
switch threshold to the default (values-carrying) agent:

  - if selfish agents switch at the crossover (~market>commons) instead of needing
    ~3x, the default agents' premium was a legitimate preference for security/
    equality (they'll pay for it);
  - if selfish agents ALSO demand ~3x, the residual is risk/distrust, not values.

Streams to docs/deideologized_sweep.json.
"""
import json
import sys

from disencloser.integrated_search import run_config

REGIMES = [(14, 0.35, 58), (18, 0.35, 130), (22, 0.35, 210), (30, 0.30, 451)]
SEEDS = [1, 2]
POPULATIONS = (4, 6, 2)
TICKS = 12
HETEROGENEITY = 0.5
MODEL = "claude-sonnet-4-6"
OUT = "docs/deideologized_sweep.json"


def main():
    results = []
    for prod, ot, wm_ref in REGIMES:
        for s in SEEDS:
            print(f"[run] SELFISH prod={prod} (worker≈{wm_ref} vs floor≈156) seed={s} ...",
                  flush=True)
            r = run_config({}, dict(productivity=prod, owner_take=ot, base_rent=1.0,
                                    public_goods_cost=0.3, mobility_rate=0.0),
                           POPULATIONS, TICKS, s, MODEL, f"selfish-p{prod}-s{s}",
                           budget_usd=2.0, max_workers=8, heterogeneity=HETEROGENEITY,
                           selfish=True)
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
