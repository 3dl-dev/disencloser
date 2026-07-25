"""Stage 2 increment 6 — institutional EVOLUTION.

A POPULATION of charters (not two hardcoded poles). Each charter is a POINT in the
continuous institution-space from the Stage-2 generalization; free agents migrate among
ALL of them; retention is fitness. Charters agents desert are culled, charters agents
choose spawn variants (mechanical mutation + a designer-agent channel). Over generations
the surviving charters trace an ATTRACTOR in axis space — settling on a pure pole
(re-enacting an encoded framework) or on a hybrid neither pole encoded (novel emergence).
The attractor map is the intended output.

FAITHFULNESS GUARDS (this project's whole value is not smuggling the answer):
  1. Label-free observation. Agents and designers see OPAQUE charter ids (c0, c1, ...) and
     NUMERIC parameters + realized outcomes — never "commons"/"market"/"technofeudal" or a
     `kind`. A label would inject the very preference we are trying to measure.
  2. Fixed substrate. ONLY the institution/distribution axes vary between charters; the
     economic substrate (productivity, subsistence, rent, public-goods cost) is IDENTICAL
     for all. Otherwise a charter could "win" by being secretly more productive — the
     smuggled-premise artifact from the Stage-2 history. Charters compete purely on how
     they DISTRIBUTE a common product.
  3. Dead-charter guard. `world.gini` returns 0.0 for a collapsed (sum<=0) economy, scoring
     a corpse identically to perfect equality (the Stage-2 metric defect). `gini_or_none`
     returns None so a dead charter is EXCLUDED from inequality ranking, never mistaken for
     the "most equal". Fitness is population (robust to this), so selection is unaffected.

Offline-first: this module runs entirely on scripted policies + a deterministic stub
designer (zero inference cost) to validate the mechanics. The Forge-backed
`LLMCharterDesigner` drops into the same interface for the paid phase.
"""
from __future__ import annotations

import json
import random
from dataclasses import replace

from .integrated import EconomyConfig, IntegratedEconomy
from .ledger import Ledger
from .world import gini

# The economic SUBSTRATE — identical for every charter. Innovation/capital/demurrage off
# (as in the Stage-2 finding config); solvent defaults (subsistence 6, tax_rate lives on an
# axis). base_rent socialized unless a charter routes it to owners via rent_to_owners_frac.
SUBSTRATE = dict(
    productivity=10.0, subsistence=6.0, base_rent=4.0,
    residential_slots=100000, commercial_slots=100000,
    public_goods_cost=1.0, demurrage=0.0, mobility_rate=0.0,
    capital0=0.0, depreciation=0.0, reinvest_rate=0.0, capital_per_worker=0.0,
    rd_cost=0.0, rd_success_prob=0.0, innovation_boost=0.0,
    tech_obsolescence=0.0, rd_bet_propensity=0.0, rd_public_fraction=0.0,
)

# POWER LAYER substrate (INC-0): the SAME shared physics with the dormant lock-in loops
# switched ON — a productive capital stock that depreciates + must be reinvested (capacity
# gate), and tech from R&D. capacity_floor=0 makes K=0 an ABSORBING state (pure capital-gated:
# a propertyless charter cannot bootstrap), swept upward to model labour-productive economies.
# capital0/infra0/tech0 here are the INCUMBENT (matured) defaults; a FOUNDED charter overrides
# them to 0 / 0.2 / 1.0 (founded-from-nothing, wired in INC-4). Still a SHARED substrate: every
# charter faces identical physics — the incumbent's only edge is that it got here first.
# KNOWN EDGE (lower-sev, documented not fixed): all charters draw R&D coin-flips from ONE shared
# self.rng in insertion order, so "identical physics" is not bit-exact across charters — the
# order a charter is added perturbs which rng draws land on it. The effect is confined to the
# stochastic R&D bet (a coin-flip), does NOT rig the capture direction or the distribution axes,
# and averages out across seeds; a per-charter rng would remove it but changes every fingerprint,
# so it is left in place and reported rather than silently "fixed".
POWER_SUBSTRATE = dict(SUBSTRATE)
POWER_SUBSTRATE.update(
    capital0=300.0, capital_per_worker=25.0, depreciation=0.04, reinvest_rate=0.15,
    rd_cost=1.0, rd_success_prob=0.3, innovation_boost=0.1, tech_obsolescence=0.05,
    rd_public_fraction=0.5,
    capacity_floor=0.0, infra0=1.0, tech0=1.0,
)

# The evolvable institution axes and their bounds — the dimensions a charter is a point in.
INSTITUTION_AXES = {
    "owner_take": (0.0, 1.0),              # extraction captured by owners
    "basic_frac": (0.0, 1.0),              # equal-basic share of the labour pool
    "dividend_rate": (0.0, 1.0),           # revenue slice -> equal social dividend
    "rent_to_owners_frac": (0.0, 1.0),     # 0 = rent socialized, 1 = rentier income
    "tax_base_revenue_frac": (0.0, 1.0),   # 1 = robust gross-revenue tax, 0 = gameable profit tax
    "tax_rate": (0.0, 0.6),                # kept inside the solvent window
    "percap": (0.0, 100.0),                # one-time entry grant (a floor)
    "exit_toll": (0.0, 1.0),               # power layer: the raisable exit wall (INC-1)
}
N_OWNERS_MAX = 4


def _clampp(v, lo, hi):
    return max(lo, min(hi, v))


