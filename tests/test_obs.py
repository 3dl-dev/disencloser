"""S1-obs: observation + action schema, validation, extraction, cache-split.

No LLM here — just the interface contract that scripted and LLM policies share.
Structured output must survive Forge's rejection of json_schema, so we test the
validate-and-extract path, and we test that the cacheable stable prefix really is
constant across ticks (the property that makes per-tick LLM calls affordable)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from disencloser.build import build_two_economy  # noqa: E402
from disencloser.observation import (  # noqa: E402
    build_observation, dynamic_tail, extract_action, normalize_action,
    stable_prefix, to_order, validate_action,
)
from disencloser.sovereignty import CommonsPolicy  # noqa: E402

# a minimal observation: agent sits in "commons", may migrate to "market"
OBS = {
    "you": {"sovereignty": "commons"},
    "legal_actions": {"migrate": {"to": ["market"]}},
}


def test_validate_accepts_legal_actions():
    for act in ({"type": "trade", "sell_qty": 10, "buy_want": 10, "buy_budget": 20},
                {"type": "hold"},
                {"type": "migrate", "to": "market"}):
        ok, err = validate_action(act, OBS)
        assert ok, f"{act} rejected: {err}"


def test_validate_rejects_illegal_actions():
    bad = [
        {"type": "migrate", "to": "commons"},        # current sovereignty
        {"type": "migrate", "to": "atlantis"},       # unknown target
        {"type": "trade", "sell_qty": -1, "buy_want": 0, "buy_budget": 0},
        {"type": "trade", "sell_qty": "x", "buy_want": 0, "buy_budget": 0},
        {"type": "trade", "sell_qty": True, "buy_want": 0, "buy_budget": 0},
        {"type": "trade", "sell_qty": float("nan"), "buy_want": 0, "buy_budget": 0},
        {"type": "trade", "sell_qty": float("inf"), "buy_want": 0, "buy_budget": 0},
        {"type": "frobnicate"},
        "not even a dict",
        {"type": "trade", "buy_want": 0, "buy_budget": 0},   # missing sell_qty
        {"type": "trade", "sell_qty": 1, "buy_want": 1, "buy_budget": 1, "x": 9},
        {"type": "hold", "sneaky": 1},                # unexpected key on hold
        {"type": "migrate", "to": "market", "extra": 1},
    ]
    for act in bad:
        ok, _ = validate_action(act, OBS)
        assert not ok, f"{act} wrongly accepted"


def test_extract_action_from_messy_text():
    assert extract_action('my move: {"type":"hold"} ok') == {"type": "hold"}
    assert extract_action({"type": "hold"}) == {"type": "hold"}
    # a brace in prose before the real object must not defeat extraction
    assert extract_action('note {not json} then {"type":"hold"}') == {"type": "hold"}
    # FIRST object wins when two are present
    assert extract_action('{"type":"hold"} {"type":"migrate","to":"x"}') \
        == {"type": "hold"}
    # non-str / non-dict input must raise ValueError (never TypeError)
    for junk in ("no json here", '{"type": broken}', 42, None, ["x"], True):
        try:
            extract_action(junk)
            assert False, f"expected ValueError on {junk!r}"
        except ValueError:
            pass


def test_normalize_strips_model_chatter():
    a = normalize_action(
        {"type": "trade", "sell_qty": 1, "buy_want": 1, "buy_budget": 1, "reason": "x"})
    assert a == {"type": "trade", "sell_qty": 1, "buy_want": 1, "buy_budget": 1}
    ok, err = validate_action(a, OBS)          # normalized action now validates
    assert ok, err
    # unknown type passes through unchanged so validate_action can still reject it
    assert normalize_action({"type": "weird", "z": 1}) == {"type": "weird", "z": 1}
    assert normalize_action("not a dict") == "not a dict"


def test_to_order_mapping():
    o = to_order({"type": "trade", "sell_qty": 3, "buy_want": 4, "buy_budget": 5})
    assert (o.sell_qty, o.buy_want, o.buy_budget) == (3, 4, 5)
    for act in ({"type": "hold"}, {"type": "migrate", "to": "market"}):
        o = to_order(act)
        assert (o.sell_qty, o.buy_want, o.buy_budget) == (0, 0, 0)


def test_stable_prefix_is_constant_across_ticks():
    w = build_two_economy(CommonsPolicy(demurrage=0.1, dividend=True), 20, 1)
    before = stable_prefix(w)
    w.run(10)
    assert stable_prefix(w) == before   # cacheable: unchanged for the whole run


def test_observation_shape():
    w = build_two_economy(CommonsPolicy(demurrage=0.1, dividend=True), 20, 1)
    w.run(3)
    a = w.members["commons"][0]
    obs = build_observation(w, a)
    assert set(obs) >= {"tick", "you", "economies", "legal_actions"}
    assert set(obs["economies"]) == {"commons", "market"}
    assert obs["you"]["sovereignty"] == "commons"
    assert obs["legal_actions"]["migrate"]["to"] == ["market"]  # excludes own
    assert obs["economies"]["commons"]["is_commons"] is True
    assert obs["economies"]["market"]["policy"] is None
    ok, err = validate_action({"type": "migrate", "to": "market"}, obs)
    assert ok, err
    assert isinstance(dynamic_tail(obs), str) and dynamic_tail(obs)


if __name__ == "__main__":
    for fn in (test_validate_accepts_legal_actions,
               test_validate_rejects_illegal_actions,
               test_extract_action_from_messy_text,
               test_to_order_mapping,
               test_stable_prefix_is_constant_across_ticks,
               test_observation_shape):
        fn()
        print(f"[PASS] {fn.__name__}")
    print("obs OK")
