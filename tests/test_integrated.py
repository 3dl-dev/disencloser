"""Stage 2 increment 1: the two economies must come out true-to-form, and the
structural invariants must block any Goodhart config that would quietly make the
market benign or the commons extractive."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from disencloser.integrated import EconomyConfig, IntegratedEconomy  # noqa: E402
from disencloser.ledger import Ledger  # noqa: E402


def _run(cfg, n_agents=10, ticks=50):
    ids = [f"a{i}" for i in range(n_agents)]
    e = IntegratedEconomy(cfg, Ledger(), "C", ids)
    e.run(ticks)
    return e


def test_technofeudal_is_extractive_and_unequal():
    e = _run(EconomyConfig.technofeudal())
    m = e.metrics()
    assert m["gini"] > 0.4, m                     # concentrated
    assert m["owner_mean"] > 5 * max(m["worker_mean"], 1.0), m   # extraction upward
    assert m["worker_mean"] < m["owner_mean"], m  # workers immiserated
    assert e.check_flow()


def test_commons_has_a_floor_and_low_inequality():
    e = _run(EconomyConfig.commons())
    m = e.metrics()
    assert m["gini"] < 0.15, m                     # egalitarian
    assert m["min_wealth"] > 0, m                  # nobody destitute — a real floor
    assert e.check_flow()


def test_commons_beats_technofeudal_for_the_median():
    # the whole thesis in one line: the typical agent is materially better off in
    # the commons than the median (worker) in technofeudalism.
    c = _run(EconomyConfig.commons()).metrics()
    t = _run(EconomyConfig.technofeudal()).metrics()
    assert c["min_wealth"] > t["worker_mean"], (c, t)


def test_rent_deepens_technofeudalism_and_is_neutral_in_commons():
    tf0 = _run(EconomyConfig.technofeudal(base_rent=0.0)).metrics()
    tf1 = _run(EconomyConfig.technofeudal()).metrics()
    assert tf1["owner_mean"] > tf0["owner_mean"], (tf0, tf1)   # rent -> owners (2nd extraction)
    assert tf1["worker_mean"] <= tf0["worker_mean"] + 1e-6, (tf0, tf1)  # workers no better
    c0 = _run(EconomyConfig.commons(base_rent=0.0)).metrics()
    c1 = _run(EconomyConfig.commons()).metrics()
    assert abs(c1["min_wealth"] - c0["min_wealth"]) < 1e-6, (c0, c1)   # socialized -> neutral
    assert c1["gini"] < 0.05


def test_technofeudalism_starves_public_goods():
    # profit tax under-collects (value sheltered in rent) -> infrastructure decays;
    # the commons' revenue tax funds it robustly. Emergent, not asserted.
    c = _run(EconomyConfig.commons()).metrics()
    t = _run(EconomyConfig.technofeudal()).metrics()
    assert c["infra"] > 0.9, c
    assert t["infra"] < 0.5, t
    assert c["infra"] > t["infra"] + 0.3, (c, t)


def test_commons_floor_holds_under_any_rent():
    # regression for the tax-off-the-top fix: even when commercial rent would eat
    # all firm income, the robust gross-revenue tax still funds infrastructure and
    # rent returns via the dividend, so nobody is destitute and infra survives.
    for rent in (0.0, 4.0, 10.0, 30.0):
        m = _run(EconomyConfig.commons(base_rent=rent)).metrics()
        assert m["min_wealth"] > 0, (rent, m)     # the floor is real
        assert m["infra"] > 0.9, (rent, m)        # public goods stay funded


def test_capital_depreciation_gives_equilibrium_and_collapse():
    # entropy's cut: with adequate reinvestment capital plateaus (a real
    # equilibrium — production is no longer a free lunch); under-reinvestment
    # cannibalizes the capital stock and output collapses.
    def run(reinvest, ticks=200):
        cfg = EconomyConfig.commons(capital0=300, capital_per_worker=25,
                                    depreciation=0.04, reinvest_rate=reinvest)
        e = IntegratedEconomy(cfg, Ledger(), "C", [f"a{i}" for i in range(10)])
        e.run(ticks)
        return e
    healthy, collapsed = run(0.15), run(0.03)
    assert healthy.metrics()["capital"] > 200 and healthy.check_flow()
    assert collapsed.metrics()["capital"] < 20            # base cannibalized
    assert collapsed.metrics()["mean_wealth"] < 10        # output collapsed to ~0
    assert collapsed.check_flow()


def test_innovation_tech_equilibrates_and_never_runs_away():
    # with obsolescence, tech reaches an equilibrium (innovation inflow == decay)
    # instead of compounding to infinity; and even with no obsolescence the hard
    # cap backstops so tech stays finite (no overflow, no nan gini, no crash).
    def run(obs, ticks=300):
        cfg = EconomyConfig.commons(rd_cost=1.0, rd_success_prob=0.3,
                                    innovation_boost=0.1, tech_obsolescence=obs,
                                    rd_public_fraction=0.5)
        e = IntegratedEconomy(cfg, Ledger(), "C", [f"a{i}" for i in range(10)])
        e.run(ticks)
        return e
    eq = run(0.05)
    m = eq.metrics()
    assert 1.0 < m["tech"] < 200 and m["tech"] == m["tech"]      # bounded, not nan
    assert m["gini"] == m["gini"] and eq.check_flow()             # gini not nan; conserved
    hard = run(0.0, ticks=400).metrics()
    assert hard["tech"] == hard["tech"] and hard["tech"] <= 1e9   # finite even with no sink


def test_innovation_incentive_emerges_from_ownership():
    # residual claim: technofeudal owners hold a far larger stake in output than
    # workers, so private R&D betting concentrates among owners — the capitalist
    # jackpot emerges from the ownership structure, it is not a set parameter.
    e = IntegratedEconomy(EconomyConfig.technofeudal(), Ledger(), "C")
    for i in range(2):
        e.add_agent(f"o{i}", "owner")
    for i in range(8):
        e.add_agent(f"w{i}", "worker")
    assert e._residual_claim("o0") > 3 * e._residual_claim("w0")


def _run_het(cfg, n_agents=10, ticks=60, h=0.4):
    import random as _r
    fac = {f"a{i}": 1.0 + _r.Random(i).uniform(-h, h) for i in range(n_agents)}
    e = IntegratedEconomy(cfg, Ledger(), "C", [f"a{i}" for i in range(n_agents)], factors=fac)
    e.run(ticks)
    return e


def test_mixed_charter_is_legal_intermediate_and_has_a_floor():
    # charter generalization: a hybrid (extraction AND a social dividend AND a
    # floor) that the purity guard used to block is legal as kind="mixed", and it
    # lands BETWEEN the poles — intermediate inequality, but unlike technofeudalism
    # it keeps a real floor (a viable social democracy, not a collapsed one).
    c = _run(EconomyConfig.commons()).metrics()
    x = _run(EconomyConfig.mixed())
    xm = x.metrics()
    t = _run(EconomyConfig.technofeudal()).metrics()
    assert x.check_flow()
    assert c["gini"] - 1e-9 <= xm["gini"] <= t["gini"] + 1e-9, (c, xm, t)  # between the poles
    assert xm["min_wealth"] > 0, xm                       # a real floor (technofeudal has none)
    assert xm["min_wealth"] > t["min_wealth"], (xm, t)    # strictly better-floored than the market


def test_institutional_space_is_continuous_and_inequality_is_v_shaped():
    # the space is a CONTINUUM, not two discrete types: sweeping the single axis
    # owner_take moves inequality smoothly (no cliff between "commons" and
    # "technofeudal"). And the response is a genuinely EMERGENT V — because owners
    # are non-producing capital, inequality is MINIMIZED not at zero extraction
    # (there owners are the idle poor) but at owner_take == n_owners/n (capital's
    # take equals its headcount share), rising toward the technofeudal pole above it.
    grid = [i / 20 for i in range(0, 13)]          # 0.00 .. 0.60 step 0.05
    ginis = []
    for ot in grid:
        cfg = EconomyConfig.mixed(owner_take=ot, n_owners=2, rent_to_owners_frac=0.0,
                                  demurrage=0.0, tax_base_revenue_frac=1.0,
                                  dividend_rate=0.05, basic_frac=0.3,
                                  public_goods_cost=1.0, tax_rate=0.2)
        ginis.append(_run_het(cfg).metrics()["gini"])
    # continuity: no discontinuous jump between regimes (a phase-change would be ~0.8)
    assert max(abs(ginis[i + 1] - ginis[i]) for i in range(len(ginis) - 1)) < 0.3, ginis
    # the minimum is interior, at the population-proportional rate 2/10 == 0.20
    argmin = grid[min(range(len(ginis)), key=lambda i: ginis[i])]
    assert abs(argmin - 0.20) < 1e-9, (argmin, ginis)
    # V-shape: strictly below both the no-extraction end and the high-extraction end
    assert min(ginis) < ginis[0] - 0.05 and min(ginis) < ginis[-1] - 0.05, ginis
    # monotone rise from the minimum toward the technofeudal pole
    lo = ginis.index(min(ginis))
    assert all(ginis[i] <= ginis[i + 1] + 1e-9 for i in range(lo, len(ginis) - 1)), ginis


def test_generalization_lifts_purity_guard_only_for_mixed():
    # the SAME economics (owner extraction + a social dividend) is rejected when it
    # claims to be a named pole (the Goodhart guard still protects those labels) but
    # accepted and runnable as kind="mixed" — that is exactly the generalization.
    for named in (EconomyConfig.commons(owner_take=0.3, n_owners=2),
                  EconomyConfig.technofeudal(dividend_rate=0.1)):
        raised = False
        try:
            named.validate()
        except ValueError:
            raised = True
        assert raised, f"named pole should stay pure: {named}"
    hybrid = EconomyConfig.mixed(owner_take=0.3, dividend_rate=0.1, n_owners=2)
    hybrid.validate()                                     # no raise — hybrids are legal here
    assert _run(hybrid).check_flow()


def test_invariants_block_goodhart():
    bad = [EconomyConfig.commons(owner_take=0.3, n_owners=2),   # benign->extractive
           EconomyConfig.technofeudal(dividend_rate=0.1),       # extractive->benign
           EconomyConfig.commons(dividend_rate=0.0, percap=0.0),  # no floor
           EconomyConfig.technofeudal(owner_take=1.5),          # unbounded axis
           EconomyConfig.commons(base_rent=-1.0),               # negative
           EconomyConfig.technofeudal(commercial_slots=0),      # zero slots -> div0
           EconomyConfig.commons(demurrage=1.5)]                # rate > 1
    for cfg in bad:
        raised = False
        try:
            IntegratedEconomy(cfg, Ledger(), "C", ["a0", "a1", "a2"])
        except ValueError:
            raised = True
        assert raised, f"config should have been rejected: {cfg}"


if __name__ == "__main__":
    for fn in (test_technofeudal_is_extractive_and_unequal,
               test_commons_has_a_floor_and_low_inequality,
               test_commons_beats_technofeudal_for_the_median,
               test_rent_deepens_technofeudalism_and_is_neutral_in_commons,
               test_technofeudalism_starves_public_goods,
               test_commons_floor_holds_under_any_rent,
               test_capital_depreciation_gives_equilibrium_and_collapse,
               test_innovation_tech_equilibrates_and_never_runs_away,
               test_innovation_incentive_emerges_from_ownership,
               test_mixed_charter_is_legal_intermediate_and_has_a_floor,
               test_institutional_space_is_continuous_and_inequality_is_v_shaped,
               test_generalization_lifts_purity_guard_only_for_mixed,
               test_invariants_block_goodhart):
        fn()
        print(f"[PASS] {fn.__name__}")
    # show the numbers
    c = _run(EconomyConfig.commons()).metrics()
    t = _run(EconomyConfig.technofeudal()).metrics()
    print("\ncommons     :", c)
    print("technofeudal:", t)
    print("integrated core OK")
