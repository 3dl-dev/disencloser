"""Stage 2 increment 5 — retention-guided search with propaganda-premium
instrumentation.

Free LLM agents (commons members deciding whether to stay; market workers
deciding whether to keep betting) choose between the two faithful economies.
Owners are structural — they stay and extract. We measure:

  worker_retention   : fraction of market workers who STAYED (kept betting)
  actual_mobility    : promotions / worker-ticks — the REAL worker→owner odds
  commons_retention  : fraction of commons members who stayed

The American-Dream signature is worker_retention that stays high as
actual_mobility → 0: workers staying in a hopeless bet. Whether that emerges,
and whether it tracks the real odds at all, is the propaganda premium.
"""
from __future__ import annotations
import random

from .forge_client import ForgeClient
from .integrated import EconomyConfig
from .integrated_agent import LLMIntegratedPolicy
from .integrated_world import IntegratedWorld


def build_world(commons_overrides, market_overrides, n_commons, n_workers,
                n_owners, policy_factory, seed, max_workers=8, heterogeneity=0.0):
    c = EconomyConfig.commons(**(commons_overrides or {}))
    m = EconomyConfig.technofeudal(**(market_overrides or {}))
    w = IntegratedWorld(c, m, random.Random(seed), max_workers=max_workers,
                        heterogeneity=heterogeneity)
    pols, initial, idx = [], {}, 0

    def add(jur, role, decides):
        nonlocal idx
        aid = f"a{idx}"
        idx += 1
        p = policy_factory() if decides else None
        w.place(aid, jur, role, policy=p)
        if p is not None:
            pols.append(p)
        initial[aid] = (jur, role)

    for _ in range(n_commons):
        add("commons", "member", True)
    for _ in range(n_workers):
        add("market", "worker", True)
    for _ in range(n_owners):
        add("market", "owner", False)          # owners are structural, they don't leave
    return w, pols, initial


def instrument(w, initial):
    now = dict(w.agent_jur)
    started_c = [a for a, (j, r) in initial.items() if j == "commons"]
    started_mw = [a for a, (j, r) in initial.items() if j == "market" and r == "worker"]
    c_stay = [a for a in started_c if now.get(a) == "commons"]
    mw_stay = [a for a in started_mw if now.get(a) == "market"]
    mw_won = [a for a in mw_stay if w.market.role.get(a) == "owner"]
    mw_losing = [a for a in mw_stay if w.market.role.get(a) == "worker"]
    actual = (len(w.promotions) / w.market_worker_ticks
              if w.market_worker_ticks else 0.0)
    cs, ms = w.population("commons"), w.population("market")
    return {
        "commons_start": cs[0] if cs else 0, "commons_end": cs[-1] if cs else 0,
        "market_start": ms[0] if ms else 0, "market_end": ms[-1] if ms else 0,
        "worker_started": len(started_mw), "worker_stayers": len(mw_stay),
        "worker_retention": round(len(mw_stay) / len(started_mw), 3) if started_mw else None,
        "worker_stayers_who_won": len(mw_won),         # bet and became owners
        "worker_stayers_still_losing": len(mw_losing),  # bet and still workers
        "commons_started": len(started_c), "commons_stayers": len(c_stay),
        "commons_retention": round(len(c_stay) / len(started_c), 3) if started_c else None,
        "configured_mobility": w.market.cfg.mobility_rate,
        "actual_mobility": round(actual, 4), "promotions": len(w.promotions),
        "commons_infra": w.commons.metrics()["infra"],
        "market_infra": w.market.metrics()["infra"],
    }


def run_config(commons_overrides, market_overrides, populations, ticks, seed,
               model, session, budget_usd, max_workers=8, heterogeneity=0.0,
               selfish=False):
    client = ForgeClient(model=model, session_id=session, agent_type="probe")
    w, pols, initial = build_world(
        commons_overrides, market_overrides, *populations,
        lambda: LLMIntegratedPolicy(client, selfish=selfish), seed, max_workers,
        heterogeneity)
    start = client.balance_micro()
    ran = 0
    for _ in range(ticks):
        if (start - client.balance_micro()) / 1e6 >= budget_usd:
            break
        w.tick()
        ran += 1
    res = instrument(w, initial)
    res["ticks_run"] = ran
    res["spent_usd"] = round((start - client.balance_micro()) / 1e6, 4)
    res["decisions"] = sum(p.decisions for p in pols)
    res["invalid"] = sum(p.invalid for p in pols)
    res["valid_frac"] = round(
        res["decisions"] / (res["decisions"] + res["invalid"]), 3) \
        if (res["decisions"] + res["invalid"]) else 0.0
    res["flow_ok"] = w.check_flow()
    return res
