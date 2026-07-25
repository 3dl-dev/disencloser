#!/usr/bin/env python3
"""δ sweep at scale: does ANY demurrage rate retain free *reasoning* agents?

For each (δ, seed) it runs the tiered harness (crowd=haiku environment, probes=
sonnet-4-6 instrument) with an open exit, and records the probe leave-rate — the
capability-selection signal the first n=2 run hinted at. Results stream to
docs/delta_sweep.json after every run so a partial sweep is still usable.

    python3 sweep_delta.py
"""
import json
import sys

from disencloser.harness import run

DELTAS = [0.0, 0.02, 0.05, 0.10, 0.20]
SEEDS = [1, 2, 3]
TICKS = 16
OUT = "docs/delta_sweep.json"


def main():
    results = []
    for d in DELTAS:
        for s in SEEDS:
            print(f"[run] delta={d} seed={s} ...", flush=True)
            _, summ = run(ticks=TICKS, budget_usd=1.5, seed=s, demurrage=d,
                          n_crowd=6, n_probe=8, max_workers=8,
                          session=f"dsweep-d{d}-s{s}", verbose=False)
            pt = summ["by_tier"].get("probe", {})
            cr = summ["by_tier"].get("crowd", {})
            rec = {"delta": d, "seed": s,
                   "probe_commons_started": pt.get("commons_started", 0),
                   "probe_commons_left": pt.get("commons_left", 0),
                   "probe_market_started": pt.get("market_started", 0),
                   "probe_market_adopted": pt.get("market_adopted", 0),
                   "crowd_commons_started": cr.get("commons_started", 0),
                   "crowd_commons_left": cr.get("commons_left", 0),
                   "retention": summ["retention"],
                   "flows": summ["flows"],
                   "composition": summ["composition"],
                   "valid_frac": summ["operability"]["valid_frac"],
                   "spent_usd": summ["run"]["spent_usd"]}
            results.append(rec)
            json.dump(results, open(OUT, "w"), indent=1)
            print(f"   commons {rec['retention']['commons_start']}->"
                  f"{rec['retention']['commons_end']} | probe_left "
                  f"{rec['probe_commons_left']}/{rec['probe_commons_started']} | "
                  f"crowd_left {rec['crowd_commons_left']}/"
                  f"{rec['crowd_commons_started']} | ${rec['spent_usd']}", flush=True)
    total = sum(r["spent_usd"] for r in results)
    print(f"DONE: {len(results)} runs, ~${total:.2f} total -> {OUT}", flush=True)


if __name__ == "__main__":
    sys.exit(main())
