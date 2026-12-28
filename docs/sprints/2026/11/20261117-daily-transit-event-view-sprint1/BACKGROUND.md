# Daily Transit Event View — Background and Evidence

**Status:** Planning input; no implementation approved or started
**Repository:** `astrology-graph-foundry`
**Perspective:** AGF source calculation, package, and temporal-contract behavior

## Purpose

This document records why a bounded enhancement to AGF's Transit outputs is being
considered, what the current repository actually does, what can plausibly be
reused, and which questions remain open. It is planning context, not an accepted
algorithm or contract.

The desired use is learning transit interpretation and composing personal daily
horoscopes. Existing Transit period analysis, streaming-index, full-package,
single-day, and temporal-source exports have useful material, but a once-daily
sample and ranked candidate view do not provide complete intraday contact
coverage. A small independent check of saved Christmas-noon positions found
Moon trine natal Uranus and Sun sextile natal Mercury missing from the top-20
candidate list; checking another instant still cannot establish all contacts
that occurred at other times that day.

The product direction clarified during planning is additive: this should be a
new event-oriented addition to the existing Transit materialization, not a
replacement or redesign of its current analysis, streaming-index, or full
outputs. A one-local-day run is the first qualification target. Repeated daily
invocations can cover longer periods; a multi-day convenience mode is deferred
unless it is nearly free after the one-day contract is proven.

## Current Transit behavior verified in this repository

### Daily calculation and selection

`src/astrology_graph_foundry/ephemeris/providers.py` implements
`LiveSwissEphemerisProvider.iter_days`. For each configured local date it
constructs one timestamp from `snapshot_time` in `snapshot_timezone`, converts
that timestamp to UTC, calculates live transit positions, and asks the graph
compiler for Transit-to-target candidates. This is a sample at one local time,
not a scan of the whole local calendar day.

`src/astrology_graph_foundry/common/graph_compiler.py` computes the complete
eligible aspect rows at a sample and then separately ranks them. The CLI/provider
path supplies `top_n_candidates` (default 25 in `ProviderConfig`; CLI Transit
uses 20 per day). The Transit period builder in
`src/astrology_graph_foundry/pipelines/transit_period.py` consumes the ranked
daily candidates for its day list and candidate-keyed arcs. Thus candidates
omitted from that daily selected list cannot be reconstructed by filtering the
analysis, streaming, or temporal-source output later.

Existing aspect selection is not the proposed restricted profile. The shared
catalog has seven aspects (`common/constants.py`), and
`common/aspects.py::orb_allowed` varies orb by body/target classes (for example,
luminaries and angles adjust the base values). The proposed feature must state
which five major aspects and which explicit orb policy it used, rather than
silently inheriting a broader/default configuration.

### Existing package families and temporal export

The public CLI command is `transit` for both a single day (`--date`) and a date
range (`--start`/`--end`). The range is the current public equivalent of the
historical “Transit Period” name. Default outputs are compact analysis and
streaming-index materializations; `--out-full` opts into the full Transit
package.

The canonical temporal source boundary is separate. AGF's
`export-temporal-graph` and `export-temporal-projection-source` consume an
appropriate full Transit package (the canonical temporal exporter also accepts
the supported streaming-index materialization), not a ranked analysis view.
`common/temporal_activation.py` explicitly identifies existing exactness as
sampled/observed rather than a solved astronomical event. The temporal source
exporter conservatively segments sampled observations using a maximum
observation gap. These are honest properties of that current contract, not
bugs that post-filtering can repair.

The planned event output should be additive and separately materialized. It
must not change the meaning, ordering, counts, or bytes/fields of existing
Transit outputs when not requested. No SPC temporal contract change is assumed.
Whether a future SPC adapter should consume the new events is deferred.

## Proposed restricted astronomical domain

The proposed first profile is deliberately smaller than the complete AGF
Transit feature space:

- geocentric ecliptic longitude;
- transiting Sun, Moon, Mercury, Venus, Mars, Jupiter, Saturn, Uranus, Neptune,
  and Pluto;
- natal targets: those ten planets and ASC, DSC, MC, and IC;
- conjunction, sextile, square, trine, and opposition;
- an explicit configurable orb policy;
- one local calendar day for the initial qualification path.

This is at most 140 body/target pairs. For a circular relative longitude there
are nine unique exact-angle branches per pair: one conjunction, two branches
for each of sextile/square/trine, and one opposition. The underlying axis
targets remain separate source records even when an output presentation groups
ASC/DSC or MC/IC as an axis-equivalent contact.

