# Disencloser — continuation breadcrumbs

A future session should read this cold and continue faithfully. Written as
context was running low; it is the execution pointer, not a summary to admire.

## Mission

Test the question under *Technofeudalism* / *Another Now*: **can a non-coercive,
post-technofeudal commons hold a reasoning population with the door open?** Build
BOTH the commons and technofeudalism true-to-form, let free (LLM) agents choose,
and measure retention. The deeper aim: whether genuinely novel institutional
arrangements *emerge* or the substrate only re-enacts encoded frameworks.

## Method — the one principle that matters

**Every "finding" is a smuggled assumption until adversarial verification and the
operator's skepticism prove otherwise.** This has held every single time. The
operator (Baron) has repeatedly caught the model favoring a side; verification
workflows have caught the rest. Treat any clean/striking result as guilty. The
whole value of this project is the artifact-hunting, not the headline.

Results that turned out to be ARTIFACTS (all corrected):
- Stage-1 "agents flee the commons" — strawman slice (a lossless-exit tax, no floor).
- "gini 0.0 / 0.8" — homogeneous agents; fixed with heterogeneity → gini now floats.
- "the commons takes over" — PerCap head-start + wealth-not-income observation; fixed with income-flow.
- "agents follow money into the rich market" — the market was secretly 3× productivity (smuggled the pro-capitalist premise).
- "unbounded equilibrium" — frictionless value pump; fixed with capital depreciation + reinvestment.
- "collective/hybrid innovation dominates" — rigged: diffusion compounded multiplicatively, capture was linear + owner-inert; fixed with a symmetric additive channel + obsolescence sink (also killed a literal tech-singularity overflow crash).

Results that SURVIVED (honest, but caveated — LLM values, coarse grids, small n):
- Free agents are broadly rational: they follow visible income.
- They carry a **pro-commons premium** — will accept ~lower pay for security/equality; a wealth-only (de-ideologized) agent switches at the crossover, the default needs ~3×. So it's a *value*, measured, not a bug.

## What's built (all in `disencloser/`, offline suite 9 files green)

- `ledger.py` — typed-asset double-entry ledger, magnitude-relative conservation.
- `integrated.py` — **the faithful economy** (this is the heart). EconomyConfig
  (every axis + bounds validate = the Goodhart guard) and IntegratedEconomy:
  one-share-one-vote basic+bonus+dividend+PerCap (commons) vs owner-extraction +
  wages (technofeudal); rent→pool→beneficiary-class; differential tax (commons
  taxes gross REVENUE robustly, technofeudal taxes PROFIT gameably); public
  goods + infra feedback; **capital stock w/ depreciation + reinvestment**
  (entropy's cut → real equilibrium/collapse); **innovation** (symmetric additive
  tech + obsolescence sink; incentive from `_residual_claim` — emerges from
  ownership; floor lets more agents afford to gamble). gini FLOATS (heterogeneity).
- `integrated_world.py` — two jurisdictions, asymmetric faithful migration
  (forfeit position, land propertyless in market vs gain a share in commons),
  worker→owner mobility ladder, `max_workers` concurrency, world check_flow.
- `integrated_agent.py` — LLM stay/migrate policy; **neutral, symmetric** prompt
  (do not editorialize — that injects the answer); income-flow observation;
  `system_prompt(selfish=...)` for the de-ideologized control.
- `integrated_search.py` + `run_*.py` — retention/propaganda instrumentation, sweeps.
- `harness.py`/`llm_agent.py`/`observation.py`/`forge_client.py` — Stage-1 substrate.
- Charts: `docs/stage1-verdict.html`, `docs/stage2-verdict.html` (artifacts).

## THE nagging open question (operator's, 2026-07-07) — do this next, it reframes everything

**The model shows capital as escapable; reality shows it irreversibly entrenched.
Why?** Because the model has *choice without power*. It offers a menu (a pre-built
commons + frictionless migration + neutral fixed rules + no coercion). Real
capital is entrenched because it controls the SUBSTRATE: it writes the rules
(rule-capture), enforces them (coercion / exit cost), owns the exits (no
ready-made alternative — the commons must be BUILT from nothing against
resistance — the bootstrapping problem from the opening theory turns), and
compounds advantage into lock-in. The sim answers "would agents PREFER a commons"
(preference) not "can a commons DISPLACE entrenched capital" (power).

