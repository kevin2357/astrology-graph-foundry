# Slice 2 — Circular Longitude Solver Core

**Status:** Implementation complete; Gate 2 review requested
**Repository:** `astrology-graph-foundry`
**Scope:** Provider-independent numerical core and focused tests only

## Outcome

Added `common.longitude_event_search`, a provider-independent search core that
accepts normalized longitude and signed speed callbacks, circular target levels,
and explicit numerical bounds. It emits solved crossing/touch events or an
`inconclusive` result with a reason. It does not invoke Swiss Ephemeris, read a
chart package, write an output artifact, or change the Transit CLI.

The helper `aspect_thresholds` expands the five major aspects around a natal
longitude. Conjunction and opposition have one branch each; sextile, square,
and trine retain their two mirrored branches. Exact and lower/upper orb
threshold levels keep their branch labels even when a caller-selected orb
makes two threshold longitudes coincide.

## Coverage argument and limits

`complete_under_profile` is explicitly conditional on all of these:

1. Longitude and signed speed describe the same continuous, differentiable
   motion over the searched interval; speed is in degrees/day.
2. The caller-selected speed and acceleration envelopes are valid throughout
   the interval, not merely at sampled instants. Sampled speed changes that
   exceed the acceleration envelope and sampled speed/displacement that exceed
   the speed envelope fail closed.
3. Each seed cell is no longer than the configured maximum step and contains
   no more than one relative-speed station reversal. The v1 profile makes that
   one-reversal assumption explicit. It cannot establish that fact for an
   arbitrary callback; it must be qualified for the supported Swiss planetary
   motion profile.
4. Maximum speed times each local interval is below 180 degrees, so circular
   longitude can be unwrapped unambiguously. Exceeding that bound is
   inconclusive.
5. Station candidates are partitioned before longitude-level crossings are
   isolated. A sign-changing speed bracket is refined to at most 0.01 seconds
   for tangent classification. A same-sign interval is certified station-free
   only when the acceleration envelope proves speed cannot reach zero; an
   unresolved interval at the configured tolerance is inconclusive.
6. Position crossings are bracketed on the resulting monotone pieces and
   bisected to a bracket no wider than the configured one-second event-time
   tolerance. A station touch is emitted only when the requested longitude
   threshold residual is within angular tolerance and speed reverses there.
7. The finite evaluation budget is sufficient. Exhaustion is inconclusive;
   partial isolated events can remain in the result but cannot be mistaken for
   a complete set.

The numerical values are explicit: 900-second seed step, 20 degrees/day speed
cap, one-second event refinement, 0.01-second station refinement, and
`1e-8` degree angular tolerance for a station touch. Acceleration is now
required in every `SearchProfile`; the solver has no single broad default
acceleration value. The selected acceleration envelope must be specific to and
qualified for the provider/body/profile. The touch tolerance is an acceptance
band: a station residual within `1e-8` degrees is treated as numerically
coincident, so an actual near miss inside that band can be labeled a touch;
just-outside cases are not accepted. This is tested on both sides of the
threshold.

### Controlled performance probe

Ran the solver against installed Swiss Ephemeris 2.10.03 with ephemeris data
under `C:\dev\swisseph`; all calculations returned flags `258` (`SWIEPH` plus
speed). One day and the same 24 exact/orb threshold levels were used per case.
The broad 250 degrees/day² envelope was compared with provisional per-case
envelopes based on the observed day-local speed acceleration plus margin:

| Case | Date (UTC) | Observed max speed change/day (deg/day²) | Acceleration bound | Broad 250: evaluations / outcome | Tighter bound: evaluations / outcome |
|---|---|---:|---:|---|---|
| Moon | 2026-12-25 | 0.303841 | 1.0 | 97 / complete | 97 / complete |
| Pluto (slow outer) | 2026-12-25 | 0.000221 | 0.001 | 12,289 / complete | 97 / complete |
| Saturn (station-adjacent day) | 2026-12-11 | 0.001832 | 0.01 | 12 / inconclusive (`station_unresolved_at_time_tolerance`) | 103 / complete |

