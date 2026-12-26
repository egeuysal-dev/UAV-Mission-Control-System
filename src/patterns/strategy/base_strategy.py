"""
GoF Strategy Kalıbı — Soyut Strateji Arayüzü Modülü: `RoutePlanningStrategy`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Sequence

from src.models.navigation_models import (
    NavigationPlanningError,
    Point2D,
    RestrictedZone,
    RoutePlan,
)


class RoutePlanningStrategy(ABC):
    """
    GoF Strategy Kalıbı — Strategy (Soyut Rota Planlama Arayüzü) Sınıfı.

    NavigationSystem sınıfının somut rota algoritmalarından bağımsız çalışmasını
    sağlayan ortak arayüzü ve yardımcı metrik hesaplamalarını tanımlar.
    """

    @property
    @abstractmethod
    def strategy_name(self) -> str:
        """Stratejinin benzersiz teknik tanımlayıcısını döndürür."""

    @property
    @abstractmethod
    def strategy_title(self) -> str:
        """Arayüzde gösterilecek okunabilir strateji başlığını döndürür."""

    @abstractmethod
    def plan_route(
        self,
        start: Point2D,
        destination: Point2D,
        restricted_zones: Optional[Sequence[RestrictedZone]] = None,
    ) -> RoutePlan:
        """
        Başlangıç ve hedef noktaları arasında kısıtlı bölgeleri dikkate alarak
        2B rota planı (`RoutePlan`) üretir.
        """

    @staticmethod
    def _validate_endpoints(start: Point2D, destination: Point2D) -> None:
        if not isinstance(start, Point2D) or not isinstance(destination, Point2D):
            raise NavigationPlanningError("Başlangıç ve hedef noktaları Point2D tipinde olmalıdır.")
        if start.distance_to(destination) < 0.1:
            raise NavigationPlanningError(
                "Başlangıç ve hedef noktaları birbirine çok yakın (< 0.1 km)."
            )

    @staticmethod
    def _calculate_total_distance(waypoints: Sequence[Point2D]) -> float:
        if len(waypoints) < 2:
            return 0.0
        total = sum(
            waypoints[i].distance_to(waypoints[i + 1]) for i in range(len(waypoints) - 1)
        )
        return round(total, 2)

    @staticmethod
    def _find_violated_zones(
        waypoints: Sequence[Point2D],
        zones: Sequence[RestrictedZone],
    ) -> Tuple[str, ...]:
        violated: List[str] = []
        for zone in zones:
            for i in range(len(waypoints) - 1):
                if zone.intersects_segment(waypoints[i], waypoints[i + 1]):
                    if zone.zone_id not in violated:
                        violated.append(zone.zone_id)
                    break
        return tuple(violated)
