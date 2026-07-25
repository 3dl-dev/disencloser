# Disencloser — Stage 1 plan ("Layer 1")

**Goal:** make the substrate answer the three descriptive questions — can free
agents **(a) operate** the commons, **(b) keep it stable**, and **(c) elect**
into it over the market — by adding agent mobility and swapping scripted
policies for LLM "free-will" agents at one hand-tuned config (**δ=0.10, m=0**,
dividend on — the Stage-0 optimum).

This is descriptive only. The optimization loop (Stage 4) and adversarial
red-team (Stage 2) are **out of scope** here — do not build them.

> Tracked as a repo doc (not rd) by decision: campfire is being retired and this
> fresh repo has no local rd/agent-spec backend. Revisit once `ready`→Nostr
> lands. Rigor tier (Pass 0): **standard** — implementer → reviewer →
> veracity-adversary per wave; no full sweep battery.

## Status (2026-07-06)

**Wave 1 complete, verified, hardened.** S1-mobility, S1-savings, S1-obs
implemented with tests; Stage-0 stays byte-identical (exit-neutrality
`rel.diff=0.00e+00`). A 7-lens adversarial verification workflow (22 agents,
running experiments) surfaced 15 findings, all folded back in:
- dividend float-split crash under sustained issuance → last-member-remainder +
  12k-tick regression; `check_conservation` false-negative at large supply →
  magnitude-relative tolerance;
- `validate_action` accepted NaN/Inf and unexpected keys → finiteness +
  allowed-key checks; `extract_action` greedy regex → first-object `raw_decode`;
- **savings test proved the wrong thing** (Saver>Spendthrift was over-bid waste,
  not shocks) → foil replaced with `HandToMouth`; test now requires the advantage
  to collapse at `bust_prob=0`, isolating the shock as the cause;
- migration-guard coverage gaps → 3 guard tests.

**P0 done** — dedicated Forge account `disencloser` created, **hard-capped at $50**
(prepaid balance, `agent` role so it's balance-gated; 402 `balance_depleted` on
exhaustion). `.env` holds the capped key (root key stays in 1Password). Verified
enforcing (balance decrements per call).

**S1-llm done (operability proven).** `forge_client.py` (stdlib, metered) +
`llm_agent.py` (`LLMPolicy` — one inference/tick decided in the migration phase
and reused by the marketplace; validate-and-retry; safe-hold fallback;
`StubClient` for offline tests). Live operability against real capped Forge:
`valid_frac=1.00`. The live test first exposed a real failure (0.50 — Haiku
preambled past the token cap and emitted no JSON); fixed with a JSON-only prompt,
`normalize_action` (strips model chatter like a `reason` field), and token
headroom. Known quality caveat: Haiku trades timidly (1 unit) — richer decisions
need stronger probe models / prompt tuning at the harness stage.

Full suite **7/7 green** (regression, mobility, savings, obs, conservation,
llm_agent, Stage-0 gates). Total Forge spend so far: ~$0.03 / $50.

**S1-instr + S1-harness + S1-verdict done — first live free-agent run.**
`instrument.py` (retention, flows, composition-of-leavers, by-tier),
`harness.py` (tiered crowd=haiku / probes=sonnet-4-6, spend-guarded), `run_harness.py`.

**First verdict** (δ=0.10, m=0, dividend on; 6 haiku + 4 sonnet; 12 ticks; open
exit; seed 1; $0.11 spend):
- (a) **operate: yes** — valid_frac 1.0 (110 decisions, 0 invalid).
- (b) **stable: partial** — commons 5→3, held 3 for 9 ticks (didn't collapse, didn't recover).
- (c) **elect: no** — net flow entirely OUT (2 left, 0 joined). **Headline: 100% of
  the reasoning probes (2/2) left the commons; 0% of the cheap crowd (0/3) did.**
  The commons retains only non-reasoning inertia; every agent that could evaluate
  the demurrage tax against an open exit left.

**δ sweep at scale done** (5 δ × 3 seeds × 16 ticks, 14 agents, concurrent
decisions, $3.66). `sweep_delta.py` → `docs/delta_sweep.json`; chart
`docs/stage1-verdict.html`. Result: **no demurrage rate reliably retains free
agents.** Leave-rate by δ (probe / crowd): 0→67/0% (control: δ=0 makes commons≡
market), 0.02→100/89%, 0.05→92/78%, **0.10→100/100% (uniformly lethal, commons→0
every seed)**, 0.20→67/67%. Dynamics are a bistable leaky bucket: heavy churn
(up to 49 entries/run), net drain at any real δ, but 2 runs herded *into* the
commons (→11, →14) — path-dependent, not clean.

**Load-bearing confound (not yet controlled): dividend-blindness.** A
demurrage-funded dividend is ~net-neutral for an average holder; agents may be
fleeing the visible tax without valuing the dividend, and they leave before it
accumulates (cold-start). So the established claim is "these agents, as prompted,
don't stay" — NOT "the mechanism is unviable." **Decisive next experiment: give
agents the net (tax−dividend) effect / force net-effect reasoning and re-run; if
they still leave, that's the real finding.** Also worth: dampen herding (hide or
lag population counts), longer horizon so the dividend materializes.

