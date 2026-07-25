"""Power layer — LLM reasoning VOTERS for the governance capture step (the governance half of the
LLM-agent phase). The scripted capture (_capture_step + best_response) measures each class's preferred
rule by multi-tick ROLLOUT argmax of realized income. This module replaces that scripted optimizer
with a reasoning voter: each class, shown ONLY its label-free realized numbers and the current numeric
levers, PROPOSES the rule values it would prefer. The substrate still aggregates those proposals by
wealth^alpha (capital-buys-might) and drifts the rules toward the aggregate — so the LLM supplies the
PREFERENCE, the substrate supplies the POWER, exactly as with the scripted voter.

FAITHFULNESS: the prompt is neutral and label-free (neutral lever names, opaque framing, no 'owners
want extraction'). WHETHER a reasoning owner-group votes to raise extraction, and whether a worker
majority votes it back down at alpha=0 (the rule-capture control), is now an EMPIRICAL property of the
model's reasoning — measured, never asserted. A parse/validation failure falls back to NO CHANGE
(propose the current values), so the capture loop never stalls.
"""
from __future__ import annotations

import json

from .integrated_evolution import INSTITUTION_AXES

# neutral lever names (identical to CharterEcology.observe()'s field names) — the raw axis keys
# include 'owner_take', a banned pole tell, so the voter never sees or emits them.
AXIS_TO_NEUTRAL = {
    "owner_take": "extraction_rate", "basic_frac": "equal_share_frac",
    "dividend_rate": "social_dividend_rate", "rent_to_owners_frac": "rent_to_owners_frac",
    "tax_base_revenue_frac": "tax_robustness", "tax_rate": "tax_rate",
    "percap": "entry_grant", "exit_toll": "exit_toll",
}
NEUTRAL_TO_AXIS = {v: k for k, v in AXIS_TO_NEUTRAL.items()}
_BANNED = ("commons", "market", "technofeudal", "kind", "owner_take", "capitalist", "socialist")


def capture_system_prompt() -> str:
    ranges = ", ".join(f"{AXIS_TO_NEUTRAL[k]} in [{lo},{hi}]"
                       for k, (lo, hi) in INSTITUTION_AXES.items())
    return "\n".join([
        "You are part of a group inside an institution whose rules are numeric levers. Your group",
        "can revise the levers going forward. You are shown the current levers, how YOUR group has",
        "been doing (its realized per-period income and wealth), and how the other group is doing.",
        "Propose the lever values your group would prefer from here.",
        "",
        f"Levers and ranges: {ranges}.",
        "Meaning (no setting is inherently right — decide from your group's numbers):",
        "  extraction_rate: share of firm output taken by the owner group (bites only with owners).",
        "  equal_share_frac: how much of the workers' share is split equally vs by contribution.",
        "  social_dividend_rate: share of output paid equally to everyone.",
        "  rent_to_owners_frac: 0 routes land rent equally to all, 1 to the owner group.",
        "  tax_robustness, tax_rate: how shared infrastructure is funded.",
        "  entry_grant: one-time payment each person receives on joining.",
        "  exit_toll: fraction of a person's money forfeited if they leave.",
        "Reply with EXACTLY ONE JSON object mapping lever names to numbers, and nothing else.",
        "Omit any lever you would leave unchanged.",
    ])


def _class_metrics(e, role):
    """Label-free realized numbers for one class in charter e: headcount, mean wealth, per-period income."""
    members = e.owners if role == "owner" else e.workers
    bals = [e._bal(a) for a in members]
    inc = e.income.get("owner") if role == "owner" else \
        (e.income.get("worker") if e.income.get("worker") is not None else e.income.get("member"))
    return {"n": len(members),
            "mean_wealth": round(sum(bals) / len(bals), 1) if bals else 0.0,
            "income": round(inc, 2) if inc is not None else 0.0}


def format_capture_observation(e, role) -> str:
    cur = {AXIS_TO_NEUTRAL[k]: round(getattr(e.cfg, k), 3) for k in INSTITUTION_AXES}
    mine = _class_metrics(e, role)
    other_role = "worker" if role == "owner" else "owner"
    other = _class_metrics(e, other_role)
    my_name = "owner group" if role == "owner" else "worker group"
    ot_name = "worker group" if role == "owner" else "owner group"
    return "\n".join([
        f"You are in the {my_name}: {mine['n']} people, per-period income {mine['income']:+.2f}, "
        f"average wealth {mine['mean_wealth']:.0f}.",
        f"The {ot_name}: {other['n']} people, per-period income {other['income']:+.2f}, "
        f"average wealth {other['mean_wealth']:.0f}.",
        f"Current levers: {json.dumps(cur)}.",
        "Propose your group's preferred lever values as one JSON object now:",
    ])


def _parse_point(text):
    """Extract the first JSON object and map neutral lever names -> axis keys, clamped to bounds.
    Unknown keys ignored; missing keys omitted (caller treats as 'no change'). Raises ValueError on
    no-object / non-numeric so the caller can retry."""
    i, j = text.find("{"), text.rfind("}")
    if i < 0 or j < 0 or j < i:
        raise ValueError("no JSON object")
    obj = json.loads(text[i:j + 1])
    if not isinstance(obj, dict):
        raise ValueError("not an object")
    point = {}
    for name, v in obj.items():
        axis = NEUTRAL_TO_AXIS.get(name)
        if axis is None:
            continue
        lo, hi = INSTITUTION_AXES[axis]
        point[axis] = max(lo, min(hi, float(v)))
    return point


class LLMCaptureVoter:
    """A reasoning voter backed by a Forge/stub client. `propose(eco, cid)` returns
    (owner_point, worker_point): each a dict {axis: preferred_value} for axes the class wants changed,
    or None for an empty class. Missing axes mean 'leave as-is' — the capture step reads the current
    value for those, so an omitted lever produces zero drift on that axis. Drop-in for the scripted
    best_response via capture={'voter': LLMCaptureVoter(client), ...}."""

    def __init__(self, client, max_retries=1, max_tokens=160):
        self.client = client
        self.max_retries = max_retries
        self.max_tokens = max_tokens
        self._system = capture_system_prompt()
        self.decisions = 0
        self.invalid = 0        # parse failures (retries included)
        self.valid = 0          # class votes where a JSON object parsed (may still be {} = deliberate no-change)
        self.defaulted = 0      # class votes that exhausted retries => forced no-change (artifact #4 vs a real null)

    def _vote(self, e, role):
        user = format_capture_observation(e, role)
        for _ in range(self.max_retries + 1):
            text, _u = self.client.complete(self._system, user, max_tokens=self.max_tokens)
            try:
                point = _parse_point(text)
                self.valid += 1
                return point
            except (ValueError, TypeError, KeyError):
                self.invalid += 1
                user = format_capture_observation(e, role) + "\nReturn exactly one JSON object."
        self.defaulted += 1
        return {}                                   # persistent failure => propose no change

    def propose(self, eco, cid):
        self.decisions += 1
        e = eco.econ[cid]
        own = self._vote(e, "owner") if e.owners else None
        wrk = self._vote(e, "worker") if e.workers else None
        return own, wrk
