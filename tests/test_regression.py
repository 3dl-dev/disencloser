"""Stage-0 must still hold after the Stage-1 changes. Byte-identical is the bar:
the exit-neutrality gate should still report rel.diff = 0."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from disencloser.gates import gate_exit_neutrality, run_all  # noqa: E402


def test_stage0_gates_still_pass():
    for name, ok, detail in run_all():
        assert ok, f"{name} FAILED: {detail}"


def test_exit_neutrality_still_exact():
    name, ok, detail = gate_exit_neutrality()
    assert ok, detail
    assert "rel.diff=0.00e+00" in detail, f"neutrality drifted: {detail}"


if __name__ == "__main__":
    for fn in (test_stage0_gates_still_pass, test_exit_neutrality_still_exact):
        fn()
        print(f"[PASS] {fn.__name__}")
    print("regression OK")