## Invariants (bind every item)

1. **The exit stays frozen and neutral.** The Market is never tuned, always
   reachable, outside any future optimizer boundary. Under mobility its params
   must not drift and the CC↔MC conversion rail must be rent-free.
2. **Retention-under-open-exit is THE loss / sufficient statistic.** An
   inoperable, unstable, or coercive commons all manifest as agents leaving.
3. **Deterministic given seed, except LLM stochasticity.** Keep the Ledger /
   Sovereignty / Contract abstractions unchanged so Stages 1.5 (many
   sovereignties), 2.5 (Kosmos), 3 (open goods) slot in without a rewrite.
4. **The population must have a genuine savings motive** — else commons and
   market are indistinguishable and retention measures nothing.
5. **All inference routes through Forge** (metered, cached, multi-model). No
   direct Anthropic calls, no campfire, no crypto, no Nostr.

## Forge integration contract (the inference backend)

Source: `~/projects/forge` (Go impl; routes `internal/handler/handler.go`).

- **Transport:** OpenAI-compatible `POST {FORGE_BASE_URL}/v1/chat/completions`,
  auth `Authorization: Bearer $FORGE_API_KEY`. Use the `openai` Python client
  with `base_url=f"{FORGE_BASE_URL}/v1"`. For prompt-cached Claude calls, use
  the Anthropic path `POST /v1/messages` with `cache_control` breakpoints.
- **Models (one endpoint, pick per tier):** crowd → `claude-haiku-4-5` or
  cheaper open (`glm-4.7-flash`, `nova-micro`, `qwen3-32b`); probes →
  `claude-sonnet-5` / `claude-opus-4-8`. Catalog: `forge/internal/catalog/models.yaml`.
- **Prompt caching:** explicit `cache_control:{type:"ephemeral"}` on the stable
  system block (Claude family only, min ~1024 tok, ≤4 checkpoints); `@deepinfra`
  GLM models cache automatically. Cache hits report in
  `usage.cache_read_input_tokens`. **Design the per-tick prompt as [cached stable
  prefix: rules + economy description] + [dynamic tail: this agent's private
  state + legal actions]** so the prefix is paid once per run, not once per tick.
- **Metering / cost-bound:** set headers `X-Forge-Project: disencloser`,
  `X-Forge-Session-Id: <run-id>`, `X-Forge-Agent-Type: crowd|probe`. Read real
  spend from response `usage` and/or `GET /v1/me/balance`.
- **Constraints:** `stream:true` → 501 (single-shot per tick, fine);
  `max_tokens` ≤ 4096 (fine); **`json_schema` response_format is REJECTED** —
  structured actions come via tool/function-calling or JSON-in-content +
  validate + one retry, never `response_format`.
- **Prereq (human):** export `FORGE_BASE_URL` + `FORGE_API_KEY` (1Password
  `op://3dl-ops/2ouq3uagcshfqo4cx3cg64ccxe/…`). Live host not in-repo.

## Prerequisite

**P0 — Forge credentials provisioned** *(human)*. `FORGE_BASE_URL` +
`FORGE_API_KEY` exported and a smoke call (`GET /v1/whoami`, `GET /v1/me/balance`)
succeeds. Blocks S1-llm and S1-harness real-inference done conditions.

## Item tree

### Wave 1 — foundational (parallel)