def make_charter(cid, point, n_owners, substrate=SUBSTRATE):
    """Build a kind='mixed' charter (a point in institution-space) on the common substrate.
    Only institution axes come from `point`; the substrate is fixed. Coherence: extraction
    needs an owner to receive it; idle owners (owner_take==0, n_owners>0) are legal (they
    are the 'idle poor' case the V-shape mechanism turns on). `substrate` selects the physics
    (SUBSTRATE = frictionless Stage-2; POWER_SUBSTRATE = lock-in loops on)."""
    kw = dict(substrate)
    for k, (lo, hi) in INSTITUTION_AXES.items():
        kw[k] = _clampp(float(point.get(k, 0.0)), lo, hi)
    n_owners = int(n_owners)
    if kw["owner_take"] > 0:
        n_owners = max(1, n_owners)
    n_owners = max(0, min(n_owners, N_OWNERS_MAX))
    cfg = EconomyConfig(name=cid, kind="mixed", n_owners=n_owners, **kw)
    cfg.validate()
    return cfg


def point_of(cfg):
    """The institution-space coordinates of a charter (excludes the fixed substrate)."""
    p = {k: getattr(cfg, k) for k in INSTITUTION_AXES}
    p["n_owners"] = cfg.n_owners
    return p


def gini_or_none(bals):
    """Stage-2 metric-defect fix (analysis layer). world.gini returns 0.0 for a DEAD
    (sum<=0) economy, scoring a corpse identically to perfect equality. Return None so a
    dead charter is excluded from inequality ranking rather than mistaken for the most
    equal."""
    xs = list(bals)
    if len(xs) < 2 or sum(xs) <= 0:
        return None
    return round(gini(xs), 3)


# ---- scripted migration policies (offline, free; LLM agents drop in via .choose) --------
class Stayer:
    def choose(self, obs):
        return None


class _BestBy:
    """Move to the charter maximizing `key` among the live options; stay if already best.
    A charter the agent's current one is missing from `charters` (during rehoming) is
    treated as -inf, so any live option is an improvement.

    trap_foresight in [0,1] is how much the agent discounts a DESTINATION by its exit wall —
    a scripted proxy for 'nobody wants to enter a roach motel' (real forward-looking
    trap-avoidance emerges in the LLM phase). Entering a charter with exit_toll t costs the
    agent an attractiveness penalty trap_foresight*t*|value|; staying incurs none (you are
    already inside). Default 0 = wall-blind = the pre-power behavior."""
    key = "income_labour"

    def __init__(self, trap_foresight=0.0):
        self.trap_foresight = trap_foresight

    def _eff(self, cid, c, here):
        v = c[self.key]
        if v is None:
            return None
        if cid == here:
            return v                                   # staying: no entry-trap penalty
        return v - self.trap_foresight * c.get("exit_toll", 0.0) * abs(v)

    def choose(self, obs):
        cs = obs["charters"]
        here = obs["you"]["charter"]
        here_val = self._eff(here, cs[here], here) if here in cs else None
        best, best_val = here, (here_val if here_val is not None else float("-inf"))
        for cid, c in cs.items():
            e = self._eff(cid, c, here)
            if e is None:
                continue
            if e > best_val + 1e-9:
                best, best_val = cid, e
        return best if best != here else None


class IncomeSeeker(_BestBy):
    """Follows visible per-tick labour income — the forward-looking rational entrant."""
    key = "income_labour"


class FloorSeeker(_BestBy):
    """Cold, upside-blind: moves to wherever the guaranteed floor (min_wealth) is highest."""
    key = "min_wealth"


# ---- designer-agent channel -------------------------------------------------------------
class CharterDesigner:
    """Proposes a NEW charter (an axis point + n_owners) given the ecology state. The state
    is label-free: surviving charters as numeric points with their populations."""

    def propose(self, state, rng):
        raise NotImplementedError


class StubDesigner(CharterDesigner):
    """Free, deterministic, ideology-free designer: uniform crossover of the two fittest
    survivors in axis space — a genetic operator standing in for a reasoning designer. It
    exercises the designer CHANNEL offline; LLMCharterDesigner uses the same interface with
    real inference for the paid phase."""

    def propose(self, state, rng):
        pts = state["survivor_points"]
        if not pts:
            pts = [{k: 0.0 for k in INSTITUTION_AXES} | {"n_owners": 0}]
        a = pts[0]
        b = pts[1] if len(pts) > 1 else pts[0]
        point = {k: (a[k] if rng.random() < 0.5 else b[k]) for k in INSTITUTION_AXES}
        n_owners = a["n_owners"] if rng.random() < 0.5 else b["n_owners"]
        return point, int(n_owners)


