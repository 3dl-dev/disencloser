"""Typed-asset ledger with double-entry transfers and conservation tracking.

The ledger is agnostic to what an asset *is* — a currency, a good, a share, a
future agent-invented token. It records ownership and moves it. Everything in
Disencloser settles here. This is the 'grounded by the record-keeping'
floor: an unbounded economy on top, double-entry underneath.

Invariant (currencies): sum of all balances of an asset == net minted of that
asset. Transfers conserve; only mint/burn change the total, and both are
tracked. The Stage-0 conservation gate checks this every tick.
"""
from __future__ import annotations
from collections import defaultdict


class Ledger:
    def __init__(self):
        # balances[asset][account] -> amount
        self.balances = defaultdict(lambda: defaultdict(float))
        # net units created (mint +, burn -) per asset, for conservation checks
        self.minted = defaultdict(float)

    def balance(self, asset: str, account: str) -> float:
        return self.balances[asset][account]

    def transfer(self, asset: str, src: str, dst: str, amount: float) -> None:
        if amount < 0:
            raise ValueError("transfer amount must be non-negative")
        if self.balances[asset][src] + 1e-9 < amount:
            raise ValueError(
                f"insufficient {asset}: {src} has "
                f"{self.balances[asset][src]}, needs {amount}"
            )
        self.balances[asset][src] -= amount
        self.balances[asset][dst] += amount

    def mint(self, asset: str, dst: str, amount: float) -> None:
        """Create new units (issuance, production). Tracked for conservation."""
        self.balances[asset][dst] += amount
        self.minted[asset] += amount

    def burn(self, asset: str, src: str, amount: float) -> None:
        """Destroy units (consumption, perishing). Clamped to balance."""
        amount = min(amount, self.balances[asset][src])
        self.balances[asset][src] -= amount
        self.minted[asset] -= amount

    def total(self, asset: str) -> float:
        return sum(self.balances[asset].values())

    def check_conservation(self, asset: str) -> bool:
        # Transfers are exactly conserving by construction; only mint/burn move
        # the total, and they move `minted` by the same amount. Any residual is
        # pure float rounding from summing many balances, which grows with the
        # magnitude — so the tolerance must scale, with an absolute floor for
        # small supplies. A fixed epsilon spuriously fails at large supply.
        residual = abs(self.total(asset) - self.minted[asset])
        return residual <= max(1e-6, 1e-9 * abs(self.minted[asset]))
