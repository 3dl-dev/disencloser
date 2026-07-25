"""Agents and scripted (non-LLM) policies.

Scripted policies exist to (a) validate the substrate cheaply and (b) give the
mechanisms something to act on. The LLM 'free-will' policies (Stage 1+ inference)
implement this same `orders` interface plus the optional `wants_migration` hook,
so nothing in the world changes when they arrive.

  Trader     -- sells its production, buys exactly its need, holds the surplus.
                Because utility caps at need, a Trader naturally accumulates a
                buffer on good ticks and draws it down on busts (rational saver).
  Hoarder    -- under-spends by a fixed rate, accumulating currency (the
                demurrage/dividend target used in the Stage-0 sweeps).
  Saver      -- buys exactly its need, holds the surplus; draws savings to cover
                busts. The rational consumption-smoother.
  HandToMouth-- buys its need only up to *this tick's* income, never touching
                savings. With no shocks it is indistinguishable from a Saver, so
                it isolates the shock-driven savings motive: any Saver advantage
                it fails to match is caused by the income shocks, not by waste.
                (This is the correct foil for the savings-motive test.)
  Spendthrift-- over-consumes (buys well beyond need, wasting currency on
                perishable excess); a waster persona, NOT a savings foil — its
                losses come from over-bidding even without shocks.

`wants_migration` (optional) lets a policy elect to move between economies; the
scripted policies here stay put (return None) unless a test subclass overrides.
"""
from __future__ import annotations
from dataclasses import dataclass

from .ledger import Ledger


@dataclass
class Order:
    sell_qty: float      # units of produced good offered for sale
    buy_want: float      # units of needed good desired
    buy_budget: float    # currency the agent will commit to buying


@dataclass
class Agent:
    id: str
    policy: object
    sovereignty: str = ""   # sovereignty name (set on placement)
    currency: str = ""      # that sovereignty's currency (set on placement)


class Trader:
    """Spend-through: convert production to currency to needed goods."""

    def orders(self, agent, prod, need, endowment, need_amt, ledger: Ledger,
               currency: str) -> Order:
        bal = ledger.balance(currency, agent.id)
        return Order(sell_qty=endowment, buy_want=need_amt, buy_budget=bal)


class Hoarder:
    """Under-spends and accumulates currency (the demurrage/dividend target)."""

    save_rate = 0.5

    def orders(self, agent, prod, need, endowment, need_amt, ledger: Ledger,
               currency: str) -> Order:
        bal = ledger.balance(currency, agent.id)
        spend_frac = 1.0 - self.save_rate
        return Order(
            sell_qty=endowment,
            buy_want=need_amt * spend_frac,
            buy_budget=bal * spend_frac,
        )


class Saver:
    """Buys exactly its need and holds the rest — a rational consumption-smoother.

    Identical policy to Trader; named separately so the savings-motive test reads
    clearly (Saver vs Spendthrift). On a bust tick it dips into accumulated
    savings to still buy full need.
    """

    def orders(self, agent, prod, need, endowment, need_amt, ledger: Ledger,
               currency: str) -> Order:
        bal = ledger.balance(currency, agent.id)
        return Order(sell_qty=endowment, buy_want=need_amt, buy_budget=bal)


class HandToMouth:
    """Buys its need only up to *this tick's* production value — never dips into
    savings. On a normal tick that covers the need exactly like a Saver; on a
    bust tick it can only afford a fraction and goes hungry. With no shocks it is
    behaviourally identical to a Saver, which is what makes it the correct foil
    for isolating the shock-driven savings motive. (Budget assumes price 1, the
    Stage-1 world price, so this-tick income == units produced.)"""

    def orders(self, agent, prod, need, endowment, need_amt, ledger: Ledger,
               currency: str) -> Order:
        return Order(sell_qty=endowment, buy_want=need_amt, buy_budget=endowment)


class Spendthrift:
    """Over-consumes: tries to buy far beyond need, wasting currency on excess
    perishable goods. A waster persona for population diversity — NOT a savings
    foil (it loses even without shocks, so it cannot isolate the shock motive)."""

    waste_multiple = 4.0

    def orders(self, agent, prod, need, endowment, need_amt, ledger: Ledger,
               currency: str) -> Order:
        bal = ledger.balance(currency, agent.id)
        return Order(
            sell_qty=endowment,
            buy_want=need_amt * self.waste_multiple,
            buy_budget=bal,
        )
