# Daily Transit Event View Sprint Log

**Status:** Planning; no implementation slices started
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
