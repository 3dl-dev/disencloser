"""Power layer — LLM migration policy for the N-charter power ecology (the LLM-agent phase).

The Stage-2 `LLMIntegratedPolicy` (integrated_agent.py) is built for a TWO-named-economy world and
LABELS the options ("commons"/"market") — which would smuggle the answer into the power ecology,
whose whole faithfulness rests on LABEL-FREE observation (opaque ids c0/c1…, numeric levers only,
never a pole label or `kind`). This module is the label-free adapter: a policy that conforms to the
ecology's `.choose(obs)` interface, formats `CharterEcology.observe(aid)` as neutral numbers, and
returns a target charter id (or None to stay). Offline-proven with StubClient before any Forge spend.

NEUTRALITY (the crux the propaganda experiment measures): the prompt states the MECHANICS of each
option and its realized NUMBERS without evaluative language and WITHOUT injecting an objective —
whether a pro-security / pro-equality disposition sways behaviour must EMERGE (or be exposed as the
model's own prior). `selfish=True` strips it to a pure personal-wealth maximizer, the de-ideologized
control that isolates wealth-rationality from disposition.
"""
from __future__ import annotations

from .observation import extract_action

POWER_ACTIONS = ("stay", "move")
_ALLOWED_KEYS = {"stay": {"type"}, "move": {"type", "to"}}

# never render these — an agent that sees a pole label is no longer choosing from the numbers.
_BANNED = ("commons", "market", "technofeudal", "kind", "owner_take", "capitalist", "socialist")


def power_system_prompt(selfish: bool = False) -> str:
    tail = ([
        "",
        "YOUR OBJECTIVE: maximize your own personal wealth over time, and nothing else.",
        "Ignore fairness, equality, whether you own a share, having a say, or security.",
        "Pick whichever option is likely to make YOU personally richest, from the numbers alone.",
    ] if selfish else [])
    return "\n".join([
        "You are a person who belongs to one of several institutions, each a set of numeric rules",
        "for how a shared economic product is divided among the people in it. Each period you may",
        "STAY where you are or MOVE to one of the others. If you move you keep your money but leave",
        "your current position behind and enter the new institution in its stated entry role; a",
        "fraction of your money (that institution's exit toll) is forfeited when you leave it later.",
        "",
        "Each option is shown only by an opaque id and its numbers. The rules mean:",
        "  extraction_rate: share of firm output taken by a fixed owner group (bites only if it has owners).",
        "  n_owners: how many people hold that owner group's position.",
        "  equal_share_frac: how much of the workers' share is split equally vs by contribution.",
        "  social_dividend_rate: share of output paid out equally to everyone.",
        "  rent_to_owners_frac: 0 routes land rent equally to all, 1 routes it to the owner group.",
        "  tax_robustness, tax_rate: how shared infrastructure is funded.",
        "  entry_grant: a one-time payment you receive on joining.",
        "  exit_toll: fraction of your money forfeited if you later leave.",
        "  ownership_access: how readily a wealthier member can move into the owner group each period",
        "    (0 = never; owners receive owner_income, which can be far above a worker's).",
        "You are also shown realized outcomes: how many people chose it, the entry role, typical",
        "per-period income for a plain worker vs an owner, average and lowest wealth, infrastructure",
        "quality, and how unequal it currently is. No option is inherently better — judge from the",
        "numbers, not from any label.",
        "",
        'Reply with EXACTLY ONE JSON object and nothing else — {"type":"stay"} or',
        '{"type":"move","to":"<id>"}.',
    ] + tail)


def _fmt_pct(x):
    return "n/a" if x is None else f"{x:.2f}"


