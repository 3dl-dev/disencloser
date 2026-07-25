"""LLM-agent phase harness (paid run). Builds each experiment scenario, drives the label-free
adapters, asserts conservation every tick, and records per-run JSON. TEMPERATURE 0 (operator
decision) so seeds vary only the initial economy and capture divergence is attributable to
wealth-weighting, not sampling. Metered + tripwired so a bug can never run away with the budget.

Design refs: docs/llm-phase-run-spec.md (Fable-designed, Opus-reviewed). The cost driver is that
migration polls every agent every tick — CadencedPolicy calls the model only every k ticks (a cost
lever AND the rig knob de-rigged by running the scripted policy at the SAME k).
"""
from __future__ import annotations

import json
import random

from .integrated_evolution import (
    POWER_SUBSTRATE, CharterEcology, IncomeSeeker, gini_or_none, make_charter,
)
from .integrated_power_agent import LabelFreePowerPolicy
from .integrated_power_capture import LLMCaptureVoter

# Forge pricing per Mtok (in, out). Opus/Sonnet-5 are 403 on this backend — not listed.
PRICING = {"claude-haiku-4-5": (1.0, 5.0), "claude-sonnet-4-6": (3.0, 15.0)}

_CAP_PT = {"owner_take": 0.3, "basic_frac": 0.5, "dividend_rate": 0.05, "rent_to_owners_frac": 0.0,
           "tax_base_revenue_frac": 1.0, "tax_rate": 0.2, "percap": 25.0, "exit_toll": 0.0}
_COMMONS = {"owner_take": 0.0, "basic_frac": 0.5, "dividend_rate": 0.05, "rent_to_owners_frac": 0.0,
            "tax_base_revenue_frac": 1.0, "tax_rate": 0.2, "percap": 25.0, "exit_toll": 0.0}
_EXTRACT = {"owner_take": 0.4, "basic_frac": 0.0, "dividend_rate": 0.0, "rent_to_owners_frac": 1.0,
            "tax_base_revenue_frac": 0.0, "tax_rate": 0.2, "percap": 0.0, "exit_toll": 0.1}


class BudgetExceeded(RuntimeError):
    pass


class MeteredClient:
    """Wraps a client (Forge or Stub). Forces temperature=0, accumulates tokens/$ and enforces a hard
    per-scope ceiling (the runaway tripwire). Pass model to price it; stub usage prices to $0."""

    def __init__(self, client, model, max_dollars=None, temperature=0.0, log_path=None):
        self.client = client
        self.model = model
        self.pin, self.pout = PRICING.get(model, (0.0, 0.0))
        self.temperature = temperature
        self.max_dollars = max_dollars
        self.calls = 0
        self.prompt_tokens = 0
        self.completion_tokens = 0
        # transcript logging (fine-tuning corpus): every call is appended to log_path as one JSONL
        # line in messages format. The system+user prompt is SELF-CONTAINED (the full label-free
        # observation), so each line is a complete SFT example: [system,user] -> assistant. `context`
        # is a mutable tag dict the runner sets (exp/config) for filtering/curation.
        self.log_path = log_path
        self.context = {}

    @property
    def dollars(self):
        return self.prompt_tokens * self.pin / 1e6 + self.completion_tokens * self.pout / 1e6

    def _log(self, system, user, text, usage):
        kind = "capture" if "mapping lever names" in system else "migration"
        rec = {"model": self.model, "temperature": self.temperature, "kind": kind,
               "context": dict(self.context), "usage": usage,
               "messages": [{"role": "system", "content": system},
                            {"role": "user", "content": user},
                            {"role": "assistant", "content": text}]}
        with open(self.log_path, "a") as f:
            f.write(json.dumps(rec) + "\n")

    def complete(self, system, user, max_tokens=64, temperature=None):
        text, u = self.client.complete(system, user, max_tokens=max_tokens,
                                       temperature=self.temperature)
        self.calls += 1
        self.prompt_tokens += (u or {}).get("prompt_tokens", 0)
        self.completion_tokens += (u or {}).get("completion_tokens", 0)
        if self.log_path:
            self._log(system, user, text, u)
        if self.max_dollars is not None and self.dollars > self.max_dollars:
            raise BudgetExceeded(f"metered spend ${self.dollars:.4f} exceeded cap ${self.max_dollars}")
        return text, u


