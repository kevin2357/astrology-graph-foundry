"""Profile-scoped event search for a moving ecliptic longitude.

This module deliberately knows nothing about Swiss Ephemeris, natal charts, or
transit output schemas. A caller supplies normalized longitude and speed
evaluators and an explicit numerical profile. ``complete_under_profile`` is a
conditional result: it assumes the supplied speed/acceleration envelopes hold
and that no more than one speed-zero lies in a seed cell. The latter is a
provider/profile qualification, not something finite samples can prove for an
arbitrary function.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import ceil, floor, isfinite
from typing import Callable, Iterable


@dataclass(frozen=True)
class SearchProfile:
    """Explicit search limits; time arguments are seconds on a caller's axis."""

    max_acceleration_degrees_per_day2: float
    max_step_seconds: float = 900.0
    root_tolerance_seconds: float = 1.0
    longitude_tolerance_degrees: float = 1e-8
    max_speed_degrees_per_day: float = 20.0
    max_evaluations: int = 100_000
    # The v1 isolation scheme is conditional on no more than one station
    # reversal inside each seed cell. This is explicit so a caller cannot
    # mistake it for a proved property of an arbitrary evaluator.
    max_station_reversals_per_seed_cell: int = 1


@dataclass(frozen=True)
class LongitudeEvent:
    target_longitude: float
    time: float
    kind: str  # "crossing" or "touch"
    direction: str  # "increasing", "decreasing", or "stationary"
    residual_degrees: float
    bracket_seconds: float


@dataclass(frozen=True)
class SearchResult:
    status: str  # "complete_under_profile" or "inconclusive"
    events: tuple[LongitudeEvent, ...]
    evaluations: int
    reason: str | None = None


@dataclass(frozen=True)
class AspectThreshold:
    """One exact-aspect branch or one of its two orb boundaries."""

    aspect: str
    branch: int
    boundary: str  # "exact", "lower_orb", or "upper_orb"
    longitude: float


def aspect_thresholds(natal_longitude: float, orb_by_aspect: dict[str, float]) -> tuple[AspectThreshold, ...]:
    """Expand major aspects into unique circular branches and orb levels.

    Conjunction and opposition have one branch; sextile, square, and trine
    retain their two mirrored branches. The returned threshold rows preserve
    branch identity even if caller-selected orbs make two levels coincide.
    """
    if not isfinite(float(natal_longitude)):
        raise ValueError("natal_longitude must be finite")
    offsets = {
        "conjunction": (0,),
        "sextile": (60, -60),
        "square": (90, -90),
        "trine": (120, -120),
        "opposition": (180,),
    }
    rows: list[AspectThreshold] = []
    for aspect, orb in orb_by_aspect.items():
        if aspect not in offsets:
            raise ValueError(f"unsupported major aspect: {aspect}")
        if not isfinite(float(orb)) or not 0 <= float(orb) < 180:
            raise ValueError(f"orb for {aspect} must be finite and in [0, 180)")
        for branch, offset in enumerate(offsets[aspect]):
            exact = (float(natal_longitude) + offset) % 360.0
            rows.append(AspectThreshold(aspect, branch, "exact", exact))
            if orb:
                rows.append(AspectThreshold(aspect, branch, "lower_orb", (exact - orb) % 360.0))
                rows.append(AspectThreshold(aspect, branch, "upper_orb", (exact + orb) % 360.0))
    return tuple(rows)


class _Inconclusive(RuntimeError):
    pass


def _wrap_delta(value: float, reference: float) -> float:
    return (value - reference + 180.0) % 360.0 - 180.0


