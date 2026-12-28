# Daily Transit Event View Sprint Log

**Status:** Slice 1 committed; Slice 2 in progress
**Repository:** `astrology-graph-foundry`

## Starting state

- Planning date: 2026-11-17 (client context).
- Existing worktree was already dirty at entry. It included modified
  `src/astrology_graph_foundry/ephemeris/live_natal.py` and
  `tests/test_ephemeris_mode_contract.py`; untracked `output/`, `tmp/`,
  `scripts/README.md`, `scripts/generate_kevin_datasets.bat`, and
  `scripts/generate_pat_jenny_relationship_datasets.bat`.
- These pre-existing paths were not edited, staged, cleaned, or committed during
  planning.
- No source code, test, or existing documentation files were changed by this
  planning pass.

## Planning actions and evidence

- Read current Transit and legacy Transit Period docs, temporal activation/source
  contract docs, public CLI registrations, live provider iteration, candidate
  compilation/ranking, return-chart root-search helpers, and bounded interval
  evaluation profile.
- Inspected installed `swisseph`: module `__version__` reported `20260201`,
  Swiss library `version` reported `2.10.03`; `calc_ut`, `solcross_ut`, and
  `mooncross_ut` are available. PySwissEph distribution metadata was unavailable
  in this environment.
- Confirmed existing daily Transit is a single local-time sample per date and
  the period builder receives ranked daily candidates rather than a complete
  untruncated contact set.
- Confirmed existing temporal source is a distinct materialization, with
  sampled exactness and conservative observation-gap segmentation; no existing
  helper solves general planetary relative-longitude aspects.
- Recorded user clarification: new event information belongs as an additive
  Transit output, while existing outputs remain unchanged; initial qualification
  is one local day and callers can repeat invocations for longer periods.

## Decisions made during planning

- No implementation or schema contract is accepted yet.
- Recommended direction: a separate opt-in event view alongside current Transit
  outputs, with exact-contact and orb-boundary solving together, a restricted
  ordinary-body/major-aspect profile, and explicit inconclusive coverage states.
- Contract decisions are listed in `BACKGROUND.md` and assigned to Slice 1 in
  `PLAN.md`.

## Slice records

No implementation slice has started; no slice result files or implementation
evidence artifacts have been created.

---

## Slice 1 planning gate — 2026-11-17

- User confirmed the event view is a separate opt-in addition to Transit, the
  first supported path is one local day, and exact contacts plus orb entry/exit
  should be handled together.
- User refined day-edge semantics: active-at-start/end contacts are included;
  corresponding beyond-interval timestamps remain null with
  `not_searched_beyond_interval`; no artificial event is placed at the interval
  edge. This includes contacts active all day without exactitude.
- User accepted per-aspect defaults, a uniform-orb override, per-aspect
  overrides, resolved policy serialization, and separation of inclusion from
  interpretive ranking. Orb threshold crossings are not uniquely privileged
  astronomical milestones.
- User accepted one-second numerical root-refinement tolerance, explicitly
  separated from event-detection completeness and human-experience timing.
- Slice 1 contract result and synthetic acceptance cases were written. No
  implementation code was changed in this slice.
- `git diff --check` passed for the planning/result documentation.
- Worktree status observed before this documentation update was clean; all
  earlier runner and ephemeris-parser work had been cleared/committed by the
  user. New pending changes are limited to this sprint's documentation.

---

## Slice 1 review clarification — 2026-11-17

- User review identified three needed contract clarifications: tangent event
  representation and non-sign-change solving; exact interval-start threshold
  ownership plus end-left-limit semantics; and a scoped, achievable basis for
  any completeness claim rather than assumptions about arbitrary functions.
- Added distinct `orb_threshold_touch` and `exact_contact_touch` event concepts,
  a zero-duration `instantaneous_touch` interval for an isolated qualifying orb
  threshold touch, and an expected-output case for exact aspect at a station.
- Clarified a solved start-edge entry is an event owned by the new day;
  `not_searched_beyond_interval` applies only to an unsolved beyond-edge
  boundary. `active_at_interval_end` is defined immediately before the
  half-open interval's excluded end.
- Slice 2 now must state supported Swiss-motion assumptions/bounds and explicit
  inconclusive conditions before reporting profile-scoped completeness.
- Replaced the synthetic case list with explicit expected outputs, including
  tangent, station, midnight, all-day-without-exactitude, DST, and failed
  refinement cases.
- This was a documentation-only clarification. No production code or tests
  were changed or run.
- User approved the clarified Slice 1 contract and authorized Slice 2; Gate 1
  is recorded as passed for the planning/contract boundary.

---

## Slice 1 approval and commit — 2026-11-17

