"""Stage 2 increment 5: search-harness plumbing + propaganda instrumentation,
validated offline with StubClient (no spend)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from disencloser.integrated_agent import LLMIntegratedPolicy, StubClient  # noqa: E402
from disencloser.integrated_search import build_world, instrument  # noqa: E402


def _factory(script):
    return lambda: LLMIntegratedPolicy(StubClient(script))


def test_stay_gives_full_retention_and_conserves():
    w, pols, initial = build_world({}, {"mobility_rate": 0.3}, 4, 4, 2,
                                   _factory('{"type":"stay"}'), seed=1, max_workers=1)
    w.run(6)
    r = instrument(w, initial)
    assert r["worker_started"] == 4 and r["commons_started"] == 4
    assert r["worker_retention"] == 1.0          # everyone kept betting (stub: stay)
    assert r["commons_retention"] == 1.0
    assert r["actual_mobility"] >= 0
    assert w.check_flow()
    # owners are structural (no policy) -> only members+workers decided
    assert len(pols) == 8


def test_workers_can_flee_to_commons():
    w, _, initial = build_world({}, {}, 2, 4, 2,
                                _factory('{"type":"migrate","to":"commons"}'),
                                seed=1, max_workers=1)
    w.run(4)
    r = instrument(w, initial)
    assert r["worker_retention"] < 1.0           # workers left the market
    assert r["commons_end"] > r["commons_start"]  # commons grew
    assert w.check_flow()


if __name__ == "__main__":
    for fn in (test_stay_gives_full_retention_and_conserves,
               test_workers_can_flee_to_commons):
        fn()
        print(f"[PASS] {fn.__name__}")
    print("integrated search (inc 5) OK")
