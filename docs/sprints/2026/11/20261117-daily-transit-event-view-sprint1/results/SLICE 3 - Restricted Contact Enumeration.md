# Slice 3 — Restricted Contact Enumeration

**Status:** Implementation complete; Gate 3 review requested
**Repository:** `astrology-graph-foundry`
**Scope:** Unranked restricted contact set, exact events, boundary events, and
in-interval contact intervals; no event schema or CLI integration

## Outcome

Added `pipelines.transit_events.enumerate_daily_contacts`, a provider-injected
daily enumerator that reads an exact Natal package, resolves canonical graph
object IDs, and searches the full 10 × 14 body/target set for the five major
aspects. It performs one solver pass per transiting body over the full union of
that body's exact and orb-boundary levels, then fans roots back out to each
canonical target/branch. It does not rank, score, or truncate candidates.

Required Natal target source keys, in deterministic output order, are:
`nSun`, `nMoon`, `nMercury`, `nVenus`, `nMars`, `nJupiter`, `nSaturn`, `nUranus`,
`nNeptune`, `nPluto`, `nASC`, `nDSC`, `nMC`, and `nIC`. Missing targets, duplicate
source keys, and colliding canonical target IDs are errors rather than silently
reduced coverage. Target IDs and the enclosing target chart ID are retained.

The v1 orb resolver implements `agf_base_v1` defaults (conjunction 6°,
sextile 4.5°, square 5.5°, trine 5.5°, opposition 6°), then a uniform override,
then per-aspect overrides. The enumerator accepts the already resolved exact
five-aspect map. No body/target adjustment and no ranking-based inclusion is
introduced.

## Internal event and interval behavior

- Exact crossings and exact station touches remain separate event types.
- Orb lower/upper crossings are classified as `orb_entry` or `orb_exit` by
  branch side plus longitude direction; orb touches are distinct.
- Every branch keeps its own canonical target ID and mirrored-aspect branch
  number, including when multiple targets share the same longitude.
- A qualifying branch remains present when active during the day but never
  exact. Active-at-start and active-at-end use the half-open daily ownership
  contract: a start root is owned; the state at end is the left limit; roots at
  the excluded end are tagged unowned and exact roots there are not returned as
  day events.
- Continuing intervals with no searched beyond-edge boundary use null internal
  endpoints plus `not_searched_beyond_interval`. A solved entry at start is
  retained as a real event. Isolated orb touches can form zero-duration
  intervals. A touch inside a continuing interval does not create a duplicate
  zero-duration interval.
- One inconclusive body makes overall coverage inconclusive. Pair slots and
  completed pair slots are reported separately; no incomplete body is silently
  treated as fully searched.
- No stable serialized IDs are assigned yet; event/interval schema and ID
  encoding remain Slice 4 work.

## Findings and fixes

The first same-coordinate test exposed event fan-out keyed only by
`(aspect, branch, boundary)`. That duplicated one longitude root 14 times in
each target's event list. The fan-out key now includes the canonical Natal
object ID, preserving distinct targets while avoiding duplicate roots within a
target.

Interval tests also cover the subtle difference between a solved entry exactly
at the included start and an exit exactly there. The former starts a normal
interval at the start with `solved_event`; the latter is a zero-duration contact
owned by the date. An excluded-end exit leaves `active_at_end` true with no
invented endpoint timestamp.

## Evidence

- 16 focused synthetic tests pass. Coverage includes all 14 required target
  IDs, required-target and duplicate-ID refusal, all 140 body/target pair slots,
  same-coordinate target identity, orb override precedence, explicit
  body-specific profiles, incomplete coverage propagation, no-exactitude
  continuing context, solved exact/orb interval events, repeated retrograde
  passes, station boundary touches inside continuing context, included-start
  entry/exit, excluded-end exact event behavior, and deterministic repeated
  enumeration.
- A read-only smoke against the ignored local `natal.full.json` QA package
  resolved 14 expected targets, reported 140 pair slots and 140 completed pair
  slots, 20 synthetic contacts, and 970 unique provider evaluations. The smoke
  is not a committed fixture dependency and used a synthetic position callback.
- Full repository suite excluding the already-known installed distribution
  metadata assertion passed 280 tests with one deselected. (The unfiltered
  environment still reports the unrelated `0.5.0` installed metadata versus
  `0.8.1` checkout mismatch from Slice 2.)
- Ruff on the new enumeration module and tests passed. `git diff --check`
  passed.

## Limits and deferred ownership

This slice is not a production-completeness qualification. It relies on the
profile-scoped solver assumptions from Slice 2, and requires an explicit
acceleration profile for every transiting body. The benchmark showed that
per-body bounds materially affect performance; their global validity and the
supported Swiss Ephemeris date domain are still unestablished. No `complete`
claim is unconditional.

The numeric interval axis is caller-owned seconds; local-date construction,
UTC/local serialization, schema validation, stable artifact/event IDs,
provenance, and filtering of unowned right-endpoint roots into the public view
remain Slice 4 responsibilities. Axis grouping is not performed and no
underlying angle record is removed.

## Gate 3 disposition

Implementation is ready for review. Gate 3 asks the reviewer to check that the
enumerator's exact target family is the intended full Natal basis, same-angle
coordinates preserve all canonical target identities, no top-N path is
reachable, intervals reflect crossing/touch and half-open edge semantics, and
an inconclusive body prevents a complete coverage status. This result does not
authorize CLI or schema integration; those are later slices.
