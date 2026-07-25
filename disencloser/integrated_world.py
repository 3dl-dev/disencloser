"""Stage 2 increment 2 — two jurisdictions with an open, ASYMMETRIC exit.

Leaving is not a 1:1 swap. You keep your liquid wealth (converted) but forfeit
your *position*: leaving the commons surrenders your one-share-one-vote member
stake; you land in technofeudalism as a **propertyless worker**, not an owner.
Entering the commons grants a member share and the one-time PerCap. A swept
`mobility_rate` gives technofeudal workers a real (usually thin) path to
ownership — the kernel of truth the American-Dream hope needs.

Migration decisions here are scripted (to validate the mechanics + faithfulness);
free LLM agents making the join/vote/migrate calls arrive in increment 4.
"""
from __future__ import annotations

from .integrated import IntegratedEconomy
from .ledger import Ledger


class IntegratedWorld:
    def __init__(self, commons_cfg, market_cfg, rng, conversion_rate=1.0,
                 max_workers=1, heterogeneity=0.0):
        self.ledger = Ledger()
        self.rng = rng
        self.conversion_rate = conversion_rate
        self.max_workers = max_workers
        self.heterogeneity = heterogeneity
        self.market_worker_ticks = 0        # denominator for the ACTUAL mobility rate
        # persistent per-agent productivity factor, shared by both economies so it
        # travels with the agent across migration. Inequality then EMERGES from
        # this diversity under each economy's rules (not a hardcoded gini).
        self.agent_factor: dict[str, float] = {}
        self.commons = IntegratedEconomy(commons_cfg, self.ledger, "CC",
                                         factors=self.agent_factor, rng=rng)
        self.market = IntegratedEconomy(market_cfg, self.ledger, "MC",
                                        factors=self.agent_factor, rng=rng)
        self.jur = {commons_cfg.name: self.commons, market_cfg.name: self.market}
        self.commons_name = commons_cfg.name
        self.market_name = market_cfg.name
        self.agent_jur: dict[str, str] = {}
        self.agent_policy: dict[str, object] = {}
        self.migrations: list[dict] = []
        self.promotions: list[dict] = []
        self.history: list[dict] = []
        self.tick_no = 0

    # ---- setup ------------------------------------------------------------
    def place(self, aid, jur_name, role, policy=None):
        if aid not in self.agent_factor:
            h = self.heterogeneity
            self.agent_factor[aid] = (1.0 + self.rng.uniform(-h, h)) if h > 0 else 1.0
        self.jur[jur_name].add_agent(aid, role)
        self.agent_jur[aid] = jur_name
        if policy is not None:
            self.agent_policy[aid] = policy

    # ---- migration (asymmetric, faithful) ---------------------------------
    def _migrate(self, aid, target):
        src = self.agent_jur[aid]
        if target == src or target not in self.jur:
            return
        se, de = self.jur[src], self.jur[target]
        amt = self.ledger.balance(se.currency, aid)
        if amt > 0:                                   # keep liquid wealth (converted)
            self.ledger.burn(se.currency, aid, amt)
            got = amt * self.conversion_rate
            self.ledger.mint(de.currency, aid, got)
            se.migrated_out += amt
            de.migrated_in += got
        se.remove_agent(aid)                          # forfeit your position/share
        role = "member" if de.cfg.kind == "commons" else "worker"  # land propertyless
        de.add_agent(aid, role)                       # commons entry grants a share + PerCap
        self.agent_jur[aid] = target
        self.migrations.append({"tick": self.tick_no, "agent": aid, "from": src,
                                "to": target, "role": role, "converted": amt})

    def _mobility_phase(self):
        m = self.market
        rate = m.cfg.mobility_rate
        if rate > 0:
            for w in [a for a in m.workers if m.role.get(a) == "worker"]:
                if self.rng.random() < rate:
                    m.promote_to_owner(w)
                    self.promotions.append({"tick": self.tick_no, "agent": w})

    def _migration_phase(self):
        if self.tick_no == 0:
            return
        deciders = [(aid, jur, self.agent_policy[aid])
                    for aid, jur in list(self.agent_jur.items())
                    if getattr(self.agent_policy.get(aid), "wants_migration", None)]
        if not deciders:
            return
        obs = [self.observe(aid) for aid, _, _ in deciders]   # all pre-migration
        if self.max_workers > 1 and len(deciders) > 1:
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(max_workers=self.max_workers) as ex:
                targets = list(ex.map(
                    lambda pair: pair[0][2].wants_migration(pair[1]),
                    list(zip(deciders, obs))))
        else:
            targets = [d[2].wants_migration(o) for d, o in zip(deciders, obs)]
        for (aid, jur, _), target in zip(deciders, targets):
            if target and target != jur and target in self.jur:
                self._migrate(aid, target)

    # ---- observation (compact; LLM-facing version in increment 4) ---------
    def observe(self, aid):
        jur = self.agent_jur[aid]
        econ = {}
        for name, je in self.jur.items():
            m = je.metrics()
            econ[name] = {
                "kind": je.cfg.kind, "population": len(je.agents),
                "mean_wealth": m["mean_wealth"], "min_wealth": m["min_wealth"],
                "owner_mean": m["owner_mean"], "worker_mean": m["worker_mean"],
                "n_owners": len(je.owners), "mobility_rate": je.cfg.mobility_rate,
                "infra": m["infra"],
                "income_labour": m["income_labour"], "income_owner": m["income_owner"],
            }
        e = self.jur[jur]
        return {"tick": self.tick_no,
                "you": {"id": aid, "jurisdiction": jur, "role": e.role.get(aid),
                        "wealth": self.ledger.balance(e.currency, aid)},
                "economies": econ}

    # ---- tick -------------------------------------------------------------
    def tick(self):
        self._migration_phase()
        self.market_worker_ticks += sum(
            1 for a in self.market.workers if self.market.role.get(a) == "worker")
        self._mobility_phase()
        for je in self.jur.values():
            je.tick()
        snap = {}
        for name, je in self.jur.items():
            m = je.metrics()
            snap[name] = {**m, "population": len(je.agents), "owners": len(je.owners)}
        self.history.append(snap)
        self.tick_no += 1
        return snap

    def run(self, ticks):
        for _ in range(ticks):
            self.tick()

    # ---- world-level flow conservation (rate=1) ---------------------------
    def check_flow(self):
        total = 0.0
        for je in self.jur.values():
            total += sum(je._bal(a) for a in je.agents)
            total += self.ledger.balance(je.currency, je.pool)
            total += self.ledger.balance(je.currency, je.public)
            total += self.ledger.balance(je.currency, je.capital)
        expected = sum(je.produced + je.granted - je.consumed
                       + je.migrated_in - je.migrated_out
                       for je in self.jur.values())
        return abs(total - expected) <= 1e-6 * max(1.0, abs(expected))

    def population(self, jur_name):
        return [s[jur_name]["population"] for s in self.history if jur_name in s]


# --- scripted decision policies (validate mechanics; LLM agents in inc 4) ---
class Stayer:
    def wants_migration(self, obs):
        return None


class RationalFloorSeeker:
    """Moves to wherever the guaranteed floor is highest — a cold, odds-blind-to-
    upside rational agent. It should flee technofeudalism (subsistence/0) for the
    commons (a real floor)."""

    def wants_migration(self, obs):
        best, best_floor = obs["you"]["jurisdiction"], None
        here = obs["economies"][obs["you"]["jurisdiction"]]["min_wealth"]
        for name, e in obs["economies"].items():
            floor = e["min_wealth"]
            if best_floor is None:
                best_floor = here
            if floor > best_floor + 1e-9:
                best, best_floor = name, floor
        return best if best != obs["you"]["jurisdiction"] else None


class Dreamer:
    """Chases ownership: always heads for (and stays in) technofeudalism, ignoring
    the odds — a scripted stand-in for the American-Dream disposition."""

    def __init__(self, market_name="market"):
        self.market_name = market_name

    def wants_migration(self, obs):
        if obs["you"]["jurisdiction"] != self.market_name:
            return self.market_name
        return None
