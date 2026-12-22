"""
GoF Composite Tasarım Kalıbı (Hiyerarşik İHA Filo ve Sürü Yönetimi) Birim Testleri.
"""

from __future__ import annotations

import pytest

from src.models.fleet_models import FleetManagementError
from src.patterns.builder import MissionPrepDirector, ReconUAVBuilder
from src.patterns.composite import (
    FleetComponent,
    UAVSquadronComposite,
    UAVUnitLeaf,
    build_default_uav_fleet,
)


def test_default_fleet_recursive_aggregations_match_leaf_sums() -> None:
    """
    3 seviyeli filo ağacında (Ana Filo -> 2 Kol -> 4 İHA) özyinelemeli toplam
    ağırlık, yakıt, sensör gücü ve birim sayısı hesaplarının doğruluğunu test eder.
    """
    wing = build_default_uav_fleet()
    assert isinstance(wing, FleetComponent)
    assert wing.is_composite is True
    assert wing.mission_type == "MIXED"
    assert wing.get_unit_count() == 4

    recon_sqn = wing.find_by_id("SQN-101")
    strike_sqn = wing.find_by_id("SQN-102")
    assert recon_sqn is not None and strike_sqn is not None
    assert recon_sqn.mission_type == "RECON"
    assert strike_sqn.mission_type == "STRIKE"
    assert recon_sqn.get_unit_count() == 2
    assert strike_sqn.get_unit_count() == 2

    # Özyinelemeli toplamların alt kolların toplamına eşit olduğunu doğrula
    assert wing.get_total_weight_kg() == pytest.approx(
        recon_sqn.get_total_weight_kg() + strike_sqn.get_total_weight_kg(), abs=0.2
    )
    assert wing.get_total_fuel_kg() == pytest.approx(
        recon_sqn.get_total_fuel_kg() + strike_sqn.get_total_fuel_kg(), abs=0.2
    )
    assert wing.get_total_sensor_power_watts() == pytest.approx(
        recon_sqn.get_total_sensor_power_watts() + strike_sqn.get_total_sensor_power_watts(),
        abs=0.2,
    )
    assert wing.get_average_endurance_hours() > 0.0


def test_uniform_order_propagation_on_leaf_and_composite() -> None:
    """
    İstemcinin tekil İHA yaprağına (`UAVUnitLeaf`) ve bir kola/filoya
    (`UAVSquadronComposite`) aynı `issue_fleet_order()` arayüzüyle emir verebildiğini doğrular.
    """
    wing = build_default_uav_fleet()

    # Sadece Keşif Koluna emir yayınla
    recon_sqn = wing.find_by_id("SQN-101")
    assert recon_sqn is not None
    affected_recon = recon_sqn.issue_fleet_order("KUZEY SEKTÖRÜ GENİŞ ALAN TARAMA")
    assert len(affected_recon) == 2

    uav_r1 = wing.find_by_id("UAV-R1")
    uav_s1 = wing.find_by_id("UAV-S1")
    assert uav_r1 is not None and uav_s1 is not None
    assert uav_r1.current_order == "KUZEY SEKTÖRÜ GENİŞ ALAN TARAMA"
    assert uav_s1.current_order == "HAZIR BEKLEME (STANDBY)"

    # Tüm Ana Filoya toplu emir yayınla (4 İHA birden güncellenmeli)
    affected_all = wing.issue_fleet_order("ACİL EMNİYET TOPLANMA NOKTASINA DÖN")
    assert len(affected_all) == 4
    assert uav_s1.current_order == "ACİL EMNİYET TOPLANMA NOKTASINA DÖN"
    assert len(wing.order_history) == 1


def test_dynamic_add_remove_and_flat_tree_export() -> None:
    """Filoya çalışma zamanında yeni İHA/kol ekleme, çıkarma ve düz tablo dönüşümünü doğrular."""
    wing = build_default_uav_fleet()
    new_uav = MissionPrepDirector(ReconUAVBuilder()).construct_standard_recon_uav()
    extra_leaf = UAVUnitLeaf("UAV-R9", "ÖNCÜ-9", new_uav)

    recon_sqn = wing.find_by_id("SQN-101")
    assert isinstance(recon_sqn, UAVSquadronComposite)
    recon_sqn.add(extra_leaf)
    assert wing.get_unit_count() == 5

    flat_rows = wing.to_flat_rows()
    assert len(flat_rows) == 8  # 1 Wing + 2 Squadrons + 5 Leaves
    assert wing.to_tree_dict()["unit_count"] == 5

    assert wing.remove("UAV-R9") is True
    assert wing.get_unit_count() == 4
    assert wing.remove("NON-EXISTENT") is False


def test_composite_prevents_cycles_and_duplicate_ids() -> None:
    """Döngüsel hiyerarşi (kendi içine/alt grubuna ekleme) ve yinelenen ID korumalarını doğrular."""
    parent = UAVSquadronComposite("GRP-A", "Ana Grup")
    child = UAVSquadronComposite("GRP-B", "Alt Grup")
    parent.add(child)

    with pytest.raises(FleetManagementError):
        parent.add(parent)

    with pytest.raises(FleetManagementError):
        child.add(parent)

    with pytest.raises(FleetManagementError):
        parent.add(UAVSquadronComposite("GRP-B", "Yinelenen Grup"))
