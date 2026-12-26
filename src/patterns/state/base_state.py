"""
GoF State Kalıbı — Soyut Durum Arayüzü Modülü: `FlightPhaseState`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Tuple

if TYPE_CHECKING:
    from src.patterns.state.flight_controller import FlightController


class FlightPhaseState(ABC):
    """
    GoF State Kalıbı — State (Soyut Durum Arayüzü) Sınıfı.

    Her uçuş fazının kendi irtifa/motor profilini, izin verilen komutlarını
    ve durum geçiş kurallarını kapsüllemesini sağlar.
    """

    @property
    @abstractmethod
    def phase_name(self) -> str:
        """Durumun benzersiz teknik adını döndürür."""

    @property
    @abstractmethod
    def display_title(self) -> str:
        """Arayüzde gösterilecek okunabilir uçuş fazı başlığını döndürür."""

    @property
    @abstractmethod
    def allowed_commands(self) -> Tuple[str, ...]:
        """Bu uçuş fazında kabul edilen geçerli komutların listesini döndürür."""

    @abstractmethod
    def apply_phase_profile(self, controller: FlightController) -> None:
        """
        Bu faza geçildiğinde FlightController üzerindeki irtifa, hız ve motor
        tepki parametrelerini fazın karakteristik profiline göre günceller.
        """

    @abstractmethod
    def handle_command(
        self,
        controller: FlightController,
        command: str,
    ) -> Tuple[bool, str]:
        """
        Komutu mevcut uçuş fazı kurallarına göre işler.

        Returns:
            (accepted, message): Komutun kabul edilip edilmediği ve açıklama metni.
        """

    def on_emergency(
        self,
        controller: FlightController,
        reason: str,
    ) -> Tuple[bool, str]:
        """
        Acil durum (sinyal kaybı, kritik yakıt, sensör arızası) tetiklendiğinde
        İHA'yı simüle edilmiş eve dönüş durumuna (`EmergencyReturnState`) geçirir.
        """
        from src.patterns.state.concrete_states import EmergencyReturnState

        controller.set_emergency_reason(reason)
        controller.transition_to(EmergencyReturnState(reason=reason))
        return (
            True,
            f"ACİL DURUM PROTOKOLÜ (FAILSAFE): '{reason}' nedeniyle "
            f"EmergencyReturnState (Acil Eve Dönüş) fazına geçildi.",
        )

    def _reject_command(self, command: str, reason: str) -> Tuple[bool, str]:
        """Geçersiz bir komutu standart açıklama formatıyla reddeder."""
        return (
            False,
            f"[{self.phase_name}] '{command}' komutu reddedildi: {reason} "
            f"(İzin verilen komutlar: {list(self.allowed_commands)})",
        )