- Commit: `4731acb Define daily transit event view contract`.
- Push: `origin/main` advanced from `cb4d9e3` to `4731acb`.
- The approved result is `results/SLICE 1 - Daily Transit Event View Contract Decision.md`.

## Slice 2 work in progress — numerical solver core

- Added a provider-independent circular longitude event-search core with
  caller-supplied longitude/speed evaluators, explicit speed/acceleration
  envelopes, bounded evaluation count, root refinement, mirrored aspect
  threshold expansion, and fail-closed inconclusive outcomes.
- Search coverage is conditional on continuous provider motion, valid declared
  speed and acceleration envelopes, angular motion below 180 degrees per seed
  step, and no more than one station reversal per seed cell. The last condition
  is explicit in the profile and is not a theorem about arbitrary functions.
  A motion-envelope violation, unresolved station, ambiguous zero-speed
  endpoint, excessive unwrap, or resource exhaustion cannot return
  `complete_under_profile`.
- The first focused run exposed a station-at-seed-boundary issue: shared
  near-zero speed could be rediscovered as unresolved in the neighboring cell.
  Added a station-adjacency guard and regression coverage.
- Focused cases now cover wraparound, all five major aspect branch counts,
  conjunction/opposition uniqueness, retrograde repeated crossings, exact
  station tangency, orb-boundary tangency, station-adjacent near miss, closed
  numeric endpoints, ambiguous zero-speed endpoint, speed-envelope violation,
  and evaluation-budget exhaustion.
- Verification: `python -m pytest -p no:cacheprovider
  tests/test_longitude_event_search.py -q` (11 passed); `python -m ruff check`
  on the new module/tests (passed); `git diff --check` (passed). Transit-focused
  regression selection passed 18 tests before the final endpoint/validation
  additions and must be rerun at Gate 2.
- No CLI, Transit package, output schema, SPC contract, dependency, or release
  change has been made.
- Gate 2 is not passed. Swiss-profile motion qualification, complete
  regression rerun, result documentation, and user review remain pending.
  Slice 2 changes remain uncommitted.

---

## Slice 2 gate package — review requested

- Added `results/SLICE 2 - Circular Longitude Solver Core.md` with the
  conditional coverage argument, provisional profile values, synthetic
  outcomes, defect/fix record, verification, and the unresolved requirement for
  controlled Swiss-provider qualification.
- Final focused solver tests: 13 passed. Final Transit/temporal/view selection:
  36 passed. Full suite excluding the known installed-metadata mismatch:
  263 passed, 1 deselected. Unfiltered full suite showed 263 passed
  and the one failure described in the result: installed distribution metadata
  `0.5.0` vs checkout runtime `0.8.1`.
- Ruff passed for the new source/test; `git diff --check` passed.
- Gate 2 remains pending user review, especially acceptance of the conditional
  station and motion-envelope assumptions. No Slice 2 commit or next-slice work
  has begun.

---

## Slice 2 review follow-ups — 2026-11-17

- User provisionally accepted Slice 2 and requested three carried checks:
  measure slow/station-adjacent performance; make station-touch angular
  tolerance explicit with threshold-edge tests; and retain the qualified Swiss
  date domain and the conditional meaning of `complete_under_profile`.
- Added a default `1e-8` degree touch acceptance tolerance and tests just inside
  and outside it. A station residual inside that numeric band is treated as
  coincident; this knowingly means a near miss inside the band can be labeled a
  touch. The threshold is recorded in the Slice 2 result.
- Ran a controlled one-day Swiss Ephemeris probe (installed 2.10.03, returned
  flags 258) using 24 exact/orb threshold levels for each case:
  - Moon, 2026-12-25: 97 evaluations, complete; observed speed acceleration
    0.303841 degrees/day².
  - Pluto, 2026-12-25: broad 250 bound took 12,289 evaluations/0.079684s;
    provisional 0.001 bound took 97/0.001107s; observed day-local acceleration
    0.000221 degrees/day².
  - Saturn, station-adjacent 2026-12-11: broad 250 bound returned inconclusive
    (`station_unresolved_at_time_tolerance`) after 12 evaluations; provisional
    0.01 bound returned complete after 103/0.001136s; observed day-local
    acceleration 0.001832 degrees/day².
- This surfaced an observed reason not to carry a broad global acceleration
  default into integration. `SearchProfile` now requires an explicit
  acceleration envelope. The benchmark-specific tighter bounds are not
  promoted to production/global guarantees: Swiss date-domain qualification
  still must determine supported dates, provider/data modes, per-body bounds,
  and the station-per-cell basis.
- The implementation tests now total 14 focused cases. Transit/temporal/view
  selection passed 36; full suite excluding installed-metadata mismatch passed
  264 with one deselected; unfiltered suite had 264 pass and the same one
  environment mismatch (`0.5.0` installed metadata vs `0.8.1` checkout).
