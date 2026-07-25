"""The world: tick loop, per-economy marketplace, migration, instrumentation.

Tick order:
  0. migration    (agents may elect to move economies; frozen 1:1 exit rail)
  1. issuance     (sovereignty.pre_trade)   -- money in
  2. marketplace  (per sovereignty)         -- goods <-> currency spot trades
  3. consume      (per agent)               -- utility; leftover goods perish
  4. demurrage + dividend (sovereignty.post_trade)  -- redistribution
  5. record metrics + population per economy

Stage 1 adds agent mobility. Migration converts the mover's whole balance at a
**frozen, rent-free 1:1 rail** (both economies price goods at `self.price`, so
one CC and one MC have equal purchasing power ⇒ the neutral rate is 1:1) and is
recorded in `self.migrations`. Commons membership over time is the retention
signal — the loss the whole project optimizes. The world stays deterministic
given the seed except for whatever randomness a policy itself introduces; the
scripted Stage-0 policies introduce none, so Stage-0 results are unchanged.
"""
from __future__ import annotations
from collections import defaultdict
from statistics import mean

from .contracts import SpotTrade
from .ledger import Ledger
from .observation import build_observation
from .sovereignty import CommonsSovereignty


def gini(xs) -> float:
    xs = sorted(x for x in xs)
    n = len(xs)
    if n == 0:
        return 0.0
    s = sum(xs)
    if s <= 0:
        return 0.0
    cum = sum(i * x for i, x in enumerate(xs, start=1))
    return (2 * cum) / (n * s) - (n + 1) / n


