import math

from astrology_graph_foundry.common.longitude_event_search import SearchProfile, aspect_thresholds, search_longitude_events


DAY = 86_400.0


def _profile(**overrides):
    values = {
        "max_step_seconds": 900.0,
        "root_tolerance_seconds": 1.0,
        "longitude_tolerance_degrees": 1e-7,
        "max_speed_degrees_per_day": 40.0,
        "max_acceleration_degrees_per_day2": 250.0,
        "max_evaluations": 100_000,
    }
    values.update(overrides)
    return SearchProfile(**values)


def test_wraparound_crossing_is_found_once_at_zero_longitude():
    result = search_longitude_events(
        start=0,
        end=DAY,
        longitude_at=lambda t: (350.0 + t / 6000.0) % 360.0,
        speed_at=lambda _t: 14.4,
        target_longitudes=[0.0, 360.0],
        profile=_profile(),
    )

    assert result.status == "complete_under_profile"
    assert len(result.events) == 1
    assert result.events[0].time == pytest_approx(60_000.0, abs=1.0)
    assert result.events[0].direction == "increasing"
    assert result.events[0].kind == "crossing"


def test_retrograde_motion_finds_both_crossings_around_a_station():
    def longitude(t):
        return 10.0 - 5.0 * math.cos(2.0 * math.pi * t / DAY)

    def speed(t):
        return 10.0 * math.pi * math.sin(2.0 * math.pi * t / DAY)

    result = search_longitude_events(
        start=0,
        end=DAY,
        longitude_at=longitude,
        speed_at=speed,
        target_longitudes=[10.0],
        profile=_profile(),
    )

    assert result.status == "complete_under_profile"
    assert len(result.events) == 2
    assert result.events[0].time == pytest_approx(DAY / 4, abs=1.0)
    assert result.events[1].time == pytest_approx(3 * DAY / 4, abs=1.0)
    assert {event.direction for event in result.events} == {"increasing", "decreasing"}


def test_exact_contact_at_station_is_emitted_as_touch_without_sign_change():
    def longitude(t):
        return 10.0 - 5.0 * math.cos(2.0 * math.pi * t / DAY)

    def speed(t):
        return 10.0 * math.pi * math.sin(2.0 * math.pi * t / DAY)

    result = search_longitude_events(
        start=0,
        end=DAY,
        longitude_at=longitude,
        speed_at=speed,
        target_longitudes=[15.0],
        profile=_profile(),
    )

    assert result.status == "complete_under_profile"
    assert len(result.events) == 1
    assert result.events[0].time == pytest_approx(DAY / 2, abs=1.0)
    assert result.events[0].kind == "touch"
    assert result.events[0].direction == "stationary"


def test_station_adjacent_near_miss_is_not_promoted_to_a_touch():
    def longitude(t):
        return 10.0 - 4.999 * math.cos(2.0 * math.pi * t / DAY)

    def speed(t):
        return 9.998 * math.pi * math.sin(2.0 * math.pi * t / DAY)

    result = search_longitude_events(
        start=0,
        end=DAY,
        longitude_at=longitude,
        speed_at=speed,
        target_longitudes=[15.0],
        profile=_profile(),
    )

    assert result.status == "complete_under_profile"
    assert result.events == ()


def test_position_search_resource_exhaustion_is_inconclusive():
    result = search_longitude_events(
        start=0,
        end=DAY,
        longitude_at=lambda t: (t / 1000.0) % 360.0,
        speed_at=lambda _t: 86.4,
        target_longitudes=[90.0],
        profile=_profile(max_speed_degrees_per_day=100.0, max_evaluations=2),
    )

    assert result.status == "inconclusive"
    assert result.reason == "evaluation_budget_exhausted"


def test_provider_motion_outside_declared_envelope_is_inconclusive():
    result = search_longitude_events(
        start=0,
        end=DAY,
        longitude_at=lambda t: (t / 1000.0) % 360.0,
        speed_at=lambda _t: 86.4,
        target_longitudes=[90.0],
        profile=_profile(max_speed_degrees_per_day=20.0),
    )

    assert result.status == "inconclusive"
    assert result.reason == "speed_envelope_exceeded"


def test_major_aspect_thresholds_preserve_mirrored_branches_and_unique_axis_aspects():
    rows = aspect_thresholds(
        10.0,
        {"conjunction": 6.0, "sextile": 4.5, "square": 5.5, "trine": 5.5, "opposition": 6.0},
    )

    exact = [row for row in rows if row.boundary == "exact"]
    assert len(exact) == 8
    assert [row.aspect for row in exact].count("conjunction") == 1
    assert [row.aspect for row in exact].count("opposition") == 1
    assert [row.aspect for row in exact].count("sextile") == 2
    assert [row.aspect for row in exact].count("square") == 2
    assert [row.aspect for row in exact].count("trine") == 2
    assert all(sum(row.aspect == name for row in rows) == 3 * branch_count for name, branch_count in {
        "conjunction": 1,
        "sextile": 2,
        "square": 2,
        "trine": 2,
        "opposition": 1,
    }.items())