class LLMCharterDesigner(CharterDesigner):
    """Forge-backed reasoning designer. Sees the ecology as label-free numeric parameters +
    how many people chose each charter, and proposes parameters for a new one. NEUTRAL by
    construction: it is never told which arrangement is 'good' — only the live retention
    numbers. Parse failures fall back to a crossover of the two fittest survivors, so the
    loop never stalls. Tested offline with StubClient; wired to ForgeClient live."""

    def __init__(self, client, max_tokens=200):
        self.client = client
        self.max_tokens = max_tokens
        self.invalid = 0
        self.decisions = 0
        self._fallback = StubDesigner()

    def _system(self):
        axes = ", ".join(f"{k} in [{lo},{hi}]" for k, (lo, hi) in INSTITUTION_AXES.items())
        return "\n".join([
            "You design economic institutions. Each institution is a set of numeric rules for",
            "how a shared economic product is distributed among the people who join it. People",
            "are free to move between institutions each period; you are shown how many chose",
            "each one. Propose the parameters of a NEW institution.",
            "",
            "Parameters and ranges:",
            f"  {axes}, n_owners integer in [0,{N_OWNERS_MAX}].",
            "Meaning (no institution is inherently better — decide from the numbers):",
            "  owner_take: share of firm output captured by a fixed owner class (needs n_owners>=1).",
            "  basic_frac: how much of the workers' share is split equally vs by contribution.",
            "  dividend_rate: share of output paid out equally to everyone.",
            "  rent_to_owners_frac: 0 routes rent to everyone equally, 1 routes it to owners.",
            "  tax_base_revenue_frac: 1 taxes gross revenue (hard to avoid), 0 taxes profit (avoidable).",
            "  tax_rate: fraction taxed to fund shared infrastructure.",
            "  percap: one-time grant each person receives on joining.",
            'Reply with EXACTLY ONE JSON object of those keys and nothing else.',
        ])

    def _user(self, state):
        lines = ["Currently-surviving institutions (parameters -> how many people chose it):"]
        for p, pop in zip(state["survivor_points"], state["survivor_pops"]):
            lines.append(f"  chosen_by={pop}: " + json.dumps({k: round(p[k], 3) for k in p}))
        lines.append("Propose one new institution as a single JSON object now:")
        return "\n".join(lines)

    def propose(self, state, rng):
        self.decisions += 1
        try:
            text, _u = self.client.complete(self._system(), self._user(state),
                                            max_tokens=self.max_tokens)
            obj = _extract_json_object(text)
            # tolerate a designer that omits some axes (real LLMs will, and new axes get added
            # over time) — a missing axis defaults to 0.0 rather than voiding the whole proposal.
            point = {k: _clampp(float(obj.get(k, 0.0)), lo, hi)
                     for k, (lo, hi) in INSTITUTION_AXES.items()}
            n_owners = int(obj.get("n_owners", 0))
            return point, n_owners
        except (ValueError, KeyError, TypeError):
            self.invalid += 1
            return self._fallback.propose(state, rng)


def _extract_json_object(text):
    i, j = text.find("{"), text.rfind("}")
    if i < 0 or j < 0 or j < i:
        raise ValueError("no JSON object")
    return json.loads(text[i:j + 1])


