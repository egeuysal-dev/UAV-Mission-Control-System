"""GoF Iterator Tasarım Kalıbı — Çoklu Gezgin ve Görev Koleksiyonları."""

from src.patterns.iterator.base import MissionIterableCollection, MissionIterator
from src.patterns.iterator.fleet_iterators import (
    BreadthFirstFleetIterator,
    DepthFirstFleetIterator,
    FleetCollection,
    MissionTypeFilterIterator,
)
from src.patterns.iterator.mission_iterators import (
    PriorityThreatIterator,
    ReverseReturnWaypointIterator,
    RouteWaypointCollection,
    SequentialWaypointIterator,
    ThreatCollection,
)

__all__ = [
    "MissionIterator",
    "MissionIterableCollection",
    "DepthFirstFleetIterator",
    "BreadthFirstFleetIterator",
    "MissionTypeFilterIterator",
    "SequentialWaypointIterator",
    "ReverseReturnWaypointIterator",
    "PriorityThreatIterator",
    "FleetCollection",
    "RouteWaypointCollection",
    "ThreatCollection",
]
