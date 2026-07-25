"""Stage 2 — the faithful, parameterized economy.

Layers, all true-to-form, all swept by magnitude, all sign-locked by invariant
(validate = the Goodhart guard):

  income/ownership : commons one-share-one-vote (basic + bonus, dividend, PerCap)
                     vs technofeudal owner-extraction + subsistence wages.
  rent (zoning)    : ALL public revenue -> pool -> paid to the beneficiary class
                     (every citizen in the commons = dividend; owners in
                     technofeudalism = rentier income). Slot scarcity prices rent.
  public goods+tax : society has costs (water/roads). They are funded by tax, and
                     the BASE differs — commons taxes gross REVENUE (robust),
                     technofeudalism taxes PROFIT (gameable: owners shelter value
                     in rent, so profit under-collects). Underfunded public goods
                     degrade infrastructure -> productivity falls. This asymmetry
                     is structural; whether technofeudalism actually underfunds
                     EMERGES from the parameters, it is not asserted.

Flow economy: labour mints firm revenue (scaled by infrastructure quality);
subsistence + public-goods spend burn; wealth = accumulated net income.
"""
from __future__ import annotations
import random
from dataclasses import dataclass
from statistics import mean

from .ledger import Ledger
from .world import gini


def _clamp(x, lo, hi):
    return max(lo, min(hi, x))


