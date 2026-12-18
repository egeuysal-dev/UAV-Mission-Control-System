"""
GoF Command Tasarım Kalıbı (Davranışsal) — Görev Komut Kuyruğu, Makro Görevler
ve Tam Geri Al / Yinele (Undo / Redo) Mekanizması.

Katılımcı Sınıflar:
- Command (ABC): MissionCommand
- ConcreteCommand 1: FlightPhaseCommand
- ConcreteCommand 2: SwitchStrategyCommand
- ConcreteCommand 3: ToggleTelemetryLayerCommand
- ConcreteCommand 4: AdvanceRouteCommand
- ConcreteCommand 5: DeployThreatCommand (Factory Method entegrasyonu)
- CompositeCommand: MacroMissionCommand
- Invoker: MissionCommandInvoker
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from copy import deepcopy
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Sequence

from src.models.command_models import CommandExecutionError, CommandExecutionRecord
from src.utils.logger import system_logger

if TYPE_CHECKING:
    from src.simulation.mission_simulator import MissionSimulator


def _utc_now_str() -> str:
    return datetime.now(timezone.utc).strftime("%H:%M:%S")


class MissionCommand(ABC):
    """
    GoF Command Kalıbı — Command (Soyut Komut Arayüzü) Sınıfı.

    Her operatör isteğini (uçuş fazı geçişi, strateji değişimi, telemetri katmanı
    açma/kapama, rota ilerletme, dinamik tehdit ekleme) kuyruğa alınabilir,
    loglanabilir ve geri alınabilir (`undo`) bağımsız bir nesne olarak kapsüller.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Komutun kısa gösterim adı."""

    @property
    @abstractmethod
    def description(self) -> str:
        """Komutun ne yaptığını açıklayan okunabilir metin."""

    @abstractmethod
    def execute(self) -> str:
        """Komutu yürütür ve sonuç özetini döndürür."""

    @abstractmethod
    def undo(self) -> str:
        """Komutun etkisini tamamen geri alır ve özet metin döndürür."""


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
        self._snapshot = {
            "state": fc.state,
            "altitude_m": fc.altitude_m,
            "speed_knots": fc.speed_knots,
            "throttle_pct": fc.throttle_pct,
            "emergency_reason": fc.emergency_reason,
            "completed_sim_tasks": fc.completed_sim_tasks,
        }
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
        prev_state = self._snapshot["state"]
        fc.transition_to(prev_state)
        fc._altitude_m = self._snapshot["altitude_m"]
        fc._speed_knots = self._snapshot["speed_knots"]
        fc._throttle_pct = self._snapshot["throttle_pct"]
        fc._emergency_reason = self._snapshot["emergency_reason"]
        fc._completed_sim_tasks = self._snapshot["completed_sim_tasks"]
        self._sim.transmit_current_telemetry(f"UNDO_{self._flight_command}")
        return f"Uçuş fazı '{prev_state.phase_name}' durumuna geri alındı."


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
        layers = list(self._sim.decorator_layers)
        if self._enable:
            if self._layer_name not in layers:
                layers.append(self._layer_name)
        else:
            layers = [l for l in layers if l != self._layer_name]
        self._sim.decorator_layers = layers
        pkt = self._sim.transmit_current_telemetry("CMD_TELEMETRY_LAYER_CHANGE")
        return f"Aktif zincir güncellendi: {pkt.wrapping_expression} ({pkt.final_size_bytes}B)"

    def undo(self) -> str:
        if self._prev_layers is None:
            raise CommandExecutionError("Geri alınacak önceki telemetri zinciri bulunamadı.")
        self._sim.decorator_layers = list(self._prev_layers)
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
            "fc_state": fc.state,
            "fc_altitude_m": fc.altitude_m,
            "fc_speed_knots": fc.speed_knots,
            "fc_throttle_pct": fc.throttle_pct,
            "fc_emergency_reason": fc.emergency_reason,
            "fc_completed_sim_tasks": fc.completed_sim_tasks,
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

        fc = self._sim.flight_controller
        fc.transition_to(snap["fc_state"])
        fc._altitude_m = snap["fc_altitude_m"]
        fc._speed_knots = snap["fc_speed_knots"]
        fc._throttle_pct = snap["fc_throttle_pct"]
        fc._emergency_reason = snap["fc_emergency_reason"]
        fc._completed_sim_tasks = snap["fc_completed_sim_tasks"]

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


class MacroMissionCommand(MissionCommand):
    """
    Composite Command (Makro Görev Komutu):
    Birden fazla `MissionCommand` nesnesini tek bir atomik görev dizisi olarak
    sırayla yürütür. Ara adımlardan biri hata verirse o ana kadar çalışan adımları
    ters sırayla geri alır (rollback). `undo()` tüm adımları LIFO sırasıyla geri alır.
    """

    def __init__(self, macro_name: str, commands: Sequence[MissionCommand]) -> None:
        if not commands:
            raise ValueError("MacroMissionCommand en az 1 alt komut içermelidir.")
        self._macro_name = macro_name
        self._commands: List[MissionCommand] = list(commands)
        self._executed_count: int = 0

    @property
    def name(self) -> str:
        return f"📦 Makro Görev: {self._macro_name} ({len(self._commands)} adım)"

    @property
    def description(self) -> str:
        step_names = " ➡️ ".join(c.name for c in self._commands)
        return f"Bileşik makro dizi: {step_names}"

    @property
    def sub_commands(self) -> List[MissionCommand]:
        return list(self._commands)

    def execute(self) -> str:
        self._executed_count = 0
        summaries: List[str] = []
        try:
            for cmd in self._commands:
                summaries.append(cmd.execute())
                self._executed_count += 1
        except Exception as exc:
            # Atomik geri alma (Rollback)
            for idx in range(self._executed_count - 1, -1, -1):
                try:
                    self._commands[idx].undo()
                except Exception:
                    pass
            self._executed_count = 0
            raise CommandExecutionError(
                f"Makro görev '{self._macro_name}' yürütülürken hata oluştu ve önceki adımlar geri alındı: {exc}"
            ) from exc
        return f"Makro ({len(summaries)} adım) tamamlandı: " + " | ".join(summaries)

    def undo(self) -> str:
        if self._executed_count == 0:
            raise CommandExecutionError("Geri alınacak yürütülmüş makro adımı yok.")
        undone: List[str] = []
        for idx in range(self._executed_count - 1, -1, -1):
            undone.append(self._commands[idx].undo())
        self._executed_count = 0
        return f"Makro ({len(undone)} adım) ters sırayla geri alındı."


class MissionCommandInvoker:
    """
    GoF Command Kalıbı — Invoker (Komut Kuyruğu & Undo/Redo Yöneticisi).

    Komutları sıraya alır (`enqueue`), tek tek veya topluca yürütür (`execute_next`,
    `execute_all_queued`), geri alma (`undo_last`) ve yineleme (`redo_last`)
    yığınlarını yönetir ve zaman damgalı denetim kaydı (`audit_log`) tutar.
    """

    def __init__(self) -> None:
        self._pending_queue: List[MissionCommand] = []
        self._undo_stack: List[MissionCommand] = []
        self._redo_stack: List[MissionCommand] = []
        self._audit_log: List[CommandExecutionRecord] = []

    @property
    def pending_queue(self) -> List[MissionCommand]:
        return list(self._pending_queue)

    @property
    def undo_stack(self) -> List[MissionCommand]:
        return list(self._undo_stack)

    @property
    def redo_stack(self) -> List[MissionCommand]:
        return list(self._redo_stack)

    @property
    def audit_log(self) -> List[CommandExecutionRecord]:
        return list(self._audit_log)

    def enqueue(self, command: MissionCommand) -> None:
        """Yeni bir komutu bekleyen görev kuyruğunun sonuna ekler."""
        if not isinstance(command, MissionCommand):
            raise TypeError("Invoker yalnızca MissionCommand nesnelerini kabul eder.")
        self._pending_queue.append(command)
        system_logger.info("Command", f"Kuyruğa eklendi: {command.name}")

    def remove_from_queue(self, index: int) -> None:
        """Bekleyen kuyruktan belirtilen indeksteki komutu çıkarır."""
        if 0 <= index < len(self._pending_queue):
            removed = self._pending_queue.pop(index)
            system_logger.info("Command", f"Kuyruktan çıkarıldı: {removed.name}")

    def clear_queue(self) -> None:
        """Bekleyen komut kuyruğunu temizler."""
        self._pending_queue.clear()

    def execute_now(self, command: MissionCommand) -> CommandExecutionRecord:
        """Verilen komutu doğrudan yürütür, Undo yığınına ekler ve Redo yığınını temizler."""
        if not isinstance(command, MissionCommand):
            raise TypeError("Invoker yalnızca MissionCommand nesnelerini kabul eder.")
        try:
            detail = command.execute()
            self._undo_stack.append(command)
            self._redo_stack.clear()
            rec = CommandExecutionRecord(
                timestamp_utc=_utc_now_str(),
                action="EXECUTE",
                command_class=command.__class__.__name__,
                command_name=command.name,
                success=True,
                detail=detail,
            )
            self._audit_log.append(rec)
            system_logger.info("Command", f"[EXECUTE] {command.name} -> {detail}")
            return rec
        except Exception as exc:
            rec = CommandExecutionRecord(
                timestamp_utc=_utc_now_str(),
                action="EXECUTE",
                command_class=command.__class__.__name__,
                command_name=command.name,
                success=False,
                detail=str(exc),
            )
            self._audit_log.append(rec)
            system_logger.error("Command", f"[EXECUTE FAILED] {command.name}: {exc}")
            return rec

    def execute_next(self) -> Optional[CommandExecutionRecord]:
        """Bekleyen kuyruktaki sıradaki ilk komutu (FIFO) çıkarıp yürütür."""
        if not self._pending_queue:
            return None
        cmd = self._pending_queue.pop(0)
        return self.execute_now(cmd)

    def execute_all_queued(self) -> List[CommandExecutionRecord]:
        """Kuyruktaki tüm bekleyen komutları sırayla yürütür."""
        results: List[CommandExecutionRecord] = []
        while self._pending_queue:
            rec = self.execute_next()
            if rec is not None:
                results.append(rec)
                if not rec.success:
                    break
        return results

    def undo_last(self) -> CommandExecutionRecord:
        """Son yürütülen komutu (`undo_stack` tepesinden) geri alır ve `redo_stack`'e taşır."""
        if not self._undo_stack:
            raise CommandExecutionError("Geri alınabilecek yürütülmüş komut yok.")
        cmd = self._undo_stack.pop()
        detail = cmd.undo()
        self._redo_stack.append(cmd)
        rec = CommandExecutionRecord(
            timestamp_utc=_utc_now_str(),
            action="UNDO",
            command_class=cmd.__class__.__name__,
            command_name=cmd.name,
            success=True,
            detail=detail,
        )
        self._audit_log.append(rec)
        system_logger.warning("Command", f"[UNDO] {cmd.name} -> {detail}")
        return rec

    def redo_last(self) -> CommandExecutionRecord:
        """Son geri alınan komutu (`redo_stack` tepesinden) yeniden yürütür."""
        if not self._redo_stack:
            raise CommandExecutionError("Yinelenecek (Redo) komut bulunmuyor.")
        cmd = self._redo_stack.pop()
        detail = cmd.execute()
        self._undo_stack.append(cmd)
        rec = CommandExecutionRecord(
            timestamp_utc=_utc_now_str(),
            action="REDO",
            command_class=cmd.__class__.__name__,
            command_name=cmd.name,
            success=True,
            detail=detail,
        )
        self._audit_log.append(rec)
        system_logger.info("Command", f"[REDO] {cmd.name} -> {detail}")
        return rec

    def get_status_summary(self) -> Dict[str, Any]:
        """Arayüz ve nesne denetçisi için komut kuyruğu özet bilgilerini döndürür."""
        return {
            "pending_count": len(self._pending_queue),
            "undo_depth": len(self._undo_stack),
            "redo_depth": len(self._redo_stack),
            "total_audit_records": len(self._audit_log),
            "last_executed": self._undo_stack[-1].name if self._undo_stack else "Yok",
        }