class World:
    def __init__(self, ledger, sovereignties, members, goods_process, rng,
                 price: float = 1.0, max_workers: int = 1):
        self.ledger: Ledger = ledger
        self.sovereignties = sovereignties           # list[Sovereignty]
        self.members = members                       # {sov_name: [Agent, ...]}
        self.goods = goods_process
        self.rng = rng
        self.price = price
        self.max_workers = max_workers               # >1 decides agents concurrently
        self.history: list[dict] = []
        self.cum_util = defaultdict(float)           # {sov_name: total utility}
        self.cum_util_agent = defaultdict(float)     # {agent_id: total utility}
        self.migrations: list[dict] = []             # every move, in order
        self.last_utils: dict[str, float] = {}       # agent_id -> last tick utility
        self.tick_no = 0

    # ---- lookups -----------------------------------------------------------
    def _all_agents(self):
        return [a for sov in self.sovereignties for a in self.members[sov.name]]

    def _sov(self, name):
        for sov in self.sovereignties:
            if sov.name == name:
                return sov
        raise KeyError(name)

    def _names(self):
        return {sov.name for sov in self.sovereignties}

    # ---- migration ---------------------------------------------------------
    def _migration_phase(self):
        """Agents decide from last tick's observed state; decisions are collected
        then applied in a fixed order, so no mover sees a half-migrated world and
        the outcome is identical whether decisions run serially or concurrently
        (max_workers>1 only overlaps the LLM calls — an I/O win, not a semantic
        change)."""
        if self.tick_no == 0:
            return  # nothing observed yet
        names = self._names()
        candidates = [a for sov in self.sovereignties
                      for a in list(self.members[sov.name])
                      if getattr(a.policy, "wants_migration", None) is not None]
        if not candidates:
            return
        obs = [build_observation(self, a) for a in candidates]   # all pre-migration
        if self.max_workers > 1 and len(candidates) > 1:
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(max_workers=self.max_workers) as ex:
                targets = list(ex.map(
                    lambda pair: pair[0].policy.wants_migration(pair[1]),
                    list(zip(candidates, obs))))
        else:
            targets = [a.policy.wants_migration(o)
                       for a, o in zip(candidates, obs)]
        for a, target in zip(candidates, targets):
            if target and target != a.sovereignty and target in names:
                self._migrate(a, target)

    def _migrate(self, agent, target_name):
        src, dst = self._sov(agent.sovereignty), self._sov(target_name)
        rate = 1.0  # commons_price / market_price; both == self.price ⇒ rent-free 1:1
        amt = self.ledger.balance(src.currency, agent.id)
        received = amt * rate
        if amt > 0:
            self.ledger.burn(src.currency, agent.id, amt)
            self.ledger.mint(dst.currency, agent.id, received)
        src.members.discard(agent.id)
        dst.members.add(agent.id)
        self.members[src.name].remove(agent)
        self.members[dst.name].append(agent)
        agent.sovereignty = dst.name
        agent.currency = dst.currency
        self.migrations.append({
            "tick": self.tick_no, "agent": agent.id,
            "from": src.name, "to": dst.name,
            "converted": amt, "received": received,
        })

    # ---- market + consumption ---------------------------------------------
    def _run_market(self, sov, assignments) -> float:
        led, price = self.ledger, self.price
        members = self.members[sov.name]
        sells = defaultdict(list)   # good -> [ [agent, qty], ... ]
        buys = defaultdict(list)    # good -> [ [agent, want, budget], ... ]

        for a in members:
            prod, need, endow, need_amt = assignments[a.id]
            led.mint(prod, a.id, endow)                # production
            o = a.policy.orders(a, prod, need, endow, need_amt, led, sov.currency)
            if o.sell_qty > 0:
                sells[prod].append([a, o.sell_qty])
            if o.buy_want > 0:
                buys[need].append([a, o.buy_want, o.buy_budget])

        traded_value = 0.0
        for good in self.goods.goods:
            s, b = sells.get(good, []), buys.get(good, [])
            self.rng.shuffle(s)
            self.rng.shuffle(b)
            si = bi = 0
            while si < len(s) and bi < len(b):
                seller, s_avail = s[si]
                buyer, b_want, b_budget = b[bi]
                qty = min(s_avail, b_want, b_budget / price,
                          led.balance(good, seller.id),
                          led.balance(sov.currency, buyer.id) / price)
                if qty <= 1e-9:
                    if s[si][1] <= 1e-9:
                        si += 1
                    else:
                        bi += 1
                    continue
                SpotTrade(seller.id, buyer.id, good, qty,
                          sov.currency, price).settle(led)
                traded_value += qty * price
                s[si][1] -= qty
                b[bi][1] -= qty
                b[bi][2] -= qty * price
                if s[si][1] <= 1e-9:
                    si += 1
                if b[bi][1] <= 1e-9:
                    bi += 1
        return traded_value

    def _consume_and_perish(self, assignments) -> dict:
        led = self.ledger
        utils = {}
        for a in self._all_agents():
            _, need, _, need_amt = assignments[a.id]
            consumed = min(need_amt, led.balance(need, a.id))
            led.burn(need, a.id, consumed)
            utils[a.id] = consumed
            for g in self.goods.goods:                 # goods are non-storable
                bal = led.balance(g, a.id)
                if bal > 0:
                    led.burn(g, a.id, bal)
        return utils

    # ---- tick --------------------------------------------------------------
    def tick(self) -> dict:
        self._migration_phase()

        ids = [a.id for a in self._all_agents()]
        assignments = self.goods.assign(ids, self.rng)

        for sov in self.sovereignties:
            sov.pre_trade(self.ledger)

        traded = {sov.name: self._run_market(sov, assignments)
                  for sov in self.sovereignties}

        utils = self._consume_and_perish(assignments)

        for sov in self.sovereignties:
            sov.post_trade(self.ledger)

        snapshot = {}
        for sov in self.sovereignties:
            members = self.members[sov.name]
            bals = [self.ledger.balance(sov.currency, a.id) for a in members]
            util = sum(utils[a.id] for a in members)
            self.cum_util[sov.name] += util
            pool = 0.0
            if isinstance(sov, CommonsSovereignty):
                pool = self.ledger.balance(sov.currency, sov.pool_account)
            supply = sum(bals) + pool
            n = len(members)
            snapshot[sov.name] = {
                "population": n,
                "currency_supply": supply,
                "velocity": traded[sov.name] / supply if supply > 0 else 0.0,
                "gini": gini(bals),
                "avg_balance": mean(bals) if bals else 0.0,
                "utility": util,
                "need_satisfaction": util / (n * self.goods.need) if n else 0.0,
                "pool": pool,
                "conserved": self.ledger.check_conservation(sov.currency),
            }
        self.last_utils = utils
        for aid, u in utils.items():
            self.cum_util_agent[aid] += u
        self.history.append(snapshot)
        self.tick_no += 1
        return snapshot

    def run(self, ticks: int) -> None:
        for _ in range(ticks):
            self.tick()

    # ---- retention ---------------------------------------------------------
    def population(self, sov_name) -> list:
        """Population of an economy over time — the retention signal for commons."""
        return [s[sov_name]["population"] for s in self.history if sov_name in s]
