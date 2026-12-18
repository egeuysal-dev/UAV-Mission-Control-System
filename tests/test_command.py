"""
GoF Command Tasarım Kalıbı (Görev Komut Kuyruğu, Makro Komutlar ve Undo / Redo) Birim Testleri.
"""

from __future__ import annotations

import pytest

from src.models.command_models import CommandExecutionError
from src.models.flight_state_models import FlightCommands
from src.patterns.command import (
    AdvanceRouteCommand,
    DeployThreatCommand,
    FlightPhaseCommand,
    MacroMissionCommand,
    MissionCommandInvoker,
    SwitchStrategyCommand,
    ToggleTelemetryLayerCommand,
)
from src.simulation.mission_simulator import MissionSimulator


def test_command_queue_fifo_execution_undo_and_redo() -> None:
    """
    Komutların FIFO sırasıyla yürütüldüğünü, `undo_last()` ile geriye ve
    `redo_last()` ile tekrar ileriye eksiksiz alınabildiğini doğrular.
    """
    sim = MissionSimulator()
    invoker = MissionCommandInvoker()

    invoker.enqueue(FlightPhaseCommand(sim, FlightCommands.TAKE_OFF))
    invoker.enqueue(SwitchStrategyCommand(sim, "LOITERING_SEARCH"))
    invoker.enqueue(ToggleTelemetryLayerCommand(sim, "AesEncryptionDecorator", enable=False))

    assert len(invoker.pending_queue) == 3
    results = invoker.execute_all_queued()
    assert len(results) == 3
    assert all(r.success for r in results)

    assert sim.flight_controller.current_phase_name == "TAKE_OFF"
    assert sim.navigation_system.strategy.strategy_name == "LOITERING_SEARCH"
    assert "AesEncryptionDecorator" not in sim.decorator_layers

    # 3 adımı sırayla geri al (LIFO Undo)
    invoker.undo_last()
    assert "AesEncryptionDecorator" in sim.decorator_layers

    invoker.undo_last()
    assert sim.navigation_system.strategy.strategy_name == "RADAR_EVASION"

    invoker.undo_last()
    assert sim.flight_controller.current_phase_name == "PREFLIGHT_IDLE"
    assert len(invoker.redo_stack) == 3

    # Tekrar ileri al (Redo)
    invoker.redo_last()
    assert sim.flight_controller.current_phase_name == "TAKE_OFF"


def test_advance_route_and_deploy_threat_commands_undo_cleanly() -> None:
    """
    AdvanceRouteCommand ve DeployThreatCommand (Command + Factory entegrasyonu)
    komutlarının harita konumunu, yakıtı ve dinamik tehdidi geri alabildiğini doğrular.
    """
    sim = MissionSimulator()
    invoker = sim.command_invoker

    initial_x = sim.uav_position.x_km
    initial_fuel = sim.current_fuel_kg
    initial_zones = len(sim.restricted_zones)

    rec_threat = invoker.execute_now(
        DeployThreatCommand(sim, "EW_JAMMER", "EW-CMD-01", 32.0, 58.0, radius_km=12.0)
    )
    assert rec_threat.success is True
    assert len(sim.dynamic_threats) == 1
    assert len(sim.restricted_zones) == initial_zones + 1

    rec_move = invoker.execute_now(
        AdvanceRouteCommand(sim, steps=2, auto_lifecycle=True, step_distance_km=18.0)
    )
    assert rec_move.success is True
    assert sim.uav_position.x_km != initial_x
    assert sim.current_fuel_kg < initial_fuel

    # Önce hareketi geri sar
    invoker.undo_last()
    assert sim.uav_position.x_km == initial_x
    assert sim.current_fuel_kg == initial_fuel

    # Sonra tehdit eklemeyi geri al
    invoker.undo_last()
    assert len(sim.dynamic_threats) == 0
    assert len(sim.restricted_zones) == initial_zones


def test_macro_mission_command_executes_and_rolls_back_atomically() -> None:
    """
    MacroMissionCommand'in birden fazla komutu tek seferde yürütüp geri alabildiğini,
    ara adımda geçersiz komut geldiğinde ise önceki adımları atomik geri aldığını doğrular.
    """
    sim = MissionSimulator()
    invoker = MissionCommandInvoker()

    valid_macro = MacroMissionCommand(
        "Hızlı Kalkış & Kaçınma",
        [
            FlightPhaseCommand(sim, FlightCommands.TAKE_OFF),
            FlightPhaseCommand(sim, FlightCommands.CLIMB_TO_CRUISE),
            SwitchStrategyCommand(sim, "RADAR_EVASION"),
        ],
    )
    rec_ok = invoker.execute_now(valid_macro)
    assert rec_ok.success is True
    assert sim.flight_controller.current_phase_name == "CRUISE"

    # Tüm makroyu tek adımda geri al
    invoker.undo_last()
    assert sim.flight_controller.current_phase_name == "PREFLIGHT_IDLE"

    # Hatalı ara adım içeren makro: 1. adım geçerli (TAKE_OFF), 2. adım geçersiz (ENTER_MISSION_ZONE)
    failing_macro = MacroMissionCommand(
        "Hatalı Atomik Rollback Testi",
        [
            FlightPhaseCommand(sim, FlightCommands.TAKE_OFF),
            FlightPhaseCommand(sim, FlightCommands.ENTER_MISSION_ZONE),
        ],
    )
    rec_fail = invoker.execute_now(failing_macro)
    assert rec_fail.success is False
    # Atomik rollback sayesinde İHA tekrar PREFLIGHT_IDLE durumunda kalmalı
    assert sim.flight_controller.current_phase_name == "PREFLIGHT_IDLE"


def test_empty_undo_or_redo_raises_command_execution_error() -> None:
    """Boş Undo/Redo yığınlarında CommandExecutionError fırlatıldığını doğrular."""
    invoker = MissionCommandInvoker()
    with pytest.raises(CommandExecutionError):
        invoker.undo_last()
    with pytest.raises(CommandExecutionError):
        invoker.redo_last()
