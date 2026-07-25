"""Analyze the LLM-phase grid outputs into headline candidates + artifact flags. Reads
docs/llm_phase_{capture,retention,crux,turnone}.json (+ scripted_refs, calibration). Produces
docs/llm_phase_analysis.json and a printed summary. NO spend — pure analysis of recorded runs.

Every headline printed here is a CANDIDATE, not a finding: it must survive Phase-4 adversarial
verification (L1-L6) before it ships. The artifact flags implement the skepticism checklist so a
clean number that is really a parse-failure / omission / dead-charter artifact is caught here first.
"""
import json
import os
from statistics import mean

DOCS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs")


def _load(name):
    p = os.path.join(DOCS, f"llm_phase_{name}.json")
    return json.load(open(p)) if os.path.exists(p) else None


def _by(rows, *keys):
    """Group rows by config keys -> list of rows."""
    out = {}
    for r in rows:
        k = tuple(r["config"].get(x) for x in keys)
        out.setdefault(k, []).append(r)
    return out


def analyze_capture(rows):
    """owner_take drift by (alpha, every); alpha=0 must de-extract (rule-capture control); does the
    outcome FLIP between every=5 and every=10 (cadence-contingent)? artifact #4: voter omission."""
    res = {"cells": len(rows), "by_alpha_every": {}, "flags": []}
    for (a, e, imm), rs in _by(rows, "alpha", "every", "immiseration_k").items():
        finals = [r["summary"]["owner_take_final"] for r in rs]
        inv = mean(r["voter"]["invalid"] / max(1, r["voter"]["decisions"]) for r in rs)
        deflt = mean(r["voter"]["defaulted"] / max(1, r["voter"]["decisions"]) for r in rs)
        res["by_alpha_every"][f"a{a}_e{e}_k{imm}"] = {
            "owner_take_final_mean": round(mean(finals), 3), "seeds": len(rs),
            "invalid_rate": round(inv, 4), "defaulted_rate": round(deflt, 4)}
    # rule-capture control: alpha=0 at every=5 must be below alpha=4
    a0 = res["by_alpha_every"].get("a0.0_e5_k0.0", {}).get("owner_take_final_mean")
    a4 = res["by_alpha_every"].get("a4.0_e5_k0.0", {}).get("owner_take_final_mean")
    if a0 is not None and a4 is not None:
        res["control_alpha0_de_extracts"] = a0 < a4
        res["flags"].append(("alpha0<alpha4 (rule-capture control)", a0 < a4, {"a0": a0, "a4": a4}))
    # cadence contingency
    for a in ("1.0", "4.0"):
        e5 = res["by_alpha_every"].get(f"a{a}_e5_k0.0", {}).get("owner_take_final_mean")
        e10 = res["by_alpha_every"].get(f"a{a}_e10_k0.0", {}).get("owner_take_final_mean")
        if e5 is not None and e10 is not None:
            flip = abs(e5 - e10) > 0.25
            res["flags"].append((f"cadence-contingent@alpha{a}", flip, {"e5": e5, "e10": e10}))
    return res


def analyze_retention(rows):
    """commons_share by (prize=owner_take, selfish); premium = default-selfish gap; artifact #1:
    defaulted (invalid->stay) inflation; order-swap must not change the result."""
    res = {"cells": len(rows), "by_variant": {}, "flags": []}
    for r in rows:
        prize = r["config"]["extractive"].get("owner_take")
        sf = r["config"]["selfish"]
        swap = r["config"].get("swap", False)
        key = f"prize{prize}_selfish{sf}{'_swap' if swap else ''}"
        res["by_variant"].setdefault(key, []).append(r)
    summ = {}
    for key, rs in res["by_variant"].items():
        shares = [r["summary"]["commons_share_final"] for r in rs]
        deflt = mean(r["policy"].get("defaulted_rate", 0.0) for r in rs)
        summ[key] = {"commons_share_mean": round(mean(shares), 3), "seeds": len(rs),
                     "defaulted_rate": round(deflt, 4)}
        if deflt > 0.05:
            res["flags"].append((f"{key} retention may be invalid->stay inflation", False,
                                 {"defaulted_rate": round(deflt, 4)}))
    res["by_variant"] = summ
    # the relocated premium: default clings to the commons MORE than selfish (chases the lottery less)
    for prize in ("0.3", "0.5", "0.7"):
        d = summ.get(f"prize{prize}_selfishFalse", {}).get("commons_share_mean")
        s = summ.get(f"prize{prize}_selfishTrue", {}).get("commons_share_mean")
        if d is not None and s is not None:
            res["flags"].append((f"premium@prize{prize} (default>selfish commons share)", d > s,
                                 {"default": d, "selfish": s, "premium": round(d - s, 3)}))
    return res


