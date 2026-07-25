"""Power layer INC-4 — turn-one injectors. Aligned capital (founder_capital_frac + patron),
a sovereign (ceilings / redistribution / one-agent-one-vote mandate), and an ADDITIVE rupture
that compresses the incumbent's capital lead. All conserve every tick."""
import os
import random
import sys
from dataclasses import replace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from disencloser.integrated_evolution import (  # noqa: E402
    POWER_SUBSTRATE, CharterEcology, make_charter,
)

_PT = {"owner_take": 0.3, "basic_frac": 0.5, "dividend_rate": 0.05, "rent_to_owners_frac": 0.0,
       "tax_base_revenue_frac": 1.0, "tax_rate": 0.2, "percap": 25.0, "exit_toll": 0.0}
_CAP = {"alpha": 4.0, "eta": 0.5, "horizon": 6, "grid": 5, "every": 4}


def _incumbent(n=10, warmup=20, **eco_kw):
    rng = random.Random(0)
    c = make_charter("c0", _PT, n_owners=2, substrate=POWER_SUBSTRATE)
    eco = CharterEcology([c], rng, heterogeneity=0.4, **eco_kw)
    for i in range(n):
        eco.place(f"a{i}", "c0", policy=None)
    eco.assign_all_owners()
    for _ in range(warmup):
        eco.tick()
    return eco


def test_found_from_nothing_capitalized_by_injectors_conserves():
    eco = _incumbent()
    cap_before_founding = sum(eco.ledger.balance(e.currency, e.capital) for e in eco.econ.values())
    cid = eco.found_charter(_PT, n_owners=0, substrate=POWER_SUBSTRATE, founders_from=["c0"],
                            n_founders=3, founder_capital_frac=0.5, patron_endowment=100.0)
    e = eco.econ[cid]
    assert e.cfg.infra0 == 0.2 and e.cfg.capital0 == 0.0        # founded from nothing
    kcap = eco.ledger.balance(e.currency, e.capital)
    assert kcap >= 100.0                                        # patron + founder capital present
    assert eco.check_flow()                                     # conserves (transfer + tracked mint)
    assert eco.population(cid) >= 1


def test_sovereign_owner_take_cap_binds_under_capture():
    # capture pressure would push owner_take up; the sovereign ceiling holds it down.
    free = _incumbent(capture=_CAP)
    capped = _incumbent(capture=_CAP, sovereign={"owner_take_cap": 0.35})
    for _ in range(24):
        free.tick()
        capped.tick()
    assert capped.econ["c0"].cfg.owner_take <= 0.35 + 1e-9
    assert capped.check_flow()


def test_sovereign_redistribution_lowers_gini_and_conserves():
    plain = _incumbent(warmup=40)
    redis = _incumbent(warmup=40, sovereign={"redistribution_rate": 0.15})
    assert redis.econ["c0"].metrics()["gini"] < plain.econ["c0"].metrics()["gini"]
    assert redis.check_flow()


def test_sovereign_alpha_mandate_forces_de_extraction():
    # high global alpha + rich owners would capture up; a one-agent-one-vote mandate (alpha_cap=0)
    # makes the charter de-extract like a democracy instead.
    plut = _incumbent(warmup=30)
    plut.capture = _CAP
    before = plut.econ["c0"].cfg.owner_take
    plut._capture_step()
    assert plut.econ["c0"].cfg.owner_take > before                # plutocratic capture rises

    mand = _incumbent(warmup=30, sovereign={"alpha_cap": 0})
    mand.capture = _CAP
    b2 = mand.econ["c0"].cfg.owner_take
    mand._capture_step()
    assert mand.econ["c0"].cfg.owner_take < b2                    # mandate de-extracts


def _K(eco, cid):
    e = eco.econ[cid]
    return eco.ledger.balance(e.currency, e.capital)


