"""Regression tests for the two conservation findings from Wave-1 verification.

Finding 1 (HIGH): the dividend split paid share=pool/n to each of n members; float
accumulation made the final transfer overdraw the pool by >1e-9 and raise, aborting
the run. Latent at the shipped issuance (I=1) but fired under sustained elevated
issuance (~tick 9.5k at I=100). Fixed by paying the last member the exact remainder.

Finding 3 (MED): check_conservation used a fixed 1e-6 absolute tolerance that
spuriously failed at large currency supply. Fixed with a magnitude-relative
tolerance."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from disencloser.build import build_two_economy  # noqa: E402
from disencloser.ledger import Ledger  # noqa: E402
from disencloser.sovereignty import CommonsPolicy  # noqa: E402


def test_dividend_survives_sustained_high_issuance():
    # I=100 crashed at ~tick 9543 before the fix; run well past that and require
    # both currencies conserved on every tick.
    w = build_two_economy(
        CommonsPolicy(issuance=100.0, demurrage=0.1, dividend=True), n=40, seed=1)
    w.run(12000)
    assert len(w.history) == 12000
    assert all(s["commons"]["conserved"] and s["market"]["conserved"]
               for s in w.history)


def test_conservation_tolerance_scales_with_supply():
    # Exactly-conserving transfers at a large supply: sum() accumulates float
    # error that would trip a fixed 1e-6 epsilon; the relative tolerance must not
    # report a false conservation failure.
    led = Ledger()
    for i in range(60):
        led.mint("X", f"a{i}", 3.3e10 + i)          # large, uneven supply
    for i in range(5000):
        led.transfer("X", f"a{i % 60}", f"a{(i * 7 + 1) % 60}", 12345.678901234)
    assert led.check_conservation("X")


if __name__ == "__main__":
    for fn in (test_dividend_survives_sustained_high_issuance,
               test_conservation_tolerance_scales_with_supply):
        fn()
        print(f"[PASS] {fn.__name__}")
    print("conservation OK")
