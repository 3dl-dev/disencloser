"""S1-savings: the environment rewards holding — *because of income shocks*.

The foil is HandToMouth, which is behaviourally identical to a Saver when there
are no shocks (both cover their need every tick). So the Saver's advantage must
COLLAPSE toward zero as bust_prob -> 0. That isolates the idiosyncratic income
shock as the cause of the savings motive, with no over-bidding / supply-waste
confound. (An earlier version compared Saver vs Spendthrift; that gap survived
even with shocks off — it measured waste, not saving — so it was replaced.)

If holding weren't rewarded by the shocks, rational agents wouldn't buffer,
there'd be no idle capital, and the commons's mobilize-idle-capital value —
hence retention — would measure nothing."""
import os
import sys
from statistics import mean

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from disencloser.agents import Agent, HandToMouth, Saver  # noqa: E402
from disencloser.build import build_single  # noqa: E402
from disencloser.goods import GoodsProcess  # noqa: E402
from disencloser.sovereignty import MarketSovereignty  # noqa: E402

# endowment (12) > need (10): a surplus that clears when others bust, so a Saver
# can rebuild its buffer on good ticks and draw it down on busts — a sustainable
# savings equilibrium rather than one-way depletion.
NORMAL, NEED, BUST = 12.0, 10.0, 2.0


def _run(bust_prob, n=40, ticks=200, seed=1):
    agents = [Agent(id=f"a{i}", policy=(Saver() if i % 2 == 0 else HandToMouth()))
              for i in range(n)]
    goods = GoodsProcess(endowment=NORMAL, need=NEED,
                         bust_prob=bust_prob, endowment_bust=BUST)
    w = build_single(lambda: MarketSovereignty("solo", "MC"), agents, seed, goods)
    w.run(ticks)
    savers = [a for a in agents if isinstance(a.policy, Saver)]
    htm = [a for a in agents if isinstance(a.policy, HandToMouth)]
    return w, savers, htm


def _gap(bust_prob, seed):
    w, savers, htm = _run(bust_prob, seed=seed)
    su = mean(w.cum_util_agent[a.id] for a in savers)
    hu = mean(w.cum_util_agent[a.id] for a in htm)
    return su - hu


def test_savings_advantage_is_caused_by_shocks():
    seeds = range(1, 6)
    gap_shocks = mean(_gap(0.2, s) for s in seeds)
    gap_none = mean(_gap(0.0, s) for s in seeds)
    assert gap_shocks > 0, f"no saver advantage under shocks: {gap_shocks:.1f}"
    # with no shocks the two policies are identical -> gap must nearly vanish.
    assert abs(gap_none) < 0.05 * gap_shocks, (
        f"advantage not shock-driven: gap(shocks)={gap_shocks:.1f}, "
        f"gap(no shocks)={gap_none:.1f}")


def test_rational_agents_hold_idle_capital():
    w, savers, _ = _run(0.2)
    sb = mean(w.ledger.balance("MC", a.id) for a in savers)
    assert sb > 0, f"saver avg balance {sb:.1f} not positive — no idle capital"


if __name__ == "__main__":
    for fn in (test_savings_advantage_is_caused_by_shocks,
               test_rational_agents_hold_idle_capital):
        fn()
        print(f"[PASS] {fn.__name__}")
    print("savings OK")
