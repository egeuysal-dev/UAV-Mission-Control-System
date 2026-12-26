"""
GoF Command Kalıbı — Soyut Komut Arayüzü ve Bileşik Makro Komut Modülü:
`MissionCommand`, `MacroMissionCommand`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Sequence

from src.models.command_models import CommandExecutionError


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
