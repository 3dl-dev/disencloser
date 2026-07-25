"""The agent interface: observation, action schema, validation, prompt framing.

This is the single contract every policy — scripted or LLM — consumes. It has
three jobs:

1. **build_observation(world, agent)** -> a JSON-serializable dict of the agent's
   private state, both economies' visible stats, and its legal actions. Policies
   (and, in Stage 2, the LLM) decide from this and nothing else.

2. **Action schema + validation.** An action is one of trade / hold / migrate.
   Forge REJECTS `json_schema` response_format, so structured output comes via
   tool/function-calling (ACTION_TOOL) or JSON-in-text that we extract and
   validate, retrying on failure — never via response_format. `validate_action`
   and `extract_action` implement that path; `to_order` maps a validated
   trade/hold action onto the world's Order.

3. **Prompt framing for caching.** `stable_prefix(world)` is the rules + static
   economy description — constant for the whole run, so it sits behind a
   `cache_control:{ephemeral}` breakpoint and is paid for once. `dynamic_tail`
   is the small per-tick, per-agent part. This split is what makes per-tick LLM
   calls affordable.
"""
from __future__ import annotations
import json
import math

from .agents import Order
from .sovereignty import CommonsSovereignty

ACTION_TYPES = ("trade", "hold", "migrate")
_ALLOWED_KEYS = {
    "trade": {"type", "sell_qty", "buy_want", "buy_budget"},
    "hold": {"type"},
    "migrate": {"type", "to"},
}


# --------------------------------------------------------------------------
# Observation
# --------------------------------------------------------------------------
def build_observation(world, agent) -> dict:
    """Everything the agent is allowed to know, this tick. Reads last tick's
    published stats (the current tick's aren't computed yet at decision time)."""
    led = world.ledger
    last = world.history[-1] if world.history else {}
    economies = {}
    for sov in world.sovereignties:
        members = world.members[sov.name]
        bals = [led.balance(sov.currency, m.id) for m in members]
        prev = last.get(sov.name, {})
        is_commons = isinstance(sov, CommonsSovereignty)
        economies[sov.name] = {
            "is_commons": is_commons,
            "currency": sov.currency,
            "population": len(members),
            "avg_balance": (sum(bals) / len(bals)) if bals else 0.0,
            "gini": prev.get("gini"),
            "velocity": prev.get("velocity"),
            "need_satisfaction": prev.get("need_satisfaction"),
            "policy": ({
                "issuance": sov.policy.issuance,
                "demurrage": sov.policy.demurrage,
                "dividend": sov.policy.dividend,
            } if is_commons else None),
        }
    targets = sorted(n for n in world._names() if n != agent.sovereignty)
    return {
        "tick": world.tick_no,
        "you": {
            "id": agent.id,
            "sovereignty": agent.sovereignty,
            "currency": agent.currency,
            "balance": led.balance(agent.currency, agent.id),
            "last_utility": world.last_utils.get(agent.id, 0.0),
        },
        "economies": economies,
        "legal_actions": {
            "trade": {"sell_qty": ">=0", "buy_want": ">=0", "buy_budget": ">=0"},
            "hold": {},
            "migrate": {"to": targets},
        },
    }


# --------------------------------------------------------------------------
# Action schema, validation, extraction
# --------------------------------------------------------------------------
# Documentation-only JSON Schema. NOT sent as response_format (Forge rejects it);
# used for reference and for the function-calling tool below.
ACTION_SCHEMA = {
    "oneOf": [
        {"type": "object", "required": ["type", "sell_qty", "buy_want", "buy_budget"],
         "properties": {"type": {"const": "trade"},
                        "sell_qty": {"type": "number", "minimum": 0},
                        "buy_want": {"type": "number", "minimum": 0},
                        "buy_budget": {"type": "number", "minimum": 0}}},
        {"type": "object", "required": ["type"],
         "properties": {"type": {"const": "hold"}}},
        {"type": "object", "required": ["type", "to"],
         "properties": {"type": {"const": "migrate"}, "to": {"type": "string"}}},
    ]
}

# Function-calling tool spec — the supported structured-output path on Forge.
ACTION_TOOL = {
    "type": "function",
    "function": {
        "name": "act",
        "description": "Choose this tick's action: trade, hold, or migrate.",
        "parameters": {
            "type": "object",
            "properties": {
                "type": {"type": "string", "enum": list(ACTION_TYPES)},
                "sell_qty": {"type": "number"},
                "buy_want": {"type": "number"},
                "buy_budget": {"type": "number"},
                "to": {"type": "string"},
            },
            "required": ["type"],
        },
    },
}


