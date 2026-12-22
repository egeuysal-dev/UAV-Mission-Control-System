"""
GoF Composite Tasarım Kalıbı (Yapısal) — Hiyerarşik İHA Filo ve Sürü Yönetimi.

Katılımcı Sınıflar:
- Component (ABC): FleetComponent
- Leaf: UAVUnitLeaf (Bireysel UAVPlatform sarmalayıcısı)
- Composite: UAVSquadronComposite (Alt kolları ve İHA'ları özyinelemeli yöneten birlik)
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from src.models.fleet_models import FleetManagementError, FleetOrderRecord
from src.patterns.builder import (
    MissionPrepDirector,
    ReconUAVBuilder,
    StrikeUAVBuilder,
    UAVPlatform,
)
from src.utils.logger import system_logger


def _utc_now_str() -> str:
    return datetime.now(timezone.utc).strftime("%H:%M:%S")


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


class UAVUnitLeaf(FleetComponent):
    """
    GoF Composite Kalıbı — Leaf (Yaprak / Tekil İHA Birimi) Sınıfı.

    `Builder` kalıbıyla doğrulanarak inşa edilmiş tek bir `UAVPlatform` nesnesini
    filo ağacının en alt birimi olarak sarmalar.
    """

    def __init__(
        self,
        node_id: str,
        callsign: str,
        platform: UAVPlatform,
    ) -> None:
        if not isinstance(platform, UAVPlatform):
            raise TypeError("UAVUnitLeaf yalnızca UAVPlatform nesnesi sarmalayabilir.")
        super().__init__(node_id=node_id, name=callsign, role=f"{platform.mission_type} İHA")
        self._platform = platform

    @property
    def platform(self) -> UAVPlatform:
        """Sarmalanan `UAVPlatform` nesnesini döndürür."""
        return self._platform

    @property
    def is_composite(self) -> bool:
        return False

    @property
    def mission_type(self) -> str:
        return self._platform.mission_type or "UNKNOWN"

    def get_unit_count(self) -> int:
        return 1

    def get_total_weight_kg(self) -> float:
        return round(self._platform.total_weight_kg, 1)

    def get_total_fuel_kg(self) -> float:
        return round(self._platform.fuel_weight_kg, 1)

    def get_total_sensor_power_watts(self) -> float:
        return round(sum(s.power_watts for s in self._platform.sensors), 1)

    def get_average_endurance_hours(self) -> float:
        return round(self._platform.estimated_endurance_hours, 1)

    def issue_fleet_order(self, order_text: str) -> List[str]:
        clean_order = order_text.strip()
        if not clean_order:
            raise FleetManagementError("Görev emri metni boş olamaz.")
        self._current_order = clean_order
        system_logger.info(
            "Composite",
            f"[UAVUnitLeaf] {self.node_id} ({self.name}) emri aldı: '{clean_order}'.",
        )
        return [f"{self.node_id} ({self.name})"]

    def to_tree_dict(self) -> Dict[str, Any]:
        return {
            "node_id": self.node_id,
            "name": self.name,
            "type": "LEAF",
            "class_name": self.__class__.__name__,
            "model_name": self._platform.model_name,
            "mission_type": self.mission_type,
            "weight_kg": self.get_total_weight_kg(),
            "fuel_kg": self.get_total_fuel_kg(),
            "sensor_power_w": self.get_total_sensor_power_watts(),
            "endurance_hr": self.get_average_endurance_hours(),
            "current_order": self.current_order,
        }

    def to_flat_rows(self, parent_id: str = "", depth: int = 0) -> List[Dict[str, Any]]:
        return [
            {
                "node_id": self.node_id,
                "parent_id": parent_id,
                "name": self.name,
                "label": f"🛸 {self.name} ({self._platform.model_name})",
                "depth": depth,
                "node_type": "UAVUnitLeaf",
                "mission_type": self.mission_type,
                "unit_count": 1,
                "weight_kg": self.get_total_weight_kg(),
                "fuel_kg": self.get_total_fuel_kg(),
                "sensor_power_w": self.get_total_sensor_power_watts(),
                "endurance_hr": self.get_average_endurance_hours(),
                "current_order": self.current_order,
            }
        ]


class UAVSquadronComposite(FleetComponent):
    """
    GoF Composite Kalıbı — Composite (Filo / Kol / Sürü Grubu) Sınıfı.

    İçerisinde hem bireysel `UAVUnitLeaf` birimlerini hem de daha alt seviyedeki
    `UAVSquadronComposite` kollarını barındırır; tüm metrikleri ve emirleri
    özyinelemeli (recursive) olarak alt bileşenlere yayar.
    """

    def __init__(self, node_id: str, name: str, role: str = "Hava Görev Grubu") -> None:
        super().__init__(node_id=node_id, name=name, role=role)
        self._children: List[FleetComponent] = []
        self._order_history: List[FleetOrderRecord] = []

    @property
    def is_composite(self) -> bool:
        return True

    @property
    def order_history(self) -> List[FleetOrderRecord]:
        return list(self._order_history)

    @property
    def mission_type(self) -> str:
        if not self._children:
            return "EMPTY"
        child_types = {c.mission_type for c in self._children if c.mission_type != "EMPTY"}
        if not child_types:
            return "EMPTY"
        if len(child_types) == 1:
            return next(iter(child_types))
        return "MIXED"

    def get_children(self) -> List[FleetComponent]:
        return list(self._children)

    def _contains_in_subtree(self, target_id: str) -> bool:
        """Belirtilen kimliğin bu düğümde veya herhangi bir alt düğümünde olup olmadığını denetler."""
        if self.node_id == target_id:
            return True
        for child in self._children:
            if child.node_id == target_id:
                return True
            if isinstance(child, UAVSquadronComposite) and child._contains_in_subtree(target_id):
                return True
        return False

    def add(self, component: FleetComponent) -> None:
        """Gruba yeni bir İHA yaprağı veya alt kol ekler (döngüsel ve yinelenen ID korumalı)."""
        if not isinstance(component, FleetComponent):
            raise TypeError("Yalnızca FleetComponent nesneleri filo ağacına eklenebilir.")
        if component is self or component.node_id == self.node_id:
            raise FleetManagementError(
                f"Döngüsel hiyerarşi hatası: '{self.node_id}' kendi içine eklenemez."
            )
        if isinstance(component, UAVSquadronComposite) and component._contains_in_subtree(
            self.node_id
        ):
            raise FleetManagementError(
                f"Döngüsel hiyerarşi hatası: '{component.node_id}' zaten '{self.node_id}' düğümünün üst grubu."
            )
        if self._contains_in_subtree(component.node_id):
            raise FleetManagementError(
                f"Yinelenen düğüm kimliği: '{component.node_id}' bu filo ağacında zaten mevcut."
            )
        self._children.append(component)
        system_logger.info(
            "Composite",
            f"[{self.node_id}] Alt bileşen eklendi: {component.node_id} ({component.__class__.__name__}).",
        )

    def remove(self, target_node_id: str) -> bool:
        """Belirtilen kimliğe sahip alt bileşeni özyinelemeli olarak arayıp çıkarır."""
        for idx, child in enumerate(self._children):
            if child.node_id == target_node_id:
                self._children.pop(idx)
                system_logger.info(
                    "Composite",
                    f"[{self.node_id}] Alt bileşen çıkarıldı: {target_node_id}.",
                )
                return True
            if isinstance(child, UAVSquadronComposite) and child.remove(target_node_id):
                return True
        return False

    def find_by_id(self, target_node_id: str) -> Optional[FleetComponent]:
        """Kimliğe göre ağaçta özyinelemeli olarak ilgili `FleetComponent` düğümünü bulur."""
        if self.node_id == target_node_id:
            return self
        for child in self._children:
            if child.node_id == target_node_id:
                return child
            if isinstance(child, UAVSquadronComposite):
                found = child.find_by_id(target_node_id)
                if found is not None:
                    return found
        return None

    def get_unit_count(self) -> int:
        return sum(child.get_unit_count() for child in self._children)

    def get_total_weight_kg(self) -> float:
        return round(sum(child.get_total_weight_kg() for child in self._children), 1)

    def get_total_fuel_kg(self) -> float:
        return round(sum(child.get_total_fuel_kg() for child in self._children), 1)

    def get_total_sensor_power_watts(self) -> float:
        return round(sum(child.get_total_sensor_power_watts() for child in self._children), 1)

    def get_average_endurance_hours(self) -> float:
        total_units = self.get_unit_count()
        if total_units == 0:
            return 0.0
        weighted_sum = sum(
            child.get_average_endurance_hours() * child.get_unit_count()
            for child in self._children
        )
        return round(weighted_sum / total_units, 1)

    def issue_fleet_order(self, order_text: str) -> List[str]:
        clean_order = order_text.strip()
        if not clean_order:
            raise FleetManagementError("Görev emri metni boş olamaz.")
        self._current_order = clean_order
        affected: List[str] = []
        for child in self._children:
            affected.extend(child.issue_fleet_order(clean_order))

        record = FleetOrderRecord(
            timestamp_utc=_utc_now_str(),
            target_node_id=self.node_id,
            target_node_name=self.name,
            order_text=clean_order,
            affected_units=tuple(affected),
        )
        self._order_history.append(record)
        system_logger.info(
            "Composite",
            f"[UAVSquadronComposite] '{self.name}' grubuna emir yayınlandı: "
            f"'{clean_order}' ({len(affected)} İHA etkilendi).",
        )
        return affected

    def to_tree_dict(self) -> Dict[str, Any]:
        return {
            "node_id": self.node_id,
            "name": self.name,
            "type": "COMPOSITE",
            "class_name": self.__class__.__name__,
            "role": self.role,
            "mission_type": self.mission_type,
            "unit_count": self.get_unit_count(),
            "total_weight_kg": self.get_total_weight_kg(),
            "total_fuel_kg": self.get_total_fuel_kg(),
            "total_sensor_power_w": self.get_total_sensor_power_watts(),
            "avg_endurance_hr": self.get_average_endurance_hours(),
            "current_order": self.current_order,
            "children": [child.to_tree_dict() for child in self._children],
        }

    def to_flat_rows(self, parent_id: str = "", depth: int = 0) -> List[Dict[str, Any]]:
        rows: List[Dict[str, Any]] = [
            {
                "node_id": self.node_id,
                "parent_id": parent_id,
                "name": self.name,
                "label": f"🏛️ {self.name}" if depth == 0 else f"📂 {self.name}",
                "depth": depth,
                "node_type": "UAVSquadronComposite",
                "mission_type": self.mission_type,
                "unit_count": self.get_unit_count(),
                "weight_kg": self.get_total_weight_kg(),
                "fuel_kg": self.get_total_fuel_kg(),
                "sensor_power_w": self.get_total_sensor_power_watts(),
                "endurance_hr": self.get_average_endurance_hours(),
                "current_order": self.current_order,
            }
        ]
        for child in self._children:
            rows.extend(child.to_flat_rows(parent_id=self.node_id, depth=depth + 1))
        return rows


def build_default_uav_fleet() -> UAVSquadronComposite:
    """
    `Builder` (`MissionPrepDirector`) ve `Composite` kalıplarını birleştirerek
    3 seviyeli örnek bir İHA Filosu ağacı (Ana Filo -> 2 Görev Kolu -> 4 İHA) inşa eder.
    """
    recon_dir = MissionPrepDirector(ReconUAVBuilder())
    strike_dir = MissionPrepDirector(StrikeUAVBuilder())

    root_wing = UAVSquadronComposite(
        node_id="WING-01",
        name="1. Ana İHA Görev Filosu",
        role="Müşterek Hava Harekât Filosu",
    )

    recon_sqn = UAVSquadronComposite(
        node_id="SQN-101",
        name="101. Keşif & İstihbarat Kolu",
        role="ISR / Geniş Alan Gözetleme Kolu",
    )
    recon_sqn.add(UAVUnitLeaf("UAV-R1", "GÖZCÜ-1", recon_dir.construct_standard_recon_uav()))
    recon_sqn.add(UAVUnitLeaf("UAV-R2", "KARTAL-2", recon_dir.construct_long_range_recon_uav()))

    strike_sqn = UAVSquadronComposite(
        node_id="SQN-102",
        name="102. Taktik Taarruz Kolu",
        role="Ağır Görev ve Bastırma Kolu",
    )
    strike_sqn.add(UAVUnitLeaf("UAV-S1", "ŞAHİN-1", strike_dir.construct_standard_strike_uav()))
    strike_sqn.add(UAVUnitLeaf("UAV-S2", "ATMACA-2", strike_dir.construct_heavy_strike_uav()))

    root_wing.add(recon_sqn)
    root_wing.add(strike_sqn)
    return root_wing
