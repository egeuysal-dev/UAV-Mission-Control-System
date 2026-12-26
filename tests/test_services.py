"""
Uygulama Servis Katmanı (`src/services`) Birim Testleri.
"""

from __future__ import annotations

import pytest

from src.services import (
    MissionReportService,
    MissionScenarioService,
    UAVPerformanceService,
)
from src.simulation.mission_simulator import MissionSimulator


def test_uav_performance_service_computes_flight_envelope_and_radar_scores() -> None:
    """UAVPerformanceService'in uçuş zarfı ve 5 eksenli radar puanlarını ürettiğini doğrular."""
    sim = MissionSimulator()
    perf = UAVPerformanceService.evaluate(sim.active_platform)

    assert perf["endurance_hours"] > 0
    assert perf["cruise_speed_kts"] > 0
    assert perf["combat_radius_km"] > 0
    assert len(perf["radar_scores"]) == 5


def test_mission_scenario_service_executes_all_scenarios_and_rejects_unknown() -> None:
    """MissionScenarioService'in tanımlı 3 senaryoyu yürüttüğünü ve geçersiz anahtarı reddettiğini doğrular."""
    sim = MissionSimulator()

    for key in MissionScenarioService.AVAILABLE_SCENARIOS:
        res = MissionScenarioService.run_scenario(sim, key)
        assert res["scenario_key"] == key
        assert res["uav_model"]

    with pytest.raises(ValueError):
        MissionScenarioService.run_scenario(sim, "INVALID_SCENARIO")


def test_mission_report_service_exports_full_aar_and_csv() -> None:
    """MissionReportService'in 9 kalıp özetini içeren AAR sözlüğü ve CSV günlüğü ürettiğini doğrular."""
    sim = MissionSimulator()
    report = MissionReportService.build_after_action_report(sim)

    assert "builder_platform" in report
    assert "factory_dynamic_threats" in report
    assert "command_invoker_summary" in report
    assert "composite_fleet_tree" in report

    csv_str = MissionReportService.export_events_csv()
    assert csv_str.startswith("Timestamp_UTC,Level,Module,Message")