**Implication for the next phase:** institutions must be **power-laden**, not just
composable. Requirements:
1. Endogenous, capturable rules — wealth → influence over which charter's terms
   hold (owners bias owner_take/exit in their favor; "capital buys might").
2. The alternative is FOUNDED, not pre-placed — starting from ~nothing, against
   the incumbent's capital/network/rule advantages.
3. Exit has a cost the incumbent can RAISE (the wall).
4. Path dependence / lock-in — early advantage compounds structurally.
Then entrenchment should EMERGE (matching reality), and the real question becomes
the turn-one one: under what conditions can a commons arise anyway (aligned
capital, a sovereign, a rupture).

## Charter generalization — DONE (2026-07-07). Institutional evolution — NEXT.

**Done:** `integrated.py`'s `tick()` no longer branches on `kind`. The two
distribution binaries were dissolved into continuous axes:
- `tax_base_revenue_frac` — 1 = robust gross-REVENUE tax (commons), 0 = gameable
  PROFIT tax (technofeudal); the differential-taxation finding is now the two poles.
- `rent_to_owners_frac` — 0 = social dividend to all (commons), 1 = rentier income
  to owners (technofeudal).
Plus the already-continuous `owner_take` (extraction) and `basic_frac` (equality).
A charter is now a POINT in this space. `validate()` keeps the purity guard for the
named kinds `commons`/`technofeudal` (Goodhart protection for the labels) but
`kind="mixed"` is bounds-only, so hybrids (extraction + dividend + floor) are legal.
Preset `EconomyConfig.mixed()` is a viable social democracy (gini ~0.67, real floor).
Regression-safe: both poles reproduce byte-identically (commons 175.0/gini -0.0,
technofeudal owner_mean 154.93/gini 0.8). Suite 13/13 (3 new tests in test_integrated.py:
mixed-is-legal-intermediate-with-floor, space-is-continuous-and-V-shaped, guard-lifted-only-for-mixed).

**EMERGENT FINDING (adversarially verified 2026-07-07 via Workflow — SURVIVES WITH
CAVEATS; 5 code-running lenses + independent analytic derivation, 32/35 findings
confirmed on re-run):** inequality (small-sample gini over accumulated wealth) is
genuinely **V-shaped** in `owner_take` with a real interior minimum at capital's
headcount share `owner_take == n_owners/n` — reproducible (ground truth reproduced to
machine precision), analytically derived (the unique root of `ot/n_owners ==
(1-ot)/n_workers`, because the firm_net split is the ONLY role-differentiated flow in
tick(); every other nonzero flow is flat-per-agent and cancels), and measure-INVARIANT
(holds under an independent gini, CoV, top/bottom ratio, and income-gini). Mechanism
confirmed at the ledger level: owners are non-producing idle capital, so at
owner_take=0 they are the strictly POOREST agents (owner_mean 1.42 vs worker 97.49); at
n_owners/n the CLASS MEANS are exactly equal (78.27 == 78.27); above it workers
immiserate to 0. Ablating idleness (letting owners also produce) DELETES the V — so the
finding hangs on the modeling choice that owners are pure idle capital (faithful to
technofeudal rentiers; a founder-who-works is not modeled). Rentier corollary holds: no
rational agent accepts owner status unless extraction exceeds its headcount share —
endogenous.

TWO STRONG-FORM CLAIMS WERE FALSIFIED (both were smuggled assumptions the earlier note
carried):
1. NOT "for n_owners=1,2,3." Only n_owners in {1,2} are genuine at n=10. At the test's
   h=0.4, **n_owners=3 COLLAPSES the economy** (total wealth → 0 over owner_take
   0.30–0.40); `world.gini` returns 0.0 for sum<=0, so an argmin search misreads a DEAD
   economy as "perfect equality" — the 0.30 "hit" is the collapse boundary happening to
   coincide with n_owners/n, not equalization. (At h=0 the n=3 economy is solvent and
   genuinely equal at 0.30; the collapse is specific to the tested heterogeneity.)
2. NOT "exactly." The n_owners/n hit is exact only on the coarse 0.05 grid
   (0.10/0.20/0.30 are grid nodes) and in the homogeneous h=0 limit. With heterogeneity
   the continuous argmin scatters n_owners/n ± ~0.01 (seed-dependent; 20-seed mean ≈
   n_owners/n, ~symmetric — NOT the systematic sub-headcount pull one seed suggested).
   Equalization is of class MEANS, not individuals: gini bottoms at ~0.166, not 0,
   because within-worker bonus dispersion persists.