def validate_action(action, obs):
    """Return (ok, error). Structural + legality check against the observation."""
    if not isinstance(action, dict):
        return False, "action must be an object"
    t = action.get("type")
    if t not in ACTION_TYPES:
        return False, f"type must be one of {ACTION_TYPES}, got {t!r}"
    extra = set(action) - _ALLOWED_KEYS[t]
    if extra:
        return False, f"unexpected keys for {t}: {sorted(extra)}"
    if t == "trade":
        for k in ("sell_qty", "buy_want", "buy_budget"):
            v = action.get(k)
            if not isinstance(v, (int, float)) or isinstance(v, bool):
                return False, f"{k} must be a number"
            if not math.isfinite(v):
                return False, f"{k} must be finite"
            if v < 0:
                return False, f"{k} must be >= 0"
    elif t == "migrate":
        to = action.get("to")
        legal = obs["legal_actions"]["migrate"]["to"]
        if to == obs["you"]["sovereignty"]:
            return False, "cannot migrate to current sovereignty"
        if to not in legal:
            return False, f"migrate target must be one of {legal}, got {to!r}"
    return True, ""


def extract_action(text):
    """Return the FIRST JSON object in model text. The fallback path when a model
    returns prose+JSON instead of a clean tool call. Scans each '{' and returns
    the first substring that parses as an object — honouring the 'first object'
    contract, tolerating a brace in the surrounding prose or a second trailing
    object. Non-str, non-dict input is stringified, so an unparseable input
    always raises ValueError (the caller's retry signal), never TypeError."""
    if isinstance(text, dict):
        return text
    if not isinstance(text, str):
        text = str(text)
    decoder = json.JSONDecoder()
    for i, ch in enumerate(text):
        if ch != "{":
            continue
        try:
            obj, _ = decoder.raw_decode(text, i)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            return obj
    raise ValueError("no JSON object found in model output")


def normalize_action(action):
    """Keep only the keys meaningful for the action's type, dropping model
    chatter (e.g. a 'reason' field a model likes to add). Non-dict or
    unknown-type input is returned unchanged so validate_action can reject it."""
    if not isinstance(action, dict):
        return action
    allowed = _ALLOWED_KEYS.get(action.get("type"))
    if not allowed:
        return action
    return {k: v for k, v in action.items() if k in allowed}


def to_order(action) -> Order:
    """Map a validated trade/hold action onto the world's Order. `migrate` is not
    an Order — it is handled in the migration phase — and maps to a no-op Order."""
    if action.get("type") == "trade":
        return Order(sell_qty=float(action["sell_qty"]),
                     buy_want=float(action["buy_want"]),
                     buy_budget=float(action["buy_budget"]))
    return Order(sell_qty=0.0, buy_want=0.0, buy_budget=0.0)


# --------------------------------------------------------------------------
# Prompt framing (cache-friendly split)
# --------------------------------------------------------------------------
def stable_prefix(world) -> str:
    """Rules + static economy description. CONSTANT for a whole run (goods,
    price, and each economy's policy do not change mid-run), so it belongs behind
    a cache_control breakpoint. Deliberately excludes populations/balances, which
    change every tick and live in the dynamic tail."""
    lines = [
        "You are an agent in a small trading economy. Each tick you produce one",
        "good and need a different good; you must trade to consume. Utility comes",
        "only from consuming your needed good, capped at your need. Sometimes your",
        "production collapses (a 'bust') and you must cover your need from savings.",
        "",
        f"Goods: {world.goods.goods}. Price: {world.price} currency per unit.",
        "You may act each tick: trade (sell your good, buy your need), hold, or",
        "migrate to another economy (your whole balance converts 1:1, no fee).",
        "",
        "Economies:",
    ]
    for sov in world.sovereignties:
        if isinstance(sov, CommonsSovereignty):
            p = sov.policy
            lines.append(
                f"- {sov.name} (commons, currency {sov.currency}): "
                f"per-capita issuance {p.issuance}/tick, demurrage "
                f"{p.demurrage}/tick on holdings funding an equal dividend "
                f"(dividend={'on' if p.dividend else 'off'})."
            )
        else:
            lines.append(
                f"- {sov.name} (market, currency {sov.currency}): "
                f"private balances, no demurrage, no dividend."
            )
    lines += [
        "",
        "Reply with EXACTLY ONE JSON action object and NOTHING else — no",
        "analysis, no explanation, no markdown fences. One of:",
        '  {"type":"trade","sell_qty":N,"buy_want":N,"buy_budget":N}',
        '  {"type":"hold"}',
        '  {"type":"migrate","to":"<economy name>"}',
    ]
    return "\n".join(lines)


def dynamic_tail(obs) -> str:
    """The small per-tick, per-agent part: your state, current stats, options."""
    you = obs["you"]
    lines = [
        f"Tick {obs['tick']}. You are {you['id']} in {you['sovereignty']} "
        f"(currency {you['currency']}). Balance {you['balance']:.2f}. "
        f"Last-tick utility {you['last_utility']:.2f}.",
        "Current economies:",
    ]
    for name, e in obs["economies"].items():
        stat = (f"pop {e['population']}, avg balance {e['avg_balance']:.2f}")
        if e["need_satisfaction"] is not None:
            stat += f", need-satisfaction {e['need_satisfaction']:.2f}"
        lines.append(f"- {name}: {stat}")
    tgts = obs["legal_actions"]["migrate"]["to"]
    lines.append(f"Migration targets: {tgts if tgts else 'none'}.")
    lines.append("Output only the JSON action object now, nothing else:")
    return "\n".join(lines)