@dataclass
class EconomyConfig:
    name: str
    kind: str                      # "commons" | "technofeudal" — the invariant
    productivity: float = 10.0     # base firm revenue per labourer per tick
    subsistence: float = 6.0       # consumption burned per agent per tick
    owner_take: float = 0.0        # AXIS: revenue fraction captured by owners
    basic_frac: float = 0.5        # commons: equal-basic share of firm net (rest = bonus)
    dividend_rate: float = 0.0     # AXIS: revenue fraction -> pool -> equal citizen dividend
    percap: float = 0.0            # AXIS: one-time capital grant per agent at entry
    demurrage: float = 0.0         # AXIS: per-tick decay on holdings -> pool
    n_owners: int = 0              # AXIS: initial owner count (technofeudal)
    mobility_rate: float = 0.0     # AXIS (technofeudal): per-tick worker->owner chance
    base_rent: float = 0.0         # AXIS: rent per unit per tick
    residential_slots: int = 100000  # AXIS (zoning): housing capacity
    commercial_slots: int = 100000   # AXIS (zoning): commercial capacity
    tax_rate: float = 0.0          # AXIS: tax rate (base blended by tax_base_revenue_frac)
    public_goods_cost: float = 0.0  # AXIS: per-capita societal cost (water/roads)
    # --- institutional-space axes (charter generalization). These dissolve the
    # last two binaries that a discrete `kind` used to imply, turning them into
    # continuous knobs so hybrid charters are expressible instead of blocked:
    #   tax_base_revenue_frac : HOW society taxes. 1 = robust gross-REVENUE base
    #       (collected off the top, as in the commons); 0 = gameable PROFIT base
    #       (value sheltered in rent escapes, as in technofeudalism); between = a
    #       hybrid. The differential-taxation finding lives here as the two poles.
    #   rent_to_owners_frac   : WHO owns the rent/pool stream. 0 = social dividend
    #       to ALL citizens (commons); 1 = rentier income to OWNERS (technofeudal);
    #       between = capital takes a cut and the rest is socialized.
    # At the two named presets these reproduce each pole exactly; a kind="mixed"
    # charter may set them anywhere. Extraction (owner_take) and equality
    # (basic_frac) are already axes — a "commons with owners paying a dividend"
    # was always expressible in parameters; it was only the purity guard in
    # validate() that blocked it. kind="mixed" lifts that guard (bounds only).
    tax_base_revenue_frac: float = 1.0
    rent_to_owners_frac: float = 0.0
    # power layer (INC-1): the raisable EXIT WALL — fraction of a leaver's wealth forfeited on
    # migrating OUT of this charter. 0 = frictionless (the Stage-2 default). Enforced by the
    # ecology's _migrate (the economy itself has no migration); a capturable institution axis.
    exit_toll: float = 0.0
    # --- entropy's cut: a productive capital stock that DECAYS and must be
    # reinvested to sustain output. This is what turns an unbounded value pump
    # into a real dissipative economy with equilibria and collapse. All default
    # 0 => the frictionless legacy behavior, so existing tests are unaffected.
    capital0: float = 0.0          # initial capital stock
    depreciation: float = 0.0      # AXIS: fraction of capital lost per tick (entropy)
    reinvest_rate: float = 0.0     # AXIS: fraction of revenue plowed back into capital
    capital_per_worker: float = 0.0  # capital needed per labourer for full output (0 = no cap)
    # --- power layer (INC-0): founding-from-nothing needs infra/tech as DATA (they were
    # hardcoded to 1.0 in __init__), and capacity_floor sets whether a propertyless charter
    # can bootstrap at all. All default to the byte-identical legacy behavior (infra/tech
    # start at 1.0; capacity is purely capital-gated). A FOUNDED charter is created at
    # infra0=0.2 (no built infrastructure), tech0=1.0 (no accumulated innovation), capital0=0.
    infra0: float = 1.0            # initial infrastructure quality in [0.2, 1]
    tech0: float = 1.0             # initial economy-wide tech multiplier (>= 1)
    capacity_floor: float = 0.0    # min output capacity at zero capital, in [0,1]. 0 => K=0 is
    #                                an absorbing state (pure capital-gated, most technofeudal);
    #                                >0 => a labour-productive economy the propertyless can bootstrap.
    # power layer (INC-3): endogenous NEGATIVE feedback + role fluidity. Both default 0 (off).
    immiseration_k: float = 0.0    # below-subsistence => productivity factor decays by this rate
    #                                (recovers when comfortable). Over-extraction hollows out the
    #                                base it feeds on, so the capture loop can reverse WITHOUT a
    #                                rupture. ownership_mobility lives on the ecology (role changes).
    ownership_mobility: float = 0.0  # per-tick chance a rich worker buys into ownership / an
    #                                idle-poor owner abdicates (ecology-enforced; here as DATA)
    # --- innovation: risky R&D bets that occasionally yield a productivity
    # STEP-FUNCTION. The capitalist jackpot (private capture drives the bet) vs
    # the commons's answer (collective funding + diffusion + a floor that lets
    # anyone afford to gamble). The debate emerges from these axes.
    rd_cost: float = 0.0           # cost of one R&D attempt (at-risk, burned)
    rd_success_prob: float = 0.0   # AXIS: probability an attempt yields an innovation
    innovation_boost: float = 0.0  # AXIS: productivity step (tech multiplier increment) on success
    tech_obsolescence: float = 0.0  # AXIS: tech decay/tick — the sink that makes tech equilibrate
    rd_bet_propensity: float = 0.0  # AXIS: base rate at which an affluent agent attempts private R&D
    rd_public_fraction: float = 0.0  # AXIS: fraction of the public budget spent on collective R&D
    # NOTE: there is deliberately no "innovation_capture" channel. All innovation
    # raises the SAME economy-wide tech; who captures its fruits is decided by the
    # existing ownership/distribution rules (owner extraction vs sharing), not by a
    # separate — and previously rigged — mechanism.

    def validate(self):
        # axis bounds — keep every swept magnitude in a valid range so a sweep
        # cannot mint negative wealth, crash mid-tick, or divide by zero.
        for name, lo, hi in (("owner_take", 0.0, 1.0), ("basic_frac", 0.0, 1.0),
                             ("dividend_rate", 0.0, 1.0), ("demurrage", 0.0, 1.0),
                             ("tax_rate", 0.0, 1.0), ("mobility_rate", 0.0, 1.0),
                             ("rd_success_prob", 0.0, 1.0), ("innovation_boost", 0.0, 1.0),
                             ("tech_obsolescence", 0.0, 1.0), ("rd_bet_propensity", 0.0, 1.0),
                             ("rd_public_fraction", 0.0, 1.0),
                             ("tax_base_revenue_frac", 0.0, 1.0),
                             ("rent_to_owners_frac", 0.0, 1.0),
                             ("exit_toll", 0.0, 1.0),
                             ("capacity_floor", 0.0, 1.0),
                             ("immiseration_k", 0.0, 1.0),
                             ("ownership_mobility", 0.0, 1.0)):
            v = getattr(self, name)
            if not (lo <= v <= hi):
                raise ValueError(f"{name} must be in [{lo}, {hi}], got {v}")
        if not (0.2 <= self.infra0 <= 1.0):
            raise ValueError(f"infra0 must be in [0.2, 1.0], got {self.infra0}")
        if self.tech0 < 1.0:
            raise ValueError(f"tech0 must be >= 1.0, got {self.tech0}")
        if self.productivity <= 0:
            raise ValueError("productivity must be > 0")
        for name in ("subsistence", "percap", "base_rent", "public_goods_cost",
                     "rd_cost", "capital0", "depreciation", "reinvest_rate",
                     "capital_per_worker"):
            if getattr(self, name) < 0:
                raise ValueError(f"{name} must be >= 0")
        if self.residential_slots < 1 or self.commercial_slots < 1:
            raise ValueError("residential_slots and commercial_slots must be >= 1")
        if self.n_owners < 0:
            raise ValueError("n_owners must be >= 0")
        # structural invariants (the Goodhart guard) — the SIGN of each economy
        if self.kind == "commons":
            if self.owner_take != 0 or self.n_owners != 0 or self.mobility_rate != 0:
                raise ValueError("commons has no owners, extraction, or worker→owner ladder")
            if self.dividend_rate <= 0 and self.percap <= 0:
                raise ValueError("commons must provide a floor (dividend and/or PerCap)")
        elif self.kind == "technofeudal":
            if not (0 < self.owner_take <= 1) or self.n_owners < 1:
                raise ValueError("technofeudal must extract to >=1 owner (0 < owner_take <= 1)")
            if self.dividend_rate != 0 or self.percap != 0:
                raise ValueError("technofeudal has no social dividend or PerCap")
        elif self.kind == "mixed":
            # a point in the continuous institutional space — bounds only, NO
            # purity guard (that is the whole point of generalization; hybrids
            # like extraction + dividend are legal here). One coherence rule:
            # extraction must have an owner to receive it.
            if self.owner_take > 0 and self.n_owners < 1:
                raise ValueError("mixed with owner_take>0 needs at least one owner")
        else:
            raise ValueError(f"unknown kind {self.kind!r}")

    @classmethod
    def commons(cls, **kw):
        d = dict(name="commons", kind="commons", owner_take=0.0, basic_frac=0.5,
                 dividend_rate=0.05, percap=50.0, demurrage=0.05, n_owners=0,
                 mobility_rate=0.0, base_rent=4.0,
                 residential_slots=100000, commercial_slots=100000,
                 tax_rate=0.2, public_goods_cost=1.5,
                 tax_base_revenue_frac=1.0, rent_to_owners_frac=0.0)   # robust tax, social dividend
        d.update(kw)
        return cls(**d)

    @classmethod
    def technofeudal(cls, **kw):
        d = dict(name="market", kind="technofeudal", owner_take=0.5, basic_frac=0.0,
                 dividend_rate=0.0, percap=0.0, demurrage=0.0, n_owners=2,
                 mobility_rate=0.02, base_rent=4.0,
                 residential_slots=8, commercial_slots=8,
                 tax_rate=0.2, public_goods_cost=1.5,
                 tax_base_revenue_frac=0.0, rent_to_owners_frac=1.0)   # profit tax, rentier income
        d.update(kw)
        return cls(**d)

    @classmethod
    def mixed(cls, **kw):
        # a canonical hybrid — "social democracy": private owners extract a modest
        # cut, YET it funds a large state the technofeudal way cannot: a HIGHER,
        # fully-robust gross-revenue tax (0.3, no profit-shelter) keeps public
        # goods funded even with a non-producing owner class, most of the rent
        # stream is socialized as a dividend, and a floor (dividend + PerCap) keeps
        # anyone from destitution. The result is INTERMEDIATE — inequality between
        # the poles with a real floor — legal only because kind="mixed" lifts the
        # purity guard. (A weakly-taxed hybrid instead spirals like technofeudalism:
        # fewer producers than the commons cannot fund 1.5/head at tax 0.2.)
        d = dict(name="mixed", kind="mixed", owner_take=0.2, basic_frac=0.5,
                 dividend_rate=0.1, percap=25.0, demurrage=0.0, n_owners=2,
                 mobility_rate=0.02, base_rent=4.0,
                 residential_slots=100000, commercial_slots=100000,
                 tax_rate=0.3, public_goods_cost=1.5,
                 tax_base_revenue_frac=1.0, rent_to_owners_frac=0.1)
        d.update(kw)
        return cls(**d)