- Gate 2 remains open pending user review of the updated result, especially the
  `1e-8` touch policy, benchmark finding, qualified date-domain requirement,
  and conditional coverage wording. No Slice 2 commit or Slice 3 work has
  begun.
- User then provisionally accepted Slice 2 as the numerical core and authorized
  proceeding, carrying the three noted checks forward. Slice 2's status is
  provisionally accepted; explicit per-body acceleration profiles are required
  for Slice 3 and the Swiss/date-domain qualification remains a later gate.

---

## Slice 2 approval, commit, and push — 2026-11-17

- User accepted Slice 2 provisionally with three checks carried into integration
  and qualification: slow/station-adjacent performance, explicit touch angular
  tolerance with threshold-edge tests, and a scoped Swiss date-domain argument.
- Commit: `0c53a11 Add circular longitude event search core`.
- Push: `origin/main` advanced from `4731acb` to `0c53a11`.
- After the performance probe, a generic broad acceleration default was removed;
  search profiles now require an explicit acceleration envelope.
- Touch classification uses `1e-8` degrees by default and has a just-inside /
  just-outside station test. This acceptance band is documented as capable of
  accepting a near miss inside the band as a numerical touch.
- Final after Slice 2 changes: 14 focused solver tests passed; full suite except
  installed metadata assertion passed 264 with one deselected; unfiltered run
  was 264 passed and one known installed-version mismatch (`0.5.0` metadata vs
  checkout `0.8.1`). Ruff and `git diff --check` passed.

## Slice 3 work in progress — restricted contact enumeration

- Read the live/cached provider boundary, `TransitableChart`, `GraphCompiler`,
  canonical chart object construction, and existing transit aspects/ranking.
- The new `pipelines.transit_events` module selects only the ten ordinary
  planetary body names and exactly 14 canonical Natal source keys (ten planets
  plus `nASC`, `nDSC`, `nMC`, `nIC`). Missing/duplicate target source keys or
  colliding canonical object IDs refuse the enumeration instead of silently
  reducing coverage.
- One solver pass per transiting body includes all exact and orb thresholds
  across 14 targets; threshold-to-contact fan-out preserves each target ID even
  when coordinates coincide. The result is ordered but unranked and includes
  all 140 body/target pair slots, explicit profile requirements, body-level
  inconclusive status, and no inherited top-N cap.
- Internal contact records now distinguish exact roots, exact touches, orb
  entries/exits, threshold touches, solved interval boundaries, active-at-start
  and left-limit active-at-end states, and non-owned roots at the excluded end.
- Initial focused tests caught duplicate event fan-out for same-longitude target
  objects; target identity is now part of every fan-out key. Tests also cover
  repeated passes, continuing contact without exactitude, interval boundaries,
  exact excluded-end handling, and required target/profile refusal.
- Current new test selection: 15 passed; Ruff passed for the new module/tests.
  Slice 3 Gate 3 is not passed; full relevant regression, result report, and
  human review remain pending. No CLI/output schema integration has begun.
- Running the current enumerator against the ignored local canonical Natal QA
  fixture resolved all 14 expected source keys and object IDs and reported 140
  completed pair slots, 20 synthetic contact branches, and 970 unique provider
  evaluations. This is a read-only local fixture smoke check, not a committed
  test dependency or live ephemeris qualification.
- Additional Slice 3 cases now cover a fully continuing contact without exact
  transit, an orb entry solved at the included start, an exit at that start as
  a zero-duration contact, and deterministic repeat enumeration. Focused tests
  currently total 16 passed; full suite excluding the known installed-version
  mismatch passed 280 with one deselected. Slice 3 Gate 3 remains pending.
- Final Gate 3 verification: 16 focused enumeration tests passed; full suite
  excluding the known installed distribution metadata mismatch passed 280 with
  one deselected; Ruff and `git diff --check` passed. The installed fixture
  smoke selected all 14 graph-backed targets and completed all 140 pair slots.
- Gate 3 result is `results/SLICE 3 - Restricted Contact Enumeration.md`.
  Slice 3 is ready for human review and remains uncommitted; no Slice 4 work has
  begun.
- User provisionally accepted Slice 3 and authorized Slice 4, carrying two
  contract checks: each contact/interval must distinguish an unresolved in-day
  boundary from a boundary not searched beyond the requested day; and orb
  validation must explicitly reject or define zero and overlapping large-orb
  cases. Public schema/docs must explain that an orb exit exactly at the
  included start can be a zero-duration contact owned by the new day.
- Gate 3 accepted provisionally; Slice 4 has started. The above status
  distinctions and orb limits are required Slice 4 design inputs, not silently
  decided product behavior.
