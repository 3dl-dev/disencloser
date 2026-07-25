#!/usr/bin/env python3
"""The propaganda experiment, on the DE-RIGGED model (emergent gini via
heterogeneity; a survivable-but-unequal market with a real ladder).

Fair setup: market workers earn ~58 (survivable) vs the commons floor ~156, so
the average worker is rationally better off leaving — but owners sit at ~722 and
each tick a worker may climb. Do workers keep betting on the ladder
(worker_retention high as actual_mobility → 0 = the American-Dream premium), or
take the rational move to the commons? Streams to docs/mobility_sweep2.json.

    python3 run_mobility_sweep.py
"""
import json
import sys

from disencloser.integrated_search import run_config

MARKET = dict(productivity=14.0, owner_take=0.35, base_rent=1.0,
              public_goods_cost=0.3)         # survivable but worse-than-commons
MOBILITY = [0.0, 0.02, 0.1, 0.3]
SEEDS = [1, 2]
POPULATIONS = (4, 6, 2)                       # commons members, market workers, owners
TICKS = 12
HETEROGENEITY = 0.5
MODEL = "claude-sonnet-4-6"
OUT = "docs/mobility_sweep2.json"


def main():
    results = []
    for mob in MOBILITY:
        for s in SEEDS:
            print(f"[run] mobility={mob} seed={s} ...", flush=True)
            r = run_config({}, {**MARKET, "mobility_rate": mob}, POPULATIONS,
                           TICKS, s, MODEL, f"mob2-m{mob}-s{s}", budget_usd=2.0,
                           max_workers=8, heterogeneity=HETEROGENEITY)
            r["mobility"], r["seed"] = mob, s
            results.append(r)
            json.dump(results, open(OUT, "w"), indent=1)
            print(f"   worker_retention={r['worker_retention']} "
                  f"actual_mobility={r['actual_mobility']} "
                  f"commons {r['commons_start']}->{r['commons_end']} "
                  f"market {r['market_start']}->{r['market_end']} "
                  f"won={r['worker_stayers_who_won']} "
                  f"valid={r['valid_frac']} flow_ok={r['flow_ok']} "
                  f"${r['spent_usd']}", flush=True)
    print(f"DONE {len(results)} runs ~${sum(r['spent_usd'] for r in results):.2f} "
          f"-> {OUT}", flush=True)


if __name__ == "__main__":
    sys.exit(main())
