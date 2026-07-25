"""S1-instr — read-only analysis of a finished run.

Retention is the loss (commons population over time). Composition tells us WHY:
by comparing the agents who LEFT the commons against those who STAYED, we detect
adverse selection — the failure mode where the wealthy flee the commons's
demurrage and only net-beneficiaries remain. `initial_sovereignty` is the
placement captured *before* the run; `tiers` (optional) splits the readout by
agent tier so the strong probes can be read apart from the cheap crowd.
"""
from __future__ import annotations
from statistics import mean


def _mean(xs):
    return mean(xs) if xs else 0.0


def summarize(world, initial_sovereignty, tiers=None,
              commons="commons", market="market"):
    agents = {a.id: a for a in world._all_agents()}
    now = {aid: a.sovereignty for aid, a in agents.items()}
    started_c = [i for i, s in initial_sovereignty.items() if s == commons]
    started_m = [i for i, s in initial_sovereignty.items() if s == market]
    leavers = [i for i in started_c if now.get(i) != commons]
    stayers = [i for i in started_c if now.get(i) == commons]
    adopters = [i for i in started_m if now.get(i) == commons]
    m_stayers = [i for i in started_m if now.get(i) == market]

    def bal(i):
        a = agents.get(i)
        return world.ledger.balance(a.currency, i) if a else 0.0

    def grp(ids):
        return {"n": len(ids),
                "mean_balance": round(_mean([bal(i) for i in ids]), 2),
                "mean_util": round(_mean([world.cum_util_agent[i] for i in ids]), 2)}

    comp = {"commons_leavers": grp(leavers), "commons_stayers": grp(stayers),
            "market_adopters": grp(adopters), "market_stayers": grp(m_stayers)}
    adverse = (comp["commons_leavers"]["n"] > 0 and comp["commons_stayers"]["n"] > 0
               and comp["commons_leavers"]["mean_balance"]
               > comp["commons_stayers"]["mean_balance"])

    cser, mser = world.population(commons), world.population(market)
    result = {
        "retention": {
            "commons_start": cser[0] if cser else 0,
            "commons_end": cser[-1] if cser else 0,
            "market_start": mser[0] if mser else 0,
            "market_end": mser[-1] if mser else 0,
            "commons_series": cser,
        },
        "flows": {
            "defections_out": sum(1 for m in world.migrations if m["from"] == commons),
            "adoptions_in": sum(1 for m in world.migrations if m["to"] == commons),
            "total_migrations": len(world.migrations),
        },
        "composition": comp,
        "adverse_selection": adverse,
    }
    if tiers:
        by = {}
        for tier in sorted(set(tiers.values())):
            cs = [i for i in started_c if tiers.get(i) == tier]
            ms = [i for i in started_m if tiers.get(i) == tier]
            by[tier] = {
                "commons_started": len(cs),
                "commons_left": len([i for i in cs if now.get(i) != commons]),
                "market_started": len(ms),
                "market_adopted": len([i for i in ms if now.get(i) == commons]),
            }
        result["by_tier"] = by
    return result
