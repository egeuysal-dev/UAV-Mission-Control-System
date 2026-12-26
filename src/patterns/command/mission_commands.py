"""
GoF Command Kalıbı — Somut Görev Komutları Modülü:
`FlightPhaseCommand`, `SwitchStrategyCommand`, `ToggleTelemetryLayerCommand`,
`AdvanceRouteCommand`, `DeployThreatCommand`.
"""

from __future__ import annotations

from copy import deepcopy
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from src.models.command_models import CommandExecutionError
from src.patterns.command.base_command import MissionCommand

if TYPE_CHECKING:
    from src.simulation.mission_simulator import MissionSimulator


class FlightPhaseCommand(MissionCommand):
    """
    ConcreteCommand 1: `FlightController` (State Kalıbı) üzerinde uçuş fazı komutu
    yürütür; `undo()` çağrıldığında önceki `FlightPhaseState` ve uçuş dinamiklerini
    birebir geri yükler.
    """

    def __init__(self, simulator: MissionSimulator, flight_command: str) -> None:
        self._sim = simulator
        self._flight_command = flight_command
        self._snapshot: Optional[Dict[str, Any]] = None

    @property
    def name(self) -> str:
        return f"Uçuş Komutu: {self._flight_command}"

    @property
    def description(self) -> str:
        return f"FlightController üzerinde '{self._flight_command}' komutunu çalıştırır."

    def execute(self) -> str:
        fc = self._sim.flight_controller
        self._snapshot = fc.capture_snapshot()
        res = fc.execute_command(self._flight_command)
        if not res.accepted:
            self._snapshot = None
            raise CommandExecutionError(
                f"FlightController komutu reddetti ({fc.current_phase_name}): {res.message}"
            )
        self._sim.transmit_current_telemetry(f"CMD_{self._flight_command}")
        return f"{res.previous_phase} ➡️ {res.current_phase} ({res.message})"

    def undo(self) -> str:
        if self._snapshot is None:
            raise CommandExecutionError("Geri alınacak uçuş fazı anlık görüntüsü bulunamadı.")
        fc = self._sim.flight_controller
        prev_phase = self._snapshot["state"].phase_name
        fc.restore_snapshot(self._snapshot)
        self._sim.transmit_current_telemetry(f"UNDO_{self._flight_command}")
        return f"Uçuş fazı '{prev_phase}' durumuna geri alındı."


class SwitchStrategyCommand(MissionCommand):
    """
    ConcreteCommand 2: `NavigationSystem` (Strategy Kalıbı) algoritmasını
    değiştirir ve `undo()` ile önceki stratejiyi + rotayı geri yükler.
    """

    def __init__(self, simulator: MissionSimulator, strategy_key: str) -> None:
        self._sim = simulator
        self._strategy_key = strategy_key
        self._prev_strategy_key: Optional[str] = None

    @property
    def name(self) -> str:
        return f"Rota Stratejisi: {self._strategy_key}"

    @property
    def description(self) -> str:
        return f"NavigationSystem stratejisini '{self._strategy_key}' olarak değiştirir."

    def execute(self) -> str:
        self._prev_strategy_key = self._sim.navigation_system.strategy.strategy_name
        plan = self._sim.switch_navigation_strategy_by_name(self._strategy_key)
        return (
            f"{self._prev_strategy_key} ➡️ {plan.strategy_name} "
            f"(Mesafe: {plan.total_distance_km} km, Güvenli: {'Evet' if plan.is_safe else 'Hayır'})"
        )

    def undo(self) -> str:
        if not self._prev_strategy_key:
            raise CommandExecutionError("Geri alınacak önceki rota stratejisi bulunamadı.")
        plan = self._sim.switch_navigation_strategy_by_name(self._prev_strategy_key)
        return f"Rota stratejisi tekrar '{plan.strategy_name}' olarak geri yüklendi."


