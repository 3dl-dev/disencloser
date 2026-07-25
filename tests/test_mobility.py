"""S1-mobility: neutral exit rail + recorded migration.

Proves: a CC->MC->CC round-trip conserves value at the rent-free 1:1 rail;
ledger conservation holds across conversion; the frozen Market is untouched by
inbound migration; migrations are logged and commons retention (population over
time) reflects the move."""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from disencloser.agents import Agent, Trader  # noqa: E402
from disencloser.build import CURRENCY_ENDOWMENT  # noqa: E402
from disencloser.goods import GoodsProcess  # noqa: E402
from disencloser.ledger import Ledger  # noqa: E402
from disencloser.sovereignty import (  # noqa: E402
    CommonsPolicy, CommonsSovereignty, MarketSovereignty,
)
from disencloser.world import World  # noqa: E402


class ScheduledMigrant(Trader):
    """Trades normally; migrates to `target` once, at tick `when`."""

    def __init__(self, when, target):
        self.when, self.target, self._done = when, target, False

    def wants_migration(self, obs):
        if not self._done and obs["tick"] == self.when:
            self._done = True
            return self.target
        return None


def _world(commons_policies, market_policies, seed=1, goods=None, max_workers=1):
    ledger = Ledger()
    goods = goods or GoodsProcess()
    commons = CommonsSovereignty("commons", "CC",
                                 CommonsPolicy(demurrage=0.1, dividend=True))
    market = MarketSovereignty("market", "MC")
    members = {"commons": [], "market": []}
    aid = 0
    for pol, sov in ([(p, commons) for p in commons_policies]
                     + [(p, market) for p in market_policies]):
        a = Agent(id=f"a{aid}", policy=pol)
        aid += 1
        a.sovereignty, a.currency = sov.name, sov.currency
        sov.admit(a.id, ledger, CURRENCY_ENDOWMENT)
        members[sov.name].append(a)
    return World(ledger, [commons, market], members, goods,
                 random.Random(seed), max_workers=max_workers)


def test_migrate_roundtrip_conserves_value():
    w = _world([Trader()], [Trader()])
    a = w.members["commons"][0]
    start = w.ledger.balance("CC", a.id)
    assert start > 0
    w.tick_no = 1  # give the logged event a real tick number

    w._migrate(a, "market")
    assert abs(w.ledger.balance("MC", a.id) - start) < 1e-9  # rent-free 1:1
    assert w.ledger.balance("CC", a.id) == 0
    assert a.sovereignty == "market" and a.currency == "MC"
    assert a.id in w._sov("market").members
    assert a.id not in w._sov("commons").members
    assert a in w.members["market"] and a not in w.members["commons"]
    assert w.ledger.check_conservation("CC") and w.ledger.check_conservation("MC")
    ev = w.migrations[-1]
    assert ev["from"] == "commons" and ev["to"] == "market"
    assert ev["converted"] == start and ev["received"] == start

    w._migrate(a, "commons")
    assert abs(w.ledger.balance("CC", a.id) - start) < 1e-9
    assert w.ledger.balance("MC", a.id) == 0
    assert w.ledger.check_conservation("CC") and w.ledger.check_conservation("MC")


def test_market_is_frozen_and_gains_only_the_conversion():
    w = _world([ScheduledMigrant(when=2, target="market")], [Trader()])
    market = w._sov("market")
    assert isinstance(market, MarketSovereignty)
    assert not hasattr(market, "policy")          # no tunable policy on the exit
    mc_before = w.ledger.total("MC")
    w.run(6)
    # exactly one migration into the market; MC supply grew only by what was
    # converted in — no issuance, no demurrage pool on the market.
    ins = [m for m in w.migrations if m["to"] == "market"]
    assert len(ins) == 1
    assert abs(w.ledger.total("MC") - (mc_before + ins[0]["received"])) < 1e-9
    assert w.ledger.balance("MC", "@pool:market") == 0
    assert w.ledger.check_conservation("MC")


def test_migration_logged_and_retention_drops():
    # two commons agents so the commons never empties; one leaves at tick 3
    w = _world([ScheduledMigrant(when=3, target="market"), Trader()], [Trader()])
    w.run(6)
    moves = [m for m in w.migrations if m["from"] == "commons"]
    assert len(moves) == 1 and moves[0]["tick"] == 3
    pops = w.population("commons")
    assert pops[2] == 2 and pops[-1] == 1     # commons loses one after tick 3
    assert w.population("market")[-1] == 2


class _BadTarget(Trader):
    def wants_migration(self, obs):
        return "atlantis"          # never a real sovereignty


class _SelfMigrant(Trader):
    def wants_migration(self, obs):
        return obs["you"]["sovereignty"]   # its own economy


class _Tick0Migrant(Trader):
    def wants_migration(self, obs):
        return "market" if obs["tick"] == 0 else None


def test_concurrent_decisions_match_serial():
    # max_workers>1 only overlaps the (here scripted, deterministic) decisions;
    # collect-then-apply in fixed order must give bit-identical migrations.
    def migs(workers):
        w = _world([ScheduledMigrant(when=2, target="market"), Trader()],
                   [Trader()], max_workers=workers)
        w.run(5)
        return w.migrations
    assert migs(1) == migs(4)


def test_migration_phase_guards_are_no_ops():
    # each guard in _migration_phase must silently refuse the move (no crash,
    # no spurious migration event polluting the retention signal).
    for policy in (_BadTarget(), _SelfMigrant(), _Tick0Migrant()):
        w = _world([policy, Trader()], [Trader()])
        w.run(5)
        assert w.migrations == [], f"{type(policy).__name__} produced {w.migrations}"


if __name__ == "__main__":
    for fn in (test_migrate_roundtrip_conserves_value,
               test_market_is_frozen_and_gains_only_the_conversion,
               test_migration_logged_and_retention_drops):
        fn()
        print(f"[PASS] {fn.__name__}")
    print("mobility OK")