**S1-obs — Agent observation + action schema** · `implementer` · sonnet ·
test-only
- **Done:** a documented observation builder (agent private state + both
  economies' visible stats + legal actions) and a structured action schema, with
  a validator and validate-then-retry extraction. Scripted *and* future LLM
  policies consume the identical interface. Prompt is split into a cacheable
  stable prefix + dynamic tail. Schema-validation tests pass (valid action
  accepted, malformed rejected + one retry path exercised).
- **Constraints:** no `json_schema` response_format (Forge rejects it); action
  space = existing world actions + `migrate`. Don't couple to any model yet.

**S1-savings — Environment has a genuine savings motive** · `implementer` ·
sonnet · feature
- **Done:** the goods process gains income/need volatility (stochastic shocks)
  so holding currency buffers utility across bad ticks. A savings-rational
  scripted agent holds avg balance > 0 and out-utilities a spend-to-zero agent
  in the *market*. Test proves holding is rewarded (integration, over a run).
- **Constraints:** must apply identically to both economies (neutrality);
  tune shock magnitude so the motive exists but doesn't dominate.

**S1-mobility — Neutral exit rail + recorded migration** · `implementer` ·
sonnet · feature
- **Done:** world exposes a `migrate` action; CC↔MC conversion at a frozen,
  rent-free rail; membership updates; every migration logged (agent, from→to,
  tick); currency conservation holds across conversion; commons retention
  (membership over time) queryable from `world.history`. Test proves a CC→MC→CC
  round-trip conserves value and Market params are untouched post-migration.
- **Constraints:** the rail and Market are frozen — no fees, no drift.

### Wave 2 — parallel

**S1-llm — LLM agent operates the economy (OPERABILITY)** · `implementer` ·
opus (policy) / runs Haiku · feature · ⟵ S1-obs, P0
- **Done:** an LLM policy on the S1-obs interface calls the **real Forge
  endpoint** (cached prefix, metering headers set) and returns schema-valid
  actions via tool-calling / validated-JSON. A small all-LLM run over K ticks
  yields ≥95% valid actions and above-chance need-satisfaction, no crashes.
- **Constraints:** **no mocking the model** — done condition requires real Forge
  calls with recorded `usage`. Handle invalid outputs with the S1-obs retry, not
  by loosening the schema.

**S1-instr — Retention, defection, composition-of-leavers** · `implementer` ·
sonnet · feature · ⟵ S1-mobility
- **Done:** from a run, compute the retention curve (commons membership over
  time), a defection-event log, and a **composition metric** — wealth/type of
  leavers vs stayers (the adverse-selection detector). Test computes all three
  from a recorded run.

### Wave 3

**S1-harness — Tiered, cost-bounded run** · `implementer` · sonnet · feature ·
⟵ S1-mobility, S1-llm, S1-savings, P0
- **Done:** instantiates a Haiku/cheap crowd + a few Sonnet/Opus probes, runs
  the two-economy world with mobility at **δ=0.10, m=0** under a **max-spend
  budget** read from Forge metering, emits a run log + S1-instr output, and
  halts cleanly at budget. Test: a bounded run completes under budget and
  produces the instrumentation artifact.
- **Constraints:** crowd may fall back to scripted if budget is tight — but the
  probes (the instrument) must be LLM. Budget enforced against real spend.

### Wave 4

**S1-verdict — Descriptive verdict on (a)/(b)/(c)** · `analysis` · opus · ⟵
S1-harness, S1-instr
- **Done:** a written verdict grounded in a **real** harness run: do free agents
  operate the commons; does it hold or bleed to the exit; who elects in/out and
  is there adverse selection — with the retention curve and composition numbers
  as evidence. Flag any instability/exploit observed as Stage-2 input.

## Reviews, veracity, coverage

- **Reviews (1 each):** S1-mobility review must verify exit-rail neutrality +
  conservation; S1-llm review must confirm real-Forge/no-mock + valid-action
  handling.
- **Veracity-adversary (in-wave, W2/3):** targets the two mockable hard parts —
  (1) faking the Forge call / "valid actions" (rewrite: test must hit the real
  endpoint and record `usage`); (2) a silently-rigged exit rail — lossy
  conversion or a drifted Market (rewrite: round-trip conservation + Market-param
  invariance asserted).
- No full sweep battery (standard tier).

## Shape

- **Total:** 7 build/analysis + 7 reviews + 1 veracity + 1 human prereq.
- **Critical path:** P0 → S1-obs → S1-llm → S1-harness → S1-verdict (~4 waves).

---

## Stage 2 — the integrated model (built 2026-07-07)

The Stage-1 verdict was a narrow slice (a lossless-exit monetary tax). Stage 2
models Varoufakis's system *and* technofeudalism true-to-form, fully
parameterized, invariants sign-locked (Goodhart guard).

Increments (all offline-tested, 9/9 test files green):
- **1 income/ownership core** (`integrated.py`) — commons one-share-one-vote
  (basic+bonus+dividend+PerCap, a floor) vs technofeudal owner-extraction +
  subsistence wages. Validated: commons floors all at ~250, technofeudal splits
  owners-vs-workers-0, gini 0.8.
- **2 two-jurisdiction world + asymmetric migration** (`integrated_world.py`) —
  leaving forfeits your position; you land in the market PROPERTYLESS as a
  worker; entering the commons grants a share + PerCap (once). Real worker→owner
  `mobility_rate` ladder (the American-Dream kernel).
- **3 rent/zoning** — all public revenue → pool → beneficiary class (dividend to
  all in commons; rentier income to owners in technofeudal). Rent MORE than
  doubles owner wealth in technofeudalism, neutral in the commons.
- **3.5 public goods + differential tax** — commons taxes REVENUE (robust),
  technofeudal taxes PROFIT (gameable; rent shelters value). Emergent result:
  technofeudalism starves public goods → infra collapses to 0.20 → productivity
  craters → owners fall 700→175. Commons funds infra, stays at 1.0.
- **4 LLM decisions** (`integrated_agent.py`) — free agents choose stay/migrate
  from a faithful, neutral prompt. Operability valid_frac 1.0.
- **5 search + propaganda instrumentation** (`integrated_search.py`) — measures
  worker_retention vs actual_mobility (the wedge = the American-Dream premium).

**Verification:** adversarial multi-lens workflow over Inc 1–4 running.
**Next:** fix any findings, then the mobility-sweep experiment
(`run_mobility_sweep.py`) — does worker retention track the real odds, or stay
high on hope? Chart + report.