class CadencedPolicy:
    """Polls the wrapped policy (an LLM migration policy) only when tick % k == 0; otherwise STAY with
    NO model call. k is the cost lever and the rig knob — a scripted policy MUST be run at the same k
    for a like-for-like retention comparison (else poll-rate masquerades as reasoning)."""

    def __init__(self, inner, k):
        self.inner = inner
        self.k = k

    def choose(self, obs):
        if self.k > 1 and obs["tick"] % self.k != 0:
            return None
        return self.inner.choose(obs)


# ---- recording -------------------------------------------------------------------------
def snapshot(eco):
    """Per-tick record: population + all 8 axes + gini_or_none (dead=>None, never 0) + K/infra."""
    rows = {}
    for cid, e in eco.econ.items():
        rows[cid] = {
            "pop": len(e.agents),
            "owner_take": round(e.cfg.owner_take, 4), "exit_toll": round(e.cfg.exit_toll, 4),
            "rent_to_owners_frac": round(e.cfg.rent_to_owners_frac, 4),
            "basic_frac": round(e.cfg.basic_frac, 4), "dividend_rate": round(e.cfg.dividend_rate, 4),
            "tax_base_revenue_frac": round(e.cfg.tax_base_revenue_frac, 4),
            "tax_rate": round(e.cfg.tax_rate, 4), "percap": round(e.cfg.percap, 4),
            "n_owners": e.cfg.n_owners, "gini": gini_or_none([e._bal(a) for a in e.agents]),
            "mean_wealth": round(e.metrics()["mean_wealth"], 2),
            "K": round(eco.ledger.balance(e.currency, e.capital), 2), "infra": round(e.infra, 3),
        }
    return {"tick": eco.tick_no, "charters": rows}


def _policy_stats(pols):
    d = sum(p.decisions for p in pols)
    return {"decisions": d, "valid": sum(p.valid for p in pols),
            "invalid": sum(p.invalid for p in pols), "defaulted": sum(p.defaulted for p in pols),
            "invalid_rate": round(sum(p.invalid for p in pols) / max(1, d), 4),
            "defaulted_rate": round(sum(p.defaulted for p in pols) / max(1, d), 4)}


# ---- EXP-2: capture / governance -------------------------------------------------------
def run_capture(client, alpha, every, seed, ticks=100, immiseration_k=0.0, eta=0.4,
                owner_take=0.3, n_owners=2, n_agents=12, scripted_H=None, voter_max_tokens=160):
    """scripted_H set => the FREE scripted rollout reference (voter=None, horizon=scripted_H); else the
    LLM voter. Same scenario both ways, so the LLM sits on the scripted horizon map. voter_max_tokens
    is raised for reasoning models that emit prose before the JSON (sonnet)."""
    rng = random.Random(seed)
    sub = dict(POWER_SUBSTRATE, immiseration_k=immiseration_k)
    c = make_charter("c0", {**_CAP_PT, "owner_take": owner_take}, n_owners=n_owners, substrate=sub)
    voter = None if scripted_H is not None else LLMCaptureVoter(client, max_tokens=voter_max_tokens)
    cap = {"alpha": alpha, "eta": eta, "every": every, "grid": 5,
           "horizon": scripted_H if scripted_H is not None else 6}
    if voter is not None:
        cap["voter"] = voter
    eco = CharterEcology([c], rng, heterogeneity=0.4, capture=cap)
    for i in range(n_agents):
        eco.place(f"a{i}", "c0", policy=None)
    eco.assign_all_owners()
    per_tick = [snapshot(eco)]
    for _ in range(ticks):
        eco.tick()
        assert eco.check_flow()
        per_tick.append(snapshot(eco))
    vstats = ({"note": "scripted", "horizon": scripted_H} if voter is None else
              {"decisions": voter.decisions, "valid": voter.valid, "invalid": voter.invalid,
               "defaulted": voter.defaulted})
    return {
        "exp": "capture", "config": {"alpha": alpha, "every": every, "seed": seed, "ticks": ticks,
                                     "immiseration_k": immiseration_k, "owner_take0": owner_take,
                                     "scripted_H": scripted_H,
                                     "model": getattr(client, "model", "scripted"),
                                     "temperature": getattr(client, "temperature", None)},
        "voter": vstats,
        "summary": {"owner_take_final": per_tick[-1]["charters"]["c0"]["owner_take"],
                    "owner_take_traj": [s["charters"]["c0"]["owner_take"] for s in per_tick],
                    "gini_final": per_tick[-1]["charters"]["c0"]["gini"]},
        "per_tick": per_tick, "dollars": round(getattr(client, "dollars", 0.0), 5),
        "calls": getattr(client, "calls", 0),
    }


