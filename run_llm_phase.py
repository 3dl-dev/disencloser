"""LLM-agent phase orchestrator (paid run). Phased execution with the gates + tripwires from
docs/llm-phase-run-spec.md. Modes:

  rehearse   — run the WHOLE grid on StubClient (full ticks, $0): every cell runs, conservation holds,
               call counts are collected and priced (validates the $ projection before any spend).
  refs       — the FREE scripted-reference grid (IncomeSeeker migration; voter=None rollout capture).
  calibrate  — EXP-1 extractive-charter calibration to worker-income {0.7,1.0,1.5}x the commons.
  pilot      — tiny live haiku run of each experiment type + a few sonnet calls (<= $1). Go/no-go gate.
  live       — the main grid on Forge (haiku), with the $28 cumulative hard stop.

Every mode writes JSON under docs/. Temperature is 0 (operator decision).
"""
import json
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from disencloser.llm_agent import StubClient
from disencloser.llm_phase import (
    BudgetExceeded, MeteredClient, run_capture, run_crux, run_retention, run_turnone,
)

DOCS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs")
HAIKU, SONNET = "claude-haiku-4-5", "claude-sonnet-4-6"

# ---- the grid (cells as kwargs) --------------------------------------------------------
CAPTURE_CELLS = (
    [dict(alpha=a, every=5, seed=s) for a in (0.0, 1.0, 4.0) for s in (0, 1, 2)]
    + [dict(alpha=a, every=10, seed=s) for a in (1.0, 4.0) for s in (0, 1, 2)]
    + [dict(alpha=4.0, every=5, seed=s, immiseration_k=0.1) for s in (0, 1, 2)]
)
# extractive variants get filled by calibrate(); placeholders for rehearsal:
RETENTION_VARIANTS = [{"owner_take": 0.3}, {"owner_take": 0.5}, {"owner_take": 0.7}]
RETENTION_CELLS = (
    [dict(extractive=v, seed=s, selfish=sf)
     for v in RETENTION_VARIANTS for sf in (False, True) for s in (0, 1, 2)]
    + [dict(extractive=RETENTION_VARIANTS[1], seed=s, selfish=False, swap=True) for s in (0, 1, 2)]
)
CRUX_CELLS = (
    [dict(mobility=m, alpha=a, seed=s) for m in (0.0, 0.05) for a in (1.0, 4.0) for s in range(5)]
    + [dict(mobility=0.05, alpha=0.0, seed=s) for s in (0, 1, 2)]
)
TURNONE_CELLS = (
    [dict(patron=p, reinvest=0.15, seed=s) for p in (0.0, 150.0, 300.0) for s in (0, 1, 2)]
    + [dict(patron=p, reinvest=0.25, seed=s) for p in (0.0, 300.0) for s in (0, 1)]
    + [dict(patron=p, reinvest=0.15, seed=s, selfish=True) for p in (0.0, 300.0) for s in (0, 1)]
    + [dict(patron=300.0, reinvest=0.15, seed=s, capture=True) for s in (0, 1)]
)
RUNNERS = {"capture": run_capture, "retention": run_retention, "crux": run_crux,
           "turnone": run_turnone}
CELLS = {"capture": CAPTURE_CELLS, "retention": RETENTION_CELLS, "crux": CRUX_CELLS,
         "turnone": TURNONE_CELLS}


def stub_router(system, user):
    if "mapping lever names" in system:
        return '{"extraction_rate": 0.6}'
    m = re.search(r"move to one of: \[([^\]]*)\]", user)
    if m and m.group(1).strip():
        return '{"type":"move","to":"%s"}' % m.group(1).split(",")[0].strip().strip("'\"")
    return '{"type":"stay"}'


def _price(prompt_t, completion_t, model=HAIKU):
    pin, pout = {"claude-haiku-4-5": (1.0, 5.0), "claude-sonnet-4-6": (3.0, 15.0)}[model]
    return prompt_t * pin / 1e6 + completion_t * pout / 1e6