Out of scope initially: harmonics, antiscia, derived points, declination,
transit-to-transit contacts, synastry/composite/Davison targets, progressed or
return techniques, interpretation/prose, and claims about when a human
experience occurs.

## Search machinery and limits found

### Existing root-search pattern

`src/astrology_graph_foundry/pipelines/return_charts.py` contains
`find_longitude_return` and `find_longitude_returns_in_range`. They use a
signed circular-angle difference, a coarse time scan, sign-change bracketing,
bisection refinement, a guard against the artificial +/-180-degree
discontinuity, and timestamp deduplication. `solar_return.py` and
`lunar_return.py` reuse these helpers.

This is a useful starting pattern, but it is not a ready-made general Transit
event solver: the range helper currently scans every six hours, solves one
body-to-fixed-longitude return at a time, and sign-change bracketing by itself
does not detect a tangent orb-boundary touch at a station. A six-hour bracket
also cannot be assumed to prove that all relative-aspect roots were found.

### Interval machinery

`src/astrology_graph_foundry/ephemeris/interval_evaluation.py` defines a
versioned proof profile, regular evaluation grids, speed-based envelopes,
evaluation budgets, and fail-closed inconclusive results. Its current v1
interval evaluator samples the full interval at one-minute spacing. This is
useful precedent for explicit resolution/budget metadata and uncertainty
handling, but its envelope is a classification mechanism, not a generalized
root/event-search contract. Reusing private helpers directly would couple two
different guarantees; a new event-search layer should first define its own
coverage semantics.

### Installed Swiss Ephemeris surface inspected

The current Python environment imports `swisseph`; its module reports
`__version__ = 20260201` and Swiss library `version = 2.10.03`. Distribution
metadata for `pyswisseph` is unavailable in this environment, so those module
attributes are the evidence observed here and should not be presented as a
wheel pin.

`calc_ut` returns positions, the actual returned calculation flags, and a
warning string. `solcross_ut` and `mooncross_ut` are available, but their
contracts find Sun/Moon crossings of a supplied longitude only. There is no
equivalent single helper for general geocentric relative-longitude aspects of
the other requested planets. The event solver will need to evaluate positions
and speeds, then solve the relevant relative-longitude branch functions.

## Algorithm concerns to settle before implementation

1. **Circular topology:** normalize and unwrap relative longitude consistently
   across 0/360 degrees; enumerate both aspect branches where appropriate; avoid
   duplicate conjunction/opposition branches.
2. **Retrograde passes:** a planet may cross one branch multiple times. Each
   valid crossing must get its own deterministic event identity.
3. **Stations and tangencies:** split or otherwise reason about monotonic
   intervals. A sign-change-only method can miss an orb touch where the relative
   speed reaches zero and the curve turns back without crossing the boundary.
4. **Contact intervals:** exact roots, orb-entry roots, and orb-exit roots are
   different event kinds. The output must not infer astronomical boundaries
   from sampled candidate-list starts/ends.
5. **Coverage:** a coarse scan may miss a short contact whose entry and exit
   both occur between probes. The algorithm needs an explicit sampling/refinement
   policy, testable bounds, a resource budget, and an `inconclusive`/failure path
   rather than an unsupported completeness claim.
6. **Orb policy:** consider a required uniform orb or a per-aspect profile.
   Whichever is chosen must be versioned and serialized with actual thresholds.
   Existing dynamic `orb_allowed` behavior is a possible named compatibility
   profile, but its target/body-dependent changes may not match the desired
   personal daily practice.
7. **Calendar boundaries:** define local-day start/end with IANA timezone rules,
   convert to UTC, prefer a half-open interval `[start, next local midnight)`,
   and give events exactly on a boundary one deterministic owning day. DST can
   produce 23- or 25-hour local days.
8. **Presentation equivalence:** retain distinct ASC/DSC and MC/IC records while
   offering a grouped axis view with transparent references back to each source
   contact.
9. **Meaning:** an exact astronomical aspect is not a guaranteed timestamp for
   a subjective event. Keep astronomical calculation statements factual.

## Slice 1 contract decisions

The following v1 direction records the user's approved choices and resolves
implementation-facing details for the contract. The numerical algorithm still
requires qualification; a declared contract is not proof that an implementation
meets its coverage claim.

- The new artifact is an additive, separately materialized view from the
  existing `transit` command. It is opt-in as `--out-events`; existing default
  analysis, streaming-index, full, and temporal-source outputs remain unchanged.