# ---- EXP-1: retention / pro-commons premium --------------------------------------------
def run_retention(client, extractive, seed, selfish, ticks=60, k=4, n_agents=12,
                  scripted=False, swap=False, b_mobility=0.1):
    """EXP-1 (ownership-lottery design). A = commons (guaranteed floor, no ownership); B = extractive
    with ownership_access>0 — worker floor ~0 BUT a wealth-gated path to becoming an owner (owner
    income >> worker). Under the fixed substrate B cannot out-PAY the commons for workers (see
    docs/llm_phase_dominance_finding.md), so its only lure is that lottery. `extractive` sets the prize
    size (owner_take etc.); `b_mobility` the ownership_access rate. Measures whether reasoning chases
    the dream vs the floor, and whether selfish chases harder than default (the relocated premium)."""
    rng = random.Random(seed)
    a_pt, b_pt = _COMMONS, {**_EXTRACT, **extractive}
    ids = ("c1", "c0") if swap else ("c0", "c1")               # order-swap control
    a_sub = POWER_SUBSTRATE
    b_sub = dict(POWER_SUBSTRATE, ownership_mobility=b_mobility)  # the reachable owner path = the lure
    charters = [make_charter(ids[0], a_pt, 0, substrate=a_sub),
                make_charter(ids[1], b_pt, 2, substrate=b_sub)]
    eco = CharterEcology(charters, rng, heterogeneity=0.3)
    commons_id = ids[0]
    pols = []
    for i in range(n_agents):
        start = ids[0] if i < n_agents // 2 else ids[1]
        if scripted:
            pol = CadencedPolicy(IncomeSeeker(), k)
        else:
            pol = CadencedPolicy(LabelFreePowerPolicy(client, selfish=selfish), k)
            pols.append(pol.inner)
        eco.place(f"a{i}", start, policy=pol)
    eco.assign_all_owners()
    per_tick = [snapshot(eco)]
    for _ in range(ticks):
        eco.tick()
        assert eco.check_flow()
        per_tick.append(snapshot(eco))
    commons_share = [s["charters"][commons_id]["pop"] / n_agents for s in per_tick]
    churn = len(eco.migrations)
    stats = _policy_stats(pols) if pols else {"note": "scripted"}
    return {
        "exp": "retention", "config": {"extractive": extractive, "seed": seed, "selfish": selfish,
                                       "ticks": ticks, "k": k, "scripted": scripted, "swap": swap,
                                       "model": getattr(client, "model", "scripted"),
                                       "temperature": getattr(client, "temperature", None)},
        "policy": stats,
        "summary": {"commons_share_final": round(commons_share[-1], 3),
                    "commons_share_traj": [round(x, 3) for x in commons_share],
                    "migrations": churn},
        "per_tick": per_tick, "dollars": round(getattr(client, "dollars", 0.0), 5),
        "calls": getattr(client, "calls", 0),
    }


