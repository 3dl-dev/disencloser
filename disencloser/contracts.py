"""Contracts: the open-ended trade layer, grounded in ledger settlement.

Stage 0 implements only SpotTrade. The design intent (Stage 3.5) is a
combinator vocabulary — credit, escrow, futures, bundles, auctions, gifts —
where every contract, however exotic, *reduces to a set of ledger transfers*.
Imagination in the expression; rigor in the settlement. cf. Peyton Jones,
Eber & Seward, 'Composing Contracts'.

The single settlement primitive everything bottoms out in is
ledger.transfer(asset, src, dst, amount) — optionally scheduled or conditioned
in later stages. SpotTrade is just two immediate transfers.
"""
from __future__ import annotations
from dataclasses import dataclass

from .ledger import Ledger


class Contract:
    def settle(self, ledger: Ledger) -> None:  # pragma: no cover - base
        raise NotImplementedError


@dataclass
class SpotTrade(Contract):
    seller: str
    buyer: str
    good: str
    good_amount: float
    currency: str
    price: float  # currency per unit of good

    def settle(self, ledger: Ledger) -> None:
        cost = self.good_amount * self.price
        ledger.transfer(self.currency, self.buyer, self.seller, cost)
        ledger.transfer(self.good, self.seller, self.buyer, self.good_amount)
