import pytest

from astrology_graph_foundry.pipelines.transit_events import (
    NATAL_TARGET_KEYS,
    TRANSITING_BODIES,
    enumerate_daily_contacts,
    natal_targets_from_package,
    resolve_orbs,
)
from astrology_graph_foundry.common.longitude_event_search import SearchProfile
from astrology_graph_foundry.common.chart_graph import build_chart_graph


DAY = 86_400.0


def _natal_package(longitude=0.0, *, omit=None):
    bodies = {
        key: {"lon": longitude, "type": "angle" if key in {"nASC", "nDSC", "nMC", "nIC"} else "planet_or_point"}
        for key in NATAL_TARGET_KEYS
        if key != omit
    }
    return {
        "metadata": {"analysis_type": "natal_dataset", "person": "Test", "source_chart_id": "test-chart-a"},
        "natal": {"person": "Test", "source_chart_id": "test-chart-a", "bodies": bodies},
    }


def _profiles(acceleration=1.0, max_speed=20.0):
    profile = SearchProfile(
        max_acceleration_degrees_per_day2=acceleration,
        max_step_seconds=900.0,
        root_tolerance_seconds=1.0,
        longitude_tolerance_degrees=1e-8,
        max_speed_degrees_per_day=max_speed,
        max_evaluations=100_000,
    )
    return {body: profile for body in TRANSITING_BODIES}


def test_target_resolver_returns_all_fourteen_canonical_source_ids():
    chart_id, targets = natal_targets_from_package(_natal_package())

    assert chart_id == "test-chart-a"
    assert len(targets) == 14
    assert tuple(target.source_key for target in targets) == NATAL_TARGET_KEYS
    assert len({target.id for target in targets}) == 14


def test_target_resolver_refuses_missing_required_angle_instead_of_silently_dropping_it():
    with pytest.raises(ValueError, match="missing required Natal targets: nIC"):
        natal_targets_from_package(_natal_package(omit="nIC"))


def test_target_resolver_refuses_colliding_canonical_object_ids():
    package = _natal_package()
    graph = build_chart_graph(package["natal"])
    sun_id = next(obj["id"] for obj in graph["objects"] if obj["source_key"] == "nSun")
    next(obj for obj in graph["objects"] if obj["source_key"] == "nMoon")["id"] = sun_id
    package["natal"]["semantic_graph"] = graph

    with pytest.raises(ValueError, match="unique canonical object IDs"):
        natal_targets_from_package(package)


def test_orb_precedence_is_base_then_uniform_then_per_aspect():
    orbs = resolve_orbs(uniform_orb=2.0, aspect_overrides={"square": 3.25})

    assert set(orbs) == {"conjunction", "sextile", "square", "trine", "opposition"}
    assert orbs["conjunction"] == 2.0
    assert orbs["square"] == 3.25


def test_enumerator_examines_all_140_pairs_and_keeps_same_coordinate_targets_distinct():
    package = _natal_package(longitude=0.0)
    result = enumerate_daily_contacts(
        natal_package=package,
        start=0.0,
        end=DAY,
        position_and_speed_at=lambda _body, seconds: (seconds / DAY, 1.0),
        profiles_by_body=_profiles(),
    )

    assert result.coverage_status == "complete_under_profile"
    assert result.target_chart_id == "test-chart-a"
    assert result.pair_count == 10 * 14
    assert result.body_search_count == 10
    assert len(result.contacts) == 10 * 14
    assert len({contact.natal_target_id for contact in result.contacts}) == 14
    assert all(contact.aspect == "conjunction" for contact in result.contacts)
    assert all(contact.intervals[0].active_at_start for contact in result.contacts)
    assert all(contact.intervals[0].active_at_end for contact in result.contacts)


def test_continuing_contact_without_an_exact_event_is_retained():
    result = enumerate_daily_contacts(
        natal_package=_natal_package(longitude=100.0),
        start=0.0,
        end=DAY,
        position_and_speed_at=lambda _body, seconds: (101.0 + seconds / DAY, 1.0),
        profiles_by_body=_profiles(),
    )

    conjunction = next(
        contact for contact in result.contacts if contact.transit_body == "Sun" and contact.natal_target_key == "nSun"
    )
    assert not conjunction.exact_events
    assert len(conjunction.intervals) == 1
    assert conjunction.intervals[0].active_at_start
    assert conjunction.intervals[0].active_at_end
    assert conjunction.intervals[0].start_time is None
    assert conjunction.intervals[0].end_time is None
    assert conjunction.intervals[0].entry_status == "not_searched_beyond_interval"
    assert conjunction.intervals[0].exit_status == "not_searched_beyond_interval"


