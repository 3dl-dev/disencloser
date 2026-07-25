"""Minimal goods economy so money has a job — now with a savings motive.

Each tick, every agent is endowed with units of the good it *produces* and has
a need for a *different* good it must acquire by trade. Utility = consuming
needed goods, capped at need (no benefit beyond it).

Stage 1 adds **idiosyncratic income shocks**: with probability `bust_prob` an
agent's production collapses to `endowment_bust` for that tick. Because busts
are independent across agents, supply still exists somewhere — but the busting
agent must cover its need out of *savings*. Holding a currency buffer is
therefore rational, which is the invariant Stage 1 needs: without a genuine
savings motive, commons and market are indistinguishable and retention measures
nothing. `bust_prob=0` (the default) reproduces Stage-0 behavior exactly and
draws no extra randomness.

Stage 0 fixed the good set. Open-ended, agent-minted good-tokens arrive in
Stage 3 — no ledger change needed, since it is already asset-agnostic.
"""
from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class GoodsProcess:
    goods: list = field(default_factory=lambda: ["G0", "G1", "G2"])
    endowment: float = 10.0       # normal production granted each tick
    need: float = 10.0            # units of the needed good an agent wants
    bust_prob: float = 0.0        # per-agent, per-tick income-shock probability
    endowment_bust: float = 1.0   # production on a bust tick (must buy from savings)

    def assign(self, agent_ids, rng):
        """Return {agent_id: (produces, needs, endowment_amt, need_amt)}.

        With bust_prob=0 the extra rng draw is short-circuited away, so the
        random stream — and every Stage-0 result — is bit-for-bit unchanged.
        """
        out = {}
        for a in agent_ids:
            p = rng.choice(self.goods)
            n = rng.choice([g for g in self.goods if g != p])
            endow = self.endowment
            if self.bust_prob > 0.0 and rng.random() < self.bust_prob:
                endow = self.endowment_bust
            out[a] = (p, n, endow, self.need)
        return out
