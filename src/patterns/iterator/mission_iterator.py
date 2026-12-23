"""
GoF Iterator Tasarım Kalıbı (Davranışsal) — Çoklu Gezinti Politikalarıyla
Filo Ağacı (DFS/BFS/Filtreli), Rota Waypoint (İleri/Tersine) ve Öncelikli Tehdit Gezgini.

Katılımcı Sınıflar:
- Iterator (ABC): MissionIterator[T]
- Aggregate / IterableCollection (ABC): MissionIterableCollection[T]
- ConcreteIterators:
  1. DepthFirstFleetIterator (DFS — Derinlik Öncelikli)
  2. BreadthFirstFleetIterator (BFS — Genişlik Öncelikli)
  3. MissionTypeFilterIterator (Görev Tipine Göre Yaprak İHA Filtreli)
  4. SequentialWaypointIterator (Kalkış -> Hedef İleri Rota Gezgini)
  5. ReverseReturnWaypointIterator (Hedef -> Ana Üs Tersine RTB Gezgini)
  6. PriorityThreatIterator (Şiddet / Mesafe Öncelikli Tehdit Gezgini)
- ConcreteAggregates:
  1. FleetCollection
  2. RouteWaypointCollection
  3. ThreatCollection
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections import deque
from typing import Deque, Generic, List, Optional, Sequence, TypeVar

from src.models.navigation_models import Point2D, RoutePlan
from src.patterns.composite import FleetComponent, UAVUnitLeaf
from src.patterns.factory import AirspaceThreat

T = TypeVar("T")


class MissionIterator(Generic[T], ABC):
    """
    GoF Iterator Kalıbı — Iterator (Soyut Gezgin) Sınıfı.

    Koleksiyonun iç veri yapısını (iç içe ağaç, kuyruk veya liste) istemciden
    gizleyerek standart `has_next()`, `next_item()`, `reset()` ve Python'un
    yerleşik `__iter__` / `__next__` protokolünü sunar.
    """

    def __init__(self, items: Sequence[T], policy_name: str) -> None:
        self._items: List[T] = list(items)
        self._policy_name: str = policy_name
        self._cursor: int = 0

    @property
    def policy_name(self) -> str:
        """Aktif gezinti politikasının okunabilir adını döndürür."""
        return self._policy_name

    @property
    def current_index(self) -> int:
        """Bir sonraki okunacak elemanın imleç (cursor) konumunu döndürür."""
        return self._cursor

    @property
    def total_items(self) -> int:
        """Gezilecek toplam eleman sayısını döndürür."""
        return len(self._items)

    def has_next(self) -> bool:
        """Sırada gezilecek eleman kalıp kalmadığını döndürür."""
        return self._cursor < len(self._items)

    def next_item(self) -> T:
        """İmlecin gösterdiği sıradaki elemanı döndürür ve imleci 1 ilerletir."""
        if not self.has_next():
            raise StopIteration(
                f"'{self._policy_name}' gezgini koleksiyonun sonuna ulaştı ({self.total_items} eleman)."
            )
        item = self._items[self._cursor]
        self._cursor += 1
        return item

    def peek_current(self) -> Optional[T]:
        """En son ziyaret edilen elemanı döndürür (henüz başlanmadıysa None)."""
        if self._cursor == 0:
            return None
        return self._items[self._cursor - 1]

    def visited_items(self) -> List[T]:
        """Şu ana kadar ziyaret edilmiş elemanların sırasını döndürür."""
        return list(self._items[: self._cursor])

    def reset(self) -> None:
        """İmleci koleksiyonun başına (0) sıfırlar."""
        self._cursor = 0

    def __iter__(self) -> MissionIterator[T]:
        return self

    def __next__(self) -> T:
        return self.next_item()


class MissionIterableCollection(Generic[T], ABC):
    """
    GoF Iterator Kalıbı — Aggregate / IterableCollection (Soyut Koleksiyon) Sınıfı.

    İstemcinin talep ettiği gezinti moduna (`mode`) göre uygun somut `MissionIterator`
    nesnesini üreten `create_iterator()` fabrika arayüzünü tanımlar.
    """

    @abstractmethod
    def available_modes(self) -> List[str]:
        """Bu koleksiyonun desteklediği gezinti politikası anahtarlarını döndürür."""

    @abstractmethod
    def create_iterator(self, mode: str) -> MissionIterator[T]:
        """Belirtilen gezinti moduna göre yeni bir somut `MissionIterator` oluşturur."""


class DepthFirstFleetIterator(MissionIterator[FleetComponent]):
    """
    ConcreteIterator 1 (DFS — Derinlik Öncelikli Filo Gezgini):
    `Composite` filo ağacını kök düğümden başlayarak her kolun en derin yaprak
    İHA'sına inip ardından sonraki kola geçerek (Pre-Order DFS) dolaşır.
    """

    def __init__(self, root: FleetComponent) -> None:
        ordered: List[FleetComponent] = []
        stack: List[FleetComponent] = [root]
        while stack:
            node = stack.pop()
            ordered.append(node)
            children = node.get_children()
            for child in reversed(children):
                stack.append(child)
        super().__init__(ordered, policy_name="DFS (Derinlik Öncelikli Ağaç Gezintisi)")


class BreadthFirstFleetIterator(MissionIterator[FleetComponent]):
    """
    ConcreteIterator 2 (BFS — Genişlik Öncelikli Filo Gezgini):
    `Composite` filo ağacını katman katman (önce Ana Filo, sonra tüm Kollar,
    ardından tüm Bireysel İHA'lar — Level-Order BFS) dolaşır.
    """

    def __init__(self, root: FleetComponent) -> None:
        ordered: List[FleetComponent] = []
        queue: Deque[FleetComponent] = deque([root])
        while queue:
            node = queue.popleft()
            ordered.append(node)
            for child in node.get_children():
                queue.append(child)
        super().__init__(ordered, policy_name="BFS (Genişlik / Katman Öncelikli Gezinti)")


class MissionTypeFilterIterator(MissionIterator[FleetComponent]):
    """
    ConcreteIterator 3 (Görev Profili Filtreli İHA Gezgini):
    `Composite` ağacı içinden yalnızca bireysel `UAVUnitLeaf` düğümlerini seçer ve
    isteğe göre `RECON`, `STRIKE` veya tüm yaprak İHA'ları (`ALL_LEAVES`) döndürür.
    """

    def __init__(self, root: FleetComponent, mission_filter: str = "ALL_LEAVES") -> None:
        dfs_nodes = list(DepthFirstFleetIterator(root))
        leaves: List[FleetComponent] = []
        for node in dfs_nodes:
            if isinstance(node, UAVUnitLeaf):
                if mission_filter == "ALL_LEAVES" or node.mission_type == mission_filter:
                    leaves.append(node)
        policy_label = (
            "Yalnızca Yaprak İHA Birimleri"
            if mission_filter == "ALL_LEAVES"
            else f"Filtreli Yaprak Gezgini ({mission_filter})"
        )
        super().__init__(leaves, policy_name=policy_label)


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


class FleetCollection(MissionIterableCollection[FleetComponent]):
    """ConcreteAggregate 1: `Composite` filo ağacı için çoklu gezgin fabrikası."""

    def __init__(self, root: FleetComponent) -> None:
        self._root = root

    def available_modes(self) -> List[str]:
        return ["DFS", "BFS", "RECON_ONLY", "STRIKE_ONLY", "LEAVES_ONLY"]

    def create_iterator(self, mode: str = "DFS") -> MissionIterator[FleetComponent]:
        if mode == "DFS":
            return DepthFirstFleetIterator(self._root)
        if mode == "BFS":
            return BreadthFirstFleetIterator(self._root)
        if mode == "RECON_ONLY":
            return MissionTypeFilterIterator(self._root, mission_filter="RECON")
        if mode == "STRIKE_ONLY":
            return MissionTypeFilterIterator(self._root, mission_filter="STRIKE")
        if mode == "LEAVES_ONLY":
            return MissionTypeFilterIterator(self._root, mission_filter="ALL_LEAVES")
        raise ValueError(
            f"Bilinmeyen filo gezinti modu: '{mode}'. Geçerli modlar: {self.available_modes()}"
        )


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