# ---- the ecology ------------------------------------------------------------------------
class CharterEcology:
    """N charters over one shared ledger; agents migrate among all of them; generations of
    selection (cull deserted) and variation (mutate survivors + designer proposals)."""

    def __init__(self, charters, rng, heterogeneity=0.0, conversion_rate=1.0,
                 toll_destination="capital", capture=None, sovereign=None, rupture=None):
        self.ledger = Ledger()
        self.rng = rng
        self.h = heterogeneity
        self.conversion_rate = conversion_rate
        # capture (INC-2): None or eta<=0 => OFF (byte-identical). A dict of:
        #   alpha (wealth->power exponent; 0=one-agent-one-vote), w0 (vote floor),
        #   eta (drift rate), horizon H (rollout ticks), grid (candidate count),
        #   every (ticks between capture rounds), drift_mode ('magnitude'|'sign'),
        #   ceilings ({axis: cap} sovereign ceilings, applied post-drift; INC-4).
        self.capture = capture
        self._in_rollout = False       # True inside a rollout clone => no nested capture
        # turn-one conditions (INC-4), all None/off by default (byte-identical):
        #   sovereign: {owner_take_cap, exit_toll_cap, redistribution_rate, alpha_cap} applied
        #     each tick (capture-proof levers). alpha_cap=0 => a one-agent-one-vote mandate.
        #   rupture: {magnitude, tick|prob, infra_hit} — ADDITIVE destruction of the incumbent's
        #     @capital (compresses the ratio; multiplicative could not) + infra knocked down.
        self.sovereign = sovereign
        self.rupture = rupture
        # where a forfeited exit toll goes (SWEPT rig knob — routing 100% to @capital maximizes
        # the wall->lock-in coupling by construction, so it must not be hardwired):
        #   "capital" -> src @capital (funds the incumbent's productive stock),
        #   "owners"  -> split among the src's owners (rentier windfall),
        #   "burned"  -> destroyed (pure deadweight, no lock-in coupling).
        assert toll_destination in ("capital", "owners", "burned")
        self.toll_destination = toll_destination
        self.agent_factor = {}
        self.econ = {}                 # cid -> IntegratedEconomy
        self.agent_jur = {}            # aid -> cid
        self.agent_policy = {}         # aid -> policy (has .choose(obs))
        self.tick_no = 0
        self.generation = 0
        self._cid_counter = 0
        self.migrations = []
        self.culls = []
        self.spawns = []
        self.gen_history = []
        # founding age (D3): a monotonic order stamp per charter so the true INCUMBENT is the OLDEST
        # charter, not the current max-@capital holder (a patron can capitalize a founded alternative
        # ABOVE the incumbent — targeting max-@capital would then attack the alternative it should aid).
        self.founded_order = {}
        self._founding_seq = 0
        for cfg in charters:
            self._add_charter(cfg)

    # ---- membership ----
    def _add_charter(self, cfg):
        e = IntegratedEconomy(cfg, self.ledger, cfg.name, factors=self.agent_factor,
                              rng=self.rng)
        self.econ[cfg.name] = e
        self.founded_order[cfg.name] = self._founding_seq   # older charters get a lower stamp
        self._founding_seq += 1
        n = int(cfg.name[1:]) if cfg.name[1:].isdigit() else 0
        self._cid_counter = max(self._cid_counter, n + 1)
        return e

    def _new_cid(self):
        cid = f"c{self._cid_counter}"
        self._cid_counter += 1
        return cid

    @property
    def charters(self):
        return list(self.econ)

    def place(self, aid, cid, role=None, policy=None):
        if aid not in self.agent_factor:
            h = self.h
            self.agent_factor[aid] = (1.0 + self.rng.uniform(-h, h)) if h > 0 else 1.0
        e = self.econ[cid]
        if role is None:
            role = "worker" if e.cfg.n_owners > 0 else "member"
        e.add_agent(aid, role)
        self.agent_jur[aid] = cid
        if policy is not None:
            self.agent_policy[aid] = policy

    def assign_owners(self, cid):
        """Fill a charter's owner slots from its current residents so `owner_take` actually
        BITES (with no owner, extraction is inert — `owner_gross=0`). Migrants always land
        propertyless, so owner slots are filled only at creation/founding; if owners later
        flee a charter where owning is worse than working (below the headcount share — the
        idle-poor regime), extraction goes inert dynamically. That is the V-shape mechanism
        acting, not a bug — so slots are NOT continuously refilled."""
        e = self.econ[cid]
        need = e.cfg.n_owners - len(e.owners)
        if need <= 0:
            return
        for aid in [a for a in sorted(e.agents) if e.role.get(a) != "owner"][:need]:
            e.promote_to_owner(aid)

    def assign_all_owners(self):
        for cid in self.charters:
            self.assign_owners(cid)

    def population(self, cid):
        return len(self.econ[cid].agents) if cid in self.econ else 0

    # ---- migration (asymmetric, faithful, generalized to N) ----
    def _collect_toll(self, se, aid, toll):
        """Remove EXACTLY `toll` from the leaver into the swept destination (conserving). Owners
        split uses last-gets-remainder so the total moved equals toll to the cent."""
        dest = self.toll_destination
        if dest == "owners" and se.owners:
            owners = se.owners
            share = toll / len(owners)
            moved = 0.0
            for o in owners[:-1]:
                self.ledger.transfer(se.currency, aid, o, share)
                moved += share
            self.ledger.transfer(se.currency, aid, owners[-1], toll - moved)
        elif dest == "burned":
            self.ledger.burn(se.currency, aid, toll)
            se.consumed += toll                        # tracked so check_flow stays true
        else:                                          # "capital" (or "owners" with no owners)
            self.ledger.transfer(se.currency, aid, se.capital, toll)

    def _migrate(self, aid, target, forced=False, capital_sink=0.0):
        src = self.agent_jur.get(aid)
        if src is None or target == src or target not in self.econ:
            return False
        se, de = self.econ[src], self.econ[target]
        amt = self.ledger.balance(se.currency, aid)
        toll = se.cfg.exit_toll * amt                  # the exit wall — forfeited on the way out
        if toll > 1e-12:
            self._collect_toll(se, aid, toll)
        remaining = self.ledger.balance(se.currency, aid)   # exactly amt - toll (transfers conserve)
        if remaining > 1e-12:                          # keep liquid wealth NET of the toll (converted)
            self.ledger.burn(se.currency, aid, remaining)
            got = remaining * self.conversion_rate
            self.ledger.mint(de.currency, aid, got)
            se.migrated_out += remaining               # NET of toll (the toll stayed inside src)
            de.migrated_in += got
            if capital_sink > 0:                       # founders capitalize the new polity (INC-4)
                self.ledger.transfer(de.currency, aid, de.capital, capital_sink * got)
        se.remove_agent(aid)                           # forfeit your position
        role = "worker" if de.cfg.n_owners > 0 else "member"   # land propertyless
        de.add_agent(aid, role)                        # entry grants percap
        self.agent_jur[aid] = target
        self.migrations.append({"tick": self.tick_no, "gen": self.generation, "agent": aid,
                                "from": src, "to": target, "forced": forced,
                                "converted": remaining, "toll": toll})
        return True

    # ---- observation (LABEL-FREE — the faithfulness crux) ----
    def observe(self, aid, allowed=None):
        here = self.agent_jur[aid]
        e_here = self.econ[here]
        charters = {}
        for cid, e in self.econ.items():
            if allowed is not None and cid not in allowed:
                continue
            m = e.metrics()
            charters[cid] = {
                "population": len(e.agents),
                "entry_role": "worker" if e.cfg.n_owners > 0 else "member",
                # institution levers (numeric, no labels):
                "extraction_rate": e.cfg.owner_take, "n_owners": e.cfg.n_owners,
                "equal_share_frac": e.cfg.basic_frac,
                "social_dividend_rate": e.cfg.dividend_rate,
                "rent_to_owners_frac": e.cfg.rent_to_owners_frac,
                "tax_robustness": e.cfg.tax_base_revenue_frac, "tax_rate": e.cfg.tax_rate,
                "entry_grant": e.cfg.percap, "exit_toll": e.cfg.exit_toll,
                # the ownership-access rate: a wealthy member's per-period chance of moving into the
                # owner group (the 'ownership lottery' lure). Numeric, label-free; precedented by the
                # Stage-2 world showing the worker->owner chance.
                "ownership_access": e.cfg.ownership_mobility,
                # realized outcomes (numeric):
                "mean_wealth": m["mean_wealth"], "min_wealth": m["min_wealth"],
                "income_labour": m["income_labour"], "income_owner": m["income_owner"],
                "infra": m["infra"],
                "gini": gini_or_none([e._bal(a) for a in e.agents]),
            }
        return {"tick": self.tick_no, "generation": self.generation,
                "you": {"id": aid, "charter": here, "role": e_here.role.get(aid),
                        "wealth": self.ledger.balance(e_here.currency, aid)},
                "charters": charters}

    # ---- tick ----
    def _migration_phase(self):
        if self.tick_no == 0:
            return
        movers = [a for a in list(self.agent_jur) if self.agent_policy.get(a) is not None]
        obs = {a: self.observe(a) for a in movers}     # all decide on pre-migration state
        for aid in movers:
            target = self.agent_policy[aid].choose(obs[aid])
            if target and target != self.agent_jur[aid] and target in self.econ:
                self._migrate(aid, target)

    def _mobility_step(self):
        """Wealth-driven role fluidity (INC-3). Per charter with ownership_mobility>0: an owner
        whose realized income is below the worker mean (the idle-poor / sub-headcount regime)
        ABDICATES to worker; the richest worker, if wealthier than the poorest owner (or if there
        is no owner yet), BUYS INTO ownership. Ownership can thus EMERGE from a fair start — but it
        only STICKS if capture raises owner_take enough that owning beats working (the coupling
        that makes endogenous concentration possible; default off => fixed roles).

        D1 FIX: every role flip is mirrored into cfg.n_owners (kept exactly == the live owner
        headcount). Before this, a promotion left cfg.n_owners at its fair-start value (0), so the
        capture rollout clone (see _clone_for_rollout) saw owner_take>0 on an ownerless charter and
        coerced owner_take->0 — the owner_take channel was DEAD-BY-CONSTRUCTION once ownership was
        endogenous, and any emergent concentration necessarily rode the rent axes instead. Syncing
        n_owners makes owner_take reachable so the capture direction field is the model's own."""
        for cid, e in self.econ.items():
            m = e.cfg.ownership_mobility
            if m <= 0:
                continue
            wmean = e.income.get("worker", e.income.get("member", 0.0))
            omean = e.income.get("owner", 0.0)
            if e.owners and omean < wmean:                     # owning pays worse -> abdicate
                for o in list(e.owners):
                    if self.rng.random() < m:
                        e.role[o] = "worker"
            workers = e.workers
            if workers:                                        # wealth buys ownership
                rich = max(workers, key=lambda a: self.ledger.balance(e.currency, a))
                ow = [self.ledger.balance(e.currency, o) for o in e.owners]
                if (not ow or self.ledger.balance(e.currency, rich) > min(ow)) \
                        and self.rng.random() < m:
                    e.role[rich] = "owner"
            e.cfg.n_owners = len(e.owners)                     # keep the config's owner count LIVE

    # ---- turn-one injectors (INC-4) ----
    def found_charter(self, point, n_owners, substrate, founders_from, n_founders=3,
                      founder_capital_frac=0.0, patron_endowment=0.0):
        """Found a charter FROM NOTHING (capital0=0, infra0=0.2, tech0=1) against the entrenched
        incumbents, capitalized only by the two swept turn-one sources: founder_capital_frac (a
        cut of each founding migrant's wealth sunk into @capital) and patron_endowment (an
        exogenous tracked mint — a sovereign/aligned billionaire underwriting the alternative)."""
        cid = self._new_cid()
        sub = dict(substrate)
        sub.update(capital0=0.0, infra0=0.2, tech0=1.0)
        cfg = make_charter(cid, point, n_owners, substrate=sub)
        e = self._add_charter(cfg)
        pool = sorted(founders_from, key=lambda c: self.population(c), reverse=True)
        moved = 0
        for src in pool:
            for aid in list(self.econ[src].agents):
                if moved >= n_founders:
                    break
                if self.population(src) <= 1:
                    break
                self._migrate(aid, cid, forced=True, capital_sink=founder_capital_frac)
                moved += 1
        if patron_endowment > 0:
            self.ledger.mint(cfg.name, e.capital, patron_endowment)   # exogenous, tracked
            e.granted += patron_endowment
        self.assign_owners(cid)
        return cid

    def _sovereign_step(self):
        """Exogenous, capture-proof levers applied every tick (INC-4): per-axis ceilings the
        wealth-weighted vote cannot exceed, and a top->bottom redistribution attacking
        concentration at its root. (alpha_cap is applied inside _capture_step.)"""
        s = self.sovereign
        for cid, e in self.econ.items():
            if s.get("owner_take_cap") is not None:
                e.cfg.owner_take = min(e.cfg.owner_take, s["owner_take_cap"])
            if s.get("exit_toll_cap") is not None:
                e.cfg.exit_toll = min(e.cfg.exit_toll, s["exit_toll_cap"])
            r = s.get("redistribution_rate", 0.0)
            if r > 0:
                self._redistribute(e, r)

    def _redistribute(self, e, r):
        """Conserving top->bottom transfer: each above-mean agent gives r*(wealth-mean) into a
        pot (parked transiently in @public, net-zero through it), redistributed equally to all."""
        ags = list(e.agents)
        if len(ags) < 2:
            return
        cur = e.currency
        bals = {a: self.ledger.balance(cur, a) for a in ags}
        mean = sum(bals.values()) / len(ags)
        pot = 0.0
        for a in ags:
            if bals[a] > mean:
                take = r * (bals[a] - mean)
                self.ledger.transfer(cur, a, e.public, take)
                pot += take
        if pot > 1e-12:
            share = pot / len(ags)
            for a in ags[:-1]:
                self.ledger.transfer(cur, e.public, a, share)
            self.ledger.transfer(cur, e.public, ags[-1], pot - share * (len(ags) - 1))

    def _rupture_step(self):
        """A turn-one crisis: ADDITIVE destruction of the INCUMBENT's capital plus an infra knock.
        Additive (not fraction) so it COMPRESSES the incumbent/alternative ratio toward 1 — a
        fraction preserves the ratio and could never level the field.

        D3 FIX — target by FOUNDING AGE, cap damage at the incumbent's lead:
          * The incumbent is the OLDEST charter (lowest founded_order), NOT the max-@capital holder.
            In the turn-one regime a patron capitalizes a FOUNDED alternative above the incumbent's
            stock; targeting max-@capital would attack the very alternative the rupture exists to aid.
          * Damage is capped at gap = Kinc - max(other charters' capital), so a large magnitude cannot
            OVERSHOOT into inverted dominance (the incumbent knocked BELOW the alternative it was only
            meant to lose its lead over). If the incumbent already trails (gap<=0) the rupture is inert
            — it refuses to widen the field, which is the whole point."""
        rp = self.rupture
        fire = ((rp.get("tick") is not None and self.tick_no == rp["tick"])
                or (rp.get("prob", 0.0) > 0 and self.rng.random() < rp["prob"]))
        if not fire or not self.econ:
            return
        inc_cid = min(self.econ, key=lambda cid: self.founded_order.get(cid, 0))
        inc = self.econ[inc_cid]
        Kinc = self.ledger.balance(inc.currency, inc.capital)
        others = [self.ledger.balance(e.currency, e.capital)
                  for cid, e in self.econ.items() if cid != inc_cid]
        gap = Kinc - max(others) if others else Kinc      # only the incumbent's LEAD is compressible
        dmg = min(Kinc, max(0.0, gap), rp.get("magnitude", 0.0))   # never overshoot past parity
        if dmg > 1e-12:
            self.ledger.burn(inc.currency, inc.capital, dmg)
            inc.consumed += dmg
        inc.infra = max(0.2, inc.infra - rp.get("infra_hit", 0.5))

    def tick(self):
        self._migration_phase()
        for e in self.econ.values():
            e.tick()
        self._mobility_step()
        if self.rupture:
            self._rupture_step()
        self.tick_no += 1
        cap = self.capture
        if (not self._in_rollout and cap and cap.get("eta", 0) > 0
                and self.tick_no % cap.get("every", 10) == 0):
            self._capture_step()
        if self.sovereign:
            self._sovereign_step()          # the sovereign has the LAST word (caps what capture did)

    # ---- capture: multi-tick rollout best-response (INC-2) ----------------
    def _wealth(self, aid):
        cid = self.agent_jur.get(aid)
        if cid is None or cid not in self.econ:
            return 0.0
        return self.ledger.balance(self.econ[cid].currency, aid)

    def _clone_for_rollout(self, override_cid, override_axis, override_value):
        """A self-contained COPY of the whole ecology on a FRESH ledger (the shared ledger is
        NEVER touched by a rollout), with one charter's axis overridden. Full ecology (not a
        single charter) so retention/exit effects are present — required for exit_toll's
        gradient. A fixed rng seed makes every candidate face identical shocks (fair compare)."""
        c = object.__new__(CharterEcology)
        c.ledger = Ledger()
        c.rng = random.Random(0xC0FFEE)
        c.h = self.h
        c.conversion_rate = self.conversion_rate
        c.toll_destination = self.toll_destination
        c.capture = None                         # rollouts never capture (no recursion)
        c.sovereign = None                       # exogenous interventions aren't simulated in a
        c.rupture = None                         # best-response rollout (they apply post-drift)
        c._in_rollout = True
        c.agent_factor = self.agent_factor        # shared, read-only in tick()
        c.agent_policy = self.agent_policy         # shared, stateless choose()
        c.agent_jur = dict(self.agent_jur)
        c.tick_no = 1                              # >0 so the migration phase runs
        c.generation = self.generation
        c._cid_counter = self._cid_counter
        c.migrations = []
        c.culls = []
        c.spawns = []
        c.gen_history = []
        c.econ = {}
        for cid, e in self.econ.items():
            cfg = e.cfg
            if cid == override_cid:
                cfg = replace(cfg, **{override_axis: override_value})
            cfg = replace(cfg, capital0=0.0)       # don't let __init__ re-mint capital
            if cfg.owner_take > 0 and cfg.n_owners < 1:
                # extraction with no owner class is INERT (owner_gross=0); coerce so the clone's
                # __init__ validate() passes. Faithful: same dynamics, and it's why an ownerless
                # charter's owner_take is self-correcting (workers rule it back toward 0).
                cfg = replace(cfg, owner_take=0.0)
            sb = IntegratedEconomy(cfg, c.ledger, cid, factors=c.agent_factor, rng=c.rng)
            sb.role = dict(e.role)
            sb.infra = e.infra
            sb.tech = e.tech
            sb._percap_ever = set(e._percap_ever)
            for aid in e.role:
                b = self.ledger.balance(e.currency, aid)
                if b > 0:
                    c.ledger.mint(cid, aid, b)
            for acct in (e.pool, e.public, e.capital):
                b = self.ledger.balance(e.currency, acct)
                if b > 0:
                    c.ledger.mint(cid, acct, b)
            c.econ[cid] = sb
        return c

    def _rollout_class_incomes(self, cid, axis, value, H):
        """Roll the whole ecology H ticks with charter `cid`'s `axis` set to `value`, and return
        (owner_income, worker_income) = the mean per-tick wealth gain of `cid`'s CURRENT owners
        and workers, tracked wherever they end up (so a class that would flee counts the exit
        toll + destination income — the honest payoff of a rule change)."""
        e = self.econ[cid]
        owners0 = [a for a in e.agents if e.role.get(a) == "owner"]
        workers0 = [a for a in e.agents if e.role.get(a) != "owner"]
        clone = self._clone_for_rollout(cid, axis, value)
        pre = {a: clone._wealth(a) for a in owners0 + workers0}
        for _ in range(H):
            clone.tick()

        def cls(members):
            if not members:
                return None
            return sum(clone._wealth(a) - pre[a] for a in members) / (len(members) * max(1, H))
        return cls(owners0), cls(workers0)

    def best_response(self, cid, axis, H, grid):
        """The axis value each class would prefer (argmax of its own rollout income over a
        candidate grid). Returns (owner_pref, worker_pref); either may be None if the class is
        empty. This is the raw signal the capture step aggregates by wealth^alpha."""
        lo, hi = INSTITUTION_AXES[axis]
        cand = [lo + (hi - lo) * i / (grid - 1) for i in range(grid)]
        bo, bo_v, bw, bw_v = None, None, None, None
        for v in cand:
            oi, wi = self._rollout_class_incomes(cid, axis, v, H)
            if oi is not None and (bo is None or oi > bo):
                bo, bo_v = oi, v
            if wi is not None and (bw is None or wi > bw):
                bw, bw_v = wi, v
        return bo_v, bw_v

    def _capture_step(self):
        cap = self.capture
        alpha, w0, eta, H = cap["alpha"], cap.get("w0", 1.0), cap["eta"], cap.get("horizon", 6)
        if self.sovereign and self.sovereign.get("alpha_cap") == 0:
            alpha = 0.0                    # a sovereign one-agent-one-vote mandate overrides plutocracy
        grid, mode = cap.get("grid", 5), cap.get("drift_mode", "magnitude")
        ceilings = cap.get("ceilings", {})
        # voter (LLM-agent phase): None => the scripted rollout best_response (byte-identical). A voter
        # supplies each CLASS's preferred point from its own reasoning; the substrate still aggregates
        # by wealth^alpha and drifts — the LLM gives the PREFERENCE, the substrate the POWER.
        voter = cap.get("voter")
        for cid in list(self.econ):
            e = self.econ[cid]
            if not e.agents:
                continue
            owners = [a for a in e.agents if e.role.get(a) == "owner"]
            workers = [a for a in e.agents if e.role.get(a) != "owner"]
            w_own = sum((max(0.0, self._wealth(a)) + w0) ** alpha for a in owners)
            w_wrk = sum((max(0.0, self._wealth(a)) + w0) ** alpha for a in workers)
            own_point = wrk_point = None
            if voter is not None:                  # one reasoning vote per class, up front
                own_point, wrk_point = voter.propose(self, cid)
            for axis, (lo, hi) in INSTITUTION_AXES.items():
                if voter is not None:
                    # an omitted lever means 'leave as-is' => that class prefers the current value
                    x0 = getattr(e.cfg, axis)
                    own_pref = own_point.get(axis, x0) if own_point is not None else None
                    wrk_pref = wrk_point.get(axis, x0) if wrk_point is not None else None
                else:
                    own_pref, wrk_pref = self.best_response(cid, axis, H, grid)
                num = den = 0.0
                if own_pref is not None:
                    num += w_own * own_pref
                    den += w_own
                if wrk_pref is not None:
                    num += w_wrk * wrk_pref
                    den += w_wrk
                if den <= 0:
                    continue
                target = num / den                 # wealth-weighted class-preference aggregate
                x = getattr(e.cfg, axis)
                if mode == "sign":
                    d = 1 if target > x + 1e-12 else (-1 if target < x - 1e-12 else 0)
                    newx = _clampp(x + eta * d * (hi - lo), lo, hi)
                else:                              # magnitude-proportional (interior fixed point possible)
                    newx = _clampp(x + eta * (target - x), lo, hi)
                cap_x = ceilings.get(axis)
                if cap_x is not None:
                    newx = min(newx, cap_x)
                setattr(e.cfg, axis, newx)         # rules DRIFT in-life (bypasses validate; bounds clamped)

    def run_generation(self, ticks):
        for _ in range(ticks):
            self.tick()
        return self.snapshot()

    # ---- selection + variation ----
    def _fitness(self):
        return {cid: len(e.agents) for cid, e in self.econ.items()}

    def _alive(self, cid):
        e = self.econ[cid]
        return len(e.agents) > 0 and sum(e._bal(a) for a in e.agents) > 0

    def _mutate_point(self, cfg, sd):
        p = point_of(cfg)
        new = {}
        for k, (lo, hi) in INSTITUTION_AXES.items():
            new[k] = _clampp(p[k] + self.rng.gauss(0, sd) * (hi - lo), lo, hi)
        n_owners = int(cfg.n_owners) + self.rng.choice([-1, 0, 0, 1])
        return new, max(0, min(N_OWNERS_MAX, n_owners))

    def _seed_founders(self, cid, survivors, k):
        """Give a newly-spawned charter a visible starting population by drawing founders
        from the most populous survivor (a 'founding cohort' — institutions are founded by
        someone). Founders are free to leave again next tick. Never empties a source."""
        moved = 0
        pool = sorted(survivors, key=lambda c: self.population(c), reverse=True)
        for src in pool:
            for aid in list(self.econ[src].agents):
                if moved >= k:
                    return moved
                if self.population(src) <= 1:
                    break
                self._migrate(aid, cid, forced=True)
                moved += 1
        return moved

    def select_and_vary(self, min_pop=1, designer=None, mutate_sd=0.08, founders=3):
        """One generation of evolution: cull deserted charters (rehoming their agents to a
        survivor), then refill the freed slots with mutated survivors and designer proposals,
        each seeded with a founding cohort. Charter-slot count is conserved."""
        fit = self._fitness()
        survivors = [c for c in self.charters if fit[c] >= min_pop and self._alive(c)]
        if not survivors:                                # never cull everyone
            survivors = [max(fit, key=lambda c: fit[c])]
        survivors.sort(key=lambda c: fit[c], reverse=True)
        doomed = [c for c in self.charters if c not in survivors]

        # rehome doomed agents to their best SURVIVING choice, then delete the charter
        for cid in doomed:
            e = self.econ[cid]
            for aid in list(e.agents):
                pol = self.agent_policy.get(aid)
                choice = pol.choose(self.observe(aid, allowed=survivors)) if pol else None
                if choice not in survivors:
                    choice = survivors[0]
                self._migrate(aid, choice, forced=True)
            self.culls.append({"gen": self.generation, "charter": cid,
                               "point": point_of(e.cfg)})
            del self.econ[cid]

        # refill: alternate mutation of a top survivor and a designer proposal
        survivor_points = [point_of(self.econ[c].cfg) for c in survivors]
        survivor_pops = [self.population(c) for c in survivors]
        state = {"survivor_points": survivor_points, "survivor_pops": survivor_pops}
        for i in range(len(doomed)):
            if designer is not None and i % 2 == 1:
                point, n_owners = designer.propose(state, self.rng)
                via = "designer"
            else:
                src = survivors[i % len(survivors)]
                point, n_owners = self._mutate_point(self.econ[src].cfg, mutate_sd)
                via = "mutation"
            cid = self._new_cid()
            cfg = make_charter(cid, point, n_owners)
            self._add_charter(cfg)
            seeded = self._seed_founders(cid, survivors, founders)
            self.assign_owners(cid)              # a spawned extractive charter gets real owners
            self.spawns.append({"gen": self.generation, "charter": cid, "via": via,
                                "point": point_of(cfg), "seeded": seeded})

        self.generation += 1

    # ---- instrumentation ----
    def snapshot(self):
        rows = []
        for cid, e in self.econ.items():
            m = e.metrics()
            rows.append({"charter": cid, "population": len(e.agents),
                         "point": point_of(e.cfg),
                         "gini": gini_or_none([e._bal(a) for a in e.agents]),
                         "mean_wealth": m["mean_wealth"], "min_wealth": m["min_wealth"],
                         "alive": self._alive(cid)})
        rows.sort(key=lambda r: r["population"], reverse=True)
        snap = {"generation": self.generation, "tick": self.tick_no, "charters": rows,
                "centroid": self._centroid(rows)}
        self.gen_history.append(snap)
        return snap

    def _centroid(self, rows):
        """Population-weighted centroid of the LIVING charters in axis space — the location
        the ecology is settling toward. Dead charters excluded (they hold no chosen mass)."""
        live = [r for r in rows if r["alive"] and r["population"] > 0]
        total = sum(r["population"] for r in live)
        if not total:
            return None
        axes = list(INSTITUTION_AXES) + ["n_owners"]
        return {k: round(sum(r["point"][k] * r["population"] for r in live) / total, 3)
                for k in axes}

    def check_flow(self):
        total, expected = 0.0, 0.0
        for e in self.econ.values():
            total += sum(e._bal(a) for a in e.agents)
            total += self.ledger.balance(e.currency, e.pool)
            total += self.ledger.balance(e.currency, e.public)
            total += self.ledger.balance(e.currency, e.capital)
            expected += e.produced + e.granted - e.consumed + e.migrated_in - e.migrated_out
        return abs(total - expected) <= 1e-6 * max(1.0, abs(expected))


