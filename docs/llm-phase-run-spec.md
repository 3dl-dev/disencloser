# Disencloser — LLM-Agent Phase Paid-Run Spec (v1)

Designed by a Fable-5 agent (design tier), Opus-reviewed (orchestration). Source: the paid-phase
design task, 2026-07-10. Budget frame: Forge balance $39.48, working ceiling ~$35; plan spends ~$21
with ~$14 adaptive headroom. Model: claude-haiku-4-5 default, claude-sonnet-4-6 on headline cells only.

> METHOD REMAINS SUPREME: every clean result is a smuggled assumption until falsified by running code
> and cleared by adversarial verification + operator skepticism. Report REGIONS (empty included), not
> single scenarios. Any conclusion that flips with the voting cadence/horizon ships contingent.

## Pre-work (offline, $0, BLOCKING before any spend)
1. `CadencedPolicy` wrapper — calls the LLM only when `tick % k == 0` (else stay). The cost driver AND
   a rig knob: polling every k ticks mechanically damps exodus vs an every-tick scripted policy.
2. Metered client — accumulates tokens/$ per run, enforces the tripwire.
3. `run_llm_phase.py` harness — builds each scenario, asserts `check_flow()` every tick, writes per-run
   JSON. Dress-rehearse the WHOLE grid on StubClient first ($0). Run the free scripted-reference grid
   (IncomeSeeker/FloorSeeker; `voter=None` rollout at H∈{1,6,12}) on every cell — the faithfulness ref.

## Experiments (run cheapest-first; capture voter is least-proven → validated first)
- **EXP-2 CAPTURE/GOVERNANCE** (~$0.60): single charter, `capture={'voter':...}`, α∈{0,1,4} × `every`∈{5,10}
  × 3 seeds, +immiseration arm. α=0 = rule-capture control (worker majority must de-extract, now empirical).
  The LLM voter has no H; `every` (cadence) is the swept horizon analog. Flip between every=5/10 ⇒ cadence-contingent.
- **EXP-1 RETENTION / PRO-COMMONS PREMIUM** (~$3.78): 2 charters (commons vs extractive), capture OFF,
  12 agents, poll k=4, 60 ticks. B-variants calibrated offline to worker-income {0.7,1.0,1.5}× A. Premium =
  gap between default-population and `selfish=True`-population 50%-commons crossovers. Order-swap control.
- **EXP-3 CONCENTRATION CRUX** (~$1.84): fair start (equal wealth, roles by lot), mobility∈{0,0.05} × α∈{1,4}
  × 5 seeds, 200 ticks. mobility=0 = fixed-role baseline ("no endogenous concentration") must be reproduced.
- **EXP-4 TURN-ONE / FOUNDING REGION** (~$5.04): matured incumbent + `found_charter` from nothing, poll k=3,
  60 ticks. patron∈{0,150,300} × reinvest × seeds, mirroring `founding_region` cells so LLM vs IncomeSeeker
  is cell-by-cell comparable. Report the region, empty included. selfish control; capture-ON extension.

## Budget (haiku unless noted)
| Item | Calls | $ |
|---|---|---|
| Pilot | ~170 | 0.25 |
| EXP-2 / EXP-1 / EXP-3 / EXP-4 | 600 / 3,780 / 1,840 / 5,036 | 11.3 |
| Sonnet replication (headline cells only) | 1,920 | 5.0 |
| Verification lenses (prompt-perturb + censoring) | ~2,000 | 2.0 |
| +15% contingency | | ~2.7 |
| **TOTAL** | ~15,350 | **≈ $21** (ceiling $35) |

Sonnet worth it exactly where the finding is about reasoning DEPTH: EXP-4 founding survival (forward-looking
trap-avoidance is the deferred artifact), EXP-1 crossover variant, EXP-2 α∈{0,4}. A haiku/sonnet FLIP on any
headline is itself a finding (tier-contingent) and blocks that cell as a general claim.