PRECONDITIONS (the location is NOT axis-universal): n_owners/n holds only at
`tax_base_revenue_frac=1` (differential profit tax OFF — the test's value); at frac<1
the crossover moves to `n_owners/(n_owners + (1-tax_rate*(1-frac))*n_workers)`
(sim-confirmed 0.248 ≈ analytic 0.25 at frac=0.5, tax_rate=0.5). Also requires
`rent_to_owners_frac=0` (rto>0 destroys the V, argmin→0), `demurrage=0`, and a solvent
window (subsistence≲7, tax_rate∈~[0.14,0.58], base_rent≲7.9); outside it the economy
collapses or fully equalizes and gini degenerates to 0. Publishable in THIS caveated
form only — the bare "tracks n_owners/n exactly for 1,2,3" would be caught immediately
by any rigorous reader (the n=3 dead-economy artifact). Full record: Workflow run
wf_c074e7e1-a40.

**METRIC DEFECT surfaced (tracked follow-up, fix in Stage-2 analysis layer):**
`world.gini` returns 0.0 when sum<=0, scoring a DEAD economy identically to perfect
equality. Harmless for the shipped solvent tests, but ANY gini argmin sweep crossing a
collapse region is corrupted. The fix belongs in the analysis layer — exclude/flag
sum<=0 (or below-subsistence) points before taking an argmin — NOT in gini's global
contract (that risks the downstream cascade). Fold it into the institutional-evolution
harness below, which is collapse-prone by design.

**Institutional evolution (the frontier) — OFFLINE MVP BUILT 2026-07-07, NOT yet
verified, NOT yet on LLM agents.** `integrated_evolution.py` + `test_integrated_evolution.py`
(12 tests) + `run_evolution.py`. `CharterEcology`: N charters over one shared ledger,
free agents migrate among ALL of them, retention = fitness, cull deserted + spawn
variants (mechanical mutation + a designer-agent channel), instrument the
population-weighted centroid = the attractor. Suite 62/62.

Three FAITHFULNESS GUARDS, each tested (this is where the answer gets smuggled if you
are not careful):
  1. LABEL-FREE observation — agents/designers see opaque ids (c0,c1,…) + NUMERIC
     levers/outcomes, NEVER "commons"/"market"/"technofeudal"/`kind`
     (`test_observation_is_label_free`).
  2. FIXED substrate — only institution axes vary; productivity/subsistence/rent/
     public-goods are identical for every charter, so a charter cannot "win" by being
     secretly more productive (the old smuggled-3×-productivity artifact).
  3. OWNERS ARE REAL — a charter with n_owners>0 assigns real owner agents so
     `owner_take` actually bites; with no owner, extraction is inert (`owner_gross=0`).
     Migrants land propertyless; if owners flee a charter where owning is worse than
     working (below the headcount share — the idle-poor regime), extraction goes inert
     DYNAMICALLY = the V-mechanism acting. Plus the Stage-2 gini metric-defect fix is
     folded in as `gini_or_none` (dead charter → None, excluded from inequality ranking).

FIRST-LOOK SCRIPTED RESULT (a baseline, NOT a finding — scripted FloorSeeker+IncomeSeeker
proxies, deterministic stub designer, 20 agents, 8 seeded charters, 12 gens): across 5
seeds the attractor is 3/5 COMMONS-like pole (owner_take≈0), 2/5 HYBRID interior
(owner_take≈0.2–0.3 WITH a strong dividend/percap floor + socialized rent), 0/5
technofeudal pole. Seed-robust signals: the extractive pole is NEVER an attractor; robust
taxation (tax_base_revenue_frac≈0.85–1.0) and a real floor always survive; the extraction
LEVEL is under-determined (0.0–0.30). LOAD-BEARING CAVEAT (why this is not yet a finding):
`FloorSeeker` literally maximizes the floor, so "floors win" is partly CIRCULAR — the
attractor reflects the proxies' objectives, not free reasoning. The result is a mechanics
baseline; the real question needs the LLM phase.

## POWER LAYER — designed + APPROVED 2026-07-08, BUILDING (offline, no Forge)

Full spec: `docs/power-layer-spec.md` (adversarial design Workflow wf_968461dc-02b — 3
designs, 9 HIGH critiques, architect synthesis). The critics caught a shared FATAL flaw: a
myopic one-tick capture vote makes owner_take's income gradient monotone-positive (owners
always want MORE; the V-min is a class-MEAN equalization point, NOT owner self-interest —
"owners prefer less" is analytically FALSE and cannot be a restoring force), so
"entrenchment emerges" would collapse into a rigged readout of alpha × typed-in wealth ×
founding order in BOTH directions. THE FIX IS THE DELIVERABLE: sweep the voting-horizon and
feedback strength; the headline is a MEASURED map of where the outcome stops being a readout
of initial conditions and becomes an emergent contest. Any conclusion that flips with the
horizon ships as horizon-contingent, never as a finding.