- V1 accepts one local calendar day through the existing `--date` input.
  Longer periods may call the one-day path repeatedly; a built-in range mode is
  deferred.
- The event view requires the full Natal target dataset so it can retain
  canonical target identity, longitudes, angles, and provenance.
- Orb coverage starts from an explicit `agf_base_v1` profile using the existing
  base defaults only: conjunction 6°, sextile 4.5°, square 5.5°, trine 5.5°,
  opposition 6°. There are no hidden body/target adjustments.
- A uniform `--orb` override applies to all five aspects. Per-aspect overrides
  are supported and take precedence over `--orb` for the aspects they name.
  The output records the selected profile, override inputs, and resolved
  per-aspect values. Orb entry/exit is a crossing of the configured threshold,
  not a uniquely privileged astronomical milestone.
- A contact qualifies if its separation enters or remains within its resolved
  orb at any point of the local day, whether or not it becomes exact that day.
  Exact contacts, orb entry/exit events, and continuing contacts are distinct
  output concepts; inclusion remains separate from later interpretive ranking.
- The searched interval is half-open in UTC after converting consecutive local
  midnights through the supplied IANA timezone: `[day_start, next_day_start)`.
  This gives exact-boundary events one deterministic owning local day and
  naturally supports 23/25-hour DST days.
- For a contact active at a searched interval edge, report
  `active_at_interval_start` / `active_at_interval_end`. If its corresponding
  entry/exit boundary is beyond that edge, leave that timestamp unset and use
  status `not_searched_beyond_interval`. Never use the search boundary as a
  substitute event. A contact active all day without an exact contact remains
  included.
- Root refinement targets a maximum one-second numerical time tolerance. This
  setting describes solver refinement only, not completeness of event
  detection, source-data accuracy, or human-experience timing.
- Event detection completeness is reported separately from root refinement. A
  result may claim complete detection only when the qualified search policy
  establishes coverage for all in-scope branches. A potential event that cannot
  be detected/refined within policy or budget must not be emitted as solved; the
  artifact reports `inconclusive` coverage and identifies the failure.
- Every solved event retains a UTC instant and IANA-zone local representation.
  Axis-equivalent angle presentation may group records but cannot delete or
  replace their separate target identities.
- Exact astronomical contacts do not claim that a human experience occurs at
  that instant.

## Evidence and source map

- `src/astrology_graph_foundry/ephemeris/providers.py` — daily local snapshot
  time and live position calculation.
- `src/astrology_graph_foundry/common/graph_compiler.py` — all candidate row
  construction followed by ranking/truncation.
- `src/astrology_graph_foundry/common/aspects.py` and `common/constants.py` —
  existing aspect catalog and dynamic orb behavior.
- `src/astrology_graph_foundry/pipelines/transit_period.py` — current selected
  daily candidates and sampled arc aggregation.
- `src/astrology_graph_foundry/pipelines/return_charts.py` — current scan,
  bracket, bisection, and deduplication precedent.
- `src/astrology_graph_foundry/ephemeris/interval_evaluation.py` — bounded
  sampling, speed envelopes, and fail-closed interval assessment.
- `src/astrology_graph_foundry/common/temporal_activation.py` and
  `src/astrology_graph_foundry/temporal_projection_adapter.py` — current
  sampled temporal-source distinction and SPC handoff boundary.
- `docs/transit_dataset.md`, `docs/transit_period_dataset.md`,
  `docs/Canonical Temporal Activation Graph.md`, and `docs/timing_pipelines.md`
  — public/current names and current temporal-source acceptance.
- `tests/test_canonical_temporal_activation_graph.py`,
  `tests/test_transit_period_compact_outputs.py`, and
  `tests/test_transit_streaming_profiles.py` — current coverage relevant to
  compatibility and sampled temporal behavior.

The full written Slice 1 contract, field/status matrix, and synthetic acceptance
cases are in `results/SLICE 1 - Daily Transit Event View Contract Decision.md`.

## Worktree provenance

At planning start the worktree already contained unrelated-to-this-sprint
changes from the preceding Natal/transit-runner work, including modifications
to the live ephemeris result parser/tests, untracked runner documentation and
batch scripts, and untracked `output/` and `tmp/` paths. This planning pass must
not clean, stage, or reinterpret those changes. Implementation begins only
after the user finishes their worktree cleanup and the intended baseline is
reviewed.