def test_exact_event_on_excluded_end_is_not_emitted_but_left_limit_is_active():
    result = enumerate_daily_contacts(
        natal_package=_natal_package(longitude=11.0),
        start=0.0,
        end=DAY,
        position_and_speed_at=lambda _body, seconds: (10.0 + seconds / DAY, 1.0),
        profiles_by_body=_profiles(),
    )

    conjunctions = [contact for contact in result.contacts if contact.aspect == "conjunction"]
    assert len(conjunctions) == 10 * 14
    assert all(not contact.exact_events for contact in conjunctions)
    assert all(contact.intervals[0].active_at_end for contact in conjunctions)
    assert all(contact.intervals[0].end_time is None for contact in conjunctions)
    assert all(contact.intervals[0].exit_status == "not_searched_beyond_interval" for contact in conjunctions)


def test_solved_orb_entry_at_included_start_is_kept_while_end_exit_is_left_limit():
    result = enumerate_daily_contacts(
        natal_package=_natal_package(longitude=10.0),
        start=0.0,
        end=DAY,
        position_and_speed_at=lambda _body, seconds: (4.0 + 12.0 * seconds / DAY, 12.0),
        profiles_by_body=_profiles(),
    )

    conjunction = next(
        contact for contact in result.contacts if contact.transit_body == "Sun" and contact.natal_target_key == "nSun"
    )
    assert conjunction.intervals[0].start_time == 0.0
    assert conjunction.intervals[0].entry_status == "solved_event"
    assert conjunction.intervals[0].active_at_start
    assert conjunction.intervals[0].end_time is None
    assert conjunction.intervals[0].active_at_end
    assert conjunction.intervals[0].exit_status == "not_searched_beyond_interval"
    assert any(event.event_type == "orb_entry" and event.time == 0.0 for event in conjunction.boundary_events)


def test_orb_exit_at_included_start_is_retained_as_a_zero_duration_contact():
    result = enumerate_daily_contacts(
        natal_package=_natal_package(longitude=10.0),
        start=0.0,
        end=DAY,
        position_and_speed_at=lambda _body, seconds: (16.0 + 12.0 * seconds / DAY, 12.0),
        profiles_by_body=_profiles(),
    )

    conjunction = next(
        contact for contact in result.contacts if contact.transit_body == "Sun" and contact.natal_target_key == "nSun"
    )
    assert len(conjunction.intervals) == 1
    assert conjunction.intervals[0].start_time == 0.0
    assert conjunction.intervals[0].end_time == 0.0
    assert conjunction.intervals[0].active_at_start
    assert conjunction.intervals[0].entry_status == "solved_event"


def test_contact_interval_and_exact_event_are_solved_without_rank_truncation():
    result = enumerate_daily_contacts(
        natal_package=_natal_package(longitude=10.0),
        start=0.0,
        end=DAY,
        position_and_speed_at=lambda _body, seconds: (20.0 * seconds / DAY, 20.0),
        profiles_by_body=_profiles(),
    )

    conjunction = next(
        contact for contact in result.contacts if contact.transit_body == "Sun" and contact.natal_target_key == "nSun"
    )
    assert len(conjunction.exact_events) == 1
    assert conjunction.exact_events[0].time == pytest.approx(DAY / 2, abs=1.0)
    assert [event.event_type for event in conjunction.boundary_events] == ["orb_entry", "orb_exit"]
    assert len(conjunction.intervals) == 1
    assert conjunction.intervals[0].start_time == pytest.approx(DAY * 4 / 20, abs=1.0)
    assert conjunction.intervals[0].end_time == pytest.approx(DAY * 16 / 20, abs=1.0)
    assert not conjunction.intervals[0].active_at_start
    assert not conjunction.intervals[0].active_at_end


