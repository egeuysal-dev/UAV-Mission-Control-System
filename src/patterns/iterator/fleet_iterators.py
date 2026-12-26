"""
GoF Iterator Kalıbı — Composite İHA Filo Ağacı Gezginleri ve Koleksiyonu:
`DepthFirstFleetIterator`, `BreadthFirstFleetIterator`,
`MissionTypeFilterIterator`, `FleetCollection`.
"""

from __future__ import annotations

from collections import deque
from typing import Deque, List

from src.patterns.composite import FleetComponent, UAVUnitLeaf
from src.patterns.iterator.base import MissionIterableCollection, MissionIterator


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