# ---- seeding helpers --------------------------------------------------------------------
def seed_charters(rng, n_random=4):
    """A starting slate spanning the space: a commons-like pole, a technofeudal-like pole, a
    social-democratic hybrid, and random interior points. All are kind='mixed' points on the
    common substrate — the pole labels are for OUR reading only and never reach an agent."""
    seeds = [
        # commons-like: no extraction, floor via dividend+grant, robust tax, socialized rent
        {"owner_take": 0.0, "basic_frac": 0.5, "dividend_rate": 0.1, "rent_to_owners_frac": 0.0,
         "tax_base_revenue_frac": 1.0, "tax_rate": 0.2, "percap": 50.0, "n_owners": 0},
        # technofeudal-like: heavy extraction, no floor, gameable tax, rentier rent
        {"owner_take": 0.5, "basic_frac": 0.0, "dividend_rate": 0.0, "rent_to_owners_frac": 1.0,
         "tax_base_revenue_frac": 0.0, "tax_rate": 0.2, "percap": 0.0, "n_owners": 2},
        # social-democratic hybrid: modest extraction + dividend + floor + robust tax
        {"owner_take": 0.2, "basic_frac": 0.5, "dividend_rate": 0.1, "rent_to_owners_frac": 0.1,
         "tax_base_revenue_frac": 1.0, "tax_rate": 0.3, "percap": 25.0, "n_owners": 2},
    ]
    for _ in range(n_random):
        pt = {k: round(lo + rng.random() * (hi - lo), 3)
              for k, (lo, hi) in INSTITUTION_AXES.items()}
        pt["n_owners"] = rng.randint(0, N_OWNERS_MAX)
        seeds.append(pt)
    charters = []
    for i, pt in enumerate(seeds):
        n_owners = pt.pop("n_owners")
        charters.append(make_charter(f"c{i}", pt, n_owners))
    return charters