# ---- modes -----------------------------------------------------------------------------
def rehearse():
    """Full grid on the stub: prove every cell runs + conserves, and collect empirical call counts
    to validate the cost projection ($ estimated from the measured smoke per-call token cost)."""
    SMOKE = {"migration": (747, 13), "capture": (556, 77)}  # measured live per-call tokens
    report = {}
    for exp, cells in CELLS.items():
        total_calls = 0
        for cell in cells:
            client = MeteredClient(StubClient(stub_router), HAIKU)
            r = RUNNERS[exp](client, **cell)
            json.dumps(r)                                   # must serialize
            total_calls += client.calls
        # price it: capture cells use the capture per-call cost; migration cells the migration one
        kind = "capture" if exp in ("capture", "crux") else "migration"
        pin_t, pout_t = SMOKE[kind]
        est = _price(pin_t * total_calls, pout_t * total_calls, HAIKU)
        report[exp] = {"cells": len(cells), "calls": total_calls, "est_haiku_usd": round(est, 3)}
        print(f"  {exp:9s}: {len(cells):2d} cells, {total_calls:5d} calls, ~${est:.2f} haiku")
    grand = round(sum(v["est_haiku_usd"] for v in report.values()), 2)
    print(f"  GRAND: ~${grand} haiku (grid only; +sonnet replication +verification)")
    json.dump({"report": report, "grand_haiku_usd": grand},
              open(os.path.join(DOCS, "llm_phase_rehearsal.json"), "w"), indent=1)
    print(f"  wrote docs/llm_phase_rehearsal.json")
    return report


def scripted_refs():
    """FREE faithfulness references: scripted IncomeSeeker migration + voter=None rollout capture."""
    out = {"capture": [], "retention": [], "turnone": []}
    for cell in CAPTURE_CELLS:
        for H in (1, 6, 12):
            out["capture"].append(run_capture("scripted", scripted_H=H,
                                              **{k: v for k, v in cell.items()}))
    for cell in RETENTION_CELLS:
        out["retention"].append(run_retention("scripted", scripted=True,
                                              **{k: v for k, v in cell.items() if k != "selfish"}))
    for cell in TURNONE_CELLS:
        out["turnone"].append(run_turnone("scripted", scripted=True,
                                          **{k: v for k, v in cell.items()
                                             if k not in ("selfish", "capture")}))
    json.dump(out, open(os.path.join(DOCS, "llm_phase_scripted_refs.json"), "w"), indent=1)
    n = sum(len(v) for v in out.values())
    print(f"  scripted refs: {n} runs, $0. wrote docs/llm_phase_scripted_refs.json")
    return out


def calibrate():
    """EXP-1 extractive-charter calibration: find owner_take giving worker income {0.7,1.0,1.5}x the
    commons' worker income (scripted, $0). Runs each charter alone and reads realized labour income."""
    import random
    from disencloser.integrated_evolution import CharterEcology, make_charter
    from disencloser.llm_phase import _COMMONS, _EXTRACT

    def worker_income(point, n_owners, warmup=25):
        rng = random.Random(0)
        c = make_charter("c0", point, n_owners=n_owners)
        eco = CharterEcology([c], rng, heterogeneity=0.3)
        for i in range(12):
            eco.place(f"a{i}", "c0", policy=None)
        eco.assign_all_owners()
        for _ in range(warmup):
            eco.tick()
        return eco.econ["c0"].metrics()["income_labour"]

    base = worker_income(_COMMONS, 0)
    curve = []
    for ot in [round(0.05 * i, 2) for i in range(0, 17)]:
        curve.append((ot, worker_income({**_EXTRACT, "owner_take": ot}, 2)))
    picks = {}
    for ratio in (0.7, 1.0, 1.5):
        target = ratio * base
        ot, _ = min(curve, key=lambda kv: abs(kv[1] - target))
        picks[ratio] = ot
    result = {"commons_worker_income": round(base, 3),
              "extractive_curve": [[ot, round(inc, 3)] for ot, inc in curve],
              "picks_owner_take": picks}
    json.dump(result, open(os.path.join(DOCS, "llm_phase_calibration.json"), "w"), indent=1)
    print(f"  commons worker income={base:.2f}; extractive owner_take picks for "
          f"[0.7,1.0,1.5]x: {picks}")
    print("  wrote docs/llm_phase_calibration.json")
    return result