def analyze_crux(rows):
    """gini/owner_take by (mobility, alpha). Fixed-role (mobility=0) baseline must NOT concentrate;
    fluid (mobility>0) CAN. alpha=0 control."""
    res = {"cells": len(rows), "by_cell": {}, "flags": []}
    for (m, a), rs in _by(rows, "mobility", "alpha").items():
        ginis = [r["summary"]["gini_final"] for r in rs if r["summary"]["gini_final"] is not None]
        ots = [r["summary"]["owner_take_final"] for r in rs]
        res["by_cell"][f"m{m}_a{a}"] = {
            "gini_mean": round(mean(ginis), 3) if ginis else None,
            "owner_take_mean": round(mean(ots), 3), "seeds": len(rs),
            "dead_cells": sum(1 for r in rs if r["summary"]["gini_final"] is None)}
    fixed = res["by_cell"].get("m0.0_a4.0", {}).get("gini_mean")
    fluid = res["by_cell"].get("m0.05_a4.0", {}).get("gini_mean")
    if fixed is not None and fluid is not None:
        res["flags"].append(("fluid concentrates more than fixed (crux)", fluid > fixed + 0.1,
                             {"fixed": fixed, "fluid": fluid}))
    return res


def analyze_turnone(rows):
    """founding survival by (patron, reinvest, migration/selfish/capture). Report the REGION, empty
    included. Compare to scripted refs (does reasoning change the IncomeSeeker collapse?)."""
    res = {"cells": len(rows), "by_cell": {}, "survive_fraction": None, "flags": []}
    surv = 0
    for r in rows:
        c = r["config"]
        key = f"p{c['patron']}_r{c['reinvest']}_sf{c.get('selfish')}_cap{c.get('capture')}_s{c['seed']}"
        s = r["summary"]["survives"]
        surv += bool(s)
        res["by_cell"][key] = {"survives": s, "alt_pop_final": r["summary"]["alt_pop_final"],
                               "K_end": r["summary"]["K_end"],
                               "defaulted_rate": r["policy"].get("defaulted_rate", 0.0)}
    res["survive_fraction"] = round(surv / max(1, len(rows)), 3)
    res["flags"].append(("founding region non-empty AND non-full (construction-sensitive)",
                         0 < surv < len(rows), {"survive_fraction": res["survive_fraction"]}))
    return res


def main():
    out = {}
    for name, fn in (("capture", analyze_capture), ("retention", analyze_retention),
                     ("crux", analyze_crux), ("turnone", analyze_turnone)):
        rows = _load(name)
        if not rows:
            print(f"  {name}: (no output yet)")
            continue
        out[name] = fn(rows)
        print(f"\n=== {name} ({out[name]['cells']} cells) ===")
        for k, v in list(out[name].items()):
            if k in ("cells", "flags"):
                continue
            print(f"  {k}: {json.dumps(v)[:400]}")
        for label, ok, detail in out[name]["flags"]:
            print(f"  [{'OK ' if ok else 'CHK'}] {label}: {detail}")
    json.dump(out, open(os.path.join(DOCS, "llm_phase_analysis.json"), "w"), indent=1)
    print("\nwrote docs/llm_phase_analysis.json")


if __name__ == "__main__":
    main()
