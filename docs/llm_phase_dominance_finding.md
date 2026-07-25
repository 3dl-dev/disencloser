# EXP-1 pre-finding — the fixed substrate makes the commons dominate worker income ($0, offline)

Calibration (docs/llm_phase_calibration.json, `run_llm_phase.py calibrate`) falsified EXP-1's original
"pro-commons premium via income crossover" design BEFORE any Forge spend.

**Result:** under the faithful fixed-productivity substrate (POWER_SUBSTRATE, all charters identical
physics), the extractive charter pays workers **0.00 net/tick at EVERY owner_take in [0, 0.8]**, versus
the commons' **3.38 net/tick**. There is no extraction level at which the "market" out-pays the commons
for a worker — the commons strictly dominates on worker income, because it has no extraction leak and
carries recurring floors (dividend + equal basic + percap) the extractive charter lacks.

**Why this matters (method):** the Stage-2 "pro-commons premium" (default population needs ~3x market
pay to defect) implicitly required the market to have a worker-income EDGE. Under a fixed substrate that
edge does not exist — it was, in the two-jurisdiction Stage-2 model, partly an artifact of the market's
distribution mechanics. So a premium measured as an income crossover is unmeasurable here WITHOUT
smuggling a market pay-advantage back in (the exact class of artifact this project exists to kill).

**Consequence for EXP-1:** the extractive charter's only faithful lure under a fixed substrate is the
**ownership lottery** — enter as a worker earning ~0, but with a wealth-gated path to becoming an owner
(owner income ≈ +10/tick, capturing extraction). EXP-1 is therefore redesigned to measure whether a
reasoning population chases that ownership dream over the commons' guaranteed floor, and whether a
`selfish=True` population chases it harder than the default (the premium, relocated from pay to lottery).
Ownership access is surfaced as a neutral observable (`ownership_access`) so the lure is perceivable —
precedented by the Stage-2 world, which showed the worker→owner chance.
