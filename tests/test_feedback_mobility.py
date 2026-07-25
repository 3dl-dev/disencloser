"""Power layer INC-3 — endogenous negative feedback (immiseration) + wealth-driven role
fluidity (ownership mobility). Mechanism tests only: immiseration decays productivity and makes
over-extraction hollow out its own base; mobility lets ownership emerge/abdicate by wealth. WHETHER
the resulting concentration is genuine rule-capture or a hoarding artifact is INC-6's job."""
import os
import random
import sys
from dataclasses import replace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from disencloser.integrated import IntegratedEconomy  # noqa: E402
from disencloser.integrated_evolution import CharterEcology, make_charter  # noqa: E402
from disencloser.ledger import Ledger  # noqa: E402

_FAIR = {"owner_take": 0.0, "basic_frac": 0.5, "dividend_rate": 0.05, "rent_to_owners_frac": 0.0,
         "tax_base_revenue_frac": 1.0, "tax_rate": 0.2, "percap": 25.0, "exit_toll": 0.0}
_OVER = {**_FAIR, "owner_take": 0.7}


def test_immiseration_off_is_byte_identical():
    # k=0 => factors never touched (homogeneous economy stays homogeneous)
    c = make_charter("c0", _OVER, n_owners=2)
    e = IntegratedEconomy(c, Ledger(), "c0", [f"a{i}" for i in range(10)])
    for _ in range(30):
        e.tick()
    assert e.factors == {}                              # no factor mutation at all
    assert e.check_flow()


def test_immiseration_decays_immiserated_workers_productivity():
    c = replace(make_charter("c0", _OVER, n_owners=2), immiseration_k=0.1)
    e = IntegratedEconomy(c, Ledger(), "c0", [f"a{i}" for i in range(10)])
    for _ in range(40):
        e.tick()
    factors = [e._factor(a) for a in e.workers]
    assert min(factors) < 0.9, factors                  # sustained deprivation decayed productivity
    assert all(f >= 0.1 for f in factors)               # never below the floor


def test_immiseration_makes_over_extraction_hollow_out():
    # the endogenous brake: an over-extracting charter with immiseration collapses its own base,
    # so the capture loop can reverse WITHOUT an exogenous rupture.
    def owner_wealth(k):
        c = replace(make_charter("c0", _OVER, n_owners=2), immiseration_k=k)
        e = IntegratedEconomy(c, Ledger(), "c0", [f"a{i}" for i in range(10)])
        for _ in range(80):
            e.tick()
        return e.metrics()["owner_mean"]
    assert owner_wealth(0.1) < 0.2 * owner_wealth(0.0)  # extraction self-destructs under feedback


def _fair_eco(mobility, seed=7, capture=None, n=10, ticks=120):
    rng = random.Random(seed)
    c = replace(make_charter("c0", _FAIR, n_owners=0), ownership_mobility=mobility)
    eco = CharterEcology([c], rng, heterogeneity=0.4, capture=capture)
    for i in range(n):
        eco.place(f"a{i}", "c0", policy=None)
    for _ in range(ticks):
        eco.tick()
    return eco


def test_mobility_off_keeps_roles_fixed():
    eco = _fair_eco(mobility=0.0)
    assert len(eco.econ["c0"].owners) == 0              # a fair (n_owners=0) start stays ownerless
    assert eco.check_flow()


def test_mobility_promotes_a_rich_worker_into_ownership():
    rng = random.Random(0)
    c = replace(make_charter("c0", _FAIR, n_owners=0), ownership_mobility=1.0)
    eco = CharterEcology([c], rng, heterogeneity=0.4)
    for i in range(6):
        eco.place(f"a{i}", "c0", policy=None)
    for _ in range(10):
        eco.tick()
    assert len(eco.econ["c0"].owners) >= 1              # wealth bought into ownership
    assert eco.check_flow()


def test_mobility_abdicates_idle_owners():
    # with owner_take=0, owning pays nothing (idle poor) => owners abdicate faster than promotion
    # refills, draining the owner class from its initial 2.
    rng = random.Random(1)
    c = replace(make_charter("c0", _FAIR, n_owners=2), ownership_mobility=1.0)
    eco = CharterEcology([c], rng, heterogeneity=0.4)
    for i in range(8):
        eco.place(f"a{i}", "c0", policy=None)
    eco.assign_all_owners()
    assert len(eco.econ["c0"].owners) == 2
    for _ in range(6):
        eco.tick()
    assert len(eco.econ["c0"].owners) <= 1              # idle ownership is not a stable class


def test_owner_take_capture_reachable_from_fair_start():
    # D1 REGRESSION: before the fix, _mobility_step promoted role='owner' WITHOUT updating
    # cfg.n_owners, so the capture rollout clone saw owner_take>0 on an ownerless charter (n_owners
    # still 0) and coerced owner_take->0 forever — the extraction channel was DEAD-BY-CONSTRUCTION
    # once ownership was endogenous. With n_owners kept live, a rich worker who buys in becomes a
    # real owner whose wealth^alpha weight pulls owner_take UP. Assert the channel is LIVE.
    cap = {"alpha": 4.0, "eta": 0.5, "horizon": 6, "grid": 5, "every": 4}
    fluid = _fair_eco(mobility=0.05, capture=cap, ticks=160)
    e = fluid.econ["c0"]
    assert e.cfg.n_owners == len(e.owners)                 # config owner count stays synced to roles
    assert e.cfg.owner_take > 0.1, e.cfg.owner_take        # extraction is REACHABLE (was pinned ~0)
    assert fluid.check_flow()

    # control: with FIXED roles (mobility 0) the same capture pressure leaves an ownerless charter
    # de-extracted — so the reachability above is opened by endogenous ownership, not handed free.
    fixed = _fair_eco(mobility=0.0, capture=cap, ticks=160)
    assert len(fixed.econ["c0"].owners) == 0
    assert fixed.econ["c0"].cfg.owner_take < 0.1, fixed.econ["c0"].cfg.owner_take


def test_endogenous_concentration_reachable_only_with_mobility():
    # THE CRUX (directional). Same fair start + same capture pressure. Fixed roles stay fair;
    # role fluidity makes concentration REACHABLE. Adversarial verification (task w8953cl21)
    # resolved that the concentration is LIVE rentier capture, NOT a hoarding artifact — pre-D1 it
    # rode rent_to_owners_frac because owner_take was coerced dead in the rollout clone; post-D1
    # owner_take is a live channel too (see test_owner_take_capture_reachable_from_fair_start). This
    # test only asserts the directional baseline: fixed roles do NOT concentrate while the fluid one CAN.
    cap = {"alpha": 4.0, "eta": 0.5, "horizon": 6, "grid": 5, "every": 4}
    fixed = _fair_eco(mobility=0.0, capture=cap)
    fluid = _fair_eco(mobility=0.05, capture=cap)
    g_fixed = fixed.econ["c0"].metrics()["gini"]
    g_fluid = fluid.econ["c0"].metrics()["gini"]
    assert len(fixed.econ["c0"].owners) == 0            # fair start stays fair under fixed roles
    assert g_fluid > g_fixed + 0.1, (g_fixed, g_fluid)  # fluidity makes concentration reachable


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print(f"[PASS] {fn.__name__}")
    print(f"\n{len(fns)} feedback/mobility tests OK")
