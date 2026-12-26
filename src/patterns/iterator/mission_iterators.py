"""
GoF Iterator Kalıbı — Rota Waypoint ve Öncelikli Tehdit Gezginleri & Koleksiyonları:
`SequentialWaypointIterator`, `ReverseReturnWaypointIterator`,
`PriorityThreatIterator`, `RouteWaypointCollection`, `ThreatCollection`.
"""

from __future__ import annotations

from typing import List, Optional, Sequence

from src.models.navigation_models import Point2D, RoutePlan
from src.patterns.factory import AirspaceThreat
from src.patterns.iterator.base import MissionIterableCollection, MissionIterator


class SequentialWaypointIterator(MissionIterator[Point2D]):
    """
    ConcreteIterator 4 (İleri Rota Gezgini):
    Bir `RoutePlan` içindeki dönüş noktalarını Kalkış Üssünden Görev Hedefine
    doğru sırayla dolaşır.
    """

    def __init__(self, route_plan: RoutePlan) -> None:
        super().__init__(
            list(route_plan.waypoints),
            policy_name="İleri Görev Rotası (Kalkış ➡️ Hedef)",
        )


class ReverseReturnWaypointIterator(MissionIterator[Point2D]):
    """
    ConcreteIterator 5 (Tersine Eve Dönüş / RTB Gezgini):
    Bir `RoutePlan` içindeki dönüş noktalarını Görev Hedefinden Ana Üsse doğru
    ters sırayla dolaşır.
    """

    def __init__(self, route_plan: RoutePlan) -> None:
        super().__init__(
            list(reversed(route_plan.waypoints)),
            policy_name="Tersine Eve Dönüş Rotası (Hedef ➡️ Ana Üs RTB)",
        )


class PriorityThreatIterator(MissionIterator[AirspaceThreat]):
    """
    ConcreteIterator 6 (Öncelikli Tehdit Gezgini):
    Factory Method ile üretilmiş `AirspaceThreat` koleksiyonunu tehdit şiddetine
    (`KRİTİK -> YÜKSEK -> ORTA`) veya İHA'ya en yakın mesafeye göre sıralayarak gezer.
    """

    _SEVERITY_RANK = {"KRİTİK": 0, "YÜKSEK": 1, "ORTA": 2, "DÜŞÜK": 3}

    def __init__(
        self,
        threats: Sequence[AirspaceThreat],
        uav_position: Optional[Point2D] = None,
        sort_by: str = "PRIORITY_SEVERITY",
    ) -> None:
        ref_pos = uav_position or Point2D(0.0, 0.0, "Referans")
        if sort_by == "NEAREST_FIRST":
            ordered = sorted(threats, key=lambda t: t.center.distance_to(ref_pos))
            label = "Mesafe Öncelikli Tehdit Gezgini (İHA'ya En Yakın)"
        else:
            ordered = sorted(
                threats,
                key=lambda t: (
                    self._SEVERITY_RANK.get(t.spec.severity, 99),
                    t.center.distance_to(ref_pos),
                ),
            )
            label = "Şiddet Öncelikli Tehdit Gezgini (KRİTİK ➡️ ORTA)"
        super().__init__(ordered, policy_name=label)


class RouteWaypointCollection(MissionIterableCollection[Point2D]):
    """ConcreteAggregate 2: `RoutePlan` dönüş noktaları için İleri / Tersine gezgin fabrikası."""

    def __init__(self, route_plan: RoutePlan) -> None:
        self._route_plan = route_plan

    def available_modes(self) -> List[str]:
        return ["FORWARD", "REVERSE_RTB"]

    def create_iterator(self, mode: str = "FORWARD") -> MissionIterator[Point2D]:
        if mode == "FORWARD":
            return SequentialWaypointIterator(self._route_plan)
        if mode == "REVERSE_RTB":
            return ReverseReturnWaypointIterator(self._route_plan)
        raise ValueError(
            f"Bilinmeyen rota gezinti modu: '{mode}'. Geçerli modlar: {self.available_modes()}"
        )


class ThreatCollection(MissionIterableCollection[AirspaceThreat]):
    """ConcreteAggregate 3: Dinamik tehdit listesi için Şiddet / Mesafe öncelikli gezgin fabrikası."""

    def __init__(
        self,
        threats: Sequence[AirspaceThreat],
        uav_position: Optional[Point2D] = None,
    ) -> None:
        self._threats = list(threats)
        self._uav_position = uav_position or Point2D(0.0, 0.0, "İHA")

    def available_modes(self) -> List[str]:
        return ["PRIORITY_SEVERITY", "NEAREST_FIRST"]

    def create_iterator(self, mode: str = "PRIORITY_SEVERITY") -> MissionIterator[AirspaceThreat]:
        if mode not in self.available_modes():
            raise ValueError(
                f"Bilinmeyen tehdit gezinti modu: '{mode}'. Geçerli modlar: {self.available_modes()}"
            )
        return PriorityThreatIterator(
            self._threats,
            uav_position=self._uav_position,
            sort_by=mode,
        )
