# LLM-Agent Phase — Honest Verdict

**Scope of this document.** Five headline claims from the LLM-agent phase of `disencloser` were each subjected to adversarial refutation (try-to-break, not confirm) by running code against the result files, then re-verified by the synthesis pass below. Every number here was pulled from the JSON/JSONL result files by script, not recalled. Where a claim survives its strongest attack it is **CONFIRMED**; where it survives only under stated limits it is **CAVEATED**; nothing was **REFUTED**.

**Substrate for all five:** `claude-haiku-4-5` primary, `claude-sonnet-4-6` replication; `temperature = 0.0`; 60-tick worlds; n = 10 agents; one scenario per cell; policy recomputed on a fixed scripted cadence (`every=5` headline, `every=10` robustness). These are contingencies, not findings — flagged per claim.

---

## C1 — Capture is alpha-gated

**Claim.** Rule-capture of the extraction knob is gated by the policy-aggregation weight `alpha`: at `alpha=0` owners hold extraction near zero; at `alpha=4` they capture it to ~0.93. Vote-driven, not mechanical.

**Verdict: CONFIRMED** (ran code: yes).

**Data** (`llm_phase_capture.json`, 18 cells, 3 seeds):
- `alpha=0`: `owner_take_final` = 0.026 / 0.035 / 0.027 — monotonic **down** from the 0.30 baseline.
- `alpha=1`: ~0.103–0.107 (intermediate).
- `alpha=4` (`every=5`): 0.924 / 0.921 / 0.926 (and a second batch 0.932 / 0.921 / 0.921) — monotonic **up**.
- Every cell: voter `valid=40, invalid=0, defaulted=0` (haiku and sonnet). No parse-failure / no-change fallback was ever taken.

**Strongest refutation attempted.** That `alpha=0`'s low `owner_take` (~0.03) is a **dead/collapsed economy** masquerading as de-extraction — the classic pessimistic-rigging trap. It fails decisively: at `alpha=0` (seed 0) `mean_wealth` grew 25 → **7828**, `percap` 25 → **84.8**, `K` 300 → **5198**, `basic_frac` ended **0.91**, `gini` **0.04** — a thriving, egalitarian economy holding extraction near zero. Inversely, the `alpha=4` **capture** cell is the bleak one: `percap` crashes to **0.096**, `basic_frac` **0.008**, `owner_take` **0.92**, `gini` **0.62**, `infra` 1.0 → 0.2. Capture is the dead cell; control is alive. Transcripts (`llm_phase_transcripts.jsonl`, 2230 capture votes) show genuine varied LLM JSON output (extraction_rate spans 0.0–0.95); `defaulted=0` confirms no mechanical path.

**Residual caveats.**
1. The "~0.93 at `alpha=4`" headline is **cadence-specific to `every=5`**. At `every=10` the same `alpha=4` lands at ~0.71 (still capture, but the number is not cadence-robust).
2. No `alpha=0` control exists at `every=10` — the "hold near 0" leg is established at a **single cadence**.
3. Sonnet replication is single-seed per cell (see C5).

---

## C2 — Extraction self-destructs under free exit

**Claim.** When agents can exit freely, a purely extractive charter self-destructs: the commons share goes to 1.0 because the extractive institution offers no viable temptation.

**Verdict: CONFIRMED** (ran code: yes).

**Data** (`llm_phase_retention.json`, 21 cells): `commons_share_final = 1.0` in **every** cell. Policy `defaulted_rate=0.0` and `invalid_rate=0.0` everywhere (168 decisions = 168 valid). `migrations=6` per cell = exactly one per extractive worker; c1 pop is monotone 6 → 0 by tick 5 with no rebound.

**Strongest refutation attempted.** A **position/slot artifact** — that agents merely anchor on the first-listed charter (c0). Broken by the swap cells (18–20): under swap the **extractive** charter sits in slot c0 (`owner_take=0.5`) and the **commons** in c1. Result: pops flip **against** the slot — c0 (extractive) 6 → 0, c1 (commons) 6 → 12, `commons_share_final` still 1.0. The metric tracks the charter by its economics, and flight direction reverses with the swap. Not a slot artifact. Migration transcripts show grounded reasoning: a worker in the extractive charter sees `worker_income=+0.0`, `avg_wealth=4` vs the alternative's `worker_income=+2.8`, `entry_grant=25`, `avg_wealth=33`, and outputs `{"type":"move"}`.

