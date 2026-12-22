"""
Hiyerarşik İHA filo / sürü yönetimi (Composite Kalıbı) için veri modelleri ve özel hatalar.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple


class FleetManagementError(ValueError):
    """
    Filo ağacına geçersiz bir düğüm, döngüsel (circular) referans veya yinelenen
    kimlik eklenmeye çalışıldığında fırlatılan özel istisna sınıfı.
    """


@dataclass(frozen=True)
class FleetOrderRecord:
    """Tekil bir İHA'ya veya bir filo/kol grubuna yayınlanan emrin kayıt nesnesi."""

    timestamp_utc: str
    target_node_id: str
    target_node_name: str
    order_text: str
    affected_units: Tuple[str, ...]