def test_retrograde_repeated_passes_produce_distinct_contact_intervals():
    import math

    result = enumerate_daily_contacts(
        natal_package=_natal_package(longitude=10.0),
        start=0.0,
        end=DAY,
        position_and_speed_at=lambda _body, seconds: (
            10.0 - 5.0 * math.cos(2.0 * math.pi * seconds / DAY),
            10.0 * math.pi * math.sin(2.0 * math.pi * seconds / DAY),
        ),
        profiles_by_body=_profiles(acceleration=250.0, max_speed=40.0),
        orb_by_aspect={"conjunction": 2.0, "sextile": 2.0, "square": 2.0, "trine": 2.0, "opposition": 2.0},
    )

    conjunction = next(
        contact for contact in result.contacts if contact.transit_body == "Sun" and contact.natal_target_key == "nSun"
    )
    assert len(conjunction.exact_events) == 2
    assert len(conjunction.intervals) == 2
    assert conjunction.intervals[0].end_time < conjunction.intervals[1].start_time


def test_boundary_touches_inside_a_continuing_contact_do_not_create_false_zero_intervals():
    import math

    amplitude = math.sqrt(17.0)
    angular_rate = 2.0 * math.pi / DAY

    def position(_body, seconds):
        phase = angular_rate * seconds
        longitude = 10.0 + 4.0 * math.cos(phase) + math.sin(phase)
        speed = 2.0 * math.pi * (-4.0 * math.sin(phase) + math.cos(phase))
        return longitude, speed

    result = enumerate_daily_contacts(
        natal_package=_natal_package(longitude=10.0),
        start=0.0,
        end=DAY,
        position_and_speed_at=position,
        profiles_by_body=_profiles(acceleration=250.0, max_speed=40.0),
        orb_by_aspect={"conjunction": amplitude, "sextile": 2.0, "square": 2.0, "trine": 2.0, "opposition": 2.0},
    )

    conjunction = next(
        contact for contact in result.contacts if contact.transit_body == "Sun" and contact.natal_target_key == "nSun"
    )
    assert len(conjunction.boundary_events) == 2
    assert all(event.event_type == "orb_threshold_touch" for event in conjunction.boundary_events)
    assert len(conjunction.intervals) == 1
    assert conjunction.intervals[0].active_at_start
    assert conjunction.intervals[0].active_at_end


def test_every_supported_transiting_body_requires_an_explicit_profile():
    with pytest.raises(ValueError, match="explicit search profiles required"):
        enumerate_daily_contacts(
            natal_package=_natal_package(),
            start=0.0,
            end=DAY,
            position_and_speed_at=lambda _body, _seconds: (0.0, 1.0),
            profiles_by_body={},
        )


def test_explicit_empty_orb_mapping_is_not_silently_treated_as_default():
    with pytest.raises(ValueError, match="exactly the five supported major aspects"):
        enumerate_daily_contacts(
            natal_package=_natal_package(),
            start=0.0,
            end=DAY,
            position_and_speed_at=lambda _body, _seconds: (0.0, 1.0),
            profiles_by_body=_profiles(),
            orb_by_aspect={},
        )


def test_inconclusive_body_makes_overall_enumeration_inconclusive():
    profiles = _profiles()
    profiles["Pluto"] = SearchProfile(
        max_acceleration_degrees_per_day2=1.0,
        max_step_seconds=900.0,
        root_tolerance_seconds=1.0,
        longitude_tolerance_degrees=1e-8,
        max_speed_degrees_per_day=0.5,
        max_evaluations=100_000,
    )
    result = enumerate_daily_contacts(
        natal_package=_natal_package(),
        start=0.0,
        end=DAY,
        position_and_speed_at=lambda body, seconds: (seconds / DAY, 1.0 if body == "Pluto" else 0.1),
        profiles_by_body=profiles,
    )

    assert result.coverage_status == "inconclusive"
    assert result.inconclusive_bodies == (("Pluto", "speed_envelope_exceeded"),)
    assert result.pair_count == 140
    assert result.completed_pair_count == 126


def test_repeated_enumeration_is_deterministic():
    arguments = {
        "natal_package": _natal_package(longitude=10.0),
        "start": 0.0,
        "end": DAY,
        "position_and_speed_at": lambda _body, seconds: (20.0 * seconds / DAY, 20.0),
        "profiles_by_body": _profiles(),
    }

    assert enumerate_daily_contacts(**arguments) == enumerate_daily_contacts(**arguments)

