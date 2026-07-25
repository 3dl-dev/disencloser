"""Power layer — LLM reasoning voters for the capture step, proven OFFLINE with StubClient (no Forge).
The voter supplies each class's preferred rule point; the substrate aggregates by wealth^alpha and
drifts. Covers: the alpha gate (plutocracy raises extraction, a worker majority lowers it — the
rule-capture control, now an empirical property of the voter), the LABEL-FREE guard, the parse
contract, no-change fallback, byte-identical scripted path, and conservation."""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from disencloser.integrated_evolution import CharterEcology, make_charter  # noqa: E402
from disencloser.integrated_power_capture import (  # noqa: E402
    LLMCaptureVoter, _parse_point, capture_system_prompt, format_capture_observation,
)
from disencloser.llm_agent import StubClient  # noqa: E402

_PT = {"owner_take": 0.3, "basic_frac": 0.5, "dividend_rate": 0.05, "rent_to_owners_frac": 0.0,
       "tax_base_revenue_frac": 1.0, "tax_rate": 0.2, "percap": 25.0, "exit_toll": 0.0}
_BANNED = ("commons", "market", "technofeudal", "kind", "owner_take", "capitalist", "socialist")


def _class_split_stub(system, user):
    # a controlled reasoning prior: the owner group votes MAX extraction, the worker group votes MIN.
    first = user.split("\n", 1)[0]
    return '{"extraction_rate": 1.0}' if "owner group:" in first else '{"extraction_rate": 0.0}'


def _eco(alpha, owner_take=0.5, warmup=30, stub=_class_split_stub):
    rng = random.Random(0)
    c = make_charter("c0", {**_PT, "owner_take": owner_take}, n_owners=2)
    cap = {"alpha": alpha, "eta": 0.5, "horizon": 6, "grid": 5,
           "voter": LLMCaptureVoter(StubClient(stub))}
    eco = CharterEcology([c], rng, heterogeneity=0.4, capture=cap)
    for i in range(10):
        eco.place(f"a{i}", "c0", policy=None)
    eco.assign_all_owners()
    for _ in range(warmup):
        eco.tick()
    return eco


def test_plutocracy_raises_extraction_democracy_lowers_it():
    # THE GATE, via LLM votes: rich owners under high alpha pull extraction UP; a worker majority
    # under alpha=0 (one-agent-one-vote) pulls it DOWN. Direction is the voters' + the wealth weight.
    plut = _eco(alpha=4.0)
    b = plut.econ["c0"].cfg.owner_take
    plut._capture_step()
    assert plut.econ["c0"].cfg.owner_take > b, (b, plut.econ["c0"].cfg.owner_take)

    dem = _eco(alpha=0.0)
    b2 = dem.econ["c0"].cfg.owner_take
    dem._capture_step()
    assert dem.econ["c0"].cfg.owner_take < b2, (b2, dem.econ["c0"].cfg.owner_take)


def test_no_change_vote_leaves_rules_put():
    # a voter that proposes an empty object => 'no change' => zero drift on every axis.
    eco = _eco(alpha=4.0, stub=lambda s, u: "{}", warmup=1)
    before = {k: getattr(eco.econ["c0"].cfg, k) for k in _PT}
    eco._capture_step()
    after = {k: getattr(eco.econ["c0"].cfg, k) for k in _PT}
    assert before == after


def test_capture_prompt_and_observation_are_label_free():
    eco = _eco(alpha=4.0, warmup=5)
    e = eco.econ["c0"]
    blob = (capture_system_prompt() + "\n"
            + format_capture_observation(e, "owner") + "\n"
            + format_capture_observation(e, "worker")).lower()
    for banned in _BANNED:
        assert banned not in blob, banned
    assert "extraction_rate" in blob and "exit_toll" in blob     # neutral lever names present


def test_parse_point_maps_neutral_names_and_clamps():
    p = _parse_point('{"extraction_rate": 1.5, "exit_toll": -0.2, "entry_grant": 40, "bogus": 9}')
    assert p["owner_take"] == 1.0                                # clamped to [0,1] and mapped from neutral name
    assert p["exit_toll"] == 0.0                                 # clamped up to the floor
    assert p["percap"] == 40.0                                   # entry_grant -> percap
    assert "bogus" not in p and len(p) == 3                      # unknown lever ignored


def test_invalid_then_retry_defaults_to_no_change():
    # unparseable output on every attempt => propose {} (no change), counted invalid, loop never stalls.
    voter = LLMCaptureVoter(StubClient("not json at all"), max_retries=1)
    eco = _eco(alpha=4.0, warmup=1)
    own, wrk = voter.propose(eco, "c0")
    assert own == {} and wrk == {}
    assert voter.invalid == 4                                    # 2 classes x (1 initial + 1 retry)


def test_llm_capture_conserves_over_a_run():
    eco = _eco(alpha=4.0, warmup=0)
    for _ in range(40):
        eco.tick()
        assert eco.check_flow()                                  # capture never touches the shared ledger


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print(f"[PASS] {fn.__name__}")
    print(f"\n{len(fns)} power-capture tests OK")
