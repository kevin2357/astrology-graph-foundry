# Daily Transit Event View Sprint Plan

**Status:** Slice 1 committed; Slice 2 provisionally accepted; Slice 3 authorized
**Repository:** `astrology-graph-foundry`
**Outcome:** Add a new event-oriented Transit materialization without changing
existing Transit outputs or the current temporal-source contract.

## Outcome

Provide an opt-in, horoscope-friendly daily event view for an explicitly
restricted set of ordinary geocentric longitude transits. The view enumerates
all qualifying contacts in that scope independently of the existing daily
shortlist, solves exact contacts and orb entry/exit events, identifies
continuing context versus day-distinguishing events, and preserves UTC plus
IANA-zone local timestamps. A one-local-day request is the qualification target;
multi-day convenience orchestration is not required for v1.

## Current evidence and assumptions

- Current public `transit` supports `--date` and `--start`/`--end`; range Transit
  is the public replacement for the historical Transit Period name.
- Existing daily calculation samples one configured local time per date.
- Existing candidate ranking/truncation occurs after row calculation, and the
  period builder receives selected candidates. Post-filtering existing views
  cannot restore omitted rows.
- Existing return-chart code provides bracket/bisection precedent but not a
  complete general transit-aspect solver or station/tangent guarantee.
- Installed `swisseph` exposes `calc_ut`, `solcross_ut`, and `mooncross_ut`;
  the latter two do not solve all requested body/target aspects.
- The user wants a new addition to the Transit package/output family, not a
  redesign or replacement of current analysis, streaming-index, or full output.
- First scope: transiting Sun–Pluto; natal Sun–Pluto and four angles; five major
  aspects; explicit orb policy; one local calendar day. No derived targets.
- The new view is an additive `--out-events` materialization and is opt-in so
  current default Transit outputs remain unchanged.
- V1 is one local calendar day through `--date`; callers can repeat the command
  for longer periods.
- Orb defaults use an explicit base profile with uniform and per-aspect
  overrides; resolved values are serialized without body/target adjustments.
- A contact active at a day edge is included even when no exact event occurs
  that day; a missing beyond-edge entry/exit time is marked
  `not_searched_beyond_interval` and remains unset.
- One-second root refinement and event-detection completeness are separate
  statuses/claims; failed or unconverged work is never presented as solved.
- Exact astronomical contact times are not claims about human experience times.

## Scope

- New additive Transit event view and schema/version.
- Complete enumeration within the restricted body/target/aspect profile before
  presentation ranking.
- Circular-branch-safe exact-root and orb-boundary search, including retrograde
  repetitions and station/tangent handling or explicit inconclusive status.
- Local-day boundaries converted with `ZoneInfo`, retaining UTC and local time.
- Explicit orb profile, calculation/source identity, provider and solver
  provenance, root accuracy, and coverage/resource status.
- Separate retained underlying angle-target records plus optional
  presentation-level axis grouping.
- CLI exposure for one local date and additive output, with existing Transit
  output contracts unchanged unless the new option is requested.
- Focused deterministic/synthetic and controlled Swiss qualification.

## Non-goals

- Replacing or changing current Transit analysis, streaming-index, full, or
  temporal-projection-source semantics.
- Changing `canonical_temporal_activation_graph.v1` or SPC contracts.
- Multi-month event batching as a v1 requirement; callers may invoke one day at
  a time.
- Harmonics, antiscia, declination, derived/optional bodies, transit-to-transit
  contacts, or non-Natal target charts.
- Horoscope prose or new astrological interpretation rules.
- Claiming subjective events occur at exact astronomical instants.
- Solving previous/next orb boundaries outside the requested day unless that is
  required to truthfully report the in-day state; external boundary search may
  remain follow-up work.

## Proposed slices and gates

### Slice 1 — Contract, tangent, and boundary semantics

Freeze the additive `--out-events` shape, one-day input contract, restricted
body/target/aspect family, `agf_base_v1` per-aspect orb defaults and override
precedence, stable contact/event identities, half-open local-day ownership,
active-at-edge and `not_searched_beyond_interval` statuses, one-second
root-refinement tolerance, and a distinct event-detection coverage status.
Define the evidence needed before the implementation may report complete
coverage and how every failure mode is represented.

**Gate 1:** The [Slice 1 contract decision](results/SLICE%201%20-%20Daily%20Transit%20Event%20View%20Contract%20Decision.md)
and synthetic cases are reviewed; existing Transit output behavior is unchanged;
orb, tangent-event, and boundary ownership semantics are explicit; the
supported-profile completeness claim is bounded rather than universal;
source/schema ownership is identified; the expected-output matrix is reviewed;
baseline tests and `git diff --check` pass; diff/log/result review and human
approval are complete.

### Slice 2 — Circular relative-longitude solver core

Build a provider-independent numerical core around relative-longitude branch
functions and caller-supplied positions/speeds. Handle wraparound, branch
enumeration, exact roots, ±orb boundaries, monotone partitioning or station
detection, root refinement (including separately validated extremum-based
tangent solving), deduplication, and evaluation/resource limits. State which
continuity/regularity assumptions and sampling, speed, or acceleration bounds
make the method sufficient for the supported Swiss planetary-motion profile.
This is a profile-scoped engineering qualification, not a completeness theorem
for arbitrary motion functions. Define explicit inconclusive conditions before
any implementation reports `complete_under_profile`.