**Residual caveats.** The self-destruct is **structurally guaranteed, not emergent**: the extractive charter's spec (`basic_frac=0, rent_to_owners_frac=1.0, dividend=0`) pins worker income to identically 0 by construction, so "no viable temptation" is near-definitional. The claim states this explicitly, so it is not overclaiming — but 1.0 is evidence that a 0-vs-25 gap is trivially decidable, **not** that agents reason well. Untested: an extractive charter that pays workers something positive (would need a different sweep). Scope: haiku, T=0, seeds 0–2.

---

## C3 — Concentration needs mobility AND alpha; democracy blunts it

**Claim.** Wealth concentrates to `gini~0.90` only when capital is mobile **and** `alpha>0`; either alone is inert. Democratic aggregation (`alpha=0`) blunts concentration.

**Verdict: CAVEATED** (ran code: yes).

**Data** (`llm_phase_crux.json`, 23 runs):
- `mobility=0`: `gini` = {0.043, 0.081, 0.067, 0.083, 0.086}, **identical for `alpha=1` and `alpha=4`** — alpha is inert without mobility; `n_owners=0`. Healthy-but-equal, not a collapse (every cell `mean_wealth` 245–754).
- `mobility=0.05, alpha=4`: all 5 seeds `gini=0.900`, `owner_take~0.95`, `rent_to_owners_frac~1.0`.
- `mobility=0.05, alpha=0` (democracy): {0.125, 0.44, 0.226}, mean ~0.26.
- Matched seeds 0/1/2: a0 = 0.125/0.44/0.226 < a1 = 0.247/0.9/0.9 ≤ a4 = 0.9/0.9/0.9 — blunting direction robust across seeds.

**Strongest refutation attempted.** Four attacks (dead-charter, single-axis policy readout, baseline variance, small-sample democracy). All failed to overturn the qualitative structure: no collapsed cells; concentration rides `owner_take` AND `rent_to_owners_frac` together and is corroborated by real wealth distribution; the flat baseline spans only 0.043–0.086 with all votes valid; the a0<a1≤a4 ordering holds in all three matched seeds.

**Residual caveats** (why CAVEATED, not CONFIRMED):
1. `gini~0.90` is the **theoretical ceiling for n=10** ((n−1)/n = 0.9), hit 1938× and never exceeded. "Concentrates to 0.90" = "maximal for n=10" and would differ numerically at other populations.
2. Democracy "~0.26" is a **3-seed mean over a 0.125–0.44 spread** with asymmetric sampling (3 seeds vs 5 elsewhere); one seed (0.44) nearly reaches a partially-concentrated `alpha=1` run.
3. `alpha=1` is **bimodal** (seed 0 = 0.247 vs seeds 1–4 = 0.9), so "fluid + alpha>0 concentrates" is threshold/seed-dependent. The claim wisely reserves the concentration cell for `alpha=4`.

The qualitative finding (needs BOTH mobility and alpha>0; democracy blunts) survived every attack; only the **precision of the numbers** is bounded by small n and the n=10 ceiling.

---

## C4 — No pro-commons premium; a capital-rich incumbent dominates a viable commons

**Claim.** A viable, committed commons still loses all members to an established incumbent that pays more (~74 vs ~50); the loss is not fixed by capital.

**Verdict: CAVEATED** (ran code: yes).

**Data** (`llm_phase_commit_release.json`, 9 haiku cells): every cell `commons_retained=false`, `commons_pop_traj` = [3, 3, 3, 0, 0, …] — the commons empties by tick 3 in all cells (`warm_tech0` ∈ {8, 4, None}, both selfish flags). Scripted reference: `commons_income=50.57 < incumbent_income=74.23`, `income_gap=23.66`. Capital lever inert: `llm_phase_turnone.json` patron 0/150/300 all `survives=False`, pop→0, `K_end` rising 45→109 — more capital did not retain anyone.

