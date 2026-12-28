# Slice 1 — Daily Transit Event View Contract Decision

**Status:** Gate 1 approved; Slice 2 authorized to begin  
**Repository:** `astrology-graph-foundry`  
**Implementation status:** No production or test code changed

## Decision summary

Add a new, opt-in event-oriented materialization to the existing Transit
command. Do not alter existing Transit analysis, streaming-index, full, or
temporal-source output semantics. The first supported request is one local day.

Suggested contract identity: `daily_transit_events_v1`. Suggested CLI option:
`--out-events PATH`. The package remains a Transit addition, not a new unrelated
pipeline and not a replacement for current outputs.

## Input and restricted calculation profile

Required inputs:

- a full exact Natal dataset supplied through Transit `--target-dataset`;
- one local date supplied through Transit `--date`;
- an IANA timezone for local-day construction/display;
- existing live-calculation provider and ephemeris configuration;
- an optional orb override described below.

The v1 restricted contact domain is:

| Dimension | Included values |
|---|---|
| Transit bodies | Sun, Moon, Mercury, Venus, Mars, Jupiter, Saturn, Uranus, Neptune, Pluto |
| Natal targets | Sun, Moon, Mercury, Venus, Mars, Jupiter, Saturn, Uranus, Neptune, Pluto, ASC, DSC, MC, IC |
| Aspects | conjunction, sextile, square, trine, opposition |
| Coordinates | geocentric ecliptic longitude |
| Date span | one local calendar day |

The result must enumerate eligible contacts before any presentation ranking.
It must not inherit the existing daily top-20 limit. Derived points, harmonics,
antiscia, declination, transit-to-transit contacts, and non-Natal target charts
are excluded.

## Orb policy

The explicit base profile is `agf_base_v1`, using the existing AGF base values
without the existing body/target-specific adjustments:

| Aspect | Base orb |
|---|---:|
| Conjunction | 6.0° |
| Sextile | 4.5° |
| Square | 5.5° |
| Trine | 5.5° |
| Opposition | 6.0° |

Override resolution is:

1. Start with the `agf_base_v1` values.
2. If supplied, `--orb N` replaces all five resolved values with `N` degrees.
3. Any supplied per-aspect override replaces that aspect's value after the
   uniform override.

For example, `--orb 2 --orb-conjunction 3` resolves conjunction to 3° and the
other four aspects to 2°. The artifact records the profile ID, override inputs,
and the complete resolved per-aspect map. Orb inclusion uses the resolved
threshold; crossing that threshold is an event in this chosen policy, not a
special astronomical event. Inclusion is independent of later interpretive
ranking.

The exact flag names for per-aspect overrides remain an implementation naming
detail, but should be unambiguous and one-to-one with the five aspects.

## Interval and contact-state semantics

For the requested local date, derive local midnight and the following local
midnight with the supplied IANA timezone, convert both to UTC, and search the
half-open interval:

```text
[interval_start_utc, interval_end_utc)
```

Thus, an event exactly at a local midnight belongs to the date beginning at
that instant. A solved threshold event exactly at interval start is included as
an event owned by that date; it is not suppressed merely because contact is
active at the start. The solver may use the interval's one-sided behavior to
classify a boundary event, but it must record the method/qualification and may
not invent evidence from an unsearched prior interval. The elapsed UTC interval
can be 23, 24, or 25 hours at DST transitions.

`active_at_interval_start` describes contact state at the included start
instant. `active_at_interval_end` describes the left-limit state immediately
before the excluded end instant. An event exactly at interval end belongs to
the next local day and is not emitted as an event for the current day.

A contact qualifies if its angular separation is within the resolved orb at
any point in the searched local day. It remains included if it never becomes
exact during that day. Contact intervals and events must distinguish:

- active at interval start;
- active at interval end;
- exact contact during the interval;
- orb entry during the interval;
- orb exit during the interval;
- exact-aspect touch at an isolated stationary extremum;
- orb-threshold touch at an isolated stationary extremum;
- closest approach that did not become exact, if included by the presentation
  contract.