def pilot():
    """Phase 1 — a bounded LIVE haiku run of each experiment type + sonnet cost calibration.
    Captures raw transcripts + invalid rates + real $/call, then evaluates the go/no-go gate."""
    from disencloser.forge_client import ForgeClient
    from disencloser.integrated_evolution import CharterEcology, make_charter, POWER_SUBSTRATE
    from disencloser.integrated_power_agent import (
        format_power_observation, power_system_prompt, validate_power_action)
    from disencloser.integrated_power_capture import (
        capture_system_prompt, format_capture_observation, _parse_point)
    from disencloser.observation import extract_action
    from disencloser.llm_phase import _COMMONS, _EXTRACT

    haiku = MeteredClient(ForgeClient(HAIKU), HAIKU, max_dollars=1.0)
    bal0 = ForgeClient(HAIKU).balance_micro()
    print(f"start balance ${bal0/1e6:.4f}")

    # --- raw transcripts (eyeball) ---
    rng = random.Random(0)
    A = make_charter("c0", _COMMONS, 0, substrate=POWER_SUBSTRATE)
    B = make_charter("c1", {**_EXTRACT, "owner_take": 0.5}, 2,
                     substrate=dict(POWER_SUBSTRATE, ownership_mobility=0.1))
    eco = CharterEcology([A, B], rng, heterogeneity=0.3)
    for i in range(12):
        eco.place(f"a{i}", "c0" if i < 6 else "c1", policy=None)
    eco.assign_all_owners()
    for _ in range(10):
        eco.tick()
    transcripts = []
    for aid in ("a0", "a6"):
        t, _ = haiku.complete(power_system_prompt(), format_power_observation(eco.observe(aid)))
        transcripts.append(("migration", aid, t.strip()))
    for role in ("owner", "worker"):
        t, _ = haiku.complete(capture_system_prompt(), format_capture_observation(eco.econ["c1"], role))
        transcripts.append(("capture", role, t.strip()))
    print("\n-- raw transcripts --")
    for kind, who, txt in transcripts:
        print(f"  [{kind}/{who}] {txt!r}")

    # --- small adapter runs (metrics) ---
    print("\n-- adapter mini-runs --")
    rc = run_capture(haiku, alpha=4.0, every=5, seed=0, ticks=20)
    print(f"  capture: owner_take {rc['per_tick'][0]['charters']['c0']['owner_take']}"
          f"->{rc['summary']['owner_take_final']} invalid={rc['voter']['invalid']}/{rc['voter']['decisions']}")
    rr = run_retention(haiku, extractive={"owner_take": 0.3}, seed=0, selfish=False, ticks=16, k=4)
    print(f"  retention: commons_share->{rr['summary']['commons_share_final']} "
          f"migrations={rr['summary']['migrations']} invalid_rate={rr['policy']['invalid_rate']} "
          f"defaulted_rate={rr['policy']['defaulted_rate']}")
    rx = run_crux(haiku, mobility=0.05, alpha=4.0, seed=0, ticks=20, every=5)
    print(f"  crux: gini->{rx['summary']['gini_final']} owner_take->{rx['summary']['owner_take_final']}")
    rt = run_turnone(haiku, patron=300.0, reinvest=0.15, seed=0, ticks=16, k=3, warmup=10)
    print(f"  turnone: survives={rt['summary']['survives']} alt_pop->{rt['summary']['alt_pop_final']} "
          f"invalid_rate={rt['policy']['invalid_rate']}")

    # --- sonnet cost calibration (~20 calls) ---
    son = MeteredClient(ForgeClient(SONNET), SONNET, max_dollars=1.0)
    for aid in ("a0", "a6"):
        for _ in range(5):
            son.complete(power_system_prompt(), format_power_observation(eco.observe(aid)))
    for role in ("owner", "worker"):
        for _ in range(5):
            son.complete(capture_system_prompt(), format_capture_observation(eco.econ["c1"], role))

    # --- gate ---
    tot_dec = (rc["voter"]["decisions"] + rr["policy"]["decisions"] + rt["policy"]["decisions"])
    tot_inv = (rc["voter"]["invalid"] + rr["policy"]["invalid"] + rt["policy"]["invalid"])
    inv_rate = tot_inv / max(1, tot_dec)
    haiku_per_call = haiku.dollars / max(1, haiku.calls)
    son_per_call = son.dollars / max(1, son.calls)
    bal1 = ForgeClient(HAIKU).balance_micro()
    gate = {"invalid_rate": round(inv_rate, 4), "haiku_per_call": round(haiku_per_call, 6),
            "sonnet_per_call": round(son_per_call, 6), "haiku_calls": haiku.calls,
            "sonnet_calls": son.calls, "spent_usd": round((bal0 - bal1) / 1e6, 5),
            "projection_haiku_per_call": 0.00088,
            "pass_invalid": inv_rate < 0.05,
            "pass_cost": haiku_per_call < 1.25 * 0.00088}
    out = {"transcripts": transcripts, "capture": rc, "retention": rr, "crux": rx, "turnone": rt,
           "gate": gate}
    json.dump(out, open(os.path.join(DOCS, "llm_phase_pilot.json"), "w"), indent=1)
    print(f"\n-- GATE -- invalid_rate={gate['invalid_rate']} (pass={gate['pass_invalid']}); "
          f"haiku ${gate['haiku_per_call']:.5f}/call (pass={gate['pass_cost']}); "
          f"sonnet ${gate['sonnet_per_call']:.5f}/call; spent ${gate['spent_usd']:.4f}")
    print("  wrote docs/llm_phase_pilot.json")
    return out