def test_all_major_aspect_and_orb_branches_are_found_by_the_solver():
    thresholds = aspect_thresholds(
        10.0,
        {"conjunction": 6.0, "sextile": 4.5, "square": 5.5, "trine": 5.5, "opposition": 6.0},
    )
    result = search_longitude_events(
        start=0,
        end=DAY * 24,
        longitude_at=lambda t: (15.0 * t / DAY) % 360.0,
        speed_at=lambda _t: 15.0,
        target_longitudes=[row.longitude for row in thresholds],
        profile=_profile(max_speed_degrees_per_day=20.0, max_acceleration_degrees_per_day2=1.0),
    )

    expected_levels = {row.longitude for row in thresholds}
    assert result.status == "complete_under_profile"
    assert len(result.events) == len(expected_levels)
    assert {event.target_longitude for event in result.events} == expected_levels


def test_orb_boundary_tangent_uses_same_touch_solver_contract():
    # The 14.5-degree level is touched at the station but never crossed; it is
    # an orb boundary for a 15-degree exact aspect with a 0.5-degree orb.
    def longitude(t):
        return 10.0 - 4.5 * math.cos(2.0 * math.pi * t / DAY)

    def speed(t):
        return 9.0 * math.pi * math.sin(2.0 * math.pi * t / DAY)

    result = search_longitude_events(
        start=0,
        end=DAY,
        longitude_at=longitude,
        speed_at=speed,
        target_longitudes=[14.5],
        profile=_profile(),
    )

    assert result.status == "complete_under_profile"
    assert len(result.events) == 1
    assert result.events[0].kind == "touch"


def test_closed_solver_interval_includes_solved_start_and_end_crossings():
    result = search_longitude_events(
        start=0,
        end=DAY,
        longitude_at=lambda t: (10.0 + t / DAY) % 360.0,
        speed_at=lambda _t: 1.0,
        target_longitudes=[10.0, 11.0],
        profile=_profile(max_speed_degrees_per_day=20.0, max_acceleration_degrees_per_day2=20.0),
    )

    assert result.status == "complete_under_profile"
    assert [event.time for event in result.events] == [0.0, DAY]


def test_endpoint_exact_contact_with_zero_speed_is_not_misclassified():
    result = search_longitude_events(
        start=0,
        end=DAY,
        longitude_at=lambda _t: 15.0,
        speed_at=lambda _t: 0.0,
        target_longitudes=[15.0],
        profile=_profile(max_speed_degrees_per_day=20.0, max_acceleration_degrees_per_day2=20.0),
    )

    assert result.status == "inconclusive"
    assert result.reason == "endpoint_station_classification_unresolved"


def test_station_touch_acceptance_tolerance_is_explicit_and_bounded():
    tolerance = 1e-8
    profile = _profile(longitude_tolerance_degrees=tolerance)

    def longitude(t):
        return 10.0 - 5.0 * math.cos(2.0 * math.pi * t / DAY)

    def speed(t):
        return 10.0 * math.pi * math.sin(2.0 * math.pi * t / DAY)

    inside = search_longitude_events(
        start=0,
        end=DAY,
        longitude_at=longitude,
        speed_at=speed,
        target_longitudes=[15.0 + tolerance * 0.9],
        profile=profile,
    )
    outside = search_longitude_events(
        start=0,
        end=DAY,
        longitude_at=longitude,
        speed_at=speed,
        target_longitudes=[15.0 + tolerance * 1.1],
        profile=profile,
    )

    assert inside.status == "complete_under_profile"
    assert len(inside.events) == 1
    assert inside.events[0].kind == "touch"
    assert outside.status == "complete_under_profile"
    assert outside.events == ()


def test_solver_rejects_unqualified_multiple_station_assumption():
    try:
        search_longitude_events(
            start=0,
            end=DAY,
            longitude_at=lambda t: t / DAY,
            speed_at=lambda _t: 1.0,
            target_longitudes=[0.5],
            profile=_profile(max_station_reversals_per_seed_cell=2),
        )
    except ValueError as exc:
        assert "one station-reversal assumption" in str(exc)
    else:
        raise AssertionError("unsupported station multiplicity must be rejected")


def test_observed_acceleration_outside_profile_is_inconclusive():
    result = search_longitude_events(
        start=0,
        end=DAY,
        longitude_at=lambda t: (10.0 + 0.5 * (t / DAY) ** 2) % 360.0,
        speed_at=lambda t: 1.0 + (t / DAY),
        target_longitudes=[10.5],
        profile=_profile(max_speed_degrees_per_day=20.0, max_acceleration_degrees_per_day2=0.1),
    )

    assert result.status == "inconclusive"
    assert result.reason == "acceleration_envelope_exceeded"


def pytest_approx(value, *, abs):
    # Keep this focused module free of a non-stdlib dependency in production;
    # pytest itself is available in the test environment.
    import pytest

    return pytest.approx(value, abs=abs)
