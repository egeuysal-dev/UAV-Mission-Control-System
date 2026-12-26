"""
GoF Composite Kalıbı — Soyut Bileşen (Component) Modülü: `FleetComponent`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List

from src.models.fleet_models import FleetOrderRecord


class FleetComponent(ABC):
    """
    GoF Composite Kalıbı — Component (Soyut Bileşen) Sınıfı.

    Hem bireysel İHA yapraklarının (`UAVUnitLeaf`) hem de alt grupları barındıran
    filo/kol düğümlerinin (`UAVSquadronComposite`) istemci tarafından tek tip
    arayüzle yönetilmesini sağlar.
    """

    def __init__(self, node_id: str, name: str, role: str) -> None:
        clean_id = node_id.strip()
        clean_name = name.strip()
        if not clean_id or not clean_name:
            raise FleetManagementError("Filo bileşeni kimliği (node_id) ve adı boş olamaz.")
        self._node_id = clean_id
        self._name = clean_name
        self._role = role
        self._current_order: str = "HAZIR BEKLEME (STANDBY)"

    @property
    def node_id(self) -> str:
        return self._node_id

    @property
    def name(self) -> str:
        return self._name

    @property
    def role(self) -> str:
        return self._role

    @property
    def current_order(self) -> str:
        return self._current_order

    @property
    @abstractmethod
    def is_composite(self) -> bool:
        """Düğümün alt eleman barındıran bir grup (Composite) olup olmadığını döndürür."""

    @property
    @abstractmethod
    def mission_type(self) -> str:
        """Bileşenin görev profilini (`RECON`, `STRIKE` veya `MIXED`) döndürür."""

    @abstractmethod
    def get_unit_count(self) -> int:
        """Alt ağaçtaki toplam bireysel İHA sayısını döndürür."""

    @abstractmethod
    def get_total_weight_kg(self) -> float:
        """Alt ağaçtaki tüm İHA'ların toplam kalkış ağırlığını (kg) hesaplar."""

    @abstractmethod
    def get_total_fuel_kg(self) -> float:
        """Alt ağaçtaki tüm İHA'ların toplam yakıt kapasitesini (kg) hesaplar."""

    @abstractmethod
    def get_total_sensor_power_watts(self) -> float:
        """Alt ağaçtaki tüm sensörlerin toplam elektrik güç tüketimini (Watt) hesaplar."""

    @abstractmethod
    def get_average_endurance_hours(self) -> float:
        """Alt ağaçtaki İHA'ların ortalama tahmini havada kalış süresini (saat) döndürür."""

    @abstractmethod
    def issue_fleet_order(self, order_text: str) -> List[str]:
        """
        Tekil bir İHA'ya veya bir kol/filo grubunun tamamına özyinelemeli olarak
        görev emri yayınlar ve etkilenen İHA çağrı kodlarını döndürür.
        """

    def get_children(self) -> List[FleetComponent]:
        """Yaprak düğümler için boş liste, Composite düğümler için alt bileşen listesini döndürür."""
        return []

    @abstractmethod
    def to_tree_dict(self) -> Dict[str, Any]:
        """Hiyerarşik yapıyı JSON/sözlük ağacı olarak döndürür."""

    @abstractmethod
    def to_flat_rows(self, parent_id: str = "", depth: int = 0) -> List[Dict[str, Any]]:
        """Ağaç yapısını Plotly Sunburst/Treemap ve tablolar için düz satır listesine dönüştürür."""
