"""
GoF Strategy Kalıbı — Context (Navigasyon Sistemi) ve Strateji Kayıt Defteri Modülü:
`NavigationSystem`, `STRATEGY_REGISTRY`.
"""

from __future__ import annotations

from typing import Dict, Optional, Sequence, Type

from src.models.navigation_models import (
    DEFAULT_RESTRICTED_ZONES,
    NavigationPlanningError,
    Point2D,
    RestrictedZone,
    RoutePlan,
)
from src.patterns.strategy.base_strategy import RoutePlanningStrategy
from src.patterns.strategy.concrete_strategies import (
    LoiteringSearchStrategy,
    RadarEvasionStrategy,
    ShortestPathStrategy,
)
from src.utils.logger import system_logger


class NavigationSystem:
    """
    GoF Strategy Kalıbı — Context (Bağlam / Navigasyon Sistemi) Sınıfı.

    Aktif rota planlama stratejisini (`RoutePlanningStrategy`) referans olarak
    tutar, çalışma zamanında strateji değişimine (`set_strategy`) izin verir
    ve farklı stratejilerin sonuçlarını karşılaştırır.
    """

    def __init__(self, strategy: Optional[RoutePlanningStrategy] = None) -> None:
        self._strategy: RoutePlanningStrategy = strategy or ShortestPathStrategy()
        system_logger.info(
            "Strategy",
            f"NavigationSystem başlatıldı. Aktif strateji: {self._strategy.strategy_name}.",
        )

    @property
    def strategy(self) -> RoutePlanningStrategy:
        """Aktif RoutePlanningStrategy nesnesini döndürür."""
        return self._strategy

    def set_strategy(self, strategy: RoutePlanningStrategy) -> None:
        """Çalışma zamanında rota hesaplama algoritmasını dinamik olarak değiştirir."""
        if not isinstance(strategy, RoutePlanningStrategy):
            raise TypeError(
                f"Strateji nesnesi RoutePlanningStrategy arayüzünü uygulamalıdır; "
                f"verilen tip: {type(strategy).__name__}"
            )
        old_name = self._strategy.strategy_name
        self._strategy = strategy
        system_logger.info(
            "Strategy",
            f"Navigasyon stratejisi değiştirildi: {old_name} -> {self._strategy.strategy_name}.",
        )

    def calculate_route(
        self,
        start: Point2D,
        destination: Point2D,
        restricted_zones: Optional[Sequence[RestrictedZone]] = None,
    ) -> RoutePlan:
        """Aktif strateji üzerinden 2B rota planını hesaplar ve döndürür."""
        plan = self._strategy.plan_route(start, destination, restricted_zones)
        system_logger.info(
            "Strategy",
            f"[{plan.strategy_name}] Rota hesaplandı: {plan.total_distance_km} km, "
            f"{plan.waypoint_count} nokta, İhlal: {len(plan.violated_zones)}.",
        )
        return plan

    def compare_all_strategies(
        self,
        start: Point2D,
        destination: Point2D,
        restricted_zones: Optional[Sequence[RestrictedZone]] = None,
    ) -> List[RoutePlan]:
        """
        Üç temel rota stratejisinin tamamını aynı harita senaryosu üzerinde
        çalıştırarak karşılaştırma listesi döndürür (aktif stratejiyi bozmaz).
        """
        strategies: List[RoutePlanningStrategy] = [
            ShortestPathStrategy(),
            RadarEvasionStrategy(),
            LoiteringSearchStrategy(),
        ]
        return [s.plan_route(start, destination, restricted_zones) for s in strategies]


STRATEGY_REGISTRY: Dict[str, RoutePlanningStrategy] = {
    "ShortestPathStrategy": ShortestPathStrategy(),
    "RadarEvasionStrategy": RadarEvasionStrategy(),
    "LoiteringSearchStrategy": LoiteringSearchStrategy(),
}

STRATEGY_CLASSES_BY_KEY: Dict[str, Type[RoutePlanningStrategy]] = {
    "SHORTEST_PATH": ShortestPathStrategy,
    "RADAR_EVASION": RadarEvasionStrategy,
    "LOITERING_SEARCH": LoiteringSearchStrategy,
}