OPERATOR DECISIONS (2026-07-08):
  1. BUILD all 7 increments INC-0..INC-6 offline (byte-identical off-state regression each).
     INC-6 (phase sweep + adversarial-verification Workflow) needs ultracode/opt-in — pause
     for it. No Forge spend in this phase.
  2. RESEARCH QUESTION = ENDOGENOUS-CONCENTRATION CRUX: build wealth-driven
     `ownership_mobility` and run "can a FAIR start (equal wealth, roles by lot — NO typed-in
     concentration) ever endogenously tip into entrenchment?" Report the fixed-role baseline
     ("entrenchment = the concentration you inject") alongside.
  3. CAPTURE MODEL = MULTI-TICK ROLLOUT BEST-RESPONSE (operator override of the realized-
     payoff recommendation): rules move toward the wealth-weighted BEST-RESPONSE found by
     forward-simulating H ticks on an ISOLATED sandbox copy of the charter's current state
     (deepcopy per candidate; the shared ledger must NOT be touched). Horizon H still rigs —
     sweep it, report flips as horizon-contingent. The gradient-sign gate stays as a
     faithfulness check (best-response direction must match the analytic owner_take sign).

BUILD STATUS (suite 72 green, byte-identical off-state held each step):
  - INC-0 ✓ substrate switch-on. EconomyConfig gains infra0/tech0/capacity_floor (defaults
    1.0/1.0/0.0 = byte-identical); capacity = floor+(1-floor)*min(1,K/(cpw*n)); K=0 VERIFIED
    absorbing at floor=0, bootstraps at floor>0. POWER_SUBSTRATE (lock-in loops on).
    `tests/test_power_substrate.py` (5).
  - INC-1 ✓ exit wall. exit_toll institution axis; _migrate does conservation-safe net-of-toll
    (toll_destination swept: capital/owners/burned, all check_flow-clean); trap_foresight in the
    migration policies discounts a walled destination. `tests/test_exit_wall.py` (5).
  - INC-2 ✓ capture = multi-tick ROLLOUT best-response (operator override). Per capture round
    (`every` ticks), per charter, per institution axis: each CLASS (owners/workers) best-responds
    — `best_response()` argmaxes that class's own income over a candidate grid via
    `_rollout_class_incomes`, which clones the WHOLE ecology onto a FRESH ledger
    (`_clone_for_rollout`, shared ledger untouched — tested) and rolls H ticks (retention/exit
    effects present, so exit_toll has a real gradient). The axis drifts toward the wealth^alpha-
    weighted aggregate of the two class preferences (magnitude or sign mode; sovereign ceilings).
    GATE PASSES: owners best-respond toward extraction, workers away; alpha=0 de-extracts (worker
    majority), high alpha + rich owners captures up; direction matches the analytic
    d(income_owner)/d(owner_take)>0 finite-difference. Inert-extraction coerced in the clone so
    validate() passes. `tests/test_capture.py` (6). capture=None => byte-identical.
  - INC-3 ✓ immiseration_k (below-subsistence => factor decay, floor 0.1; over-extraction hollows
    out its own base — capture reverses WITHOUT a rupture) + wealth-driven ownership_mobility
    (ecology `_mobility_step`: rich worker buys in, idle-poor owner abdicates; `labour` now tracks
    ACTUAL owners so ownership can EMERGE from a fair start). `tests/test_feedback_mobility.py` (7).
  - INC-4 ✓ turn-one injectors: `found_charter` (from-nothing: capital0=0/infra0=0.2, capitalized
    by founder_capital_frac via `_migrate` capital_sink + patron_endowment tracked mint); sovereign
    {owner_take_cap/exit_toll_cap ceilings (last word, post-capture), redistribution_rate,
    alpha_cap=0 mandate}; ADDITIVE rupture on the incumbent's @capital (compresses the ratio). All
    conserve. `tests/test_turn_one.py` (5).
  - INC-5 ✓ instrumentation `power_instrument.py`: bootstrap_exponent (founding = bifurcation),
    divergence_trace (capture MEASURED vs alpha=0 counterfactual), readout_probe (outcome vs
    initial-condition), channel_control (alpha=0 must de-extract). `run_power.py` report.
    `tests/test_power_instrumentation.py` (4). FIRST LOOK: plutocracy owner_take->1.0 (gini 0.83,
    divergence 0->0.83); democracy owner_take->0.167 (=n_owners/n, control PASSES); immiseration
    blunts capture (0.62, wealth 6151->1162). NOT verified.
  - INC-6 ✓ phase sweep (`run_power_sweep.py` -> `docs/power_sweep.json`: capture governed by alpha,
    democracy@0 -> near-total capture@>=2) + ADVERSARIAL VERIFICATION Workflow wf_b6589034-8f3 (24
    agents, 18 findings, 15 confirmed real). Suite 94 green through INC-5.

