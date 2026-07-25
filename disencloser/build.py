"""Helpers to assemble worlds. Keeps run.py and gates.py declarative."""
from __future__ import annotations
import random

from .agents import Agent, Hoarder, Trader
from .goods import GoodsProcess
from .ledger import Ledger
from .sovereignty import CommonsSovereignty, MarketSovereignty
from .world import World

CURRENCY_ENDOWMENT = 50.0   # starting money, identical across economies


def make_population(n, seed, hoarder_frac=0.4):
    """Deterministic mixed population of Traders and Hoarders."""
    rng = random.Random(seed)
    agents = []
    for i in range(n):
        policy = Hoarder() if rng.random() < hoarder_frac else Trader()
        agents.append(Agent(id=f"a{i}", policy=policy))
    return agents


def _place(agents, sov, ledger):
    for a in agents:
        a.sovereignty = sov.name
        a.currency = sov.currency
        sov.admit(a.id, ledger, CURRENCY_ENDOWMENT)


def build_single(sovereignty_factory, agents, seed, goods=None):
    """One economy, one population. `sovereignty_factory(currency)` -> Sovereignty."""
    ledger = Ledger()
    goods = goods or GoodsProcess()
    sov = sovereignty_factory()
    _place(agents, sov, ledger)
    rng = random.Random(seed * 7919 + 1)
    return World(ledger, [sov], {sov.name: list(agents)}, goods, rng)


def build_two_economy(commons_policy, n, seed, goods=None, hoarder_frac=0.4):
    """A commons and the frozen market, side by side, split population."""
    ledger = Ledger()
    goods = goods or GoodsProcess()
    market = MarketSovereignty("market", "MC")
    commons = CommonsSovereignty("commons", "CC", commons_policy)
    pop = make_population(n, seed, hoarder_frac=hoarder_frac)
    half = len(pop) // 2
    _place(pop[:half], commons, ledger)
    _place(pop[half:], market, ledger)
    rng = random.Random(seed * 7919 + 1)
    return World(ledger, [commons, market],
                 {"commons": pop[:half], "market": pop[half:]}, goods, rng)
