"""S1-harness — a tiered, cost-bounded, free-agent run at one config.

Crowd (cheap model) is the environment; probes (strong model) are the instrument
whose stay/leave choices we read most carefully. Agents start split across the
commons and the frozen market and may migrate each tick; retention-under-open-
exit is the signal. Spend is guarded two ways: a soft `budget_usd` checked
against the live Forge balance each tick, and the account's hard $50 ceiling
underneath. build_world takes injected clients so it is unit-testable offline
with StubClient; run() wires real ForgeClients.
"""
from __future__ import annotations
import random

from . import instrument
from .agents import Agent
from .forge_client import ForgeClient
from .goods import GoodsProcess
from .llm_agent import LLMPolicy
from .ledger import Ledger
from .sovereignty import CommonsPolicy, CommonsSovereignty, MarketSovereignty
from .world import World


def build_world(commons_policy, goods, crowd_client, probe_client,
                n_crowd=8, n_probe=4, seed=1, endowment=50.0, max_workers=1):
    ledger = Ledger()
    commons = CommonsSovereignty("commons", "CC", commons_policy)
    market = MarketSovereignty("market", "MC")
    members = {"commons": [], "market": []}
    tiers, policies = {}, []
    idx = 0

    def add(client, tier, sov):
        nonlocal idx
        pol = LLMPolicy(client)
        a = Agent(id=f"a{idx}", policy=pol); idx += 1
        a.sovereignty, a.currency = sov.name, sov.currency
        sov.admit(a.id, ledger, endowment)
        members[sov.name].append(a)
        tiers[a.id] = tier
        policies.append(pol)

    for i in range(n_crowd):
        add(crowd_client, "crowd", commons if i % 2 == 0 else market)
    for i in range(n_probe):
        add(probe_client, "probe", commons if i % 2 == 0 else market)

    w = World(ledger, [commons, market], members, goods, random.Random(seed),
              max_workers=max_workers)
    for p in policies:
        p.bind(w)
    initial = {a.id: a.sovereignty
               for sov in w.sovereignties for a in members[sov.name]}
    return w, policies, tiers, initial


def run(ticks=15, budget_usd=3.0, seed=1, demurrage=0.10, issuance=0.0,
        crowd_model="claude-haiku-4-5", probe_model="claude-sonnet-4-6",
        n_crowd=8, n_probe=4, session="s1-harness", verbose=True, max_workers=8):
    goods = GoodsProcess(endowment=12, need=10, bust_prob=0.15, endowment_bust=2)
    policy = CommonsPolicy(issuance=issuance, demurrage=demurrage, dividend=True)
    crowd = ForgeClient(model=crowd_model, session_id=session, agent_type="crowd")
    probe = ForgeClient(model=probe_model, session_id=session, agent_type="probe")
    w, pols, tiers, initial = build_world(policy, goods, crowd, probe,
                                          n_crowd, n_probe, seed,
                                          max_workers=max_workers)
    start = crowd.balance_micro()
    ran = 0
    for t in range(ticks):
        spent = (start - crowd.balance_micro()) / 1e6
        if spent >= budget_usd:
            if verbose:
                print(f"[budget] stop at tick {t}: spent ${spent:.3f} >= ${budget_usd}")
            break
        w.tick()
        ran += 1
        if verbose:
            c = w.history[-1]["commons"]["population"]
            m = w.history[-1]["market"]["population"]
            print(f"  tick {ran}: commons {c} / market {m} "
                  f"(migrations so far {len(w.migrations)})")

    spent = (start - crowd.balance_micro()) / 1e6
    dec = sum(p.decision_count for p in pols)
    inv = sum(p.invalid_count for p in pols)
    summ = instrument.summarize(w, initial, tiers)
    summ["operability"] = {
        "decisions": dec, "invalid_attempts": inv,
        "valid_frac": round(dec / (dec + inv), 3) if (dec + inv) else 0.0}
    summ["run"] = {"ticks_run": ran, "spent_usd": round(spent, 4),
                   "config": {"demurrage": demurrage, "issuance": issuance,
                              "dividend": True},
                   "crowd_tokens": crowd.total_tokens,
                   "probe_tokens": probe.total_tokens}
    return w, summ