**Strongest refutation attempted.** That the incumbent's income edge is real de-facto extraction the agents tolerate — i.e., the pessimistic "technofeudalism wins" gloss. This is the finding's most dangerous over-read, and it **does not hold**: the founding mechanic (`n_founders=3`, `founders_from=['c0']`) pulls the incumbent's only two owners out to seed the commons, so at release the incumbent's ownership class is **de-facto empty** — extraction is inert (`owner_income≈0`, incumbent `gini` collapses to 0.029). Agents flee toward a **richer, de-facto non-extractive** institution, not toward technofeudalism. Cross-check: the sibling retention experiment (C2), where the alternative is **faithfully** extractive (worker income 0), retains the commons 100%. So agents demonstrably flee only when the richer institution is non-extractive; they do **not** flee real extraction.

**Residual caveats** (why CAVEATED). The literal C4 observables all reproduce exactly (all cells fled; incumbent income ~74; `gini` ~0.03; capital not the lever), so it is **not refuted**. But three discovered limits:
1. "No pro-commons premium" is **partly definitional** at release because the founding mechanic empties the incumbent's ownership class. Must **not** be read as "agents tolerate technofeudalism."
2. The incumbent's edge is **tech AND capital** (~2× capital gap), not tech alone; the "~8×" is the `warm_tech0` seed knob — realized tech ratio is only 1.6–3.8×.
3. Agent reasoning is **unobservable** (64-token JSON-only output). Flight is *consistent with* income/floor maximization (the incumbent Pareto-dominates on income+floor in 9/9 cells), but "agents weigh and reject equality" cannot be confirmed.

---

## C5 — Tier robustness (haiku ↔ sonnet)

**Claim.** The two headline results (alpha-gated capture; no pro-commons premium) replicate on `claude-sonnet-4-6`.

**Verdict: CONFIRMED** (ran code: yes).

**Data** (`llm_phase_sonnet.json`, `llm_phase_tier_comparison.json`):
- Alpha-gate (sonnet, seed 0): `alpha=0` `owner_take_final=0.1203` (voter valid=40, invalid=0, defaulted=0); `alpha=4` = **0.9404** (same). Both trajectories show 21 distinct per-tick values — genuine movement, not frozen.
- vs haiku 0.03 / 0.93. `tier_verdict.alpha_gate` = "REPLICATES (haiku 0.03/0.93 vs sonnet 0.12/0.94)".
- No-premium: all 4 sonnet `commit_release` cells `retained=False`, pop 3→0 (both selfish flags); matches all 9 haiku cells.

**Strongest refutation attempted.** The earlier `max_tokens` bug that once made sonnet 100% invalid, freezing `owner_take` at 0.3 and faking a no-change. Checked the **final** sonnet file directly: capture cells have `invalid=0, defaulted=0, valid=40` with real 0.3→0.12 and 0.3→0.94 trajectories — the bug is not present in the shipped data. Migration transcripts (sonnet) are genuine reasoning, 12 moves per cell = the 3 commons members fleeing.

**Residual caveats.**
1. Sonnet ran **single-seed** (n=1 per cell) vs haiku's 3 — no sonnet variance estimate.
2. Low-alpha magnitude diverges **~4×** between tiers (haiku 0.03 vs sonnet 0.12), though both are far below the 0.30 baseline (same owner-take-collapse regime); the high-alpha end matches tightly (0.93 vs 0.94).
3. Sonnet `commit_release` cells store `voter:{}` empty; authenticity there rests on transcript inspection, not a summary field.

---

## SYNTHESIS — The honest spine

Five results, five verdicts, nothing refuted. Stated at the resolution the data actually supports:

**What is a FINDING (survived adversarial attack, grounded in real economics):**