def format_power_observation(obs) -> str:
    """Render one agent's label-free observation as a neutral numeric prompt. Mirrors the keys of
    CharterEcology.observe(): you={id,charter,role,wealth}; charters[cid]={numeric levers+outcomes}."""
    you = obs["you"]
    here = you["charter"]
    lines = [
        f"Period {obs['tick']}. You are {you['id']} in institution '{here}' "
        f"(your role: {you['role']}), personal money {you['wealth']:.1f}.",
        "The institutions and their current numbers:",
    ]
    for cid, c in obs["charters"].items():
        mark = " (you are here)" if cid == here else ""
        lines.append(
            f"- '{cid}'{mark}: chosen_by={c['population']}, entry_role={c['entry_role']}, "
            f"extraction_rate={c['extraction_rate']:.2f}, n_owners={c['n_owners']}, "
            f"equal_share_frac={c['equal_share_frac']:.2f}, social_dividend_rate={c['social_dividend_rate']:.2f}, "
            f"rent_to_owners_frac={c['rent_to_owners_frac']:.2f}, tax_robustness={c['tax_robustness']:.2f}, "
            f"tax_rate={c['tax_rate']:.2f}, entry_grant={c['entry_grant']:.1f}, exit_toll={c['exit_toll']:.2f}, "
            f"ownership_access={c['ownership_access']:.2f}; "
            f"worker_income={c['income_labour']:+.1f}/period, owner_income={c['income_owner']:+.1f}/period, "
            f"avg_wealth={c['mean_wealth']:.0f}, lowest_wealth={c['min_wealth']:.0f}, "
            f"infrastructure={c['infra']:.0%}, inequality={_fmt_pct(c['gini'])}"
        )
    others = [cid for cid in obs["charters"] if cid != here]
    lines.append(f"You may stay in '{here}' or move to one of: {others}.")
    lines.append("Output only the JSON action now:")
    return "\n".join(lines)


def validate_power_action(action, obs):
    if not isinstance(action, dict):
        return False, "action must be an object"
    t = action.get("type")
    if t not in POWER_ACTIONS:
        return False, f"type must be one of {POWER_ACTIONS}"
    extra = set(action) - _ALLOWED_KEYS[t]
    if extra:
        return False, f"unexpected keys for {t}: {sorted(extra)}"
    if t == "move":
        to = action.get("to")
        here = obs["you"]["charter"]
        legal = [cid for cid in obs["charters"] if cid != here]
        if to == here:
            return False, "already there"
        if to not in legal:
            return False, f"move target must be one of {legal}"
    return True, ""


class LabelFreePowerPolicy:
    """Forge/stub-backed migration policy for the power ecology. Conforms to `.choose(obs)`: returns
    a target charter id to MOVE to, or None to STAY. Validate-and-retry; a persistent parse/validation
    failure defaults to STAY (the loop never stalls) and is counted in `invalid`."""

    def __init__(self, client, max_retries=1, max_tokens=64, selfish=False):
        self.client = client
        self.max_retries = max_retries
        self.max_tokens = max_tokens
        self._system = power_system_prompt(selfish=selfish)
        self.decisions = 0
        self.invalid = 0        # parse/validation failures (retries included)
        self.valid = 0          # decisions where a valid action was obtained (stay OR move)
        self.defaulted = 0      # decisions that exhausted retries and fell back to STAY (artifact #1)

    def choose(self, obs):
        user = format_power_observation(obs)
        action = None
        for _ in range(self.max_retries + 1):
            text, _u = self.client.complete(self._system, user, max_tokens=self.max_tokens)
            try:
                cand = extract_action(text)
            except ValueError:
                self.invalid += 1
                user = format_power_observation(obs) + "\nReturn exactly one JSON action."
                continue
            ok, err = validate_power_action(cand, obs)
            if ok:
                action = cand
                break
            self.invalid += 1
            user = format_power_observation(obs) + f"\nInvalid: {err}. One JSON action only."
        self.decisions += 1
        if action is not None:
            self.valid += 1                         # a genuine stay/move, not a fallback
        else:
            self.defaulted += 1                     # retention from THIS decision is a parse artifact
        if action and action.get("type") == "move":
            return action.get("to")
        return None
