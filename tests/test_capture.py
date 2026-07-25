"""Power layer INC-2 — multi-tick rollout best-response capture. The direction field is a
theorem about the model's OWN income (owners best-respond toward extraction, workers away from
it), aggregated by wealth^alpha: alpha=0 de-extracts (majority workers), high alpha + rich
owners captures up. Rollouts never touch the shared ledger. Off-state is byte-identical."""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from disencloser.integrated import IntegratedEconomy  # noqa: E402
from disencloser.integrated_evolution import (  # noqa: E402
    INSTITUTION_AXES, CharterEcology, IncomeSeeker, make_charter, seed_charters,
)
from disencloser.ledger import Ledger  # noqa: E402

_PT = {"owner_take": 0.3, "basic_frac": 0.5, "dividend_rate": 0.05, "rent_to_owners_frac": 0.0,
       "tax_base_revenue_frac": 1.0, "tax_rate": 0.2, "percap": 25.0, "exit_toll": 0.0}


def _charter_eco(owner_take=0.3, n=10, capture=None, warmup=15):
    rng = random.Random(0)
    c = make_charter("c0", {**_PT, "owner_take": owner_take}, n_owners=2)
    eco = CharterEcology([c], rng, heterogeneity=0.4, capture=capture)
    for i in range(n):
        eco.place(f"a{i}", "c0", policy=None)      # no policy => no migration confound
    eco.assign_all_owners()
    for _ in range(warmup):
        eco.tick()
    return eco


def test_capture_none_is_byte_identical():
    eco = _charter_eco(capture=None, warmup=20)
    assert eco.econ["c0"].cfg.owner_take == 0.3    # never drifted
    assert eco.check_flow()


def test_rollout_does_not_touch_shared_ledger():
    eco = _charter_eco(warmup=10)
    cur = eco.econ["c0"].currency
    before = {a: eco.ledger.balance(cur, a) for a in eco.econ["c0"].agents}
    before_infra, before_tech = eco.econ["c0"].infra, eco.econ["c0"].tech
    eco._rollout_class_incomes("c0", "owner_take", 0.9, H=8)   # a big hypothetical change
    after = {a: eco.ledger.balance(cur, a) for a in eco.econ["c0"].agents}
    assert before == after                          # the real ledger is untouched
    assert (eco.econ["c0"].infra, eco.econ["c0"].tech) == (before_infra, before_tech)
    assert eco.econ["c0"].cfg.owner_take == 0.3     # and the real config too


def test_best_response_owner_take_matches_analytics():
    # THE GATE: the rollout says owners prefer HIGH extraction, workers LOW — and that matches a
    # direct finite-difference of the model's own tick() income. Direction is measured, not set.
    eco = _charter_eco(owner_take=0.3, warmup=15)
    own_pref, wrk_pref = eco.best_response("c0", "owner_take", H=8, grid=6)
    assert own_pref > wrk_pref, (own_pref, wrk_pref)
    assert own_pref >= 0.75 and wrk_pref <= 0.25, (own_pref, wrk_pref)

    def owner_income_at(ot):
        cc = make_charter("cx", {**_PT, "owner_take": ot}, n_owners=2)
        e = IntegratedEconomy(cc, Ledger(), "cx", [f"a{i}" for i in range(10)])
        for _ in range(15):
            e.tick()
        return e.income.get("owner", 0.0)
    assert owner_income_at(0.5) > owner_income_at(0.1)   # d(owner income)/d(owner_take) > 0


def test_alpha_zero_de_extracts_high_alpha_captures():
    # alpha=0 (one-agent-one-vote): the 8 workers outweigh the 2 owners => owner_take drifts DOWN.
    dem = _charter_eco(owner_take=0.5, capture={"alpha": 0.0, "eta": 0.5, "horizon": 6, "grid": 5})
    before = dem.econ["c0"].cfg.owner_take
    dem._capture_step()
    assert dem.econ["c0"].cfg.owner_take < before - 1e-6, (before, dem.econ["c0"].cfg.owner_take)

    # high alpha + owners who accumulated wealth (30 ticks at owner_take=0.5): capital buys might,
    # owner_take drifts UP toward the owners' preferred corner.
    plut = _charter_eco(owner_take=0.5, warmup=30,
                        capture={"alpha": 4.0, "eta": 0.5, "horizon": 6, "grid": 5})
    before2 = plut.econ["c0"].cfg.owner_take
    plut._capture_step()
    assert plut.econ["c0"].cfg.owner_take > before2 + 1e-6, (before2, plut.econ["c0"].cfg.owner_take)


def test_capture_conserves_and_axes_stay_in_bounds():
    rng = random.Random(2)
    charters = seed_charters(rng, n_random=2)       # 5 charters
    eco = CharterEcology(charters, rng, heterogeneity=0.4,
                         capture={"alpha": 2.0, "eta": 0.3, "horizon": 5, "grid": 4, "every": 5})
    for i in range(15):
        eco.place(f"a{i}", eco.charters[i % len(eco.charters)], policy=IncomeSeeker())
    eco.assign_all_owners()
    for _ in range(25):
        eco.tick()
    assert eco.check_flow()                          # capture never touched the real ledger
    for cid, e in eco.econ.items():
        for axis, (lo, hi) in INSTITUTION_AXES.items():
            assert lo - 1e-9 <= getattr(e.cfg, axis) <= hi + 1e-9, (cid, axis)


def test_sovereign_ceiling_caps_capture():
    # a ceiling on owner_take blocks the plutocratic drift from exceeding it (INC-4 hook, tested now)
    plut = _charter_eco(owner_take=0.5, warmup=30,
                        capture={"alpha": 4.0, "eta": 0.9, "horizon": 6, "grid": 5,
                                 "ceilings": {"owner_take": 0.55}})
    plut._capture_step()
    assert plut.econ["c0"].cfg.owner_take <= 0.55 + 1e-9


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print(f"[PASS] {fn.__name__}")
    print(f"\n{len(fns)} capture tests OK")
