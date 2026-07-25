"""Stage 2 increment 6 — institutional evolution mechanics, validated OFFLINE (scripted
policies + deterministic stub designer, zero inference). Every faithfulness guard has a test:
label-free observation, fixed substrate, dead-charter exclusion. The Forge-backed designer is
exercised via StubClient so its parse/validate path is proven without spend."""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from disencloser.integrated_evolution import (  # noqa: E402
    INSTITUTION_AXES, N_OWNERS_MAX, SUBSTRATE, CharterEcology, FloorSeeker, IncomeSeeker,
    LLMCharterDesigner, StubDesigner, gini_or_none, make_charter, point_of, seed_charters,
)
from disencloser.llm_agent import StubClient  # noqa: E402


def _ecology(policy_factory=IncomeSeeker, n_agents=12, seed=0, h=0.4, n_random=4):
    rng = random.Random(seed)
    charters = seed_charters(rng, n_random=n_random)
    eco = CharterEcology(charters, rng, heterogeneity=h)
    cids = eco.charters
    for i in range(n_agents):
        eco.place(f"a{i}", cids[i % len(cids)], policy=policy_factory())
    eco.assign_all_owners()          # fill owner slots so owner_take actually bites
    return eco


def test_make_charter_clamps_and_fixes_substrate():
    # out-of-range axes clamp into bounds; the economic substrate is IDENTICAL to SUBSTRATE
    # (only institution axes may differ) — the faithfulness invariant.
    cfg = make_charter("c0", {"owner_take": 2.0, "tax_rate": -1.0, "percap": 999}, n_owners=0)
    assert cfg.owner_take == 1.0 and cfg.tax_rate == 0.0 and cfg.percap == 100.0
    assert cfg.n_owners == 1                      # extraction>0 forces an owner to receive it
    for k, v in SUBSTRATE.items():
        assert getattr(cfg, k) == v, (k, getattr(cfg, k), v)
    cfg.validate()                                # kind='mixed', in bounds -> legal


def test_idle_owner_is_legal():
    # owner_take==0 with n_owners>0 (the idle-poor case the V-shape turns on) is legal.
    cfg = make_charter("c0", {"owner_take": 0.0}, n_owners=2)
    assert cfg.n_owners == 2 and cfg.owner_take == 0.0
    cfg.validate()


def test_gini_or_none_excludes_dead_economy():
    # the Stage-2 metric defect: world.gini scores a corpse (sum<=0) as 0.0 == perfect
    # equality. gini_or_none returns None so a dead charter is never ranked "most equal".
    assert gini_or_none([0.0, 0.0, 0.0]) is None      # dead -> None, NOT 0.0
    assert gini_or_none([]) is None
    assert gini_or_none([5.0]) is None                # singleton undefined
    assert gini_or_none([10.0, 30.0]) is not None and gini_or_none([10.0, 30.0]) > 0


def test_observation_is_label_free():
    # the crux: an agent/designer must NEVER see the pole labels or `kind` — only opaque
    # charter ids and numeric parameters/outcomes. A label would smuggle the answer.
    eco = _ecology()
    eco.tick()
    obs = eco.observe("a0")
    blob = json.dumps(obs).lower()
    for banned in ("commons", "market", "technofeudal", "kind", "\"owner_take\""):
        assert banned not in blob, banned
    for cid in obs["charters"]:
        assert cid[0] == "c" and cid[1:].isdigit(), cid   # opaque ids only
    # each charter is described by numeric levers + outcomes
    c = next(iter(obs["charters"].values()))
    for field in ("extraction_rate", "tax_robustness", "income_labour", "min_wealth"):
        assert field in c


def test_migration_across_n_charters_is_faithful():
    # migration works among >2 charters: forfeit position, keep converted wealth, land in the
    # target's entry role (worker if it has owners, else member).
    eco = _ecology(n_agents=9, n_random=3)         # 6 charters
    assert len(eco.charters) >= 4
    a = "a0"
    src = eco.agent_jur[a]
    # pick a target with owners so the entry role is 'worker'
    target = next(c for c in eco.charters if c != src and eco.econ[c].cfg.n_owners > 0)
    eco.econ[src].tick()                           # give a0 some wealth to convert
    w_before = eco.ledger.balance(eco.econ[src].currency, a)
    assert eco._migrate(a, target)
    assert eco.agent_jur[a] == target
    assert a not in eco.econ[src].agents           # position forfeited
    assert eco.econ[target].role[a] == "worker"    # landed propertyless
    got = eco.ledger.balance(eco.econ[target].currency, a)
    assert abs(got - (w_before + eco.econ[target].cfg.percap)) < 1e-6  # wealth kept + entry grant


def test_ecology_flow_conserved_through_migration_and_ticks():
    eco = _ecology(policy_factory=FloorSeeker, n_agents=12)
    for _ in range(40):
        eco.tick()
    assert eco.check_flow()
    # every agent is somewhere; nobody vanished
    assert sum(len(e.agents) for e in eco.econ.values()) == 12


def test_mutation_stays_in_bounds_and_keeps_substrate():
    eco = _ecology()
    parent = eco.econ[eco.charters[0]].cfg
    for _ in range(200):
        point, n_owners = eco._mutate_point(parent, sd=0.3)
        child = make_charter("c99", point, n_owners)
        for k, (lo, hi) in INSTITUTION_AXES.items():
            assert lo <= getattr(child, k) <= hi, (k, getattr(child, k))
        assert 0 <= child.n_owners <= N_OWNERS_MAX
        for k, v in SUBSTRATE.items():
            assert getattr(child, k) == v          # mutation never touches the substrate


