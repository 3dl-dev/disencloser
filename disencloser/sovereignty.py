"""Sovereignties: economies with their own currency and monetary policy.

A Sovereignty governs membership and applies policy to its own currency.

  MarketSovereignty  -- the FROZEN EXIT. Standard private money, no
                        redistribution. Never tuned by the optimizer. Its
                        existence-and-neutrality is the whole experiment's
                        anchor: a genuinely competitive non-Varoufakian option
                        that is always reachable.

  CommonsSovereignty -- the Varoufakian trio: per-capita issuance, demurrage,
                        and a demurrage-funded dividend. Each is independently
                        toggleable, which is exactly what the Stage-0
                        exit-neutrality gate exploits: with policy OFF a commons
                        must be behaviorally identical to the market.

Later stages instantiate MANY commons (the design tournament) and add a Kosmos
clearing layer between them; the interface here is built to accommodate that.
"""
from __future__ import annotations
from dataclasses import dataclass

from .ledger import Ledger


class Sovereignty:
    def __init__(self, name: str, currency: str):
        self.name = name
        self.currency = currency
        self.members: set[str] = set()

    def admit(self, agent_id: str, ledger: Ledger, endowment: float) -> None:
        self.members.add(agent_id)
        if endowment:
            ledger.mint(self.currency, agent_id, endowment)

    # money in, before trade
    def pre_trade(self, ledger: Ledger) -> None:  # pragma: no cover - base
        pass

    # redistribution, after trade
    def post_trade(self, ledger: Ledger) -> None:  # pragma: no cover - base
        pass


class MarketSovereignty(Sovereignty):
    """The frozen exit. No policy, ever."""

    def pre_trade(self, ledger: Ledger) -> None:
        pass

    def post_trade(self, ledger: Ledger) -> None:
        pass


@dataclass
class CommonsPolicy:
    issuance: float = 0.0   # m: per-capita currency minted per member per tick
    demurrage: float = 0.0  # delta: fraction of each balance decayed per tick
    dividend: bool = False  # redistribute the demurrage pool equally each tick

    @classmethod
    def off(cls) -> "CommonsPolicy":
        """A commons with policy off — must equal the market. Neutrality gate."""
        return cls(issuance=0.0, demurrage=0.0, dividend=False)


class CommonsSovereignty(Sovereignty):
    def __init__(self, name: str, currency: str, policy: CommonsPolicy):
        super().__init__(name, currency)
        self.policy = policy
        self.pool_account = f"@pool:{name}"

    def pre_trade(self, ledger: Ledger) -> None:
        if self.policy.issuance:
            for a in self.members:
                ledger.mint(self.currency, a, self.policy.issuance)

    def post_trade(self, ledger: Ledger) -> None:
        # demurrage: decay each member's balance into the common pool
        if self.policy.demurrage:
            for a in self.members:
                decay = ledger.balance(self.currency, a) * self.policy.demurrage
                if decay > 1e-12:
                    ledger.transfer(self.currency, a, self.pool_account, decay)
        # dividend: split the pool equally; the last member takes the exact
        # remainder so the pool drains to 0 and float accumulation over the n
        # transfers can never overdraw it (which would raise and abort the tick).
        if self.policy.dividend and self.members:
            pool = ledger.balance(self.currency, self.pool_account)
            if pool > 1e-12:
                members = list(self.members)
                share = pool / len(members)
                for a in members[:-1]:
                    ledger.transfer(self.currency, self.pool_account, a, share)
                remaining = ledger.balance(self.currency, self.pool_account)
                if remaining > 0:
                    ledger.transfer(self.currency, self.pool_account,
                                    members[-1], remaining)
