"""Power layer — the label-free LLM migration adapter, proven OFFLINE with StubClient (no Forge).
Covers: the .choose() contract (move/stay/invalid-retry-default-stay), the LABEL-FREE guard on both
the system prompt and the rendered observation, and a live drop-in to CharterEcology (migration
happens, conservation holds)."""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from disencloser.integrated_evolution import CharterEcology, make_charter  # noqa: E402
from disencloser.integrated_power_agent import (  # noqa: E402
    LabelFreePowerPolicy, format_power_observation, power_system_prompt, validate_power_action,
)
from disencloser.llm_agent import StubClient  # noqa: E402

_A = {"owner_take": 0.0, "basic_frac": 0.5, "dividend_rate": 0.1, "rent_to_owners_frac": 0.0,
      "tax_base_revenue_frac": 1.0, "tax_rate": 0.2, "percap": 50.0, "exit_toll": 0.0}
_B = {"owner_take": 0.4, "basic_frac": 0.0, "dividend_rate": 0.0, "rent_to_owners_frac": 1.0,
      "tax_base_revenue_frac": 0.0, "tax_rate": 0.2, "percap": 0.0, "exit_toll": 0.1}

_BANNED = ("commons", "market", "technofeudal", "kind", "owner_take", "capitalist", "socialist")


def _ecology(policy_factory):
    rng = random.Random(0)
    charters = [make_charter("c0", _A, n_owners=0), make_charter("c1", _B, n_owners=2)]
    eco = CharterEcology(charters, rng, heterogeneity=0.3)
    for i in range(8):
        eco.place(f"a{i}", "c0" if i < 4 else "c1", policy=policy_factory())
    eco.assign_all_owners()
    return eco


def test_choose_returns_move_target():
    pol = LabelFreePowerPolicy(StubClient('{"type":"move","to":"c1"}'))
    obs = _ecology(lambda: LabelFreePowerPolicy(StubClient())).observe("a0")   # a0 is in c0
    assert pol.choose(obs) == "c1"                       # a valid move target is returned


def test_choose_stay_returns_none():
    pol = LabelFreePowerPolicy(StubClient('{"type":"stay"}'))
    obs = _ecology(lambda: LabelFreePowerPolicy(StubClient())).observe("a0")
    assert pol.choose(obs) is None


def test_invalid_target_retries_then_defaults_to_stay():
    # target its OWN charter -> 'already there' invalid -> retry same -> default STAY, counted invalid.
    eco = _ecology(lambda: LabelFreePowerPolicy(StubClient()))
    obs = eco.observe("a0")                              # a0 is in c0
    pol = LabelFreePowerPolicy(StubClient('{"type":"move","to":"c0"}'), max_retries=1)
    assert pol.choose(obs) is None
    assert pol.invalid == 2                              # both the initial call and the one retry failed


def test_prompt_and_observation_are_label_free():
    eco = _ecology(lambda: LabelFreePowerPolicy(StubClient()))
    eco.tick()
    obs = eco.observe("a0")
    blob = (power_system_prompt() + "\n" + power_system_prompt(selfish=True) + "\n"
            + format_power_observation(obs)).lower()
    for banned in _BANNED:
        assert banned not in blob, banned
    # the rendered observation exposes the neutral numeric levers, and only opaque ids
    rendered = format_power_observation(obs)
    for field in ("extraction_rate", "exit_toll", "worker_income", "infrastructure"):
        assert field in rendered
    assert "'c0'" in rendered and "'c1'" in rendered


def test_validate_power_action_contract():
    obs = _ecology(lambda: LabelFreePowerPolicy(StubClient())).observe("a0")   # here = c0
    assert validate_power_action({"type": "stay"}, obs)[0] is True
    assert validate_power_action({"type": "move", "to": "c1"}, obs)[0] is True
    assert validate_power_action({"type": "move", "to": "c0"}, obs)[0] is False   # already there
    assert validate_power_action({"type": "move", "to": "c9"}, obs)[0] is False   # not a real option
    assert validate_power_action({"type": "hold"}, obs)[0] is False               # unknown type


def test_llm_policy_drops_into_ecology_and_conserves():
    # every c0 resident is told to move to c1; c1 residents 'already there' -> stay. After a tick the
    # population shifts toward c1 and conservation holds under the label-free LLM migration path.
    eco = _ecology(lambda: LabelFreePowerPolicy(StubClient('{"type":"move","to":"c1"}')))
    p1_before = eco.population("c1")
    eco.tick()                                         # tick_no 0: migration phase is skipped by design
    eco.tick()                                         # tick_no 1: the LLM policy now drives migration
    assert eco.population("c1") > p1_before             # c0 residents moved to c1 (others 'already there')
    assert eco.check_flow()                             # net-of-toll bookkeeping stays conserving


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print(f"[PASS] {fn.__name__}")
    print(f"\n{len(fns)} power-agent tests OK")
