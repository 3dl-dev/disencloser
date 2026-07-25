"""Offline power-layer report (scripted, zero inference). Runs a power scenario and the
anti-artifact instrumentation. A FIRST LOOK, not a verified finding: the scripted no-policy
agents are proxies, and per the project method every clean cell is a smuggled assumption until
INC-6's adversarial Workflow and the operator clear it.
"""
from statistics import mean

from disencloser.power_instrument import (
    bootstrap_exponent, channel_control, divergence_trace, founding_region, power_scenario,
    readout_probe,
)


def _final(eco):
    e = eco.econ["c0"]
    m = e.metrics()
    return {"owner_take": round(e.cfg.owner_take, 3), "owners": len(e.owners),
            "gini": m["gini"], "mean_wealth": m["mean_wealth"], "exit_toll": round(e.cfg.exit_toll, 3)}


def report(alpha=4.0, immiseration_k=0.0, ownership_mobility=0.0, exit_toll=0.0, ticks=80):
    def build(seed=0):
        return power_scenario(seed=seed, alpha=alpha, eta=0.5, capture_every=4,
                              immiseration_k=immiseration_k, ownership_mobility=ownership_mobility,
                              exit_toll=exit_toll, owner_take=0.3)
    print(f"\n=== power report  alpha={alpha} immiseration_k={immiseration_k} "
          f"mobility={ownership_mobility} exit_toll={exit_toll} ticks={ticks} ===")
    eco = build()
    for _ in range(ticks):
        eco.tick()
        assert eco.check_flow(), "conservation broke — a value pump was reintroduced"
    print("  final:", _final(eco))
    print("  bootstrap_exponent g =", round(bootstrap_exponent(eco.econ['c0'].cfg), 4),
          "(linearized sub-capacity rate at FROZEN infra0 — NOT a founding verdict; see below)")
    tr = divergence_trace(build, ticks=ticks)
    print(f"  capture divergence from alpha=0 counterfactual: start={tr[0]:.3f} "
          f"end={tr[-1]:.3f} max={max(tr):.3f}  (capital-buys-might, measured)")
    cc = channel_control(build, seeds=[0, 1, 2], ticks=ticks)
    print(f"  channel control owner_take: plutocracy={cc['plutocracy']} vs democracy(alpha=0)="
          f"{cc['democracy']}  (democracy must be lower or the rule substrate is rigged)")
    rp = readout_probe(build, seeds=[0, 1, 2, 3, 4], ticks=ticks,
                       metric=lambda e: e.econ["c0"].metrics()["gini"])
    print(f"  initial-condition readout (gini across 5 seeds): mean={rp['mean']} "
          f"spread={rp['spread']}  (large spread => outcome is a relabelled input, not emergence)")


def founding_report():
    """Founding is a REGION, not a single scenario (D4). Report survival across patron x reinvest x
    migration — empty included — never a bare 'the commons can't be founded' claim."""
    print("\n=== founding survival region (patron x reinvest x migration) ===")
    reg = founding_region(patrons=[0.0, 100.0, 300.0], reinvests=[0.08, 0.15, 0.25])
    print(f"  survival fraction = {reg['survival_fraction']}  ({reg['n_survive']}/{reg['n']} cells)")
    for mig in (False, True):
        surv = sorted({c["patron"] for c in reg["cells"] if c["migration"] is mig and c["survives"]})
        print(f"  migration={mig!s:5}: survives at patrons {surv or 'none'}")
    print("  read: a zero seed deadlocks (K=0 absorbing); a patron-seeded charter survives WITHOUT "
          "migration; under myopic IncomeSeeker migration the founded polity empties out regardless "
          "of capital. Construction-sensitive both ways — no single scenario is the finding; the "
          "migration collapse is a scripted-proxy artifact deferred to the LLM phase.")


if __name__ == "__main__":
    report(alpha=4.0)                                       # plutocratic capture, no brakes
    report(alpha=4.0, immiseration_k=0.1)                   # + endogenous negative feedback
    report(alpha=4.0, ownership_mobility=0.05)              # + role fluidity (concentration crux)
    report(alpha=0.0)                                       # democracy control
    founding_report()