class IntegratedEconomy:
    def __init__(self, config: EconomyConfig, ledger: Ledger, currency: str,
                 agent_ids=None, factors=None, rng=None):
        config.validate()
        self.cfg = config
        self.ledger = ledger
        self.currency = currency
        self.rng = rng if rng is not None else random.Random(0)
        self.pool = f"@pool:{config.name}"
        self.public = f"@public:{config.name}"
        self.capital = f"@capital:{config.name}"
        # persistent per-agent productivity factor (heterogeneity); mean ~1.0.
        # Homogeneous (all 1.0) unless a factors dict is supplied by the world.
        self.factors = factors if factors is not None else {}
        self.role: dict[str, str] = {}
        self.infra = config.infra0     # infrastructure quality in [0.2, 1] (productivity mult)
        self.tech = config.tech0       # economy-wide tech multiplier, raised by diffused innovation
        self.innovations = 0           # count of successful R&D step-functions
        self.produced = 0.0
        self.consumed = 0.0
        self.granted = 0.0
        self.migrated_in = 0.0
        self.migrated_out = 0.0
        self.income: dict[str, float] = {}   # net per-tick income by role (flow signal)
        self._percap_ever = set()
        if config.capital0 > 0:
            ledger.mint(currency, self.capital, config.capital0)
            self.granted += config.capital0
        if agent_ids:
            for i, a in enumerate(agent_ids):
                role = "member" if config.kind == "commons" else (
                    "owner" if i < config.n_owners else "worker")
                self.add_agent(a, role)

    # ---- membership -------------------------------------------------------
    @property
    def agents(self):
        return list(self.role)

    @property
    def owners(self):
        return [a for a, r in self.role.items() if r == "owner"]

    @property
    def workers(self):
        return [a for a, r in self.role.items() if r != "owner"]

    def add_agent(self, aid, role):
        self.role[aid] = role
        if self.cfg.percap and aid not in self._percap_ever:
            self.ledger.mint(self.currency, aid, self.cfg.percap)
            self.granted += self.cfg.percap
            self._percap_ever.add(aid)

    def remove_agent(self, aid):
        self.role.pop(aid, None)

    def promote_to_owner(self, aid):
        if aid in self.role:
            self.role[aid] = "owner"

    def _factor(self, aid):
        return self.factors.get(aid, 1.0)

    def _apply_innovation(self):
        """A successful R&D bet is a productivity step — it raises the economy's
        tech multiplier. SYMMETRIC by design: private and collective innovation
        do the same thing. WHO captures the resulting extra output is decided by
        the ownership/distribution rules downstream (owners enclose it in a
        technofeudal firm; it's shared in a commons), not by a separate channel.
        A hard cap backstops the obsolescence sink against float overflow."""
        self.innovations += 1
        # ADDITIVE steps (not multiplicative): with the obsolescence sink this
        # always reaches a finite equilibrium tech = 1 + inflow/obsolescence and
        # can never diverge, whatever the innovation rate. The cap is a backstop.
        self.tech = min(self.tech + self.cfg.innovation_boost, 1e9)

    def _residual_claim(self, aid):
        """Fraction of an extra unit of firm output this agent would capture — the
        private incentive to fund risky R&D. Concentrated ownership → owners capture
        a large share (high incentive); workers capture little (they won't fund it);
        a commons spreads it equally (weak private incentive → the free-rider problem
        the collective channel exists to solve). The incentive EMERGES from the
        distribution rule (owner_take), not a separate dial — so it interpolates
        smoothly for hybrid charters too."""
        cfg = self.cfg
        if self.role.get(aid) == "owner" and self.owners:
            return cfg.owner_take / len(self.owners)
        n_labour = len([a for a in self.agents if self.role.get(a) != "owner"])
        # residual on the labour pool: (1 - owner_take) shared among non-owners
        return (1 - cfg.owner_take) / max(1, n_labour)

    # ---- tick -------------------------------------------------------------
    def _distribute_bonus(self, recipients, bonus):
        # bonus rewards contribution (a proxy for the Another Now peer-awarded
        # points) — so sharing is NOT perfectly equal; inequality emerges from
        # agent heterogeneity, compressed but not erased by the equal basic.
        total_f = sum(self._factor(a) for a in recipients)
        if recipients and bonus > 1e-12 and total_f > 0:
            for m in recipients:
                self.ledger.mint(self.currency, m, bonus * self._factor(m) / total_f)

    def tick(self):
        L, cur, cfg = self.ledger, self.currency, self.cfg
        ags = self.agents
        pre_bal = {a: self._bal(a) for a in ags}     # for the net-income flow signal
        # labour tracks ACTUAL owners (by role), not the cfg count — so ownership can EMERGE or
        # empty out via mobility (INC-3). Byte-identical when roles match cfg.n_owners at init.
        labour = self.workers if self.owners else ags

        # capital constrains output: too little capital per labourer throttles
        # production (capacity < 1). Capital that isn't maintained decays below.
        n_l = len(labour)
        K = L.balance(cur, self.capital)
        capacity = (cfg.capacity_floor
                    + (1.0 - cfg.capacity_floor) * min(1.0, K / (cfg.capital_per_worker * n_l))
                    if (cfg.capital_per_worker > 0 and n_l) else 1.0)
        eff_prod = cfg.productivity * self.infra * capacity * self.tech  # tech from innovation
        revenue = eff_prod * sum(self._factor(a) for a in labour)  # heterogeneous output
        self.produced += revenue

        # reinvestment plows part of revenue back into the capital stock
        reinvest = cfg.reinvest_rate * revenue
        if reinvest > 0:
            L.mint(cur, self.capital, reinvest)

        # TAX, robust base: the gross-REVENUE share is collected *off the top*
        # (before rent can shelter it). tax_base_revenue_frac sets how much of the
        # tax is levied here vs on PROFIT after extraction below (the gameable base
        # — value hidden in rent escapes it). frac=1 → pure commons robustness;
        # frac=0 → pure technofeudal gameability; between → a hybrid.
        revenue_tax = cfg.tax_rate * cfg.tax_base_revenue_frac * revenue
        if revenue_tax > 1e-12:
            L.mint(cur, self.public, revenue_tax)
        taxable = revenue - reinvest - revenue_tax

        # commercial rent + dividend slice -> pool
        commercial_rent = 0.0
        if cfg.base_rent and labour:
            scarcity = max(1.0, len(labour) / cfg.commercial_slots)
            commercial_rent = min(taxable, cfg.base_rent * len(labour) * scarcity)
        div_slice = cfg.dividend_rate * (taxable - commercial_rent)
        if commercial_rent > 0:
            L.mint(cur, self.pool, commercial_rent)
        if div_slice > 0:
            L.mint(cur, self.pool, div_slice)
        firm_net = taxable - commercial_rent - div_slice

        # UNIFIED distribution (charter generalization — one code path, no branch
        # on kind). firm_net splits into an owner-EXTRACTED portion and a LABOUR
        # portion; the labour portion splits into an equal 'basic' and a
        # contribution-weighted 'bonus'. owner_take (extraction) and basic_frac
        # (equality) are independent axes, so pure extraction (technofeudal), pure
        # sharing (commons), and every hybrid between are the SAME computation.
        owners = self.owners
        labour = [a for a in ags if self.role.get(a) != "owner"]
        owner_gross = cfg.owner_take * firm_net if owners else 0.0
        # profit tax hits the extracted portion; its weight is the gameable share
        # of the tax base (1 - revenue_frac). The robust revenue tax ran above.
        profit_tax = cfg.tax_rate * (1.0 - cfg.tax_base_revenue_frac) * owner_gross
        owner_net = owner_gross - profit_tax
        if profit_tax > 1e-12:
            L.mint(cur, self.public, profit_tax)
        if owners and owner_net > 1e-12:
            for o in owners:
                L.mint(cur, o, owner_net / len(owners))
        # labour pool: an equal basic + a contribution-weighted bonus. Wages/shares
        # carry skill dispersion, so within-labour inequality EMERGES rather than
        # everyone being pinned to an identical amount.
        labour_pool = firm_net - owner_gross
        basic = cfg.basic_frac * labour_pool
        if labour and basic > 1e-12:
            for m in labour:
                L.mint(cur, m, basic / len(labour))
        self._distribute_bonus(labour, labour_pool - basic)

        # residential rent + demurrage -> pool
        if cfg.base_rent and ags:
            scarcity = max(1.0, len(ags) / cfg.residential_slots)
            rent = cfg.base_rent * scarcity
            for a in ags:
                pay = min(rent, L.balance(cur, a))
                if pay > 0:
                    L.transfer(cur, a, self.pool, pay)
        if cfg.demurrage:
            for a in ags:
                d = L.balance(cur, a) * cfg.demurrage
                if d > 1e-12:
                    L.transfer(cur, a, self.pool, d)

        # collective R&D: the commons funds innovation from the public budget and
        # its gains DIFFUSE to all (no free-rider problem, but no private jackpot).
        if cfg.rd_public_fraction > 0 and cfg.rd_cost > 0:
            rd_budget = L.balance(cur, self.public) * cfg.rd_public_fraction
            # cap bets per tick — you can't run unlimited experiments, and it
            # decouples bet volume from the (growing) budget so tech can't run away.
            n_bets = min(int(rd_budget / cfg.rd_cost), 2 * len(ags) + 2)
            for _ in range(n_bets):
                L.burn(cur, self.public, cfg.rd_cost)
                self.consumed += cfg.rd_cost
                if self.rng.random() < cfg.rd_success_prob:
                    self._apply_innovation()

        # public goods: spend tax on infrastructure; surplus -> pool; degrade if short
        cost = cfg.public_goods_cost * len(ags)
        fund = L.balance(cur, self.public)
        spend = min(cost, fund)
        if spend > 0:
            L.burn(cur, self.public, spend)
            self.consumed += spend
        funded = (spend / cost) if cost > 1e-12 else 1.0
        surplus = L.balance(cur, self.public)
        if surplus > 1e-12:
            L.transfer(cur, self.public, self.pool, surplus)

        # pool payout: the rent/pool stream splits between OWNERS (rentier income)
        # and ALL citizens (social dividend) by rent_to_owners_frac. 0 = pure
        # dividend (commons), 1 = pure rentier (technofeudal), between = capital
        # takes a cut and the remainder is socialized.
        pool_bal = L.balance(cur, self.pool)
        if pool_bal > 1e-12:
            owner_cut = pool_bal * cfg.rent_to_owners_frac if owners else 0.0
            if owner_cut > 1e-12:
                share = owner_cut / len(owners)
                for o in owners[:-1]:
                    L.transfer(cur, self.pool, o, share)
                last = min(owner_cut - share * (len(owners) - 1),
                           L.balance(cur, self.pool))
                if last > 1e-12:
                    L.transfer(cur, self.pool, owners[-1], last)
            # citizens (all agents) take the remainder — the social dividend
            rem = L.balance(cur, self.pool)
            if rem > 1e-12 and ags:
                share = rem / len(ags)
                for a in ags[:-1]:
                    L.transfer(cur, self.pool, a, share)
                tail = L.balance(cur, self.pool)
                if tail > 0:
                    L.transfer(cur, self.pool, ags[-1], tail)

        # private R&D: an affluent agent gambles on the jackpot, and the incentive
        # to gamble scales with how much of the upside it can CAPTURE. Only agents
        # with a buffer above subsistence can afford the risk — which is why a
        # floor (dividend/PerCap) widens who gets to innovate.
        if cfg.rd_cost > 0 and cfg.rd_bet_propensity > 0:
            buffer = cfg.rd_cost + cfg.subsistence
            n = max(1, len(ags))
            for a in ags:
                if L.balance(cur, a) < buffer:
                    continue
                # incentive EMERGES from the agent's residual claim on output
                bet_p = min(1.0, cfg.rd_bet_propensity * self._residual_claim(a) * n)
                if self.rng.random() < bet_p:
                    L.burn(cur, a, cfg.rd_cost)
                    self.consumed += cfg.rd_cost
                    if self.rng.random() < cfg.rd_success_prob:
                        self._apply_innovation()

        # subsistence consumption (+ immiseration: sustained deprivation decays productivity —
        # the endogenous brake that lets over-extraction hollow out its own base, INC-3)
        for a in ags:
            bal = L.balance(cur, a)
            c = min(cfg.subsistence, bal)
            if c > 0:
                L.burn(cur, a, c)
                self.consumed += c
            if cfg.immiseration_k:
                f = self.factors.get(a, 1.0)
                if bal < cfg.subsistence:                      # couldn't fully feed -> decay
                    self.factors[a] = max(0.1, f * (1.0 - cfg.immiseration_k))
                elif bal > 2 * cfg.subsistence and f < 1.0:    # comfortable -> partial recovery
                    self.factors[a] = min(1.0, f + 0.5 * cfg.immiseration_k * (1.0 - f))

        # entropy: capital depreciates — a real value sink. At steady state
        # reinvestment == depreciation and output plateaus; a system that
        # under-reinvests watches its capital, and its production, decay.
        if cfg.depreciation:
            dep = cfg.depreciation * L.balance(cur, self.capital)
            if dep > 1e-12:
                L.burn(cur, self.capital, dep)
                self.consumed += dep

        # net per-tick income by role — the forward-looking earning signal a
        # migrant actually cares about (not others' accumulated wealth, which is
        # contaminated by the PerCap head-start and history).
        by_role = {}
        for a in ags:
            by_role.setdefault(self.role.get(a), []).append(self._bal(a) - pre_bal[a])
        self.income = {r: sum(v) / len(v) for r, v in by_role.items() if v}

        # infrastructure updates (lagged: applies to next tick's productivity)
        self.infra = _clamp(0.5 * self.infra + 0.5 * funded, 0.2, 1.0)

        # tech obsolescence — the sink that makes tech EQUILIBRATE (innovation
        # inflow vs decay) instead of compounding to infinity. Mirrors capital
        # depreciation: at steady state, new innovation just offsets obsolescence.
        if cfg.tech_obsolescence:
            self.tech = 1.0 + (self.tech - 1.0) * (1.0 - cfg.tech_obsolescence)

    def run(self, ticks):
        for _ in range(ticks):
            self.tick()

    # ---- instrumentation --------------------------------------------------
    def _bal(self, a):
        return self.ledger.balance(self.currency, a)

    def metrics(self):
        w = [self._bal(a) for a in self.agents]
        ow = [self._bal(a) for a in self.owners]
        wk = [self._bal(a) for a in self.workers]
        mem_inc = self.income.get("member")
        wk_inc = self.income.get("worker")
        labour_inc = mem_inc if mem_inc is not None else (wk_inc or 0.0)
        return {
            "gini": round(gini(w), 3),
            "mean_wealth": round(mean(w), 2) if w else 0.0,
            "min_wealth": round(min(w), 2) if w else 0.0,
            "owner_mean": round(mean(ow), 2) if ow else 0.0,
            "worker_mean": round(mean(wk), 2) if wk else 0.0,
            "infra": round(self.infra, 3),
            "income_labour": round(labour_inc, 2),          # net /tick for a worker/member
            "income_owner": round(self.income.get("owner", 0.0), 2),
            "capital": round(self.ledger.balance(self.currency, self.capital), 1),
            "tech": round(self.tech, 3), "innovations": self.innovations,
        }

    def check_flow(self):
        total = (sum(self._bal(a) for a in self.agents)
                 + self.ledger.balance(self.currency, self.pool)
                 + self.ledger.balance(self.currency, self.public)
                 + self.ledger.balance(self.currency, self.capital))
        expected = (self.produced + self.granted - self.consumed
                    + self.migrated_in - self.migrated_out)
        return abs(total - expected) <= 1e-6 * max(1.0, abs(expected))