def _two_charter_rupture(k0, k1, magnitude):
    """c0 founded first (the incumbent by age), c1 founded LATER (higher founding stamp). Capital
    stocks set exactly via capital0 so the rupture logic is exercised without econ-dynamics noise;
    prob=1 so a direct _rupture_step() fires."""
    rng = random.Random(1)
    c0 = make_charter("c0", _PT, n_owners=2, substrate=dict(POWER_SUBSTRATE, capital0=k0))
    eco = CharterEcology([c0], rng, heterogeneity=0.4,
                         rupture={"magnitude": magnitude, "prob": 1.0, "infra_hit": 0.5})
    for i in range(6):
        eco.place(f"a{i}", "c0", policy=None)
    eco.tick_no = 5                                    # advance so c1 is founded 'later'
    c1 = make_charter("c1", _PT, n_owners=2, substrate=dict(POWER_SUBSTRATE, capital0=k1))
    eco._add_charter(c1)
    for i in range(6, 10):
        eco.place(f"a{i}", "c1", policy=None)
    return eco


def test_rupture_targets_incumbent_by_age_not_max_capital():
    # D3 REGRESSION (the exact bug): a patron-boosted alternative (c1) is founded LATER and holds
    # MORE @capital than the older incumbent (c0). The old max-@capital rule would attack c1 — the
    # very alternative the rupture exists to aid. Targeting by founding age picks c0 (oldest); since
    # c0 has no lead over c1 the rupture is correctly INERT — and crucially c1 is NEVER attacked.
    eco = _two_charter_rupture(k0=200.0, k1=400.0, magnitude=150.0)
    assert eco.founded_order["c0"] < eco.founded_order["c1"]    # c0 is the true (older) incumbent
    assert _K(eco, "c1") > _K(eco, "c0")                        # yet c1 is the max-@capital holder
    before1 = _K(eco, "c1")
    eco._rupture_step()
    assert _K(eco, "c1") == before1                            # the alternative is PROTECTED, not attacked
    assert eco.check_flow()


def test_rupture_caps_damage_at_gap_no_inverted_dominance():
    # D3 REGRESSION (the overshoot): incumbent leads (300 vs 200) and the magnitude (1000) alone
    # would knock it far BELOW the alternative — an inverted dominance the additive rupture must not
    # manufacture. Damage is capped at the lead (gap=100), so c0 lands exactly at parity with c1.
    eco = _two_charter_rupture(k0=300.0, k1=200.0, magnitude=1000.0)
    before0, before1 = _K(eco, "c0"), _K(eco, "c1")
    eco._rupture_step()
    after0, after1 = _K(eco, "c0"), _K(eco, "c1")
    assert after1 == before1                          # only the incumbent is hit
    assert after0 < before0                           # the incumbent's lead was compressed
    assert abs(after0 - before1) < 1e-6               # compressed exactly to parity (ratio -> 1)
    assert after0 >= before1 - 1e-6                   # never overshot into inverted dominance
    assert eco.check_flow()


def test_rupture_compresses_turn_one_incumbent_ratio_via_tick_path():
    # End-to-end via tick(): a matured incumbent (c0) plus a commons (c1) FOUNDED-FROM-NOTHING and
    # underwritten by a patron — a genuine turn-one alternative, NOT preselected below by a rigged
    # capital0 (that preselection is what made the old 'compress toward 1' assertion trivial). A large
    # magnitude would overshoot; the gap cap lands the incumbent at parity with the founded commons.
    rng = random.Random(0)
    inc = make_charter("c0", _PT, n_owners=2, substrate=POWER_SUBSTRATE)
    eco = CharterEcology([inc], rng, heterogeneity=0.4,
                         rupture={"magnitude": 1000.0, "tick": 25, "infra_hit": 0.5})
    for i in range(10):
        eco.place(f"a{i}", "c0", policy=None)
    eco.assign_all_owners()
    for _ in range(20):
        eco.tick()
    alt = eco.found_charter(_PT, n_owners=2, substrate=POWER_SUBSTRATE, founders_from=["c0"],
                            n_founders=3, patron_endowment=250.0)

    def ratio():
        return _K(eco, "c0") / max(_K(eco, alt), 1e-9)
    while eco.tick_no < 25:
        eco.tick()
    before = ratio()
    eco.tick()                                        # tick 25 fires the scheduled rupture
    after = ratio()
    assert after < before, (before, after)            # the incumbent's lead was compressed
    assert _K(eco, "c0") >= _K(eco, alt) - 1e-6       # but not inverted below the founded alternative
    assert eco.check_flow()


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print(f"[PASS] {fn.__name__}")
    print(f"\n{len(fns)} turn-one tests OK")