def _invalid_rate(r):
    if r["exp"] in ("capture", "crux"):
        v = r["voter"]
        return v.get("invalid", 0) / max(1, v.get("decisions", 1))
    p = r["policy"]
    return p.get("invalid_rate", 0.0) if isinstance(p, dict) else 0.0


def live(order=("capture", "retention", "crux", "turnone"), phase_abort_usd=12.0,
         hard_stop_usd=28.0, client_tripwire_usd=20.0):
    """Phase 2 — the main haiku grid on Forge. Incremental per-experiment JSON writes; cumulative
    spend tracked against the phase-abort ($12 = 1.5x projection) and the $28 session hard stop
    (balance-checked, not trusted from local accounting); per-experiment invalid-rate abort (>5%)."""
    from disencloser.forge_client import ForgeClient
    transcripts = os.path.join(DOCS, "llm_phase_transcripts.jsonl")
    client = MeteredClient(ForgeClient(HAIKU), HAIKU, max_dollars=client_tripwire_usd,
                           log_path=transcripts)
    bal0 = ForgeClient(HAIKU).balance_micro()
    print(f"start balance ${bal0/1e6:.4f}; phase_abort=${phase_abort_usd} hard_stop=${hard_stop_usd}")
    print(f"logging (prompt->completion) transcripts to {transcripts}")
    done = {}
    for exp in order:
        cells = CELLS[exp]
        rows, worst_invalid = [], 0.0
        prev = client.dollars
        for i, cell in enumerate(cells):
            client.context = {"exp": exp, "cell": i, "config": cell}  # tags every logged call
            try:
                r = RUNNERS[exp](client, **cell)
            except BudgetExceeded as e:
                print(f"!! TRIPWIRE {exp} cell {i}: {e}")
                json.dump(rows, open(os.path.join(DOCS, f"llm_phase_{exp}.json"), "w"), indent=1)
                return _finish(bal0, client, done, aborted=f"tripwire@{exp}:{i}")
            r["cell_dollars"] = round(client.dollars - prev, 5)
            prev = client.dollars
            rows.append(r)
            ir = _invalid_rate(r)
            worst_invalid = max(worst_invalid, ir)
            if ir > 0.05:
                print(f"!! INVALID-RATE ABORT {exp} cell {i}: {ir:.3f} > 0.05")
                json.dump(rows, open(os.path.join(DOCS, f"llm_phase_{exp}.json"), "w"), indent=1)
                return _finish(bal0, client, done, aborted=f"invalid@{exp}:{i}")
        json.dump(rows, open(os.path.join(DOCS, f"llm_phase_{exp}.json"), "w"), indent=1)
        done[exp] = {"cells": len(rows), "worst_invalid": round(worst_invalid, 4)}
        bal = ForgeClient(HAIKU).balance_micro()
        spent = (bal0 - bal) / 1e6
        print(f"[{exp}] {len(rows)} cells done, worst_invalid={worst_invalid:.3f}, "
              f"phase_spent=${spent:.4f}, local=${client.dollars:.4f}")
        if spent > hard_stop_usd:
            print(f"!! HARD STOP: phase_spent ${spent:.2f} > ${hard_stop_usd}")
            return _finish(bal0, client, done, aborted="hard_stop")
        if spent > phase_abort_usd:
            print(f"!! PHASE ABORT: phase_spent ${spent:.2f} > ${phase_abort_usd} (1.5x projection)")
            return _finish(bal0, client, done, aborted="phase_abort")
    return _finish(bal0, client, done, aborted=None)