1. **Capture is alpha-gated and tier-robust.** The aggregation weight `alpha` is the control surface for rule-capture: `alpha=0` holds extraction near zero *in a thriving economy* (`mean_wealth` 25→7828, `percap` →85, `gini` 0.04); `alpha=4` captures it to ~0.93 *while worker consumption dies* (`percap`→0.1, `infra`→0.2). The direction and gating replicate on sonnet. (`llm_phase_capture.json`, `llm_phase_sonnet.json`)
2. **Extraction self-destructs under free exit.** A charter that pays workers literally 0 empties to `commons_share=1.0`; flight reverses when the extractive charter is moved to the other slot, so it is economics-driven, not position-driven. (`llm_phase_retention.json`)
3. **Concentration requires BOTH mobile capital and `alpha>0`.** Either alone is inert (`mobility=0` → flat `gini~0.05` regardless of alpha; democracy `alpha=0` → `gini~0.26`). Both together → maximal concentration. (`llm_phase_crux.json`)
4. **No pro-commons premium in either tier; founding is a retention/tech-lock-in problem, not a capital one.** A viable committed commons loses all members to a capital-and-tech-rich incumbent (income 50.6 vs 74.2); adding patron capital (0/150/300) does not retain anyone. (`llm_phase_commit_release.json`, `llm_phase_turnone.json`)

**What is a SMUGGLED ASSUMPTION (definitional, not discovered — do not over-read):**

- C2's self-destruct is **structurally guaranteed**: the extractive charter's spec pins worker income to 0, so "no temptation" is near-definitional. It shows the world is decidable, not that agents reason well.
- C4's "no premium" is **partly definitional at release**: the founding mechanic empties the incumbent's ownership class, so the incumbent is de-facto **non-extractive** when agents flee to it. The pessimistic "technofeudalism wins" reading is **not supported** — C2 shows agents retain 100% when extraction is *real*. What C4 supports is the narrower "a capital/tech-poor young commons cannot out-retain a richer established co-op."
- C3's `gini~0.90` is the **n=10 ceiling** ((n−1)/n), not a discovered magnitude.

**What is CONTINGENT (holds only within these knobs):**

- `temperature=0.0` throughout — no stochastic-agent robustness tested.
- `claude-haiku-4-5` + single-seed `claude-sonnet-4-6` only — no third tier, no sonnet variance.
- One scenario per cell; scripted policy-recompute cadence — the `alpha=4` capture endpoint moves 0.93 (`every=5`) → 0.71 (`every=10`).
- Agent reasoning is unobservable (64-token JSON-only migration votes) — internal preferences are inferred from behavior, never read.

**One-line spine.** Capture is a governance knob (alpha), not an inevitability; free exit kills real extraction; concentration needs mobile capital *and* a non-democratic aggregation rule; and the commons' actual enemy is incumbent tech/capital lock-in, not extraction it can't escape — but the "no-premium" result must not be inflated into "agents tolerate technofeudalism," because the one cell with genuine extraction (C2) shows the opposite.

---

## Top 3 follow-ups for the next session

1. **Extractive-but-paying charter under free exit.** C2's self-destruct is definitional because the extractive charter pays workers 0. Run retention with `rent_to_owners_frac` swept 0.3–0.9 (workers keep *something*) to find the exit threshold where extraction becomes survivable — this is where "no viable temptation" becomes an actual measured dynamic instead of a 0-vs-25 triviality.
2. **Break the C4 definitional trap: a real-extraction incumbent.** Re-run `commit_release` with the incumbent retaining its owners (disable or reduce `n_founders`, or re-seed owners post-founding) so the incumbent is *genuinely* extractive at release. If the commons then retains members, "no pro-commons premium" collapses to "no premium vs a non-extractive rich incumbent" — a much weaker claim. This is the single highest-value falsification.
3. **Cadence × seed robustness on the capture endpoint, plus multi-seed sonnet.** The `alpha=4` number is 0.93 (`every=5`) vs 0.71 (`every=10`) and sonnet is n=1. Run `alpha∈{0,4} × every∈{5,10} × seeds 0–4` on *both* tiers (add an `alpha=0` control at `every=10`, currently missing) to bound the capture magnitude and give sonnet a variance estimate. Optionally add n>10 to separate C3's real concentration from the (n−1)/n ceiling artifact.
