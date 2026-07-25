"""Power layer INC-1 — the raisable exit wall. Forfeiture on the way out, EXACT conservation
for every toll destination, trap_foresight deterrence of entrants, and a byte-identical
exit_toll=0 path."""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from disencloser.integrated_evolution import (  # noqa: E402
    CharterEcology, IncomeSeeker, make_charter,
)

_PT = {"owner_take": 0.3, "basic_frac": 0.5, "dividend_rate": 0.05, "rent_to_owners_frac": 0.0,
       "tax_base_revenue_frac": 1.0, "tax_rate": 0.2, "percap": 25.0}


def _two(dest="capital", toll=0.5):
    rng = random.Random(0)
    walled = make_charter("c0", {**_PT, "exit_toll": toll}, n_owners=2)
    open_ = make_charter("c1", {**_PT, "exit_toll": 0.0, "owner_take": 0.0}, n_owners=0)
    eco = CharterEcology([walled, open_], rng, heterogeneity=0.4, toll_destination=dest)
    for i in range(6):
        eco.place(f"a{i}", "c0", policy=None)     # no policy => no auto-migration
    eco.assign_all_owners()
    for _ in range(20):
        eco.tick()                                # accumulate some wealth
    return eco


def test_exit_toll_forfeits_the_right_fraction():
    eco = _two(toll=0.5)
    worker = next(a for a in eco.econ["c0"].agents if eco.econ["c0"].role[a] != "owner")
    W = eco.ledger.balance(eco.econ["c0"].currency, worker)
    assert W > 0
    eco._migrate(worker, "c1")
    landed = eco.ledger.balance(eco.econ["c1"].currency, worker)
    # kept half (1 - exit_toll) at conversion 1.0, plus c1's entry grant (percap=25)
    assert abs(landed - (0.5 * W + 25.0)) < 1e-6, (landed, W)


def test_conservation_holds_for_every_toll_destination():
    for dest in ("capital", "owners", "burned"):
        eco = _two(dest=dest, toll=0.6)
        assert eco.check_flow(), f"conservation broke before migrate ({dest})"
        src = eco.econ["c0"]
        cap0 = eco.ledger.balance(src.currency, src.capital)
        owners_before = sum(eco.ledger.balance(src.currency, o) for o in src.owners)
        consumed0 = src.consumed
        worker = next(a for a in src.agents if src.role[a] != "owner")
        W = eco.ledger.balance(src.currency, worker)
        eco._migrate(worker, "c1")
        assert eco.check_flow(), f"conservation broke after migrate ({dest})"
        toll = 0.6 * W
        if dest == "capital":
            assert abs(eco.ledger.balance(src.currency, src.capital) - (cap0 + toll)) < 1e-6
        elif dest == "owners":
            after = sum(eco.ledger.balance(src.currency, o) for o in src.owners)
            assert abs(after - (owners_before + toll)) < 1e-6
        else:
            assert abs(src.consumed - (consumed0 + toll)) < 1e-6


def test_exit_toll_zero_is_byte_identical_migration():
    eco = _two(toll=0.0)
    worker = next(a for a in eco.econ["c0"].agents if eco.econ["c0"].role[a] != "owner")
    W = eco.ledger.balance(eco.econ["c0"].currency, worker)
    eco._migrate(worker, "c1")
    landed = eco.ledger.balance(eco.econ["c1"].currency, worker)
    assert abs(landed - (W + 25.0)) < 1e-6         # full wealth kept, as before
    assert eco.check_flow()


def test_trap_foresight_deters_entry_to_a_walled_charter():
    # a wall-blind agent chases the highest income (the walled charter); a wall-averse agent
    # discounts it below an unwalled lower-income option.
    obs = {"you": {"charter": "h"}, "charters": {
        "h": {"income_labour": 1.0, "exit_toll": 0.0},
        "A": {"income_labour": 5.0, "exit_toll": 0.9},   # rich but a roach motel
        "B": {"income_labour": 3.0, "exit_toll": 0.0}}}   # poorer but free to leave
    assert IncomeSeeker(trap_foresight=0.0).choose(obs) == "A"
    assert IncomeSeeker(trap_foresight=1.0).choose(obs) == "B"


def test_exit_toll_visible_in_observation():
    eco = _two(toll=0.4)
    eco.tick()
    obs = eco.observe(next(iter(eco.agent_jur)))
    assert "exit_toll" in next(iter(obs["charters"].values()))
    assert obs["charters"]["c0"]["exit_toll"] == 0.4


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print(f"[PASS] {fn.__name__}")
    print(f"\n{len(fns)} exit-wall tests OK")