## Metrics/outputs
Per run one JSON record (config incl. git commit/model/temp/cadence/seed; per-tick retention + all 8 axis
trajectories + gini_or_none [dead→null, never 0] + K/infra + check_flow; per-decision raw actions/votes +
valid flags + omission flags; summary incl. invalid rate, stay-by-default count, crossover, matched-seed
α-divergence, tokens+$). Files: `docs/llm_phase_{pilot,capture,migration,crux,turnone,costs}.json`.

## Kill/stop
Pre-flight: suite green, stub dress-rehearsal wrote all JSONs, scripted refs archived, balance ≥ $35.
Pilot gate (≤$1): NO-GO if invalid >5%, $/call >1.25× projection, or any conservation fail.
Tripwires: per-run abort at 2× projected tokens; phase abort at 1.5× projection; **hard stop at $28 cumulative**
(balance-checked, not trusted from local accounting). Per-exp abort: invalid >5% over any 50-call window;
check_flow false (halt everything); all-agents-identical-from-tick-0 (degenerate artifact — inspect transcripts).

### Skepticism checklist — THIS run's likely artifacts (named)
1. **Invalid→stay retention inflation** — parse-fail defaults to STAY; a "stays in commons" headline could be
   parse failures. Report retention conditioned on VALID decisions; stay-by-default must be ~0 on headline cells.
2. **Position/id bias** — preference for first-listed / 'c0' / status-quo ("stay" listed first). Order-swap control mandatory.
3. **Cadence rigging** (the trap_foresight of this phase) — poll-every-k damps exodus vs every-tick scripted.
   Reference: scripted IncomeSeeker at the SAME k, + k∈{2,4} spot-check. Capture: report per-round drift, not per-tick.
4. **Capture omission laziness** — "omit unchanged levers" ⇒ an unengaged model produces zero drift = fake
   "owners don't entrench" null (flatters the commons thesis — watch BOTH directions). Report per-axis omission rates.
5. **Entry-grant churn** — percap=25 pays on joining; ping-pong grant farming is a value-exploit, not preference.
6. **Premium = the model's trained values** — ships as "THIS model carries X premium," never "reasoning populations do."
7. **Dead-charter gini** — collapse cells use gini_or_none; a corpse must never rank "most equal."
8. **Temperature noise dressed as regions** — no boundary from <3 seeds; widen boundary cells before reporting.

## Verification (before any verdict/CONTINUATION update)
Adversarial Workflow, lenses run code to REFUTE both directions: L1 order/position, L2 cadence, L3 censoring
(drop invalid→stay), L4 prompt-perturbation, L5 control-audit (α=0 de-extracts / selfish moves toward
wealth-rationality / no range narrowed to manufacture a region), L6 pessimism lens (construct the OPTIMISTIC
reading of every pessimistic cell — that direction feels right and hides). Workflow model routing:
orchestration/verification/veracity → Opus 4.8; design sub-step → Fable 5; analysis → Sonnet; mechanical → Haiku.

## Phased execution & gates
0. Offline ($0): pre-work + stub rehearsal + scripted refs + EXP-1 calibration. Gate: suite green, all stub JSONs written.
1. Pilot (≤$1): mini-run of each exp type on haiku + ~20 sonnet calls to calibrate. Gate: invalid <5%, $/call ≤1.25×
   projection, conservation holds, operator spot-reads transcripts.
2. Main haiku grid (~$13): EXP-2 → EXP-1 → EXP-3 → EXP-4. Balance-reconcile between experiments.
3. Sonnet replication (~$5): headline cells only. Gate: tier-consistency table.
4. Adversarial verification (~$2 + Workflow). Gate to publish: every headline survived all lenses or ships flagged.

## OPEN DESIGN DECISIONS (operator)
- **Temperature.** Fable's plan assumes T=0.7 (natural population sampling) and substitutes matched-seed
  cross-arm comparison for the impossible paired counterfactual. Opus note: T=0 would give reproducible,
  clean counterfactuals (divergence attributable to wealth-weighting, not sampling) at the cost of a less
  "natural" population. Recommend T=0 for the capture-divergence measurements at minimum. UNRESOLVED.
- **Scope to start.** Full plan ~$21, or start with pilot + EXP-2 only (~$1.6) and decide from there.