The root/event records for exact contact, orb entry, and orb exit are different
event kinds. An orb entry/exit is a solved crossing of the selected orb
threshold, never an inferred start/end derived from a daily shortlist.
Threshold touches are a fourth event class, `orb_threshold_touch`, not an entry
or exit. Represent the touch as a distinct solved event and, when the closed orb
predicate is satisfied only at that instant, also represent a zero-duration
contact interval whose start/end coincide with the touch instant and whose
interval kind is `instantaneous_touch`. If an exact-aspect branch is touched at
a station while remaining inside a positive orb interval, record a distinct
`exact_contact_touch` event; the surrounding orb contact interval remains a
positive-duration interval with its own entry/exit semantics.

When a contact is active at the start, its entry may be before the searched
interval; when active at the end, its exit may be after the interval. V1 does
not search beyond the requested local day. Use `not_searched_beyond_interval`
only if the corresponding boundary timestamp has not been solved within the
owned interval. A solved entry/exit at interval start is retained as an actual
event. Otherwise:

- retain the explicit active-at-edge state;
- leave the corresponding entry/exit timestamp unset;
- set the corresponding boundary status to
  `not_searched_beyond_interval`;
- do not substitute the search boundary as an event time.

If a contact is active at both edges but is not exact during the day, it still
appears as a continuing contact. If it exits/re-enters or otherwise creates
multiple intervals within the day, each interval and its in-day boundaries must
be represented distinctly.

## Event detection versus root refinement

These are separate claims:

- **Event-detection coverage** answers whether every in-scope exact root and
  every in-scope orb-interval crossing/touch in the requested interval was
  found under the qualified search policy.
- **Root refinement** answers whether a bracketed event was numerically refined
  to the configured tolerance.

The solver target is maximum one-second numerical time tolerance, stored as an
explicit solver setting. A timestamp is marked solved only if the selected
method converges and its residual/acceptance checks pass. A sign-changing
bracket is one valid refinement method but is not required for a tangent: a
separately validated extremum-based method may solve a touch without a
sign-changing bracket. Failed, nonconvergent, or ambiguous candidates must not
be serialized as solved events.

Completeness is a scoped qualification claim, not a theorem for arbitrary
motion functions. It applies only to the explicitly supported Swiss Ephemeris
provider/profile, requested date/domain, and versioned bounded search policy.
Slice 2 must state the planetary-motion regularity assumptions and the
sampling/derivative bounds used to partition the interval into regions where
the event functions can be searched, including how all relevant stationary
points/tangencies are found or bounded. It must identify conditions that force
`inconclusive` (including data/returned-mode mismatch, unresolved station
structure, exhausted evaluation budget, failed extrema/root refinement, or
uncovered branches). The independent fixture/oracle suite is qualification
evidence for that scoped policy, not a claim about arbitrary functions.

An output may report event-detection coverage `complete_under_profile` only
when the qualified policy establishes coverage across all requested
body/target/aspect branches, including station-adjacent behavior. If Slice 2
cannot state and justify an achievable supported-motion assumption/bound, the
implementation must not claim complete coverage; return an appropriately
limited/inconclusive status and bring the contract back for review. Root
convergence alone does not prove complete event detection.

No exact astronomical timestamp promises a corresponding human experience at
that time.

## Identity, axis grouping, and provenance

- Preserve the full Natal source-chart identity and canonical target object IDs.
- Keep ASC, DSC, MC, and IC as separate underlying target contact records.
- Presentation may provide axis-equivalent grouping, but the group references
  each original record and does not replace/remove source identity.
- Event/contact IDs must be deterministic for identical source, date, policy,
  solver/profile versions, and results. Slice 2/4 implementation design must
  make branch and event-kind uniqueness explicit.
- Store both UTC instants (canonical ordering/deduplication) and local
  ISO-formatted instants plus the IANA zone (display).
- Record calculation profile/runtime and actual ephemeris mode, source target
  identity, resolved orb policy, solver version, maximum root-time tolerance,
  event-detection coverage status, and any inconclusive reasons.

The exact ID encoding and the final schema field names require Slice 2/4 design
review but cannot weaken these semantics.

