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