def search_longitude_events(
    *,
    start: float,
    end: float,
    longitude_at: Callable[[float], float],
    speed_at: Callable[[float], float],
    target_longitudes: Iterable[float],
    profile: SearchProfile,
) -> SearchResult:
    """Find every crossing/touch of requested circular longitude levels.

    The numeric search interval is closed at both ends; daily half-open
    ownership is applied by the eventual output layer. `longitude_at` returns
    degrees in [any equivalent of] 0..360 and
    `speed_at` returns signed degrees/day. Inputs are called at absolute
    seconds on the caller's time axis. A speed-zero is isolated by adaptive
    subdivision and bisection. Position roots are then isolated on intervals
    partitioned by those stations. Tangencies at a station are emitted as
    ``touch`` events. Resource exhaustion, a violated motion envelope, a cell
    that cannot be classified, or a displacement too large to unwrap returns
    `inconclusive` and preserves any events already isolated.
    """
    if not (isfinite(start) and isfinite(end)) or end <= start:
        raise ValueError("start and end must be finite and start < end")
    if not all(
        isfinite(value)
        for value in (
            profile.max_step_seconds,
            profile.root_tolerance_seconds,
            profile.longitude_tolerance_degrees,
            profile.max_speed_degrees_per_day,
            profile.max_acceleration_degrees_per_day2,
        )
    ):
        raise ValueError("search profile values must be finite")
    if profile.max_step_seconds <= 0 or profile.root_tolerance_seconds <= 0:
        raise ValueError("search step and root tolerance must be positive")
    if profile.longitude_tolerance_degrees <= 0:
        raise ValueError("longitude tolerance must be positive")
    if profile.max_speed_degrees_per_day <= 0 or profile.max_acceleration_degrees_per_day2 <= 0:
        raise ValueError("motion envelopes must be positive")
    if profile.max_evaluations < 2:
        raise ValueError("max_evaluations must be at least 2")
    if profile.max_station_reversals_per_seed_cell != 1:
        raise ValueError("this solver profile currently requires exactly one station-reversal assumption per seed cell")
    raw_targets = tuple(float(target) for target in target_longitudes)
    if any(not isfinite(target) for target in raw_targets):
        raise ValueError("target longitudes must be finite")
    targets = tuple(sorted({target % 360.0 for target in raw_targets}))
    if not targets:
        return SearchResult("complete_under_profile", (), 0)

    cache_lon: dict[float, float] = {}
    cache_speed: dict[float, float] = {}
    evaluations = 0

    def evaluate(t: float) -> tuple[float, float]:
        nonlocal evaluations
        if t not in cache_lon:
            if evaluations >= profile.max_evaluations:
                raise _Inconclusive("evaluation_budget_exhausted")
            lon = float(longitude_at(t)) % 360.0
            speed = float(speed_at(t))
            evaluations += 1
            if not (isfinite(lon) and isfinite(speed)):
                raise _Inconclusive("non_finite_position_or_speed")
            if abs(speed) > profile.max_speed_degrees_per_day:
                raise _Inconclusive("speed_envelope_exceeded")
            cache_lon[t], cache_speed[t] = lon, speed
        return cache_lon[t], cache_speed[t]

    def station_root(a: float, b: float, va: float, vb: float) -> float:
        if va == 0:
            return a
        if vb == 0:
            return b
        if va * vb > 0:
            raise _Inconclusive("station_root_not_bracketed")
        # Station location is also used to certify a tangent. Refine more
        # tightly than the public event-time tolerance so its longitude
        # residual can distinguish a touch from a nearby miss.
        station_tolerance = min(profile.root_tolerance_seconds, 0.01)
        while b - a > station_tolerance:
            m = (a + b) / 2
            vm = evaluate(m)[1]
            if vm == 0:
                return m
            if va * vm <= 0:
                b, vb = m, vm
            else:
                a, va = m, vm
        return (a + b) / 2

    def isolate_stations(a: float, b: float, va: float, vb: float) -> list[float]:
        days = (b - a) / 86400.0
        allowed_speed_change = profile.max_acceleration_degrees_per_day2 * days + 1e-9
        if abs(vb - va) > allowed_speed_change:
            raise _Inconclusive("acceleration_envelope_exceeded")
        if va == 0:
            return [a]
        if vb == 0:
            return [b]
        if va * vb < 0:
            return [station_root(a, b, va, vb)]
        # If the acceleration envelope cannot bring either endpoint speed to
        # zero across this interval, there is no station in the interval.
        if min(abs(va), abs(vb)) > profile.max_acceleration_degrees_per_day2 * days:
            return []
        if b - a <= profile.root_tolerance_seconds:
            raise _Inconclusive("station_unresolved_at_time_tolerance")
        mid = (a + b) / 2
        vm = evaluate(mid)[1]
        return isolate_stations(a, mid, va, vm) + isolate_stations(mid, b, vm, vb)

    events: list[LongitudeEvent] = []
    known_reversal_times: list[float] = []

    def add_event(target: float, time: float, kind: str, direction: str, bracket: float) -> None:
        lon, _ = evaluate(time)
        residual = abs(_wrap_delta(lon, target))
        if residual > profile.longitude_tolerance_degrees and kind == "touch":
            raise _Inconclusive("station_touch_residual_exceeded")
        if not any(e.target_longitude == target and abs(e.time - time) <= profile.root_tolerance_seconds for e in events):
            events.append(LongitudeEvent(target, time, kind, direction, residual, bracket))

    def bisect_level(a: float, b: float, target_unwrapped: float, u0: float) -> tuple[float, float]:
        la, _ = evaluate(a)
        fa = u0
        fb = u0 + _wrap_delta(evaluate(b)[0], la)
        if (fa - target_unwrapped) * (fb - target_unwrapped) > 0:
            raise _Inconclusive("position_root_not_bracketed")
        while b - a > profile.root_tolerance_seconds:
            m = (a + b) / 2
            fm = u0 + _wrap_delta(evaluate(m)[0], la)
            if (fa - target_unwrapped) * (fm - target_unwrapped) <= 0:
                b, fb = m, fm
            else:
                a, fa = m, fm
        return (a + b) / 2, b - a

    try:
        count = max(1, ceil((end - start) / profile.max_step_seconds))
        grid = [start + (end - start) * i / count for i in range(count + 1)]
        stations: list[float] = []
        for a, b in zip(grid, grid[1:]):
            va, vb = evaluate(a)[1], evaluate(b)[1]
            # A seed endpoint can be a station already bracketed in its
            # neighboring cell. Floating-point speed at the shared endpoint
            # need not be exactly zero; under the profile's one-station-per-
            # seed-cell assumption, do not recursively rediscover it as an
            # unresolved same-sign near-zero.
            if any(min(abs(a - known), abs(b - known)) <= profile.root_tolerance_seconds for known in stations):
                continue
            stations.extend(isolate_stations(a, b, va, vb))
        stations = sorted({round(t, 6) for t in stations if start < t < end})
        for station in stations:
            probe = min(0.1, (end - start) / 1000.0)
            if station - probe >= start and station + probe <= end:
                before = evaluate(station - probe)[1]
                after = evaluate(station + probe)[1]
                if before * after < 0:
                    known_reversal_times.append(station)

        # Refine the position grid with station boundaries. Seed cells are
        # still retained so that every local unwrap is bounded by max_step.
        times = sorted(set(grid + stations))
        unwrapped: dict[float, float] = {times[0]: evaluate(times[0])[0]}
        for a, b in zip(times, times[1:]):
            days = (b - a) / 86400.0
            if profile.max_speed_degrees_per_day * days >= 180.0:
                raise _Inconclusive("longitude_unwrap_bound_exceeded")
            la, _ = evaluate(a)
            lb, _ = evaluate(b)
            delta = _wrap_delta(lb, la)
            if abs(delta) > profile.max_speed_degrees_per_day * days + profile.longitude_tolerance_degrees:
                raise _Inconclusive("observed_displacement_exceeds_speed_envelope")
            ua = unwrapped[a]
            ub = ua + delta
            unwrapped[b] = ub
            low, high = sorted((ua, ub))
            direction = "increasing" if ub > ua else "decreasing" if ub < ua else "stationary"
            for base in targets:
                first = ceil((low - base - profile.longitude_tolerance_degrees) / 360.0)
                last = floor((high - base + profile.longitude_tolerance_degrees) / 360.0)
                for k in range(first, last + 1):
                    level = base + 360.0 * k
                    if abs(ua - level) <= profile.longitude_tolerance_degrees:
                        stationary = any(abs(a - station) <= 0.02 for station in known_reversal_times)
                        if (a == start or a == end) and abs(evaluate(a)[1]) <= 1e-8 and not stationary:
                            raise _Inconclusive("endpoint_station_classification_unresolved")
                        add_event(base, a, "touch" if stationary else "crossing", "stationary" if stationary else direction, 0.0)
                    elif abs(ub - level) <= profile.longitude_tolerance_degrees:
                        stationary = any(abs(b - station) <= 0.02 for station in known_reversal_times)
                        if (b == start or b == end) and abs(evaluate(b)[1]) <= 1e-8 and not stationary:
                            raise _Inconclusive("endpoint_station_classification_unresolved")
                        add_event(base, b, "touch" if stationary else "crossing", "stationary" if stationary else direction, 0.0)
                    elif low < level < high:
                        root, width = bisect_level(a, b, level, ua)
                        add_event(base, root, "crossing", direction, width)
        events.sort(key=lambda e: (e.time, e.target_longitude, e.kind))
        return SearchResult("complete_under_profile", tuple(events), evaluations)
    except _Inconclusive as exc:
        events.sort(key=lambda e: (e.time, e.target_longitude, e.kind))
        return SearchResult("inconclusive", tuple(events), evaluations, str(exc))