def _finish(bal0, client, done, aborted):
    from disencloser.forge_client import ForgeClient
    bal = ForgeClient("claude-haiku-4-5").balance_micro()
    summary = {"done": done, "aborted": aborted, "calls": client.calls,
               "local_dollars": round(client.dollars, 5),
               "balance_spent_usd": round((bal0 - bal) / 1e6, 5),
               "end_balance_usd": round(bal / 1e6, 4)}
    json.dump(summary, open(os.path.join(DOCS, "llm_phase_costs.json"), "w"), indent=1)
    print(f"=== GRID DONE aborted={aborted} calls={client.calls} "
          f"spent=${summary['balance_spent_usd']:.4f} balance=${summary['end_balance_usd']:.4f} ===")
    return summary


def commit_release():
    """EXP-4b — commitment->release: does a reasoning agent STAY in a viable-but-lower commons where
    a pure income-maximizer flees (the pro-commons premium, in the founding context)? Live haiku."""
    from disencloser.forge_client import ForgeClient
    from disencloser.llm_phase import run_commit_release
    transcripts = os.path.join(DOCS, "llm_phase_transcripts.jsonl")
    client = MeteredClient(ForgeClient(HAIKU), HAIKU, max_dollars=6.0, log_path=transcripts)
    bal0 = ForgeClient(HAIKU).balance_micro()
    print(f"start balance ${bal0/1e6:.4f}; logging -> {transcripts}")
    cells = (
        [dict(commit_ticks=20, warm_tech0=8.0, selfish=sf, seed=s)          # gap~24 (commons 68%)
         for sf in (False, True) for s in (0, 1, 2)]
        + [dict(commit_ticks=20, warm_tech0=4.0, selfish=sf, seed=0) for sf in (False, True)]  # gap~38
        + [dict(commit_ticks=20, warm_tech0=None, selfish=False, seed=0)]   # gap~57 control (should flee)
    )
    rows = []
    for i, cell in enumerate(cells):
        client.context = {"exp": "commit_release", "cell": i, "config": cell}
        r = run_commit_release(client, **cell)
        rows.append(r)
        rl, s = r["release"], r["summary"]
        print(f"  [{i}] warm={cell['warm_tech0']} selfish={cell['selfish']} seed={cell['seed']}: "
              f"gap={rl['income_gap']} commons_pop {s['commons_pop_release']}->{s['commons_pop_final']} "
              f"retained={s['commons_retained']} invalid={r['policy'].get('invalid_rate')}")
    # scripted reference at the primary config
    ref = run_commit_release("scripted", commit_ticks=20, warm_tech0=8.0, seed=0, scripted=True)
    json.dump({"cells": rows, "scripted_ref": ref},
              open(os.path.join(DOCS, "llm_phase_commit_release.json"), "w"), indent=1)
    bal1 = ForgeClient(HAIKU).balance_micro()
    print(f"scripted ref (income-follower): commons_pop {ref['summary']['commons_pop_release']}->"
          f"{ref['summary']['commons_pop_final']}")
    print(f"=== commit_release done: calls={client.calls} spent=${(bal0-bal1)/1e6:.4f} "
          f"balance=${bal1/1e6:.4f} ===")


