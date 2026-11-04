# AE-01 — Lightweight electric aircraft for civilian sensing

**Proposed repository:** `sensing-aircraft`  
**Status:** Research specification, 2026-10-28; implementation and experiments have not been executed.  
**Intent source:** [eng-research, Aerospace → ultra-lightweight airplane for sensoring](https://app.notion.com/p/402a1ee8bd068049accae3dcf68095ae). The source asks for minimum aircraft weight with strong sensing capability and identifies autonomy and electric propulsion as common themes.

## 1. Research proposition and independent value

Build a reproducible aircraft-and-payload sizing laboratory that identifies the mass–endurance–measurement-quality frontier for civilian environmental mapping and infrastructure inspection. “Lightest” is meaningful only after fixing the mission and minimum acceptable measurement quality. The thesis therefore asks which combinations of airframe geometry, sensor payload, onboard computation, and battery pack satisfy the same sensing mission with the lowest take-off mass.

The independently useful product is a local design-analysis package: a user supplies a mission and candidate component cards and receives feasible designs, rejected designs with reasons, sensitivity plots, and a reproducible evidence report. It can support a university design study or a civilian payload integrator without any other portfolio service running. Initial commercial usefulness is a hypothesis; no market demand is established by this specification.

**Research questions.** How much of the mass budget is driven by sensing quality versus endurance? When does a more capable sensor reduce total mission energy by reducing repeated passes? Does joint optimization materially change the best design compared with selecting an airframe before the payload? How robust is the answer to wind, battery aging, and uncertainty in aerodynamic efficiency?

**Falsifiable hypotheses.** H1: joint payload–airframe optimization yields a feasible design with lower take-off mass than a sequential design under identical mission constraints. H2: adaptive sensing duty cycles reduce energy per accepted measurement without lowering accepted coverage. A failure to establish either effect is a valid result; the deliverable must explain which constraint or uncertainty dominates.

## 2. Scope and proposed reference mission

The first study is a fixed-wing, battery-electric, uncrewed aircraft in simulation. Compare a simple conventional wing and a flying-wing configuration only after each has a credible aerodynamic model. Multirotor comparisons are optional and must use a separate hover-capable mission class. Do not compare a fixed-wing mission needing a runway with a hover mission while hiding the operational difference.

Proposed, configurable study values are a 1 km² mapping area, a 0.25–1.0 kg payload sweep, 30–90 minute mission duration, and wind cases of 0, 5, and 10 m/s. These are experiment design assumptions, not a customer requirement, flight permission, or demonstrated capability. Freeze the actual map geometry, launch/recovery method, altitude assumptions, and sensor quality threshold before optimization. Evaluate at least RGB imaging and one higher-power payload class using documented component cards; do not invent a particular sensor's specifications.

Out of scope for the first thesis increment: new battery chemistry, flight-certified autopilots, production tooling, detailed structural certification, unbounded “ultra-sensing,” and deployment. Autonomy initially means reproducible mission planning and energy-aware route execution in simulation. An unrestricted language model is not an inner-loop flight controller.

## 3. Models, equations, and interfaces

The mass ledger must reconcile structure, payload, avionics, propulsion, energy storage, wiring, thermal provisions, and integration margin. Energy is the time integral of propulsion plus auxiliary power; using W and seconds requires division by 3,600 for Wh. Available mission energy must account for the selected usable state-of-charge window and a separately identified reserve. Report pack-level values, never cell-level energy density as installed aircraft performance.

Use analytic sizing first, followed by a parametric geometry and aerodynamic analysis adapter. [NASA's OpenVSP material](https://www.nasa.gov/software/openvsp-ground-school/) identifies a relevant geometry tool [AER-S01]; [OpenConcept](https://mdolab-openconcept.readthedocs-hosted.com/en/latest/) is a candidate conceptual-design adapter for electric aircraft [AER-S02]. Their availability does not validate a newly constructed aircraft model. Pin actual tool versions when implementation begins.

| Boundary | Required content |
|---|---|
| Mission input | `mission_id`, coordinate reference system, area in m², track geometry in m, altitude in m with datum, wind in m/s, duration in s, reserve policy |
| Component input | Mass in kg, dimensions in m, power in W, source URL/version, measured versus modeled status, uncertainty distribution and applicability |
| Sensing model | Ground sampling distance in m/pixel where applicable, field of view in rad, exposure/blur constraints, accepted coverage definition, quality uncertainty |
| Design output | Mass breakdown, geometry reference, power and energy time series, feasible/infeasible/indeterminate status, active constraints, Pareto membership |
| Evidence output | Experiment/result envelopes, input hashes, solver status, convergence history, calibrated domain, unresolved model limitations |

Do not equate sensor count with useful information. Define an “accepted measurement” using mission-specific accuracy, resolution, georegistration, and coverage criteria. If a quality model lacks calibration evidence, label its outputs as proxies. Coordinate-frame conversions and units must be explicit; missing payload measurements remain unknown.

## 4. Experimental design

Implement three baselines: a fixed candidate aircraft with payload swaps; sequential airframe-then-payload optimization; and joint deterministic constrained optimization. Add learned surrogate-assisted search only after the deterministic baseline is reproducible. Keep component options, compute budget, constraints, and stopping rules matched. Run a sensor-duty-cycle ablation independently from geometry changes to separate their effects.

Use a coarse factorial or space-filling sweep over payload, mission duration, wind, battery usable energy, and aerodynamic uncertainty. Refine only promising regions with a predeclared refinement rule. Reserve complete mission geometries and weather cases as a held-out validation set; never train a surrogate and evaluate it on neighboring points from the same optimized trajectory without stating the dependence.

Estimate paired differences across the same missions. Report distributions and confidence intervals for mass, energy per accepted km², mission completion, and coverage quality. Include infeasible cases in the denominator. Propagate component-card uncertainty and aerodynamic model discrepancy rather than reporting optimizer precision as physical accuracy. A design selected under optimistic parameters must be rerun under the uncertainty ensemble and reported separately from robustly feasible designs.

Failure cases include headwind beyond the flight-model domain, degraded battery capacity, sensor dropout, payload power spikes, overweight integration, and a route that cannot be completed with the reserve policy. A fail-safe outcome in this study is a flagged infeasible or indeterminate mission, not an invented successful flight.

## 5. Evidence plan and acceptance gates

Start with public tool examples and provenance-bearing component records. Obtain permission and calibration information before including partner telemetry. Synthetic data may test interfaces and optimization behavior but cannot establish real endurance or measurement accuracy. The selected source documents provide tools and methodology, not measured performance of this proposed aircraft.

The following numeric thresholds are proposed software/research gates, to be frozen before the final evaluation:

- **AE-01-R1:** Every candidate has a complete mass ledger; arithmetic closure differs by no more than 0.1% from its declared total. Every physical parameter has a unit and provenance status.
- **AE-01-R2:** The analytic fixture reproduces an independently calculated energy balance within 0.1%. A deliberate W/Wh unit mismatch and frame mismatch are rejected.
- **AE-01-R3:** The selected numerical model passes a documented refinement study. A change of no more than 2% in mission energy under refinement is a provisional screening threshold, and is acceptable only when it is smaller than the relevant decision margin; otherwise refine further or report the decision unresolved.
- **AE-01-R4:** At least three mission families receive all three baselines, failure cases, and paired uncertainty analysis. Report the full feasible frontier and rejected designs.
- **AE-01-R5:** Each hypothesis receives a supported/imprecise/unsupported conclusion with its effect estimate. No positive-improvement threshold is required to complete the thesis.
- **AE-01-R6:** A second environment regenerates tables and figures from frozen artifacts. Physical flight readiness is explicitly outside this release claim.

## 6. Repository boundaries and cross-use

The only portfolio-level contract dependency is FND-01 `research-contracts`; bundle a small fixture so the repository works offline. Consume optional versioned pack envelopes from EN-02 `storage-density`, component efficiency maps from AE-03 `propulsion-architectures`, and validated model-domain reports from AE-06 `coupled-flight-validation`. Publish vehicle and mission cards for AE-04 `drone-coordination` and AE-07 `reflight-inspection`.

AI-01 `evaluation-lab` may compare search methods and AI-03 `data-feedback` may curate component records. AI-02 `factuality-uncertainty` can audit engineering report claims. These are artifact exchanges; no cross-domain import or live service is mandatory. FND-02 `decision-runtime` is optional for high-level mission-planning experiments after the deterministic baselines exist.

## 7. Delivery sequence and backlog

Proposed repository structure: `src/sizing/`, `src/sensing/`, `src/optimization/`, `adapters/`, `missions/`, `component_cards/`, `experiments/`, `validation/`, `reports/`, and `tests/fixtures/`.

1. **AE-01-T1 — Freeze mission and metric cards.** Select the sensing-quality definition, launch/recovery assumptions, data rights, and uncertainty ranges. Output a preregistered experiment plan.
2. **AE-01-T2 — Implement ledgers and analytic baselines.** Close mass and energy balances and record every rejected candidate.
3. **AE-01-T3 — Add geometry and sensing adapters.** Verify units, coordinate frames, and sensor-energy coupling against independent fixtures.
4. **AE-01-T4 — Run matched optimization and robustness studies.** Produce frontier, ablations, uncertainty, and failure-case tables.
5. **AE-01-T5 — Write the thesis and reusable package.** Include the baseline dataset, reproduction command specification, limitations, and model cards.

A later bench phase would measure payload power and propulsion efficiency; a later flight phase would require a selected airframe, responsible operator, test location, calibrated instrumentation, and an applicable operational assessment. The current task specifies those evidence needs and does not initiate either phase.
