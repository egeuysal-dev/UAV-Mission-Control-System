"""
GoF Iterator Tasarım Kalıbı (Filo DFS/BFS, Filtreli, Rota ve Öncelikli Tehdit Gezgini) Birim Testleri.
"""

from __future__ import annotations

import pytest

from src.models.navigation_models import DEFAULT_RESTRICTED_ZONES, Point2D
from src.patterns.composite import UAVUnitLeaf, build_default_uav_fleet
from src.patterns.factory import EwJammerFactory, SamRadarFactory, WeatherHazardFactory
from src.patterns.iterator import (
    FleetCollection,
    RouteWaypointCollection,
    ThreatCollection,
)
from src.patterns.strategy import NavigationSystem, RadarEvasionStrategy


def test_fleet_dfs_and_bfs_iterators_produce_distinct_traversal_orders() -> None:
    """
    Composite filo ağacı üzerinde DFS ve BFS gezginlerinin iç ağaç yapısını
    gizleyerek beklenen farklı ziyaret sıralarını ürettiğini doğrular.
    """
    fleet = build_default_uav_fleet()
    collection = FleetCollection(fleet)

    dfs_ids = [node.node_id for node in collection.create_iterator("DFS")]
    bfs_ids = [node.node_id for node in collection.create_iterator("BFS")]

    assert dfs_ids == [
        "WING-01",
        "SQN-101",
        "UAV-R1",
        "UAV-R2",
        "SQN-102",
        "UAV-S1",
        "UAV-S2",
    ]
    assert bfs_ids == [
        "WING-01",
        "SQN-101",
        "SQN-102",
        "UAV-R1",
        "UAV-R2",
        "UAV-S1",
        "UAV-S2",
    ]
    assert dfs_ids != bfs_ids


def test_fleet_mission_type_filter_iterator_yields_matching_leaves_only() -> None:
    """Filtreli gezginin yalnızca RECON veya STRIKE yaprak İHA birimlerini döndürdüğünü doğrular."""
    fleet = build_default_uav_fleet()
    collection = FleetCollection(fleet)

    recon_units = list(collection.create_iterator("RECON_ONLY"))
    strike_units = list(collection.create_iterator("STRIKE_ONLY"))
    all_leaves = list(collection.create_iterator("LEAVES_ONLY"))

    assert [u.node_id for u in recon_units] == ["UAV-R1", "UAV-R2"]
    assert [u.node_id for u in strike_units] == ["UAV-S1", "UAV-S2"]
    assert len(all_leaves) == 4
    assert all(isinstance(u, UAVUnitLeaf) for u in all_leaves)


def test_iterator_cursor_has_next_reset_and_stop_iteration() -> None:
    """has_next(), next_item(), peek_current(), reset() ve StopIteration sözleşmesini doğrular."""
    fleet = build_default_uav_fleet()
    it = FleetCollection(fleet).create_iterator("RECON_ONLY")

    assert it.total_items == 2
    assert it.has_next() is True
    assert it.peek_current() is None

    first = it.next_item()
    assert first.node_id == "UAV-R1"
    assert it.peek_current() is first
    assert it.current_index == 1

    second = it.next_item()
    assert second.node_id == "UAV-R2"
    assert it.has_next() is False

    with pytest.raises(StopIteration):
        it.next_item()

    it.reset()
    assert it.current_index == 0
    assert it.has_next() is True
    assert it.next_item().node_id == "UAV-R1"


def test_route_waypoint_forward_and_reverse_rtb_iterators() -> None:
    """Rota waypoint koleksiyonunun ileri (Kalkış->Hedef) ve tersine (RTB) gezintisini doğrular."""
    nav = NavigationSystem(RadarEvasionStrategy())
    plan = nav.calculate_route(
        Point2D(10.0, 10.0, "Start"),
        Point2D(85.0, 80.0, "Target"),
        DEFAULT_RESTRICTED_ZONES,
    )
    wp_collection = RouteWaypointCollection(plan)

    forward_pts = list(wp_collection.create_iterator("FORWARD"))
    reverse_pts = list(wp_collection.create_iterator("REVERSE_RTB"))

    assert len(forward_pts) == len(plan.waypoints)
    assert forward_pts[0] == reverse_pts[-1]
    assert forward_pts[-1] == reverse_pts[0]


def test_priority_and_nearest_threat_iterators() -> None:
    """Tehdit gezgininin KRİTİK->YÜKSEK->ORTA ve en yakın mesafe sıralamasını doğrular."""
    wx = WeatherHazardFactory().deploy_threat("WX-1", 15.0, 15.0, 10.0)   # ORTA, çok yakın
    ew = EwJammerFactory().deploy_threat("EW-1", 40.0, 40.0, 12.0)        # YÜKSEK, orta mesafe
    sam = SamRadarFactory().deploy_threat("SAM-1", 80.0, 80.0, 12.0)      # KRİTİK, uzak

    uav_pos = Point2D(10.0, 10.0, "İHA")
    collection = ThreatCollection([wx, ew, sam], uav_position=uav_pos)

    by_severity = [t.threat_id for t in collection.create_iterator("PRIORITY_SEVERITY")]
    by_distance = [t.threat_id for t in collection.create_iterator("NEAREST_FIRST")]

    assert by_severity == ["SAM-1", "EW-1", "WX-1"]
    assert by_distance == ["WX-1", "EW-1", "SAM-1"]


def test_invalid_iterator_modes_raise_value_error() -> None:
    """Desteklenmeyen gezinti modu istendiğinde ValueError fırlatıldığını doğrular."""
    fleet_col = FleetCollection(build_default_uav_fleet())
    with pytest.raises(ValueError):
        fleet_col.create_iterator("UNKNOWN_MODE")

    threat_col = ThreatCollection([])
    with pytest.raises(ValueError):
        threat_col.create_iterator("BAD_SORT")