class ToggleTelemetryLayerCommand(MissionCommand):
    """
    ConcreteCommand 3: Telemetri `Decorator` zincirine çalışma zamanında bir
    katman ekler veya çıkarır; `undo()` ile önceki zinciri geri yükler.
    """

    def __init__(
        self,
        simulator: MissionSimulator,
        layer_name: str,
        enable: bool = True,
    ) -> None:
        self._sim = simulator
        self._layer_name = layer_name
        self._enable = enable
        self._prev_layers: Optional[List[str]] = None

    @property
    def name(self) -> str:
        verb = "Ekle" if self._enable else "Çıkar"
        return f"Telemetri Katmanı {verb}: {self._layer_name}"

    @property
    def description(self) -> str:
        verb = "ekler" if self._enable else "çıkarır"
        return f"Decorator zincirinden '{self._layer_name}' katmanını {verb}."

    def execute(self) -> str:
        self._prev_layers = list(self._sim.decorator_layers)
        if self._enable:
            self._sim.add_decorator_layer(self._layer_name)
        else:
            self._sim.remove_decorator_layer_by_name(self._layer_name)
        pkt = self._sim.transmit_current_telemetry("CMD_TELEMETRY_LAYER_CHANGE")
        return f"Aktif zincir güncellendi: {pkt.wrapping_expression} ({pkt.final_size_bytes}B)"

    def undo(self) -> str:
        if self._prev_layers is None:
            raise CommandExecutionError("Geri alınacak önceki telemetri zinciri bulunamadı.")
        self._sim.set_decorator_layers(list(self._prev_layers))
        pkt = self._sim.transmit_current_telemetry("UNDO_TELEMETRY_LAYER_CHANGE")
        return f"Telemetri zinciri geri yüklendi: {pkt.wrapping_expression}"


class AdvanceRouteCommand(MissionCommand):
    """
    ConcreteCommand 4: İHA'yı aktif rota boyunca belirtilen adım kadar ilerletir
    (`run_simulation_tick`); `undo()` ile konum, iz, yakıt, saat ve uçuş fazını
    eksiksiz olarak önceki ana geri sarar.
    """

    def __init__(
        self,
        simulator: MissionSimulator,
        steps: int = 1,
        auto_lifecycle: bool = True,
        step_distance_km: Optional[float] = None,
    ) -> None:
        if steps < 1:
            raise ValueError("Adım sayısı en az 1 olmalıdır.")
        self._sim = simulator
        self._steps = steps
        self._auto_lifecycle = auto_lifecycle
        self._step_distance_km = step_distance_km
        self._snapshot: Optional[Dict[str, Any]] = None

    @property
    def name(self) -> str:
        return f"Rotada İlerle ({self._steps} Adım)"

    @property
    def description(self) -> str:
        return f"İHA'yı aktif rota üzerinde {self._steps} simülasyon adımı ilerletir."

    def execute(self) -> str:
        fc = self._sim.flight_controller
        self._snapshot = {
            "tick_count": self._sim.tick_count,
            "mission_elapsed_seconds": self._sim.mission_elapsed_seconds,
            "current_fuel_kg": self._sim.current_fuel_kg,
            "heading_deg": self._sim.heading_deg,
            "uav_position": deepcopy(self._sim.uav_position),
            "route_distance_traveled_km": self._sim.route_distance_traveled_km,
            "route_progress_pct": self._sim.route_progress_pct,
            "active_waypoint_index": self._sim.active_waypoint_index,
            "flight_trail": deepcopy(self._sim.flight_trail),
            "strategy_key": self._sim.navigation_system.strategy.strategy_name,
            "fc_snapshot": fc.capture_snapshot(),
        }

        last_res: Dict[str, Any] = {}
        for _ in range(self._steps):
            last_res = self._sim.run_simulation_tick(
                auto_evade_radar_threat=True,
                auto_lifecycle=self._auto_lifecycle,
                step_distance_km=self._step_distance_km,
            )
        return (
            f"{self._steps} adım ilerletildi -> Konum: ({last_res['uav_x_km']:.1f}, "
            f"{last_res['uav_y_km']:.1f}) km (%{last_res['route_progress_pct']:.1f}), "
            f"Faz: {last_res['flight_phase']}, Yakıt: {last_res['fuel_remaining_kg']:.1f} kg"
        )

    def undo(self) -> str:
        if self._snapshot is None:
            raise CommandExecutionError("Geri sarılacak uçuş anlık görüntüsü bulunamadı.")
        snap = self._snapshot
        self._sim.tick_count = snap["tick_count"]
        self._sim.mission_elapsed_seconds = snap["mission_elapsed_seconds"]
        self._sim.current_fuel_kg = snap["current_fuel_kg"]
        self._sim.heading_deg = snap["heading_deg"]
        self._sim.uav_position = deepcopy(snap["uav_position"])
        self._sim.route_distance_traveled_km = snap["route_distance_traveled_km"]
        self._sim.route_progress_pct = snap["route_progress_pct"]
        self._sim.active_waypoint_index = snap["active_waypoint_index"]
        self._sim.flight_trail = deepcopy(snap["flight_trail"])

        self._sim.flight_controller.restore_snapshot(snap["fc_snapshot"])

        self._sim.switch_navigation_strategy_by_name(snap["strategy_key"])
        self._sim.uav_position = deepcopy(snap["uav_position"])
        self._sim.heading_deg = snap["heading_deg"]
        return (
            f"İHA konumu ({self._sim.uav_position.x_km:.1f}, {self._sim.uav_position.y_km:.1f}) km "
            f"ve yakıt {self._sim.current_fuel_kg:.1f} kg değerine geri sarıldı."
        )