Measured runtimes were 0.001345s/0.001369s for Moon (broad/tighter),
0.079684s/0.001107s for Pluto, and 0.000172s/0.001136s for Saturn. These are
single local timings, not stable benchmark claims. The broad envelope did
expose a real performance/coverage problem for Pluto and a false inconclusive
near Saturn's station. Requiring an explicit acceleration envelope prevents a
generic broad default from being silently used. Per-body bounds remain
provisional: these one-day observed differences are not global maxima or a
proof that the envelope holds between samples.

Swiss qualification must identify the actual supported date domain (including
ephemeris mode/data coverage and any exclusions) and the basis for each body's
speed/acceleration envelopes and the one-station-per-15-minute-cell assumption.
Selected dates alone cannot establish those properties for all supported dates.
Until that domain-specific qualification is retained, callers must not turn
`complete_under_profile` into an unconditional completeness claim.

The solver works on a closed numeric interval and reports a root at either
endpoint when it can classify it. Daily output remains responsible for the
contract's half-open `[start, end)` date ownership. A zero-speed exact contact
at a search endpoint is inconclusive because one-sided evidence cannot safely
classify it as crossing or tangent.

## Tests and findings

Synthetic expected outcomes cover:

- circular wrap through 0 degrees with duplicate-equivalent input levels;
- all five aspect branch counts and the unique conjunction/opposition branch;
- direct/retrograde repeated crossings around a station;
- exact aspect tangency at a reversal station without a sign-changing position
  bracket;
- orb-boundary tangency under the same event classification;
- a station-adjacent near miss that must not become a touch;
- exact start/end roots in the closed numerical core;
- ambiguous zero-speed endpoint classification;
- speed and acceleration envelope violation;
- unresolved evaluation budget; and
- rejection of unsupported station multiplicity assumptions.

The initial test run found a station-at-seed-boundary defect: after one cell
bracketed a station, a floating-point near-zero speed at the shared endpoint
could cause the next cell to recursively rediscover it as an unresolved
same-sign station. The implementation now recognizes an already bracketed
station near a shared endpoint, and regression coverage exercises this shape.

## Verification

- Focused solver tests: `python -m pytest -p no:cacheprovider
  tests/test_longitude_event_search.py -q` — 13 passed.
- Transit, temporal, and view regression selection — 36 passed.
- Full suite excluding the installed-metadata assertion — 264 passed, 1
  deselected.
- Unfiltered full suite — 264 passed, 1 failed: the current interpreter's
  installed `astrology-graph-foundry` distribution metadata reports `0.5.0`,
  while this checkout's runtime version is `0.8.1`; failure is in
  `test_installed_distribution_and_runtime_versions_agree`. No reinstall was
  attempted because that would mutate the interpreter environment. This is an
  environment/version mismatch, not a solver assertion.
- Ruff on the new module and test — passed.
- `git diff --check` — passed.

## Gate 2 disposition

The user provisionally accepted Slice 2 as a numerical core and authorized
proceeding, with three qualifications carried forward: (1) measure solver
performance on slow and station-adjacent motion; (2) make touch angular
tolerance explicit and test its acceptance boundary; and (3) preserve the
supported Swiss date domain and conditional profile semantics. The benchmark
and tolerance tests are now recorded above. Slice 3 may proceed, but must use
explicit provider/body-specific acceleration profiles. Live-provider
qualification must still establish and retain the supported date domain; the
one-station-per-900-second-cell assumption and bounds are not established for
every supported date. `complete_under_profile` must not become an unconditional
completeness claim. The installed distribution metadata mismatch also remains
to be resolved in the intended test environment before the final regression
gate is called clean.

No production CLI/output integration, schema, dependency, cross-repository
change, commit, or release is included in this slice.