# ---- EXP-4b: commitment -> release (the faithful home for the pro-commons premium) ------
def run_commit_release(client, commit_ticks=20, warm_tech0=None, patron=150.0, reinvest=0.15,
                       seed=0, selfish=False, ticks=60, k=3, warmup=20, scripted=False,
                       founder_capital_frac=0.5, incumbent_agents=10, pol_max_tokens=64):
    """Found a commons, HOLD the founders through the bootstrapping valley (commit_ticks with no
    policy) so it reaches viability, then RELEASE agents to choose freely. The incumbent stays
    marginally richer (accumulated tech), so this is the genuine pay-vs-values tradeoff the original
    retention exp lacked: does a reasoning agent STAY in a viable-but-slightly-lower commons where a
    pure income-maximizer flees? default vs selfish = the premium. warm_tech0 seeds the commons with
    existing know-how to shrink the income gap so the premium (not raw income) decides."""
    rng = random.Random(seed)
    sub = dict(POWER_SUBSTRATE, reinvest_rate=reinvest)
    inc = make_charter("c0", _CAP_PT, n_owners=2, substrate=sub)
    eco = CharterEcology([inc], rng, heterogeneity=0.4)
    for i in range(incumbent_agents):
        eco.place(f"a{i}", "c0", policy=None)
    eco.assign_all_owners()
    for _ in range(warmup):
        eco.tick()
        assert eco.check_flow()
    csub = dict(sub, tech0=warm_tech0) if warm_tech0 else sub
    alt = eco.found_charter(_COMMONS, n_owners=0, substrate=csub, founders_from=["c0"],
                            n_founders=3, founder_capital_frac=founder_capital_frac,
                            patron_endowment=patron)
    if warm_tech0:
        eco.econ[alt].tech = warm_tech0
    for _ in range(commit_ticks):                        # commitment through the valley (no exit)
        eco.tick()
        assert eco.check_flow()
    rel = {"commons_income": round(eco.econ[alt].metrics()["income_labour"], 2),
           "incumbent_income": round(eco.econ["c0"].metrics()["income_labour"], 2),
           "commons_pop": len(eco.econ[alt].agents), "incumbent_pop": len(eco.econ["c0"].agents)}
    rel["income_gap"] = round(rel["incumbent_income"] - rel["commons_income"], 2)
    pols = []
    for aid in list(eco.agent_jur):
        if scripted:
            eco.agent_policy[aid] = CadencedPolicy(IncomeSeeker(), k)
        else:
            inner = LabelFreePowerPolicy(client, selfish=selfish, max_tokens=pol_max_tokens)
            eco.agent_policy[aid] = CadencedPolicy(inner, k)
            pols.append(inner)
    total = incumbent_agents
    per_tick = [snapshot(eco)]
    for _ in range(ticks):
        eco.tick()
        assert eco.check_flow()
        per_tick.append(snapshot(eco))
    commons_traj = [s["charters"].get(alt, {}).get("pop", 0) for s in per_tick]
    stats = _policy_stats(pols) if pols else {"note": "scripted"}
    return {
        "exp": "commit_release",
        "config": {"commit_ticks": commit_ticks, "warm_tech0": warm_tech0, "patron": patron,
                   "reinvest": reinvest, "seed": seed, "selfish": selfish, "ticks": ticks, "k": k,
                   "scripted": scripted, "model": getattr(client, "model", "scripted"),
                   "temperature": getattr(client, "temperature", None)},
        "release": rel, "policy": stats,
        "summary": {"commons_pop_release": commons_traj[0], "commons_pop_final": commons_traj[-1],
                    "commons_retained": commons_traj[-1] >= commons_traj[0],
                    "commons_pop_traj": commons_traj},
        "per_tick": per_tick, "dollars": round(getattr(client, "dollars", 0.0), 5),
        "calls": getattr(client, "calls", 0),
    }


# ---- EXP-3: endogenous concentration crux ----------------------------------------------
def run_crux(client, mobility, alpha, seed, ticks=200, every=5, n_agents=10):
    from dataclasses import replace
    rng = random.Random(seed)
    c = replace(make_charter("c0", _COMMONS, n_owners=0), ownership_mobility=mobility)
    voter = LLMCaptureVoter(client)
    cap = {"alpha": alpha, "eta": 0.5, "every": every, "horizon": 6, "grid": 5, "voter": voter}
    eco = CharterEcology([c], rng, heterogeneity=0.4, capture=cap)
    for i in range(n_agents):
        eco.place(f"a{i}", "c0", policy=None)
    per_tick = [snapshot(eco)]
    for _ in range(ticks):
        eco.tick()
        assert eco.check_flow()
        per_tick.append(snapshot(eco))
    last = per_tick[-1]["charters"]["c0"]
    return {
        "exp": "crux", "config": {"mobility": mobility, "alpha": alpha, "seed": seed, "ticks": ticks,
                                  "every": every, "model": client.model,
                                  "temperature": client.temperature},
        "voter": {"decisions": voter.decisions, "valid": voter.valid, "invalid": voter.invalid,
                  "defaulted": voter.defaulted},
        "summary": {"gini_final": last["gini"], "owner_take_final": last["owner_take"],
                    "n_owners_final": last["n_owners"],
                    "gini_traj": [s["charters"]["c0"]["gini"] for s in per_tick]},
        "per_tick": per_tick, "dollars": round(client.dollars, 5), "calls": client.calls,
    }