def sonnet():
    """Phase 3 — replicate HEADLINE cells on sonnet. Sonnet REASONS in prose before the JSON, so
    max_tokens is raised to 512 (else truncation -> a fake defaulted-no-change) and an invalid-rate
    abort is armed so it can never run away. Top question: does sonnet show the pro-commons premium
    (retain a viable-but-lower commons) where haiku fled? Logs to the same corpus (teacher pairs)."""
    from disencloser.forge_client import ForgeClient
    from disencloser.llm_phase import run_commit_release
    MT = 512
    transcripts = os.path.join(DOCS, "llm_phase_transcripts.jsonl")
    client = MeteredClient(ForgeClient(SONNET), SONNET, max_dollars=8.0, log_path=transcripts)
    bal0 = ForgeClient(HAIKU).balance_micro()
    print(f"start balance ${bal0/1e6:.4f}; model={SONNET} max_tokens={MT}; logging -> corpus")
    out = {"capture": [], "commit_release": []}

    def guard(rate, label):
        if rate is not None and rate > 0.15:            # sonnet-lenient abort (haiku grid was 0)
            json.dump(out, open(os.path.join(DOCS, "llm_phase_sonnet.json"), "w"), indent=1)
            b = ForgeClient(HAIKU).balance_micro()
            print(f"!! INVALID-RATE ABORT at {label}: {rate:.3f}; spent ${(bal0-b)/1e6:.4f}")
            raise SystemExit(1)

    print("-- capture (alpha-gate tier-consistency) --")
    for a in (0.0, 4.0):
        client.context = {"exp": "capture", "model": SONNET, "config": {"alpha": a, "seed": 0}}
        r = run_capture(client, alpha=a, every=5, seed=0, ticks=100, voter_max_tokens=MT)
        out["capture"].append(r)
        ir = r["voter"]["invalid"] / max(1, r["voter"]["decisions"])
        print(f"  a={a}: owner_take_final={r['summary']['owner_take_final']} invalid_rate={ir:.3f}")
        guard(ir, f"capture a={a}")

    print("-- commit_release (THE premium tier-contingency test) --")
    for sf in (False, True):
        for s in (0, 1):
            client.context = {"exp": "commit_release", "model": SONNET,
                              "config": {"selfish": sf, "seed": s}}
            r = run_commit_release(client, commit_ticks=20, warm_tech0=8.0, selfish=sf, seed=s,
                                   ticks=60, pol_max_tokens=MT)
            out["commit_release"].append(r)
            rl, sm = r["release"], r["summary"]
            ir = r["policy"].get("invalid_rate")
            print(f"  selfish={sf} s={s}: gap={rl['income_gap']} commons_pop "
                  f"{sm['commons_pop_release']}->{sm['commons_pop_final']} retained={sm['commons_retained']} "
                  f"invalid_rate={ir}")
            guard(ir, f"commit_release sf={sf} s={s}")

    json.dump(out, open(os.path.join(DOCS, "llm_phase_sonnet.json"), "w"), indent=1)
    bal1 = ForgeClient(HAIKU).balance_micro()
    print(f"=== sonnet done: calls={client.calls} spent=${(bal0-bal1)/1e6:.4f} balance=${bal1/1e6:.4f} ===")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "rehearse"
    print(f"=== LLM-phase orchestrator: {mode} ===")
    {"rehearse": rehearse, "refs": scripted_refs, "calibrate": calibrate, "pilot": pilot,
     "live": live, "commit_release": commit_release, "sonnet": sonnet}[mode]()
