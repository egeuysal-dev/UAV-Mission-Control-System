"""
GoF State Kalıbı — Somut Uçuş Fazı Durumları Modülü:
`PreflightIdleState`, `TakeOffState`, `CruiseState`, `CombatState`, `EmergencyReturnState`.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Tuple

from src.models.flight_state_models import FlightCommands
from src.patterns.state.base_state import FlightPhaseState

if TYPE_CHECKING:
    from src.patterns.state.flight_controller import FlightController


class PreflightIdleState(FlightPhaseState):
    """
    GoF State Kalıbı — ConcreteState 1 (Yerde Bekleme ve Uçuş Öncesi Hazırlık).

    İHA pist başında yerde beklemededir. İrtifa 0 m, hız 0 knot, motor rölantidedir.
    Yalnızca motor kontrolü ve kalkış (`TAKE_OFF`) komutlarını kabul eder;
    seyir veya görev komutlarını reddeder.
    """

    @property
    def phase_name(self) -> str:
        return "PREFLIGHT_IDLE"

    @property
    def display_title(self) -> str:
        return "Yerde Bekleme (Preflight Idle)"

    @property
    def allowed_commands(self) -> Tuple[str, ...]:
        return (
            FlightCommands.START_ENGINE_CHECKS,
            FlightCommands.TAKE_OFF,
        )

    def apply_phase_profile(self, controller: FlightController) -> None:
        controller.update_flight_dynamics(
            altitude_m=0.0,
            speed_knots=0.0,
            throttle_pct=12.0,
            engine_response="Rölanti / Yer Bekleme Modu (Düşük Devir)",
        )

    def handle_command(
        self,
        controller: FlightController,
        command: str,
    ) -> Tuple[bool, str]:
        if command == FlightCommands.START_ENGINE_CHECKS:
            controller.mark_preflight_checked(True)
            controller.update_flight_dynamics(
                altitude_m=0.0,
                speed_knots=0.0,
                throttle_pct=28.0,
                engine_response="Uçuş Öncesi Motor & Aviyonik Testi Tamamlandı",
            )
            return (
                True,
                "Motor, aviyonik ve kontrol yüzeyi testleri başarıyla tamamlandı; kalkışa hazır.",
            )

        if command == FlightCommands.TAKE_OFF:
            controller.transition_to(TakeOffState())
            return (
                True,
                "Kalkış komutu onaylandı. Tam güç verildi, TakeOffState fazına geçildi.",
            )

        return self._reject_command(
            command,
            "İHA henüz yerde bekleme fazında; önce kalkış (TAKE_OFF) yapılmalıdır.",
        )

    def on_emergency(
        self,
        controller: FlightController,
        reason: str,
    ) -> Tuple[bool, str]:
        """Yerdeyken acil durum tetiklenirse motorlar güvenli şekilde durdurulur, uçuş başlatılmaz."""
        controller.set_emergency_reason(reason)
        controller.update_flight_dynamics(
            altitude_m=0.0,
            speed_knots=0.0,
            throttle_pct=0.0,
            engine_response="Yerde Güvenli Kesme (Emergency Cutoff)",
        )
        return (
            True,
            f"İHA zaten yerde ({self.phase_name}); '{reason}' nedeniyle motorlar güvenli kesildi.",
        )


class TakeOffState(FlightPhaseState):
    """
    GoF State Kalıbı — ConcreteState 2 (Kalkış ve İlk Tırmanış Fazı).

    İHA maksimum motor itkisiyle (%95) pistten ayrılmış ve ilk tırmanış irtifasındadır.
    Yalnızca seyir irtifasına geçiş (`CLIMB_TO_CRUISE`) veya acil eve dönüş
    (`TRIGGER_EMERGENCY_RTB`) komutlarını kabul eder; görev icra komutlarını reddeder.
    """

    @property
    def phase_name(self) -> str:
        return "TAKE_OFF"

    @property
    def display_title(self) -> str:
        return "Kalkış ve Tırmanış (Take-Off)"

    @property
    def allowed_commands(self) -> Tuple[str, ...]:
        return (
            FlightCommands.CLIMB_TO_CRUISE,
            FlightCommands.TRIGGER_EMERGENCY_RTB,
        )

    def apply_phase_profile(self, controller: FlightController) -> None:
        controller.update_flight_dynamics(
            altitude_m=600.0,
            speed_knots=95.0,
            throttle_pct=95.0,
            engine_response="Maksimum Kalkış İtkisi (Yüksek Tırmanış Oranı)",
        )

    def handle_command(
        self,
        controller: FlightController,
        command: str,
    ) -> Tuple[bool, str]:
        if command == FlightCommands.CLIMB_TO_CRUISE:
            controller.transition_to(CruiseState())
            return (
                True,
                "Hedef irtifaya ulaşıldı; ekonomik seyir (CruiseState) fazına geçildi.",
            )

        if command == FlightCommands.TRIGGER_EMERGENCY_RTB:
            return self.on_emergency(controller, "Kalkış esnasında manuel acil dönüş komutu")

        return self._reject_command(
            command,
            "Kalkış tırmanışı tamamlanmadan bu komut çalıştırılamaz.",
        )


class CruiseState(FlightPhaseState):
    """
    GoF State Kalıbı — ConcreteState 3 (Normal Seyir Fazı).

    İHA operasyonel seyir irtifasında (6000 m) ve ekonomik motor devrindedir (%65).
    Rota koruma (`MAINTAIN_VECTOR`), görev bölgesine giriş (`ENTER_MISSION_ZONE`),
    normal iniş (`LAND_AND_PARKING`) veya acil dönüş (`TRIGGER_EMERGENCY_RTB`)
    komutlarını kabul eder.
    """

    @property
    def phase_name(self) -> str:
        return "CRUISE"

    @property
    def display_title(self) -> str:
        return "Operasyonel Seyir (Cruise)"

    @property
    def allowed_commands(self) -> Tuple[str, ...]:
        return (
            FlightCommands.MAINTAIN_VECTOR,
            FlightCommands.ENTER_MISSION_ZONE,
            FlightCommands.LAND_AND_PARKING,
            FlightCommands.TRIGGER_EMERGENCY_RTB,
        )

    def apply_phase_profile(self, controller: FlightController) -> None:
        controller.update_flight_dynamics(
            altitude_m=6000.0,
            speed_knots=140.0,
            throttle_pct=65.0,
            engine_response="Ekonomik Seyir Rejimi (Otopilot İrtifa Tutma Aktif)",
        )

    def handle_command(
        self,
        controller: FlightController,
        command: str,
    ) -> Tuple[bool, str]:
        if command == FlightCommands.MAINTAIN_VECTOR:
            controller.update_flight_dynamics(
                altitude_m=6000.0,
                speed_knots=142.0,
                throttle_pct=64.0,
                engine_response="Seyir Vektörü ve İrtifa Sabitlendi",
            )
            return (True, "Seyir irtifası (6000 m) ve rota vektörü stabil şekilde korunuyor.")

        if command == FlightCommands.ENTER_MISSION_ZONE:
            controller.transition_to(CombatState())
            return (
                True,
                "Görev bölgesine giriş yapıldı; temsili görev fazına (CombatState) geçildi.",
            )

        if command == FlightCommands.LAND_AND_PARKING:
            controller.transition_to(PreflightIdleState())
            return (
                True,
                "Alçalma ve iniş prosedürü tamamlandı; PreflightIdleState fazına dönüldü.",
            )

        if command == FlightCommands.TRIGGER_EMERGENCY_RTB:
            return self.on_emergency(controller, "Seyir esnasında acil eve dönüş komutu")

        return self._reject_command(
            command,
            "Seyir fazında doğrudan görev simülasyonu veya kalkış komutu çalıştırılamaz.",
        )


class CombatState(FlightPhaseState):
    """
    GoF State Kalıbı — ConcreteState 4 (Temsili Görev / Operasyon Fazı).

    Not: Bu sınıf yalnızca eğitim ve durum deseni simülasyonu amaçlı temsili bir
    görev fazıdır. Gerçek silah ateşleme veya fiziksel hedefleme işlemi içermez.

    Bu fazda İHA görev irtifasına (4200 m) iner ve yüksek manevra motor tepkisine (%85)
    geçer. Temsili görev adımı (`EXECUTE_SIM_TASK`), görev bölgesinden çıkış
    (`EXIT_MISSION_ZONE`) veya acil dönüş (`TRIGGER_EMERGENCY_RTB`) komutlarını kabul eder.
    """

    @property
    def phase_name(self) -> str:
        return "COMBAT"

    @property
    def display_title(self) -> str:
        return "Temsili Görev Fazı (Combat Sim)"

    @property
    def allowed_commands(self) -> Tuple[str, ...]:
        return (
            FlightCommands.EXECUTE_SIM_TASK,
            FlightCommands.EXIT_MISSION_ZONE,
            FlightCommands.TRIGGER_EMERGENCY_RTB,
        )

    def apply_phase_profile(self, controller: FlightController) -> None:
        controller.update_flight_dynamics(
            altitude_m=4200.0,
            speed_knots=165.0,
            throttle_pct=85.0,
            engine_response="Yüksek Manevra ve Görev Tepki Rejimi (Sensör/Pod Aktif)",
        )

    def handle_command(
        self,
        controller: FlightController,
        command: str,
    ) -> Tuple[bool, str]:
        if command == FlightCommands.EXECUTE_SIM_TASK:
            task_count = controller.increment_sim_tasks()
            return (
                True,
                f"Temsili görev simülasyon adımı #{task_count} (sentetik veri kaydı) başarıyla yürütüldü.",
            )

        if command == FlightCommands.EXIT_MISSION_ZONE:
            controller.transition_to(CruiseState())
            return (
                True,
                "Görev bölgesi terk edildi; standart seyir fazına (CruiseState) dönüldü.",
            )

        if command == FlightCommands.TRIGGER_EMERGENCY_RTB:
            return self.on_emergency(controller, "Görev fazında acil eve dönüş komutu")

        return self._reject_command(
            command,
            "Aktif görev fazındayken doğrudan iniş veya kalkış yapılamaz; önce EXIT_MISSION_ZONE ile seyir fazına çıkılmalıdır.",
        )


class EmergencyReturnState(FlightPhaseState):
    """
    GoF State Kalıbı — ConcreteState 5 (Failsafe / Acil Eve Dönüş Fazı).

    Sinyal kesilmesi, kritik yakıt seviyesi veya sistem arızası durumunda devreye girer.
    Güvenli dönüş irtifası (3500 m) ve korumalı motor rejimi (%75) uygulanır.
    Görevle ilgili tüm komutlar kilitlenir; yalnızca güvenli iniş (`LAND_AND_PARKING`)
    komutuna izin verilir.
    """

    def __init__(self, reason: str = "Failsafe Tetiklendi") -> None:
        self._reason = reason

    @property
    def reason(self) -> str:
        """Acil eve dönüş durumuna geçiş nedenini döndürür."""
        return self._reason

    @property
    def phase_name(self) -> str:
        return "EMERGENCY_RETURN"

    @property
    def display_title(self) -> str:
        return "Acil Eve Dönüş (Emergency RTB / Failsafe)"

    @property
    def allowed_commands(self) -> Tuple[str, ...]:
        return (FlightCommands.LAND_AND_PARKING,)

    def apply_phase_profile(self, controller: FlightController) -> None:
        controller.update_flight_dynamics(
            altitude_m=3500.0,
            speed_knots=125.0,
            throttle_pct=75.0,
            engine_response=f"Failsafe Güvenli Koridor İtkisi (Neden: {self._reason})",
        )

    def handle_command(
        self,
        controller: FlightController,
        command: str,
    ) -> Tuple[bool, str]:
        if command == FlightCommands.LAND_AND_PARKING:
            controller.clear_emergency_reason()
            controller.transition_to(PreflightIdleState())
            return (
                True,
                "Acil eve dönüş inişi başarıyla tamamlandı; İHA güvenli şekilde PreflightIdleState fazına alındı.",
            )

        return self._reject_command(
            command,
            f"Acil durum modu aktif ('{self._reason}'); güvenlik gereği yalnızca LAND_AND_PARKING komutuna izin verilir.",
        )