**Gate 2:** A reviewed coverage argument identifies supported-motion assumptions,
search bounds, and failure/inconclusive conditions; fixtures cover all five
aspects, both mirrored branches, conjunction/opposition uniqueness, 0/360 wrap,
retrograde repeated crossings, short contacts, exact-at-station tangent, orb
threshold tangent, near misses, and budget exhaustion; all observed results
match expected outputs; root residuals meet tolerance; deterministic repeated
results; focused tests and diff/log review; approval.

### Slice 3 — Restricted contact enumeration

Resolve exact Natal target longitudes/IDs and enumerate all 10×14 body/target
pairs under the five-aspect profile before any ranking. Derive continuing
contact intervals from solved boundaries and day-edge state. Preserve the
separate angle records while making axis-equivalence grouping a presentation
reference only. No inherited top-N cap may drop an eligible contact.

**Gate 3:** Deterministic oracle fixtures agree on the complete qualifying set
for the supported profile across ordinary, retrograde, station, and
no-exactitude cases; the scoped coverage argument remains satisfied; every
contact maps to a source body and canonical target; duplicate and no-duplicate
branch expectations hold; selection counts match independent reference
calculations; relevant test suite, diff/log review, approval.

### Slice 4 — Daily event-view contract and provenance

Define and implement the new view/schema. Record local date, IANA timezone,
UTC start/end, orb profile/version, calculation profile, source-chart identity,
ephemeris/provider provenance, solver profile/precision, completeness status,
and the distinctions among exact events, orb entries/exits, active-at-boundary
context, and closest sampled observations. Include local timestamps for display
but retain UTC as the comparison/deduplication basis.

**Gate 4:** Schema validation for complete and inconclusive packages; UTC/local
round trips; DST 23/25-hour days; exact-midnight ownership; stable IDs; no claim
that closest samples are solved events; independent serialization/reload tests;
diff/log review and approval.

### Slice 5 — Transit CLI integration without output regression

Add the new event materialization to the existing `transit` invocation as an
additive output through `--out-events PATH`, used with `--date`.
Do not modify current default analysis, streaming-index, full, or temporal
export paths. Reuse existing exact target-dataset identity and configured Swiss
provider; expose orb/search controls only where their contracts are settled.

**Gate 5:** CLI help/validation, one real controlled Swiss day, saved full-Natal
input, actual returned ephemeris flags, output directory behavior, existing
Transit exact-output regression fixtures, and all temporal-source tests pass;
no changes to SPC contract or existing output shapes; diff/log review and
approval.

### Slice 6 — Qualification and documentation closure

Run restricted-scope deterministic fixtures and controlled live calculations;
benchmark one-day cost and documented resource limits; test the output against
the new schema and retain compact evidence. Update Transit user docs, package
inventory/contract references, and this sprint's results/log. Recommend whether
short-range repeated-day convenience is safe as a later slice.

**Gate 6:** Relevant/full tests pass; independent event/root checks pass;
performance and coverage limitations are explicit; existing outputs remain
compatible; `git diff --check`; reviewed docs/results/diff/log; human approval.

Every gate ends with review and stops for human approval before committing or
beginning the next slice. A discovered defect is fixed with a regression test
and the affected gate rerun, not waived.

## Controls

- Inspect and preserve the worktree before every slice. Slice 1 was committed
  from a clean boundary; Slice 2 changes are limited to the provider-independent
  solver core and its tests until Gate 2 review.
- Preserve all existing changes and generated files; no reset, cleanup, or
  broad rewrite.
- No changes to SPC, SBE, API, or project repositories in this sprint.
- No changes to current Transit outputs or temporal-source contract without
  explicit evidence and a separately reviewed decision.
- Do not treat a sampled observation as a solved boundary or exact event.
- Do not call the result complete if station/tangent/short-duration cases or
  resource exhaustion leave possible contacts unresolved.
- Keep calculation provenance and stable source identities; local display time
  supplements, never replaces, UTC event time.
- No commits, releases, or publication without explicit approval.

## Dependencies

- A clean, identified AGF starting commit after the user's worktree cleanup.
- Slice 1 agreement on output semantics, orb profile, root tolerance, and
  coverage vocabulary.
- Available exact Swiss files/runtime for controlled live qualification; saved
  fixtures can validate core algorithms without live files.
- Existing Natal full package and `TransitableChart`/identity contracts.
- No runtime dependency on SPC; temporal export compatibility is regression
  tested but is not part of the new feature's execution path.

## Exit criteria

- New event output is additive and existing Transit output contracts are
  unchanged when it is not requested.
- Every contact under the documented restricted profile is enumerated before
  ranking/truncation, or the artifact explicitly reports incomplete/inconclusive
  coverage.
- Exact contacts and in-interval orb entry/exit events have solved UTC times,
  local display times, precision/status, and deterministic identities.
- Active-at-start/end and out-of-window/unknown boundary states are not
  conflated with entry/exit events.
- Circular wraparound, both branches, retrograde repetition, stations/tangencies,
  near-misses, day edges, DST, and deduplication are tested.
- The orb policy and solver/calculation provenance are explicit and versioned.
- Existing Transit, full/compact materialization, and temporal-source tests pass.
- User-facing docs and schema inventory explain the new view and its limits.
- Worktree is clean at the approved boundary and changes are committed only after
  human approval.

## Deferred work

- multi-day batching/range output beyond repeated single-day calls;
- previous/next orb boundaries outside the requested local day;
- repeated-pass aggregation across long horizons;
- SPC temporal route adapter or temporal schema evolution;
- derived-point/harmonic/antiscia/declination and non-Natal target support;
- additional reports or narrative interpretation.
