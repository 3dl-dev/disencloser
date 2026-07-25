"""Disencloser — a testbed for a non-coercive post-capitalist economy.

Stage 0: general abstractions (Ledger, Sovereignty, Contract), one commons
vs a neutral frozen market, scripted agents, and the exit-neutrality gate.
No LLMs. See README.md for the staged roadmap.
"""
from .agents import (
    Agent, HandToMouth, Hoarder, Order, Saver, Spendthrift, Trader,
)
from .contracts import Contract, SpotTrade
from .forge_client import ForgeClient
from .goods import GoodsProcess
from .ledger import Ledger
from .llm_agent import LLMPolicy, StubClient
from .observation import (
    ACTION_TOOL,
    build_observation,
    dynamic_tail,
    extract_action,
    normalize_action,
    stable_prefix,
    to_order,
    validate_action,
)
from .sovereignty import (
    CommonsPolicy,
    CommonsSovereignty,
    MarketSovereignty,
    Sovereignty,
)
from .world import World, gini

__all__ = [
    "Agent", "HandToMouth", "Hoarder", "Order", "Saver", "Spendthrift", "Trader",
    "Contract", "SpotTrade", "GoodsProcess", "Ledger",
    "ForgeClient", "LLMPolicy", "StubClient",
    "CommonsPolicy", "CommonsSovereignty", "MarketSovereignty", "Sovereignty",
    "World", "gini",
    "build_observation", "stable_prefix", "dynamic_tail",
    "validate_action", "extract_action", "normalize_action", "to_order",
    "ACTION_TOOL",
]