## Compatibility and output behavior

- `transit --out-events PATH` creates only the new additive event view in
  addition to any existing outputs explicitly requested by the invocation.
- `--date` is required when requesting this v1 view. Range generation is
  deferred; callers can run one day at a time.
- Existing analysis, streaming-index, full-package, and temporal-source files
  keep their current contracts and selection behavior.
- The new view is not currently an input to AGF's canonical temporal exporter
  and does not change SPC's temporal schema/route.
- A new schema file and runtime/package inventory registration are required.

## Required synthetic acceptance fixtures

Before the Gate 1 design is considered implementation-ready, retain a reviewed
test-case table covering:

| Case | Expected output |
|---|---|
| Relative longitude wraps from 359.x° to 0.x° without approaching a branch | No false exact/contact-boundary event; coverage stays complete only if all branch segments were otherwise qualified. |
| Each of the five aspects; two mirrored branches for sextile, square, and trine | Correct aspect/branch identity; one branch for conjunction and opposition; no duplicate event at circular equivalence. |
| Direct and retrograde crossings, including multiple same-branch contacts | Each distinct exact root and each in-orb interval has a distinct deterministic event/interval ID; all qualifying intervals remain present. |
| Station-adjacent near miss outside orb | No qualifying contact interval and no exact event; optionally a closest-approach record is clearly marked non-exact and outside-orb. |
| Orb threshold tangent at a station without sign change | One `orb_threshold_touch` event, not entry/exit; if the closed orb predicate holds only at that point, one zero-duration `instantaneous_touch` interval. |
| Exact aspect is reached at a station and the relative longitude reverses without crossing the exact branch | One `exact_contact_touch` event solved by validated extremum method with no sign-changing bracket; the positive-orb interval still has its actual orb entry/exit roots. |
| Brief in-orb interval with entry and exit between the initial coarse probes | Both boundaries and the interval are found by qualified refinement, or coverage is inconclusive; never silently omit the contact. |
| Solved orb entry exactly at interval start | Entry event emitted at `interval_start_utc`, owned by this date; active-at-start is true; no `not_searched_beyond_interval` for that solved entry. |
| Event exactly at interval end | Not emitted for this date; it belongs to the next date's included start if that day's run finds it. Current-day `active_at_interval_end` is the left-limit state before the excluded endpoint. |
| Contact already active at start and boundary lies before interval; contact still active at end and boundary lies after interval | Contact remains included, even with no exact event; missing entry/exit timestamp is null with `not_searched_beyond_interval`; no event is placed at the search edge. |
| Active all day but never exact | Contact interval appears with active-at-start/end true, exact-contact list empty, and both unsolved outer boundary statuses `not_searched_beyond_interval`. |
| Multiple in-day contact intervals for one body/target/aspect branch | Each interval has its own solved in-window entry/exit events and stable ID; no collapse across a station/reversal. |
| Consecutive dates around DST transition | Each date has correct local boundaries and UTC duration (23/25 hours as applicable); UTC/local round trips pass and no boundary event is duplicated. |
| Event bracket/refinement failure versus event-detection uncertainty | Failed candidate is not marked solved; refinement status and coverage status are separate; any unresolved candidate that could violate completeness makes coverage inconclusive. |
| Stable IDs, repeat run, and axis grouping | Identical inputs/profile produce identical IDs and serialization; grouping references both axis-target records without removing either. |

## Deferred decisions and follow-ups

- Multi-day convenience mode and throughput maximum.
- Searching beyond a day to find previous/next orb boundaries.
- Integration with SPC's temporal projection source contract.
- Other target/derived feature families.
- Final output field names and ID hash mechanics, subject to this contract.

## Gate 1 recommendation

Treat the above as the Slice 1 design decision. Slice 2 can implement and
falsify the solver against the explicit expected outcomes; it must first state
the supported Swiss-motion assumptions/bounds and fail-closed conditions. The
extremum-based tangent path is allowed only with its own validation evidence.
It must not silently weaken coverage or timestamp semantics. Human review
remains required before Slice 2.