def test_stub_designer_recombines_survivors_in_bounds():
    rng = random.Random(1)
    a = {k: lo for k, (lo, hi) in INSTITUTION_AXES.items()} | {"n_owners": 0}
    b = {k: hi for k, (lo, hi) in INSTITUTION_AXES.items()} | {"n_owners": 3}
    state = {"survivor_points": [a, b], "survivor_pops": [5, 3]}
    point, n_owners = StubDesigner().propose(state, rng)
    for k, (lo, hi) in INSTITUTION_AXES.items():
        assert point[k] in (a[k], b[k])            # uniform crossover: each gene from a parent
        assert lo <= point[k] <= hi
    assert n_owners in (0, 3)
    make_charter("c1", point, n_owners).validate()  # always a legal charter


def test_llm_designer_parses_and_falls_back():
    # canned valid JSON -> parsed & clamped; garbage -> fallback to crossover, no stall.
    good = ('{"owner_take":0.3,"basic_frac":0.4,"dividend_rate":0.1,"rent_to_owners_frac":0.2,'
            '"tax_base_revenue_frac":0.8,"tax_rate":0.25,"percap":30,"n_owners":2}')
    d = LLMCharterDesigner(StubClient(script=good))
    state = {"survivor_points": [{k: 0.1 for k in INSTITUTION_AXES} | {"n_owners": 1}],
             "survivor_pops": [4]}
    point, n_owners = d.propose(state, random.Random(0))
    assert abs(point["owner_take"] - 0.3) < 1e-9 and n_owners == 2 and d.invalid == 0
    make_charter("cX", point, n_owners).validate()
    d2 = LLMCharterDesigner(StubClient(script="I refuse to answer in JSON"))
    point2, n2 = d2.propose(state, random.Random(0))
    assert d2.invalid == 1                          # fell back
    make_charter("cY", point2, n2).validate()       # still a legal charter


def test_deserted_charter_is_culled_and_slots_conserved():
    eco = _ecology(policy_factory=FloorSeeker, n_agents=12, n_random=2)  # 5 charters
    k0 = len(eco.charters)
    designer = StubDesigner()
    prev_charters = set(eco.charters)
    culled_any = False
    for _ in range(6):
        eco.run_generation(ticks=25)
        assert eco.check_flow()
        eco.select_and_vary(min_pop=1, designer=designer, founders=3)
        assert eco.check_flow()
        assert len(eco.charters) == k0             # slot count conserved
        assert sum(len(e.agents) for e in eco.econ.values()) == 12  # population conserved
        if set(eco.charters) != prev_charters:
            culled_any = True
        prev_charters = set(eco.charters)
    assert eco.generation == 6
    assert culled_any, "no charter was ever replaced across 6 generations"
    assert len(eco.culls) > 0 and len(eco.spawns) > 0


def test_agents_flee_low_floor_charter_for_high_floor():
    # controlled, robust test that selection RESPONDS to choice: a high-floor charter vs a
    # worker-immiserating extractive one, both on the SAME substrate. FloorSeekers must
    # concentrate in the high-floor charter and desert the extractive one.
    rng = random.Random(5)
    good = make_charter("c0", {"owner_take": 0.0, "basic_frac": 0.5, "dividend_rate": 0.1,
        "rent_to_owners_frac": 0.0, "tax_base_revenue_frac": 1.0, "tax_rate": 0.2,
        "percap": 50.0}, n_owners=0)
    bad = make_charter("c1", {"owner_take": 0.6, "basic_frac": 0.0, "dividend_rate": 0.0,
        "rent_to_owners_frac": 1.0, "tax_base_revenue_frac": 0.0, "tax_rate": 0.2,
        "percap": 0.0}, n_owners=2)
    eco = CharterEcology([good, bad], rng, heterogeneity=0.4)
    for i in range(12):
        eco.place(f"a{i}", "c0" if i % 2 == 0 else "c1", policy=FloorSeeker())
    eco.assign_all_owners()
    assert len(eco.econ["c1"].owners) == 2       # extraction has real owners to bite
    for _ in range(40):
        eco.tick()
    assert eco.check_flow()
    assert eco.population("c0") > eco.population("c1")   # workers fled to the high floor
    assert eco.population("c0") >= 9, eco.population("c0")  # strong concentration


def test_selection_loop_settles_and_reports_attractor():
    # the full loop runs many generations, stays conserved, and yields a centroid (the
    # attractor location) computed only over LIVING charters (dead ones excluded).
    eco = _ecology(policy_factory=FloorSeeker, n_agents=16, seed=3)
    for _ in range(8):
        eco.run_generation(ticks=25)
        eco.select_and_vary(min_pop=1, designer=StubDesigner(), founders=3)
    snap = eco.snapshot()
    assert eco.check_flow()
    assert snap["centroid"] is not None
    assert all(0.0 <= snap["centroid"][k] <= hi for k, (lo, hi) in INSTITUTION_AXES.items())
    live = [r for r in snap["charters"] if r["alive"] and r["population"] > 0]
    assert live and all(r["min_wealth"] >= 0 for r in live)   # survivors are viable, not dead


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print(f"[PASS] {fn.__name__}")
    print(f"\n{len(fns)} evolution tests OK")
