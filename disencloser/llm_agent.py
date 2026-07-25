"""LLM 'free-will' policy — a Forge-backed agent implementing the same
`orders` + `wants_migration` interface as the scripted policies, so the world
does not change when free agents arrive.

One inference per tick decides a single action: trade | hold | migrate. The
decision is made in the migration phase (which runs first each tick), cached,
and reused by the marketplace's `orders()` call — so the model is queried once
per tick, not twice. Unparseable/invalid output is retried once with the
validator's error fed back; on repeated failure the agent safely holds.

Testability: the policy depends only on a `client` exposing
`.complete(system, user, max_tokens) -> (text, usage)`. `StubClient` supplies
canned responses for offline tests; `ForgeClient` supplies real inference. Use
one client per tier (shared across that tier's agents) and one LLMPolicy
instance per agent (each caches its own last action).
"""
from __future__ import annotations

from .observation import (
    dynamic_tail,
    extract_action,
    normalize_action,
    stable_prefix,
    to_order,
    validate_action,
)


class StubClient:
    """Deterministic offline client. `script` may be a string, a list of strings
    (cycled per call), or a callable(system, user) -> string."""

    def __init__(self, script='{"type":"hold"}'):
        self.script = script
        self.calls = 0

    def complete(self, system, user, max_tokens=64, temperature=0.7):
        self.calls += 1
        s = self.script
        if callable(s):
            out = s(system, user)
        elif isinstance(s, (list, tuple)):
            out = s[(self.calls - 1) % len(s)]
        else:
            out = s
        return out, {"prompt_tokens": 0, "completion_tokens": 0}


class LLMPolicy:
    def __init__(self, client, max_retries=1, max_tokens=96):
        self.client = client
        self.max_retries = max_retries
        self.max_tokens = max_tokens
        self._system = None
        self._last_action = {"type": "hold"}
        self.invalid_count = 0     # parse/validation failures (retries + defaults)
        self.decision_count = 0    # ticks a decision was produced

    def bind(self, world):
        """Cache the run-constant system prefix (rules + economy description)."""
        self._system = stable_prefix(world)
        return self

    def _decide(self, obs):
        system = self._system or ""
        user = dynamic_tail(obs)
        for _ in range(self.max_retries + 1):
            text, _usage = self.client.complete(system, user,
                                                max_tokens=self.max_tokens)
            try:
                cand = normalize_action(extract_action(text))
            except ValueError as e:
                self.invalid_count += 1
                user = dynamic_tail(obs) + (
                    f"\nYour last reply had no valid JSON action ({e}). "
                    "Reply with exactly one action object and nothing else.")
                continue
            ok, err = validate_action(cand, obs)
            if ok:
                self.decision_count += 1
                return cand
            self.invalid_count += 1
            user = dynamic_tail(obs) + (
                f"\nYour last action was invalid: {err}. "
                "Reply with exactly one valid action object.")
        self.decision_count += 1
        return {"type": "hold"}     # safe default after repeated failure

    def wants_migration(self, obs):
        action = self._decide(obs)
        self._last_action = action
        return action.get("to") if action.get("type") == "migrate" else None

    def orders(self, agent, prod, need, endowment, need_amt, ledger, currency):
        return to_order(self._last_action)
