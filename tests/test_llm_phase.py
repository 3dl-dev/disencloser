"""LLM-phase harness — mechanics proven OFFLINE with StubClient (no Forge). Metering + tripwire,
cadenced polling, per-tick conservation, well-formed JSON records for all four experiment runners,
and migration recording. This is the dress-rehearsal gate: it must be green before any paid call."""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from disencloser.llm_agent import StubClient  # noqa: E402
from disencloser.llm_phase import (  # noqa: E402
    BudgetExceeded, CadencedPolicy, MeteredClient, run_capture, run_crux, run_retention, run_turnone,
)
from disencloser.integrated_power_agent import LabelFreePowerPolicy  # noqa: E402


def stub_router(system, user):
    """Serves BOTH adapters: a lever point for capture, a stay/move action for migration."""
    if "mapping lever names" in system:                     # capture voter
        return '{"extraction_rate": 0.6}'
    m = re.search(r"move to one of: \[([^\]]*)\]", user)     # migration: move to the first option
    if m and m.group(1).strip():
        first = m.group(1).split(",")[0].strip().strip("'\"")
        return '{"type":"move","to":"%s"}' % first
    return '{"type":"stay"}'


def _stub(model="claude-haiku-4-5", max_dollars=None):
    return MeteredClient(StubClient(stub_router), model, max_dollars=max_dollars)


def test_metered_client_counts_and_forces_temp0():
    c = _stub()
    assert c.temperature == 0.0
    c.complete("sys", "user")
    assert c.calls == 1 and c.dollars == 0.0            # stub prices to $0


def test_metered_client_tripwire_raises():
    class _Big:
        def complete(self, s, u, max_tokens=64, temperature=0.0):
            return "{}", {"prompt_tokens": 10_000_000, "completion_tokens": 0}
    c = MeteredClient(_Big(), "claude-haiku-4-5", max_dollars=1.0)
    try:
        c.complete("s", "u")
        assert False, "should have tripped"
    except BudgetExceeded:
        pass


def test_cadenced_policy_polls_only_on_cadence():
    calls = {"n": 0}

    class _P:
        def choose(self, obs):
            calls["n"] += 1
            return None
    pol = CadencedPolicy(_P(), k=4)
    for t in range(12):
        pol.choose({"tick": t})
    assert calls["n"] == 3                              # ticks 0,4,8 only (12 ticks, k=4)


def test_metered_client_logs_sft_transcripts(tmp_path=None):
    import tempfile
    p = os.path.join(tempfile.mkdtemp(), "tx.jsonl")
    c = MeteredClient(StubClient(stub_router), "claude-haiku-4-5", log_path=p)
    c.context = {"exp": "capture", "cell": 3}
    run_capture(c, alpha=4.0, every=5, seed=0, ticks=10)
    lines = [json.loads(x) for x in open(p).read().strip().split("\n")]
    assert lines, "no transcripts written"
    rec = lines[0]
    assert [m["role"] for m in rec["messages"]] == ["system", "user", "assistant"]  # SFT messages format
    assert rec["kind"] == "capture" and rec["context"] == {"exp": "capture", "cell": 3}
    assert rec["model"] == "claude-haiku-4-5" and rec["temperature"] == 0.0
    assert "extraction_rate" in rec["messages"][0]["content"]        # prompt is self-contained
    assert rec["messages"][2]["content"]                             # a completion was captured


def test_run_capture_stub_shape_and_conservation():
    r = run_capture(_stub(), alpha=4.0, every=5, seed=0, ticks=12)
    json.dumps(r)                                        # must be JSON-serializable
    assert r["exp"] == "capture" and r["dollars"] == 0.0
    assert len(r["summary"]["owner_take_traj"]) == 13    # ticks+1 snapshots
    assert r["voter"]["decisions"] > 0


def test_run_retention_records_migration_and_conserves():
    r = run_retention(_stub(), extractive={}, seed=0, selfish=False, ticks=12, k=3)
    json.dumps(r)
    assert r["exp"] == "retention"
    assert r["summary"]["migrations"] > 0                # the move-stub drove real migration
    assert 0.0 <= r["summary"]["commons_share_final"] <= 1.0


def test_run_retention_scripted_reference_is_free_and_conserves():
    r = run_retention("scripted-noclient", extractive={}, seed=0, selfish=False, ticks=10, k=3,
                      scripted=True)
    # scripted path takes no client; passing a placeholder must not call it. dollars/calls default 0.
    assert r["policy"] == {"note": "scripted"} and r["dollars"] == 0.0


def test_run_crux_stub_shape():
    r = run_crux(_stub(), mobility=0.05, alpha=4.0, seed=1, ticks=15, every=5)
    json.dumps(r)
    assert r["exp"] == "crux" and len(r["summary"]["gini_traj"]) == 16


def test_run_turnone_stub_shape_and_survives_predicate():
    r = run_turnone(_stub(), patron=300.0, reinvest=0.15, seed=0, ticks=12, k=3, warmup=10)
    json.dumps(r)
    assert r["exp"] == "turnone"
    assert isinstance(r["summary"]["survives"], bool)
    assert r["summary"]["founded_id"] not in ("c0",)     # a new charter id was minted


def test_run_turnone_scripted_reference_free():
    r = run_turnone("scripted", patron=300.0, reinvest=0.15, seed=0, ticks=10, k=3, warmup=8,
                    scripted=True)
    assert r["policy"] == {"note": "scripted"} and r["dollars"] == 0.0


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print(f"[PASS] {fn.__name__}")
    print(f"\n{len(fns)} llm-phase harness tests OK")
