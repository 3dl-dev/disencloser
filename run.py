#!/usr/bin/env python3
"""Stage-0 demonstration + gates.

    python run.py

Runs a commons-vs-frozen-market world with the full Varoufakian policy on,
prints per-economy metrics, then runs the three Stage-0 gates, then shows the
redistribution mechanism working (demurrage-funded dividend lowers inequality).
"""
from statistics import mean

from disencloser.build import build_two_economy
from disencloser.gates import run_all
from disencloser.sovereignty import CommonsPolicy


def demo(ticks=200):
    policy = CommonsPolicy(issuance=1.0, demurrage=0.1, dividend=True)
    w = build_two_economy(policy, n=40, seed=1)
    w.run(ticks)
    print(f"=== Two-economy run: commons(policy on) vs market, {ticks} ticks ===")
    print(f"  commons policy: issuance={policy.issuance}, "
          f"demurrage={policy.demurrage}, dividend={policy.dividend}\n")
    header = f"  {'economy':<9}{'velocity':>10}{'gini':>8}{'need_sat':>10}{'pool':>9}"
    print(header)
    for name in ("commons", "market"):
        v = mean(s[name]["velocity"] for s in w.history)
        g = mean(s[name]["gini"] for s in w.history)
        sat = mean(s[name]["need_satisfaction"] for s in w.history)
        pool = mean(s[name]["pool"] for s in w.history)
        print(f"  {name:<9}{v:>10.3f}{g:>8.3f}{sat:>10.3f}{pool:>9.3f}")
    print()


def redistribution_check(ticks=200):
    on = build_two_economy(
        CommonsPolicy(issuance=1.0, demurrage=0.1, dividend=True), 40, 1)
    off = build_two_economy(CommonsPolicy.off(), 40, 1)
    on.run(ticks)
    off.run(ticks)
    g_on = mean(s["commons"]["gini"] for s in on.history)
    g_off = mean(s["commons"]["gini"] for s in off.history)
    print("=== Redistribution: does the demurrage-funded dividend bite? ===")
    print(f"  commons gini  policy OFF: {g_off:.3f}")
    print(f"  commons gini  policy ON : {g_on:.3f}")
    verdict = "inequality reduced" if g_on < g_off else "NO EFFECT"
    print(f"  -> {verdict} (Δgini = {g_on - g_off:+.3f})\n")


def gates():
    print("=== Stage-0 gates ===")
    all_ok = True
    for name, ok, detail in run_all():
        all_ok &= ok
        print(f"  [{'PASS' if ok else 'FAIL'}] {name:<20} {detail}")
    print(f"\n  {'ALL GATES PASS' if all_ok else 'GATE FAILURE'} — "
          f"{'substrate sound; ready for Stage 1 (LLM probes).' if all_ok else 'fix before proceeding.'}")
    return all_ok


if __name__ == "__main__":
    demo()
    redistribution_check()
    ok = gates()
    raise SystemExit(0 if ok else 1)
