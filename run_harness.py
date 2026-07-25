#!/usr/bin/env python3
"""Run the S1 harness (free LLM agents, tiered, cost-bounded) and print the
descriptive verdict on operate / stable / elect.

    python3 run_harness.py [ticks] [budget_usd]
"""
import json
import sys

from disencloser.harness import run


def main():
    ticks = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    budget = float(sys.argv[2]) if len(sys.argv) > 2 else 3.0
    print("=== S1 harness: free agents at demurrage=0.10, m=0, dividend on ===")
    print("    crowd=claude-haiku-4-5, probes=claude-sonnet-4-6, "
          "open exit to a frozen market\n")
    w, s = run(ticks=ticks, budget_usd=budget, n_crowd=6, n_probe=4)
    r, f, c = s["retention"], s["flows"], s["composition"]
    op = s["operability"]
    print("\n--- VERDICT ---")
    print(f"(a) operability: valid_frac={op['valid_frac']} "
          f"({op['decisions']} decisions, {op['invalid_attempts']} invalid attempts)")
    print(f"(b/c) retention: commons {r['commons_start']} -> {r['commons_end']}   "
          f"market {r['market_start']} -> {r['market_end']}")
    print(f"      series (commons pop/tick): {r['commons_series']}")
    print(f"      flows: {f['defections_out']} left commons, "
          f"{f['adoptions_in']} joined commons, {f['total_migrations']} moves total")
    print(f"composition (who leaves vs stays):")
    print(f"      leavers  n={c['commons_leavers']['n']:>2} "
          f"bal={c['commons_leavers']['mean_balance']:>7} "
          f"util={c['commons_leavers']['mean_util']}")
    print(f"      stayers  n={c['commons_stayers']['n']:>2} "
          f"bal={c['commons_stayers']['mean_balance']:>7} "
          f"util={c['commons_stayers']['mean_util']}")
    print(f"      adopters n={c['market_adopters']['n']:>2} "
          f"bal={c['market_adopters']['mean_balance']:>7} "
          f"util={c['market_adopters']['mean_util']}")
    print(f"      adverse selection (wealthier flee commons): {s['adverse_selection']}")
    print(f"by tier: {json.dumps(s.get('by_tier', {}))}")
    rr = s["run"]
    print(f"\nspend: ${rr['spent_usd']} | ticks_run={rr['ticks_run']} | "
          f"crowd {rr['crowd_tokens']} tok, probe {rr['probe_tokens']} tok")


if __name__ == "__main__":
    main()