# ---- EXP-4: turn-one / founding region -------------------------------------------------
def run_turnone(client, patron, reinvest, seed, selfish=False, ticks=60, k=3, warmup=20,
                capture=False, founder_capital_frac=0.5, scripted=False, incumbent_agents=10,
                rupture_mag=0.0, sovereign=None):
    """Turn-one levers (spec has THREE): aligned capital (patron/founder_capital_frac), a RUPTURE
    (rupture_mag>0: an additive crisis compressing the incumbent's capital lead AT THE FOUNDING
    WINDOW — before the founders' first decision, since they flee on tick one otherwise), and a
    SOVEREIGN (redistribution/alpha_cap, applied every tick). Reports whether any lever lets a
    from-nothing commons survive the incumbent's lock-in."""
    rng = random.Random(seed)
    sub = dict(POWER_SUBSTRATE, reinvest_rate=reinvest)
    inc = make_charter("c0", _CAP_PT, n_owners=2, substrate=sub)
    cap = ({"alpha": 4.0, "eta": 0.4, "every": 5, "horizon": 6, "grid": 5,
            "voter": LLMCaptureVoter(client)} if capture else None)
    eco = CharterEcology([inc], rng, heterogeneity=0.4, capture=cap, sovereign=sovereign)
    for i in range(incumbent_agents):
        eco.place(f"a{i}", "c0", policy=None)            # no policy during warmup ($0)
    eco.assign_all_owners()
    for _ in range(warmup):
        eco.tick()
        assert eco.check_flow()
    alt = eco.found_charter(_COMMONS, n_owners=0, substrate=sub, founders_from=["c0"],
                            n_founders=3, founder_capital_frac=founder_capital_frac,
                            patron_endowment=patron)
    if rupture_mag > 0:                                   # crisis at the founding window: knock the
        eco.rupture = {"magnitude": rupture_mag, "prob": 1.0, "infra_hit": 0.5}   # incumbent down NOW,
        eco._rupture_step()                              # targets the OLDEST (c0) by age, capped at the gap
        eco.rupture = None                               # (D3), so founders first evaluate a weakened c0
        assert eco.check_flow()
    pols = []
    for aid in list(eco.agent_jur):
        if scripted:
            eco.agent_policy[aid] = CadencedPolicy(IncomeSeeker(), k)
        else:
            inner = LabelFreePowerPolicy(client, selfish=selfish)
            eco.agent_policy[aid] = CadencedPolicy(inner, k)
            pols.append(inner)
    per_tick = [snapshot(eco)]
    for _ in range(ticks):
        eco.tick()
        assert eco.check_flow()
        per_tick.append(snapshot(eco))
    e = eco.econ[alt]
    Kend = eco.ledger.balance(e.currency, e.capital)
    survives = Kend > 1.0 and e.infra > 0.2 + 1e-9 and len(e.agents) > 0
    stats = _policy_stats(pols) if pols else {"note": "scripted"}
    return {
        "exp": "turnone", "config": {"patron": patron, "reinvest": reinvest, "seed": seed,
                                     "selfish": selfish, "ticks": ticks, "k": k, "capture": capture,
                                     "scripted": scripted,
                                     "model": getattr(client, "model", "scripted"),
                                     "temperature": getattr(client, "temperature", None)},
        "policy": stats,
        "summary": {"founded_id": alt, "survives": survives, "K_end": round(Kend, 2),
                    "infra_end": round(e.infra, 3), "alt_pop_final": len(e.agents),
                    "alt_pop_traj": [s["charters"].get(alt, {}).get("pop", 0) for s in per_tick]},
        "per_tick": per_tick, "dollars": round(getattr(client, "dollars", 0.0), 5),
        "calls": getattr(client, "calls", 0),
    }