class DeployThreatCommand(MissionCommand):
    """
    ConcreteCommand 5 (Command + Factory Method Entegrasyonu):
    `ThreatFactoryRegistry` üzerinden görev sahasına yeni bir `AirspaceThreat`
    (SAM Radar, EW Karıştırıcı veya Fırtına Hücresi) yerleştirir; `undo()` ile
    haritadan kaldırır ve rotayı yeniden hesaplar.
    """

    def __init__(
        self,
        simulator: MissionSimulator,
        threat_type_key: str,
        threat_id: str,
        x_km: float,
        y_km: float,
        radius_km: Optional[float] = None,
    ) -> None:
        self._sim = simulator
        self._threat_type_key = threat_type_key
        self._threat_id = threat_id
        self._x_km = x_km
        self._y_km = y_km
        self._radius_km = radius_km
        self._deployed_id: Optional[str] = None

    @property
    def name(self) -> str:
        return f"Tehdit Üret ({self._threat_type_key}): {self._threat_id}"

    @property
    def description(self) -> str:
        return (
            f"Factory Method ile ({self._x_km}, {self._y_km}) km konumuna "
            f"'{self._threat_type_key}' tehdidi yerleştirir."
        )

    def execute(self) -> str:
        threat = self._sim.deploy_factory_threat(
            threat_type_key=self._threat_type_key,
            threat_id=self._threat_id,
            x_km=self._x_km,
            y_km=self._y_km,
            radius_km=self._radius_km,
        )
        self._deployed_id = threat.threat_id
        return (
            f"{threat.display_name} haritaya eklendi "
            f"@ ({threat.center.x_km}, {threat.center.y_km}) km, R={threat.radius_km} km"
        )

    def undo(self) -> str:
        if not self._deployed_id:
            raise CommandExecutionError("Kaldırılacak tehdit kimliği bulunamadı.")
        removed = self._sim.remove_factory_threat(self._deployed_id)
        if not removed:
            raise CommandExecutionError(f"Tehdit haritada bulunamadı: {self._deployed_id}")
        return f"'{self._deployed_id}' tehdidi görev sahasından kaldırıldı ve rota güncellendi."
