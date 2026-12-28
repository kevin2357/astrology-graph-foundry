"""Unranked, restricted daily transit contact enumeration.

This is the contact-enumeration layer for the opt-in event view. It consumes a
canonical Natal package and caller-supplied geocentric longitude/speed values;
it does not calculate Swiss positions or serialize the eventual event schema.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Callable, Mapping

from astrology_graph_foundry.common.chart_graph import build_chart_graph
from astrology_graph_foundry.common.transitable_chart import from_package
from astrology_graph_foundry.common.longitude_event_search import (
    AspectThreshold,
    LongitudeEvent,
    SearchProfile,
    aspect_thresholds,
    search_longitude_events,
)


TRANSITING_BODIES = (
    "Sun",
    "Moon",
    "Mercury",
    "Venus",
    "Mars",
    "Jupiter",
    "Saturn",
    "Uranus",
    "Neptune",
    "Pluto",
)
NATAL_TARGET_KEYS = (
    "nSun",
    "nMoon",
    "nMercury",
    "nVenus",
    "nMars",
    "nJupiter",
    "nSaturn",
    "nUranus",
    "nNeptune",
    "nPluto",
    "nASC",
    "nDSC",
    "nMC",
    "nIC",
)
ASPECT_NAMES = ("conjunction", "sextile", "square", "trine", "opposition")
BASE_ORBS_V1 = {
    "conjunction": 6.0,
    "sextile": 4.5,
    "square": 5.5,
    "trine": 5.5,
    "opposition": 6.0,
}
ORB_PROFILE_VERSION = "agf_base_v1"


@dataclass(frozen=True)
class NatalTransitTarget:
    id: str
    source_key: str
    name: str
    longitude: float
    object_type: str


@dataclass(frozen=True)
class ContactEvent:
    event_type: str
    boundary: str
    time: float
    target_longitude: float
    kind: str
    direction: str
    residual_degrees: float
    bracket_seconds: float
    owned_by_half_open_interval: bool


@dataclass(frozen=True)
class ContactInterval:
    start_time: float | None
    end_time: float | None
    active_at_start: bool
    active_at_end: bool
    entry_status: str
    exit_status: str


@dataclass(frozen=True)
class ContactBranch:
    transit_body: str
    natal_target_id: str
    natal_target_key: str
    natal_target_name: str
    aspect: str
    branch: int
    exact_longitude: float
    orb: float
    exact_events: tuple[ContactEvent, ...]
    boundary_events: tuple[ContactEvent, ...]
    intervals: tuple[ContactInterval, ...]


@dataclass(frozen=True)
class DailyContactEnumeration:
    target_chart_id: str
    coverage_status: str
    contacts: tuple[ContactBranch, ...]
    pair_count: int
    completed_pair_count: int
    body_search_count: int
    solver_evaluations: int
    provider_evaluations: int
    inconclusive_bodies: tuple[tuple[str, str], ...]


def resolve_orbs(
    *,
    uniform_orb: float | None = None,
    aspect_overrides: Mapping[str, float] | None = None,
) -> dict[str, float]:
    """Resolve the fixed v1 base policy, uniform override, then aspect overrides."""
    resolved = dict(BASE_ORBS_V1)
    if uniform_orb is not None:
        resolved = {aspect: float(uniform_orb) for aspect in ASPECT_NAMES}
    for aspect, value in (aspect_overrides or {}).items():
        if aspect not in ASPECT_NAMES:
            raise ValueError(f"unsupported major aspect orb override: {aspect}")
        resolved[aspect] = float(value)
    for aspect, value in resolved.items():
        if not isfinite(value) or not 0 < value < 180:
            raise ValueError(f"orb for {aspect} must be finite and in (0, 180)")
    return resolved


def natal_targets_from_package(package: dict) -> tuple[str, tuple[NatalTransitTarget, ...]]:
    """Resolve the required 10 planetary and 4 angle targets by canonical IDs."""
    target = from_package(package)
    if target.chart_type != "natal":
        raise ValueError("daily transit event enumeration requires a Natal target package")
    graph = target.semantic_graph or build_chart_graph(target.chart)
    by_key: dict[str, list[dict]] = {key: [] for key in NATAL_TARGET_KEYS}
    for obj in graph.get("objects", []):
        key = obj.get("source_key")
        if key in by_key and obj.get("longitude") is not None:
            by_key[key].append(obj)
    missing = [key for key, objects in by_key.items() if not objects]
    duplicates = [key for key, objects in by_key.items() if len(objects) > 1]
    if missing or duplicates:
        details = []
        if missing:
            details.append(f"missing required Natal targets: {', '.join(missing)}")
        if duplicates:
            details.append(f"duplicate required Natal targets: {', '.join(duplicates)}")
        raise ValueError("; ".join(details))
    rows = tuple(
        NatalTransitTarget(
            id=str(by_key[key][0]["id"]),
            source_key=key,
            name=str(by_key[key][0].get("name") or key),
            longitude=float(by_key[key][0]["longitude"]) % 360.0,
            object_type=str(by_key[key][0].get("object_type") or "unknown"),
        )
        for key in NATAL_TARGET_KEYS
    )
    if len({row.id for row in rows}) != len(rows):
        raise ValueError("required Natal transit targets do not have unique canonical object IDs")
    return target.chart_id, rows


def _as_contact_event(
    event: LongitudeEvent,
    threshold: AspectThreshold,
    *,
    end: float,
) -> ContactEvent:
    if threshold.boundary == "exact":
        event_type = "exact_contact_touch" if event.kind == "touch" else "exact_contact"
    elif event.kind == "touch":
        event_type = "orb_threshold_touch"
    else:
        inbound = (threshold.boundary == "lower_orb" and event.direction == "increasing") or (
            threshold.boundary == "upper_orb" and event.direction == "decreasing"
        )
        event_type = "orb_entry" if inbound else "orb_exit"
    return ContactEvent(
        event_type=event_type,
        boundary=threshold.boundary,
        time=event.time,
        target_longitude=event.target_longitude,
        kind=event.kind,
        direction=event.direction,
        residual_degrees=event.residual_degrees,
        bracket_seconds=event.bracket_seconds,
        owned_by_half_open_interval=event.time < end,
    )


def _is_in_orb(longitude: float, center: float, orb: float, tolerance: float) -> bool:
    delta = (longitude - center + 180.0) % 360.0 - 180.0
    return abs(delta) <= orb + tolerance


def _contact_intervals(
    *,
    start: float,
    end: float,
    body: str,
    center: float,
    orb: float,
    boundary_events: tuple[ContactEvent, ...],
    longitude_at: Callable[[str, float], float],
    angular_tolerance: float,
) -> tuple[ContactInterval, ...]:
    event_times = sorted({event.time for event in boundary_events if start <= event.time <= end})
    points = sorted({start, end, *event_times})
    segment_inside: list[bool] = []
    for left, right in zip(points, points[1:]):
        midpoint = (left + right) / 2.0
        segment_inside.append(_is_in_orb(longitude_at(body, midpoint), center, orb, angular_tolerance))

    intervals: list[ContactInterval] = []
    index = 0
    while index < len(segment_inside):
        if not segment_inside[index]:
            index += 1
            continue
        first = index
        while index + 1 < len(segment_inside) and segment_inside[index + 1]:
            index += 1
        last = index
        left_time = points[first]
        right_time = points[last + 1]
        at_start = left_time == start
        at_end = right_time == end
        start_entries = [
            event
            for event in boundary_events
            if event.time == left_time and event.event_type == "orb_entry" and event.owned_by_half_open_interval
        ]
        intervals.append(
            ContactInterval(
                start_time=left_time if not at_start or start_entries else None,
                end_time=None if at_end else right_time,
                active_at_start=at_start,
                active_at_end=at_end,
                entry_status="solved_event" if not at_start or start_entries else "not_searched_beyond_interval",
                exit_status="not_searched_beyond_interval" if at_end else "solved_event",
            )
        )
        index += 1

    # A boundary touch with no in-orb segment on either side is an isolated,
    # zero-duration contact. At the excluded right endpoint it belongs to the
    # next day's run and is not emitted here.
    for event in boundary_events:
        if event.event_type != "orb_threshold_touch" or not event.owned_by_half_open_interval:
            continue
        if any(
            (interval.start_time is None or interval.start_time <= event.time)
            and (interval.end_time is None or event.time <= interval.end_time)
            for interval in intervals
        ):
            continue
        intervals.append(
            ContactInterval(
                start_time=event.time,
                end_time=event.time,
                active_at_start=event.time == start,
                active_at_end=False,
                entry_status="instantaneous_touch",
                exit_status="instantaneous_touch",
            )
        )

    # If an orb exit occurs exactly at the included start, the closed
    # boundary point is a qualifying zero-duration contact even though the
    # immediately following open segment lies outside the orb.
    if not any(interval.active_at_start for interval in intervals):
        for event in boundary_events:
            if event.time == start and event.event_type == "orb_exit" and event.owned_by_half_open_interval:
                intervals.append(
                    ContactInterval(
                        start_time=start,
                        end_time=start,
                        active_at_start=True,
                        active_at_end=False,
                        entry_status="solved_event",
                        exit_status="solved_event",
                    )
                )

    # An entry crossing exactly at the excluded interval end is not active
    # during this half-open date and is therefore not a contact for this run.
    return tuple(sorted(intervals, key=lambda item: (-1.0 if item.start_time is None else item.start_time)))


def enumerate_daily_contacts(
    *,
    natal_package: dict,
    start: float,
    end: float,
    position_and_speed_at: Callable[[str, float], tuple[float, float]],
    profiles_by_body: Mapping[str, SearchProfile],
    orb_by_aspect: Mapping[str, float] | None = None,
) -> DailyContactEnumeration:
    """Enumerate all qualifying ordinary major-aspect contacts, without ranking.

    `position_and_speed_at` receives a transiting body and absolute seconds on
    the caller's axis and returns longitude degrees plus signed degrees/day.
    `start` and `end` form a closed numerical search; event ownership is tagged
    for a caller's half-open daily output. One solver pass per transiting body
    covers every configured Natal target/aspect threshold, allowing exact and
    boundary roots to share provider evaluations without top-N selection.
    """
    if not (isfinite(start) and isfinite(end)) or end <= start:
        raise ValueError("start and end must be finite and start < end")
    missing_profiles = [body for body in TRANSITING_BODIES if body not in profiles_by_body]
    if missing_profiles:
        raise ValueError(f"explicit search profiles required for: {', '.join(missing_profiles)}")
    chart_id, targets = natal_targets_from_package(natal_package)
    orbs = dict(BASE_ORBS_V1 if orb_by_aspect is None else orb_by_aspect)
    if set(orbs) != set(ASPECT_NAMES):
        raise ValueError("orb_by_aspect must define exactly the five supported major aspects")
    for aspect, orb in orbs.items():
        if not isfinite(float(orb)) or not 0 < float(orb) < 180:
            raise ValueError(f"orb for {aspect} must be finite and in (0, 180)")

    cache: dict[tuple[str, float], tuple[float, float]] = {}
    solver_evaluations = 0
    inconclusive: list[tuple[str, str]] = []
    contacts: list[ContactBranch] = []

    def values_at(body: str, time_value: float) -> tuple[float, float]:
        key = (body, time_value)
        if key not in cache:
            longitude, speed = position_and_speed_at(body, time_value)
            cache[key] = (float(longitude) % 360.0, float(speed))
        return cache[key]

    for body in TRANSITING_BODIES:
        thresholds_by_target: dict[str, tuple[AspectThreshold, ...]] = {}
        all_thresholds: list[AspectThreshold] = []
        for target in targets:
            rows = aspect_thresholds(target.longitude, dict(orbs))
            thresholds_by_target[target.id] = rows
            all_thresholds.extend(rows)
        search = search_longitude_events(
            start=start,
            end=end,
            longitude_at=lambda time_value, body=body: values_at(body, time_value)[0],
            speed_at=lambda time_value, body=body: values_at(body, time_value)[1],
            target_longitudes=[row.longitude for row in all_thresholds],
            profile=profiles_by_body[body],
        )
        solver_evaluations += search.evaluations
        if search.status != "complete_under_profile":
            inconclusive.append((body, search.reason or "unspecified"))
            continue

        events_by_label: dict[tuple[str, str, int, str], list[ContactEvent]] = {}
        for event in search.events:
            for target in targets:
                for row in thresholds_by_target[target.id]:
                    if row.longitude == event.target_longitude:
                        label = (target.id, row.aspect, row.branch, row.boundary)
                        events_by_label.setdefault(label, []).append(_as_contact_event(event, row, end=end))

        for target in targets:
            target_rows = thresholds_by_target[target.id]
            exact_rows = [row for row in target_rows if row.boundary == "exact"]
            for exact_row in exact_rows:
                exact_events = tuple(
                    sorted(
                        events_by_label.get((target.id, exact_row.aspect, exact_row.branch, "exact"), []),
                        key=lambda item: item.time,
                    )
                )
                exact_events = tuple(event for event in exact_events if event.owned_by_half_open_interval)
                lower_events = events_by_label.get((target.id, exact_row.aspect, exact_row.branch, "lower_orb"), [])
                upper_events = events_by_label.get((target.id, exact_row.aspect, exact_row.branch, "upper_orb"), [])
                boundary_events = tuple(sorted((*lower_events, *upper_events), key=lambda item: (item.time, item.boundary)))
                intervals = _contact_intervals(
                    start=start,
                    end=end,
                    body=body,
                    center=exact_row.longitude,
                    orb=float(orbs[exact_row.aspect]),
                    boundary_events=boundary_events,
                    longitude_at=lambda body_name, time_value: values_at(body_name, time_value)[0],
                    angular_tolerance=profiles_by_body[body].longitude_tolerance_degrees,
                )
                if exact_events or intervals:
                    contacts.append(
                        ContactBranch(
                            transit_body=body,
                            natal_target_id=target.id,
                            natal_target_key=target.source_key,
                            natal_target_name=target.name,
                            aspect=exact_row.aspect,
                            branch=exact_row.branch,
                            exact_longitude=exact_row.longitude,
                            orb=float(orbs[exact_row.aspect]),
                            exact_events=exact_events,
                            boundary_events=boundary_events,
                            intervals=intervals,
                        )
                    )

    contacts.sort(
        key=lambda item: (
            TRANSITING_BODIES.index(item.transit_body),
            NATAL_TARGET_KEYS.index(item.natal_target_key),
            ASPECT_NAMES.index(item.aspect),
            item.branch,
        )
    )
    return DailyContactEnumeration(
        target_chart_id=chart_id,
        coverage_status="inconclusive" if inconclusive else "complete_under_profile",
        contacts=tuple(contacts),
        pair_count=len(TRANSITING_BODIES) * len(targets),
        completed_pair_count=(len(TRANSITING_BODIES) - len(inconclusive)) * len(targets),
        body_search_count=len(TRANSITING_BODIES),
        solver_evaluations=solver_evaluations,
        provider_evaluations=len(cache),
        inconclusive_bodies=tuple(inconclusive),
    )
