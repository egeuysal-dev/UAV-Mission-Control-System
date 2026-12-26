"""
GoF Composite Kalıbı — Varsayılan 3 Seviyeli İHA Filosu Hazırlayıcı Modülü:
`build_default_uav_fleet`.
"""

from __future__ import annotations

from src.patterns.builder import (
    MissionPrepDirector,
    ReconUAVBuilder,
    StrikeUAVBuilder,
)
from src.patterns.composite.fleet_nodes import UAVSquadronComposite, UAVUnitLeaf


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
