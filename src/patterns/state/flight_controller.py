"""
GoF State Kalıbı — Context (Uçuş Kontrolcüsü) Modülü: `FlightController`.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from src.models.flight_state_models import (
    FlightCommands,
    InvalidFlightCommandError,
    StateTransitionResult,
)
from src.patterns.state.base_state import FlightPhaseState
from src.patterns.state.concrete_states import PreflightIdleState
from src.utils.logger import system_logger


class FlightController:
    """
    GoF State Kalıbı — Context (Bağlam / Uçuş Kontrolcüsü) Sınıfı.

    İHA'nın aktif uçuş fazı nesnesini (`FlightPhaseState`) barındırır ve gelen
    tüm uçuş komutlarını `if-elif-else` blokları kullanmadan doğrudan aktif
    durum nesnesine delege eder.
    """

    def __init__(self, initial_state: Optional[FlightPhaseState] = None) -> None:
        self._altitude_m: float = 0.0
        self._speed_knots: float = 0.0
        self._throttle_pct: float = 0.0
        self._engine_response: str = ""
        self._preflight_checked: bool = False
        self._completed_sim_tasks: int = 0
        self._emergency_reason: Optional[str] = None
        self._history: List[StateTransitionResult] = []

        self._state: FlightPhaseState = initial_state or PreflightIdleState()
        self._state.apply_phase_profile(self)
        system_logger.info(
            "State",
            f"FlightController başlatıldı. Başlangıç fazı: {self._state.phase_name}.",
        )

    @property
    def state(self) -> FlightPhaseState:
        """Aktif FlightPhaseState nesnesini döndürür."""
        return self._state

    @property
    def current_phase_name(self) -> str:
        """Aktif uçuş fazının teknik adını döndürür."""
        return self._state.phase_name

    @property
    def altitude_m(self) -> float:
        """Anlık simüle edilmiş irtifayı (metre) döndürür."""
        return self._altitude_m

    @property
    def speed_knots(self) -> float:
        """Anlık simüle edilmiş hava hızını (knot) döndürür."""
        return self._speed_knots

    @property
    def throttle_pct(self) -> float:
        """Anlık motor gaz/itki yüzdesini döndürür."""
        return self._throttle_pct

    @property
    def engine_response(self) -> str:
        """Aktif faza özgü motor tepki modunu döndürür."""
        return self._engine_response

    @property
    def preflight_checked(self) -> bool:
        """Uçuş öncesi yer kontrollerinin yapılıp yapılmadığını döndürür."""
        return self._preflight_checked

    @property
    def completed_sim_tasks(self) -> int:
        """Görev fazında tamamlanan temsili simülasyon adımı sayısını döndürür."""
        return self._completed_sim_tasks

    @property
    def emergency_reason(self) -> Optional[str]:
        """Aktif bir acil durum varsa nedenini döndürür."""
        return self._emergency_reason

    def update_flight_dynamics(
        self,
        altitude_m: float,
        speed_knots: float,
        throttle_pct: float,
        engine_response: str,
    ) -> None:
        """Durum sınıflarının uçuş dinamiklerini güncellemesi için kullanılan metot."""
        self._altitude_m = float(altitude_m)
        self._speed_knots = float(speed_knots)
        self._throttle_pct = float(throttle_pct)
        self._engine_response = engine_response

    def mark_preflight_checked(self, checked: bool = True) -> None:
        """Uçuş öncesi kontrol bayrağını günceller."""
        self._preflight_checked = checked

    def increment_sim_tasks(self) -> int:
        """Tamamlanan temsili görev sayacını 1 artırır ve yeni değeri döndürür."""
        self._completed_sim_tasks += 1
        return self._completed_sim_tasks

    def set_emergency_reason(self, reason: str) -> None:
        """Acil durum nedenini kaydeder."""
        self._emergency_reason = reason

    def clear_emergency_reason(self) -> None:
        """Acil durum nedenini temizler."""
        self._emergency_reason = None

    def get_allowed_commands(self) -> List[str]:
        """Aktif uçuş fazında izin verilen komutların listesini döndürür."""
        return list(self._state.allowed_commands)

    def transition_to(self, new_state: FlightPhaseState) -> None:
        """
        Uçuş kontrolcüsünü yeni bir uçuş fazına (`FlightPhaseState`) geçirir,
        fazın uçuş dinamiklerini uygular ve geçişi olay günlüğüne kaydeder.
        """
        if not isinstance(new_state, FlightPhaseState):
            raise TypeError("Yeni durum FlightPhaseState arayüzünü uygulamalıdır.")

        old_phase = self._state.phase_name
        self._state = new_state
        self._state.apply_phase_profile(self)
        system_logger.info(
            "State",
            f"Durum Geçişi: {old_phase} -> {self._state.phase_name} "
            f"(İrtifa: {self._altitude_m} m, Hız: {self._speed_knots} kts, Motor: %{self._throttle_pct}).",
        )

    def execute_command(
        self,
        command: str,
        raise_on_invalid: bool = False,
    ) -> StateTransitionResult:
        """
        Verilen komutu aktif uçuş fazı nesnesine (`self._state.handle_command`) iletir.
        Geçersiz komutları reddeder, olay günlüğüne yazar ve sonucu döndürür.
        """
        previous_phase = self._state.phase_name
        accepted, message = self._state.handle_command(self, command)

        result = StateTransitionResult(
            accepted=accepted,
            command=command,
            previous_phase=previous_phase,
            current_phase=self._state.phase_name,
            altitude_m=self._altitude_m,
            speed_knots=self._speed_knots,
            throttle_pct=self._throttle_pct,
            engine_response=self._engine_response,
            message=message,
            allowed_commands=self._state.allowed_commands,
        )
        self._history.append(result)

        if accepted:
            system_logger.info("State", f"[Komut Kabul: {command}] {message}")
        else:
            system_logger.warning("State", f"[Komut Reddedildi: {command}] {message}")
            if raise_on_invalid:
                raise InvalidFlightCommandError(message)

        return result

    def trigger_emergency(
        self,
        reason: str = "Sinyal Kaybı / Kritik Yakıt Seviyesi",
    ) -> StateTransitionResult:
        """
        Herhangi bir anda acil durum senaryosunu tetikleyerek aktif fazın
        `on_emergency` davranışını çalıştırır.
        """
        previous_phase = self._state.phase_name
        accepted, message = self._state.on_emergency(self, reason)

        result = StateTransitionResult(
            accepted=accepted,
            command=FlightCommands.TRIGGER_EMERGENCY_RTB,
            previous_phase=previous_phase,
            current_phase=self._state.phase_name,
            altitude_m=self._altitude_m,
            speed_knots=self._speed_knots,
            throttle_pct=self._throttle_pct,
            engine_response=self._engine_response,
            message=message,
            allowed_commands=self._state.allowed_commands,
        )
        self._history.append(result)
        system_logger.error("State", message)
        return result

    def capture_snapshot(self) -> Dict[str, Any]:
        """
        Uçuş kontrolcüsünün anlık durum nesnesi ve uçuş dinamiklerini kapsüllenmiş
        bir sözlük (Memento benzeri anlık görüntü) olarak döndürür.

        `Command.undo()` gibi harici istemciler bu arayüz sayesinde özel (`_`)
        alanlara doğrudan erişmeden durumu güvenle yedekleyebilir.
        """
        return {
            "state": self._state,
            "altitude_m": self._altitude_m,
            "speed_knots": self._speed_knots,
            "throttle_pct": self._throttle_pct,
            "engine_response": self._engine_response,
            "preflight_checked": self._preflight_checked,
            "completed_sim_tasks": self._completed_sim_tasks,
            "emergency_reason": self._emergency_reason,
        }

    def restore_snapshot(self, snapshot: Dict[str, Any]) -> None:
        """
        `capture_snapshot()` ile alınmış bir anlık görüntüyü kapsüllemeyi
        bozmadan uçuş kontrolcüsüne geri yükler.
        """
        state = snapshot.get("state")
        if not isinstance(state, FlightPhaseState):
            raise TypeError("Anlık görüntüdeki 'state' alanı geçerli bir FlightPhaseState olmalıdır.")

        old_phase = self._state.phase_name
        self._state = state
        self._altitude_m = float(snapshot["altitude_m"])
        self._speed_knots = float(snapshot["speed_knots"])
        self._throttle_pct = float(snapshot["throttle_pct"])
        self._engine_response = str(snapshot.get("engine_response", self._engine_response))
        self._preflight_checked = bool(snapshot.get("preflight_checked", self._preflight_checked))
        self._completed_sim_tasks = int(snapshot["completed_sim_tasks"])
        self._emergency_reason = snapshot.get("emergency_reason")
        system_logger.info(
            "State",
            f"Anlık Görüntü Geri Yüklendi: {old_phase} -> {self._state.phase_name} "
            f"(İrtifa: {self._altitude_m} m, Hız: {self._speed_knots} kts, Motor: %{self._throttle_pct}).",
        )

    def get_transition_history(self) -> List[StateTransitionResult]:
        """Gerçekleşen tüm komut ve durum geçiş geçmişinin kopyasını döndürür."""
        return list(self._history)

    def get_status_summary(self) -> Dict[str, Any]:
        """Kullanıcı arayüzü (Dashboard / Flight Controller) için anlık durum özetini döndürür."""
        return {
            "current_phase": self._state.phase_name,
            "display_title": self._state.display_title,
            "state_class": self._state.__class__.__name__,
            "altitude_m": self._altitude_m,
            "speed_knots": self._speed_knots,
            "throttle_pct": self._throttle_pct,
            "engine_response": self._engine_response,
            "allowed_commands": list(self._state.allowed_commands),
            "preflight_checked": self._preflight_checked,
            "completed_sim_tasks": self._completed_sim_tasks,
            "emergency_reason": self._emergency_reason,
            "history_count": len(self._history),
        }
