"""
Görev komut kuyruğu ve Geri Al / Yinele (Command Kalıbı) için veri modelleri ve özel hatalar.
"""

from __future__ import annotations

from dataclasses import dataclass


class CommandExecutionError(RuntimeError):
    """
    Bir görev komutu yürütülürken veya geri alınırken (undo/redo) geçersiz durum
    veya kural ihlali oluştuğunda fırlatılan özel istisna sınıfı.
    """


@dataclass(frozen=True)
class CommandExecutionRecord:
    """Yürütülen, geri alınan veya yinelenen her komutun denetim (audit) kaydı."""

    timestamp_utc: str
    action: str  # "EXECUTE", "UNDO", "REDO"
    command_class: str
    command_name: str
    success: bool
    detail: str