POWER LAYER VERDICT — FAITHFUL_WITH_CAVEATS (adversarially verified 2026-07-08). SUBSTRATE SOLID:
conservation holds under every new flow (0/2560 ticks broke it), off-state byte-identical AND
non-vacuous (11/12 on-states change the fingerprint), capture rollouts hermetic, capture faithful in
the fixed-owner regime (owner_take from the model's own argmax income; alpha=0 de-extracts). The
four confirmed HIGH-SEV defects are now FIXED (2026-07-09), each with a byte-identical off-state
check (fingerprint unchanged: e523d601…), conservation held every tick, and a NEW regression test
proving the artifact is gone. Suite green (17 test files). Details:
  D1 FIXED — `_mobility_step` now keeps `cfg.n_owners == len(owners)` on every role flip
     (integrated_evolution.py ~473), so the rollout clone no longer coerces owner_take->0 on a
     charter that has endogenously grown an owner. owner_take is REACHABLE from a fair start (verified:
     rises to the corner across seeds; test_owner_take_capture_reachable_from_fair_start). RE-ATTRIBUTION:
     the earlier C3 concentration (gini 0.900) was LIVE rentier capture via `rent_to_owners_frac`->1
     because owner_take was dead in the clone — NOT a hoarding artifact and NOT rigged toward the
     outcome; post-fix owner_take is a live channel too. Both channels documented in code.
  D2 FIXED — `bootstrap_exponent` docstring corrected: it is a LINEARIZED sub-capacity rate at FROZEN
     infra0, faithful ONLY in the capital-isolated regime; it is NOT a founding predictor (blind to the
     K=0 absorbing barrier and to infra 0.2->1.0 recovery). Added `founding_bifurcation` — a MEASURED,
     seed/infra-aware probe. Regression (test_bootstrap_exponent_mispredicts_founding_measured_probe_
     does_not): g reads the same negative value for patron=0 and patron=300, yet the measured probe
     correctly splits deadlock (no seed) from survival (patron=300) — g's misprediction exhibited.
  D3 FIXED — `_rupture_step` targets the OLDEST charter by founding age (new `founded_order` stamp),
     not max-@capital, and caps additive damage at the incumbent's LEAD over the strongest alternative
     so a large magnitude cannot overshoot into inverted dominance. Regressions: it protects a patron-
     boosted younger alternative (test_rupture_targets_incumbent_by_age_not_max_capital) and lands the
     incumbent exactly at parity, never below (test_rupture_caps_damage_at_gap_no_inverted_dominance).
     The old rupture test's rigged capital0=20 preselection is replaced by a founded-from-nothing+patron
     alternative.
  D4 FIXED — single-scenario founding claims removed. `founding_region` sweeps patron x reinvest x
     migration and reports the SURVIVAL REGION (empty included). Measured result: survival_fraction
     0.333 — a zero seed deadlocks (K=0 absorbing); a patron seed WITHOUT migration survives across all
     reinvest rates; under myopic IncomeSeeker migration the founded polity empties out regardless of
     capital. Construction-sensitive BOTH ways; the migration collapse is itself a scripted-proxy
     artifact deferred to the LLM phase. run_power.py / run_power_sweep.py report the region, not a point.
  Lower-sev handled: check_flow() asserted every tick in run_power.py + run_power_sweep.py; the sweep
  reports owner_take as a TIME SERIES across ticks 50/100/200 (the brake is chaotic and UNDERSTATED at
  ticks=50 — e.g. alpha=4,k=0.10 owner_take 0.890->0.555->0.229); shared-rng insertion-order edge
  DOCUMENTED at integrated_evolution.py (R&D-coin-flip-confined, does not rig direction, left in place
  to preserve fingerprints). Still-open lower-sev: C3 fragile/non-monotone (robust only alpha>=4).
  NOTE: A-capture + B-immiseration lenses shipped placeholder stubs (harness quirk); their claims were
  adjudicated via reconciliation/other lenses. NEXT: the layer is now trusted for the LLM-agent phase
  (~$42 Forge). Full prior record: task w8953cl21 output.
  (deferred: LLM-agent phase, ~$42 Forge; debt-bondage its own increment.)

## LLM-AGENT PHASE — SUBSTRATE BUILT + STUB-PROVEN 2026-07-09 (offline, $0 Forge; paid run NEXT)

Both halves of the LLM phase are built as LABEL-FREE adapters over the power ecology and proven
offline with StubClient — no Forge spent. The paid run now exercises the whole phase at once.
  - MIGRATION: `disencloser/integrated_power_agent.py` — `LabelFreePowerPolicy` conforms to the
    ecology's `.choose(obs)`; renders `CharterEcology.observe()` as NEUTRAL numbers over opaque ids
    (the Stage-2 `LLMIntegratedPolicy` could NOT be reused — it labels the options "commons"/"market").
    Validate-and-retry, defaults to STAY. `tests/test_power_agent.py` (6): .choose contract, label-free
    guard on prompt+obs, validate contract, live drop-in to CharterEcology (migration fires, conserves).
  - CAPTURE: `disencloser/integrated_power_capture.py` — `LLMCaptureVoter` supplies each CLASS's
    preferred rule POINT from its own reasoning (label-free, neutral lever names — the raw axis key
    `owner_take` is a banned pole tell); the substrate still aggregates by wealth^alpha and drifts, so
    the LLM gives the PREFERENCE and the substrate the POWER. Wired into `_capture_step` via
    `capture={'voter': ...}`; `voter=None` => the scripted rollout best_response, BYTE-IDENTICAL
    (fingerprint e523d601 unchanged). `tests/test_power_capture.py` (6): the alpha gate reproduced via
    LLM votes (plutocracy raises extraction, a worker majority lowers it — the rule-capture control is
    now an EMPIRICAL property of the voter), label-free guard, parse/clamp/no-change-fallback, conserves.
  FAITHFULNESS (unchanged discipline): both prompts are neutral and inject NO objective — whether a
  reasoning population carries a pro-security/equality premium (migration) and whether reasoning owners
  vote to entrench while a worker majority votes back (capture) are now MEASURED, not asserted. The
  scripted realized-payoff drift and the rollout gate remain as the faithfulness references.
  NEXT (paid, ~$42 Forge, needs operator go): a small live smoke (a few agents, real client parses the
  neutral prompt + returns valid actions) then the migration+capture phase run. Forge models available:
  `claude-haiku-4-5`, `claude-sonnet-4-6` (Opus/Sonnet-5 403 on this backend); `.env` holds the $50-capped key.

## LLM-AGENT PHASE — RUN COMPLETE + ADVERSARIALLY VERIFIED 2026-07-12 (~$16 Forge; verdict: docs/llm-phase-verdict.md)

Ran the scripted-mechanics LLM phase on Forge (haiku primary, sonnet replication), T=0, 9318-pair
transcript corpus captured (docs/llm_phase_transcripts.jsonl — fine-tuning-ready messages format).
Every headline routed through the Opus adversarial-verification Workflow (wf_851e3ba0-bfe, 5 refutation
lenses + synthesis, all RAN CODE). Verdicts: C1 CONFIRMED, C2 CONFIRMED, C3 CAVEATED, C4 CAVEATED,
C5 CONFIRMED — NOTHING REFUTED. Full record: docs/llm-phase-verdict.md. The honest spine:

FINDINGS (survived attack):
  1. CAPTURE IS ALPHA-GATED + TIER-ROBUST. LLM owner-voters drift owner_take 0.30->~0.93 at alpha=4 but
     a worker majority holds it ~0.03 at alpha=0 (rule-capture control PASSES — and alpha=0 is a THRIVING
     egalitarian economy mean_wealth 25->7828, NOT a dead null; alpha=4 is the bleak cell, percap->0.1,
     infra->0.2). Replicates on sonnet (0.12/0.94). 0 invalid/defaulted. (llm_phase_capture.json)
  2. FREE EXIT KILLS *REAL* EXTRACTION. A charter paying workers 0 empties to commons_share=1.0; flight
     REVERSES under order-swap (economics, not slot). CAVEAT: near-definitional (extractive spec pins
     worker income to 0) — shows the world is decidable, not that agents reason well. (llm_phase_retention.json)
  3. CONCENTRATION NEEDS MOBILITY *AND* alpha>0. Fixed roles OR democracy (alpha=0) prevent it (gini 0.07 /
     0.26); fluid+alpha=4 -> gini 0.90. CAVEAT: 0.90 is the n=10 ceiling (n-1)/n; alpha=1 bimodal. (llm_phase_crux.json)

THE KEY CORRECTION (C4 — the method catching a PESSIMISTIC over-read, exactly what it exists for):
  My earlier framing "a capital-rich EXTRACTIVE incumbent dominates a viable commons; extraction wins" is
  WRONG. The verification found the founding mechanic (n_founders=3 from c0) DRAINS the incumbent's only 2
  owners to seed the commons, so at release the incumbent has ZERO owners -> extraction is INERT
  (owner_income~0, incumbent gini->0.03). Agents flee to a RICHER, DE-FACTO NON-EXTRACTIVE incumbent, NOT
  technofeudalism. Cross-check: C2 (extraction REAL) retains the commons 100%. So the honest, narrow finding
  is: "a capital/tech-poor young commons cannot out-retain a RICHER ESTABLISHED (non-extractive) co-op" —
  NOT "agents tolerate technofeudalism." No pro-commons premium was actually tested (no genuine extraction at
  release). Founding remains a retention + tech/capital lock-in problem, not a capital-alone problem.

TOP-3 NEXT (from the verdict): (1) retention with rent_to_owners_frac swept 0.3-0.9 (workers keep SOMETHING)
to find where extraction becomes survivable — turns C2 from definitional into a measured exit threshold. (2)
THE high-value falsification: re-run commit_release with the incumbent RETAINING its owners (reduce n_founders
or re-seed owners post-founding) so it is GENUINELY extractive at release — if the commons then retains, "no
premium" collapses. (3) cadence x seed robustness on the capture endpoint (0.93@every=5 vs 0.71@every=10) +
multi-seed sonnet + n>10 to separate real concentration from the (n-1)/n ceiling.
CONTINGENCIES (all findings): T=0 only; haiku + single-seed sonnet; one scenario per cell; scripted cadence;
agent reasoning unobservable (64-tok JSON votes). Balance ~$23 of the $50 cap remains.

## Infra / how to run

- Forge inference: `.env` (gitignored) holds a **$50-hard-capped** `disencloser`
  Forge key (`op://3dl-ops/2ouq3uagcshfqo4cx3cg64ccxe/…` is the root key in 1Password;
  the project key was minted from it — see plan doc). ~$8 spent so far. Balance:
  `GET {FORGE_BASE_URL}/v1/me/balance`. Available models: `claude-haiku-4-5`,
  `claude-sonnet-4-6` (Opus/Sonnet-5 return 403 on this Bedrock backend).
- Run tests: `cd ~/projects/disencloser && for t in tests/test_*.py; do python3 $t; done` + `python3 run.py`.
- Verification pattern (high value): a Workflow with adversarial lenses that RUN
  code to break invariants, then verify each finding. See prior runs; it caught
  15, 12, and 16 real issues across the three stages. USE IT before trusting any
  new mechanism or drawing any conclusion.
- Plan/status: `docs/stage1-plan.md` (has a Stage-2 section). Tracked as repo docs
  (NOT rd/campfire — campfire is being retired; see global memory).
