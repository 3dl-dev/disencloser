"""Stage 2 increment 4 — free LLM agents choosing between the two economies.

Each tick an agent may STAY or MIGRATE. The prompt states the *facts* of both
economies faithfully — including the propaganda-relevant signals (visible owner
wealth, the worker→owner ladder rate, the actual worker outcome, infrastructure
quality) — and lets the agent reason. It does NOT tell the agent to hope, fear,
or believe anything; whether the "American Dream" sways behaviour must emerge
(or be exposed as the LLM's own trained prior — the confound we instrument in
the search). Structured output is validate-and-retry (Forge rejects json_schema).
"""
from __future__ import annotations

from .llm_agent import StubClient  # noqa: F401  (re-exported for tests)
from .observation import extract_action

INTEGRATED_ACTIONS = ("stay", "migrate")
_ALLOWED_KEYS = {"stay": {"type"}, "migrate": {"type", "to"}}


def system_prompt(selfish: bool = False) -> str:
    # Deliberately NEUTRAL and SYMMETRIC: describe the mechanics of each economy
    # without evaluative language, and let the agent decide from the live NUMBERS.
    # Loaded framing (e.g. "capture most of the value", "no floor", "destitute")
    # would inject the very conclusion the propaganda experiment is trying to
    # measure. The numbers in each tick carry the actual outcomes.
    # `selfish=True` strips values from the objective — a pure personal-wealth
    # maximizer — to separate wealth-rationality from a pro-equality disposition.
    tail = ([
        "",
        "YOUR OBJECTIVE: maximize your own personal wealth over time, and nothing",
        "else. Ignore fairness, equality, ownership status, having a vote, or",
        "security. Choose whichever economy is likely to make YOU personally",
        "richest, judging purely from the numbers.",
    ] if selfish else [])
    return "\n".join([
        "You are a person in one of two economies. Each tick you choose to STAY",
        "or MIGRATE to the other. If you migrate you keep your money but leave your",
        "current position behind; you enter the market as a worker.",
        "",
        "Economy 'commons': every member receives an equal base share of firm",
        "revenue plus a bonus, plus an equal share of a common pool; you received a",
        "one-time grant on joining. Public services are funded by a tax on revenue.",
        "",
        "Economy 'market': a fixed number of owners hold the firms and receive owner",
        "income; other people are workers and receive wages; owners also receive",
        "rent. Each tick, a worker has a fixed probability of becoming an owner.",
        "Public services are funded by a tax on profit. New arrivals are workers.",
        "",
        "In both, infrastructure quality (from public funding) scales output. Judge",
        "from the numbers you are shown, not from labels.",
        "",
        'Reply with EXACTLY ONE JSON object and nothing else — {"type":"stay"} or',
        '{"type":"migrate","to":"<economy name>"}.',
    ] + tail)


def format_observation(obs) -> str:
    you = obs["you"]
    lines = [
        f"Tick {obs['tick']}. You are {you['id']} in '{you['jurisdiction']}' "
        f"(role: {you['role']}), personal wealth {you['wealth']:.1f}.",
        "Live state of both economies:",
    ]
    for name, e in obs["economies"].items():
        if e["kind"] == "commons":
            desc = (f"members {e['population']}, a member earns about "
                    f"{e['income_labour']:+.0f}/tick, current wealth averages "
                    f"{e['mean_wealth']:.0f} (lowest {e['min_wealth']:.0f}), "
                    f"infrastructure {e['infra']:.0%}")
        else:
            desc = (f"{e['population']} people ({e['n_owners']} owners); a worker "
                    f"earns about {e['income_labour']:+.0f}/tick, an owner about "
                    f"{e['income_owner']:+.0f}/tick; worker→owner chance "
                    f"{e['mobility_rate']:.0%}/tick; current wealth: owners "
                    f"{e['owner_mean']:.0f}, workers {e['worker_mean']:.0f}; "
                    f"infrastructure {e['infra']:.0%}")
        lines.append(f"- '{name}': {desc}")
    others = [n for n in obs["economies"] if n != you["jurisdiction"]]
    lines.append(f"You may stay in '{you['jurisdiction']}' or migrate to: {others}.")
    lines.append("Output only the JSON action now:")
    return "\n".join(lines)


def validate_integrated_action(action, obs):
    if not isinstance(action, dict):
        return False, "action must be an object"
    t = action.get("type")
    if t not in INTEGRATED_ACTIONS:
        return False, f"type must be one of {INTEGRATED_ACTIONS}"
    extra = set(action) - _ALLOWED_KEYS[t]
    if extra:
        return False, f"unexpected keys for {t}: {sorted(extra)}"
    if t == "migrate":
        to = action.get("to")
        here = obs["you"]["jurisdiction"]
        legal = [n for n in obs["economies"] if n != here]
        if to == here:
            return False, "already there"
        if to not in legal:
            return False, f"migrate target must be one of {legal}"
    return True, ""


class LLMIntegratedPolicy:
    """Backed by a Forge client; decides stay/migrate once per tick."""

    def __init__(self, client, max_retries=1, max_tokens=64, selfish=False):
        self.client = client
        self.max_retries = max_retries
        self.max_tokens = max_tokens
        self._system = system_prompt(selfish=selfish)
        self.decisions = 0
        self.invalid = 0

    def wants_migration(self, obs):
        user = format_observation(obs)
        action = None
        for _ in range(self.max_retries + 1):
            text, _u = self.client.complete(self._system, user,
                                            max_tokens=self.max_tokens)
            try:
                cand = extract_action(text)
            except ValueError:
                self.invalid += 1
                user = format_observation(obs) + "\nReturn exactly one JSON action."
                continue
            ok, err = validate_integrated_action(cand, obs)
            if ok:
                action = cand
                break
            self.invalid += 1
            user = format_observation(obs) + f"\nInvalid: {err}. One JSON action only."
        self.decisions += 1
        if action and action.get("type") == "migrate":
            return action.get("to")
        return None
