"""
Ekran 9: Fleet Hierarchy — GoF Composite Kalıbı ile Hiyerarşik İHA Filosu ve Sürü Yönetimi.
"""

from __future__ import annotations

import streamlit as st

from src.models.fleet_models import FleetManagementError
from src.patterns.builder import (
    MissionPrepDirector,
    ReconUAVBuilder,
    StrikeUAVBuilder,
)
from src.patterns.composite import (
    FleetComponent,
    UAVSquadronComposite,
    UAVUnitLeaf,
)
from src.simulation.mission_simulator import MissionSimulator
from ui.components.charts import (
    create_fleet_hierarchy_sunburst_chart,
    create_fleet_squadron_comparison_chart,
)
from ui.components.theme import render_pattern_header


def _collect_composite_nodes(node: FleetComponent) -> list[UAVSquadronComposite]:
    """Ağaçtaki tüm `UAVSquadronComposite` (grup/kol) düğümlerini toplar."""
    found: list[UAVSquadronComposite] = []
    if isinstance(node, UAVSquadronComposite):
        found.append(node)
        for child in node.get_children():
            found.extend(_collect_composite_nodes(child))
    return found


def _collect_all_nodes(node: FleetComponent) -> list[FleetComponent]:
    """Ağaçtaki tüm düğümleri (hem Composite hem Leaf) toplar."""
    found: list[FleetComponent] = [node]
    for child in node.get_children():
        found.extend(_collect_all_nodes(child))
    return found


def render_fleet_composite_page(sim: MissionSimulator) -> None:
    """Composite tasarım kalıbı hiyerarşik İHA filosu yönetimi ve Sunburst grafiği ekranını çizer."""
    render_pattern_header(
        badge="8. COMPOSITE KALIBI — YAPISAL (STRUCTURAL)",
        title="Hiyerarşik İHA Filo / Sürü Ağacı ve Tek Tip Toplu Emir Yönetimi",
        problem_solved=(
            "Tekil İHA birimleri (`UAVUnitLeaf`) ile çoklu kol/filo gruplarının (`UAVSquadronComposite`) "
            "parça-bütün (part-whole) ağaç hiyerarşisinde organize edilmesini ve istemcinin tek bir İHA'ya "
            "da tüm filoya da aynı `FleetComponent` arayüzüyle özyinelemeli metrik hesabı ve emir "
            "yayınlaması yapabilmesini sağlar."
        ),
        participants="FleetComponent (ABC), UAVUnitLeaf (Leaf), UAVSquadronComposite (Composite)",
    )

    fleet = sim.fleet_root

    # Üst Özyinelemeli Filo KPI Kartları
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Toplam İHA Birimi", f"{fleet.get_unit_count()} İHA", f"Profil: {fleet.mission_type}")
    k2.metric("Filo Toplam Ağırlık", f"{fleet.get_total_weight_kg():,.1f} kg")
    k3.metric("Filo Toplam Yakıt", f"{fleet.get_total_fuel_kg():,.1f} kg")
    k4.metric("Toplam Sensör Gücü", f"{fleet.get_total_sensor_power_watts():,.0f} W")
    k5.metric("Ort. Havada Kalış", f"{fleet.get_average_endurance_hours():.1f} Saat")

    if "fleet_feedback" in st.session_state:
        ok, msg = st.session_state.pop("fleet_feedback")
        if ok:
            st.success(msg)
        else:
            st.error(msg)

    col_ctrl, col_vis = st.columns([1.2, 1.8])

    composite_nodes = _collect_composite_nodes(fleet)
    all_nodes = _collect_all_nodes(fleet)

    with col_ctrl:
        st.subheader("1. 📢 Tek Tip Emir Yayınla (`issue_fleet_order`)")
        st.caption(
            "İster tek bir `UAVUnitLeaf` İHA'yı, ister bir kolu (`SQN-101`), ister tüm Ana Filoyu "
            "(`WING-01`) seçin; aynı `FleetComponent.issue_fleet_order()` çağrısı özyinelemeli çalışır."
        )
        target_map = {
            n.node_id: f"{'🏛️' if n.is_composite else '🛸'} {n.node_id} — {n.name} ({n.__class__.__name__})"
            for n in all_nodes
        }
        selected_target_id = st.selectbox(
            "Emir Verilecek Hedef Düğüm (Leaf veya Composite):",
            options=list(target_map.keys()),
            format_func=lambda nid: target_map[nid],
        )
        order_preset = st.selectbox(
            "Görev Emri Metni:",
            options=[
                "KUZEY SEKTÖRÜ GENİŞ ALAN ISR TARAMASI",
                "RADAR KAÇINMA FORMASYONUNA GEÇ (NOE 1200M)",
                "ELEKTRONİK HARP KORUMA PROTOKOLÜ (AES + FEC)",
                "ACİL EMNİYET TOPLANMA NOKTASINA DÖN (RTB)",
            ],
        )
        if st.button("📢 Seçili Düğüme Emir Yayınla", type="primary", use_container_width=True):
            target_node = fleet.find_by_id(selected_target_id)
            if target_node is not None:
                affected = target_node.issue_fleet_order(order_preset)
                st.session_state["fleet_feedback"] = (
                    True,
                    f"✅ `{target_node.__class__.__name__}` (`{target_node.node_id}`) emri aldı! "
                    f"Etkilenen İHA ({len(affected)}): {', '.join(affected)}",
                )
                st.rerun()

        st.divider()
        st.subheader("2. ➕ Filoya Dinamik İHA veya Alt Kol Ekle")
        parent_map = {
            c.node_id: f"📂 {c.node_id} — {c.name}" for c in composite_nodes
        }
        parent_id = st.selectbox(
            "Eklenecek Üst Grup (`UAVSquadronComposite`):",
            options=list(parent_map.keys()),
            format_func=lambda cid: parent_map[cid],
        )
        add_mode = st.radio(
            "Eklenecek Bileşen Türü:",
            options=["LEAF", "COMPOSITE"],
            format_func=lambda m: "🛸 Bireysel İHA (UAVUnitLeaf)" if m == "LEAF" else "📂 Yeni Alt Kol (UAVSquadronComposite)",
            horizontal=True,
        )

        if add_mode == "LEAF":
            next_uav_idx = fleet.get_unit_count() + 1
            leaf_id = st.text_input("İHA Kimliği (ID):", value=f"UAV-X{next_uav_idx}")
            callsign = st.text_input("Çağrı Kodu (Callsign):", value=f"DOĞAN-{next_uav_idx}")
            preset_choice = st.selectbox(
                "Builder Platform Reçetesi:",
                options=["ACTIVE_SIM", "STD_RECON", "LONG_RECON", "STD_STRIKE", "HEAVY_STRIKE"],
                format_func=lambda p: {
                    "ACTIVE_SIM": f"⭐ Aktif Simülasyon İHA'sı ({sim.active_platform.model_name})",
                    "STD_RECON": "ANKA-R Standart Keşif (ReconUAVBuilder)",
                    "LONG_RECON": "AKSUNGUR-R Stratejik Keşif (ReconUAVBuilder)",
                    "STD_STRIKE": "AKINCI-S Taktik Görev (StrikeUAVBuilder)",
                    "HEAVY_STRIKE": "AKINCI-B Ağır Görev (StrikeUAVBuilder)",
                }[p],
            )
            if st.button("➕ İHA Birimini Filoya Ekle", use_container_width=True):
                parent_node = fleet.find_by_id(parent_id)
                if isinstance(parent_node, UAVSquadronComposite):
                    if preset_choice == "ACTIVE_SIM":
                        uav_obj = sim.active_platform
                    elif preset_choice == "STD_RECON":
                        uav_obj = MissionPrepDirector(ReconUAVBuilder()).construct_standard_recon_uav()
                    elif preset_choice == "LONG_RECON":
                        uav_obj = MissionPrepDirector(ReconUAVBuilder()).construct_long_range_recon_uav()
                    elif preset_choice == "STD_STRIKE":
                        uav_obj = MissionPrepDirector(StrikeUAVBuilder()).construct_standard_strike_uav()
                    else:
                        uav_obj = MissionPrepDirector(StrikeUAVBuilder()).construct_heavy_strike_uav()
                    try:
                        parent_node.add(UAVUnitLeaf(leaf_id, callsign, uav_obj))
                        st.session_state["fleet_feedback"] = (
                            True,
                            f"✅ Yeni `UAVUnitLeaf` (`{leaf_id}` - {callsign}) `{parent_node.node_id}` altına eklendi!",
                        )
                        st.rerun()
                    except FleetManagementError as exc:
                        st.error(f"❌ Filo Hatası: {exc}")
        else:
            sqn_id = st.text_input("Yeni Kol Kimliği (ID):", value=f"SQN-10{len(composite_nodes) + 1}")
            sqn_name = st.text_input("Yeni Kol Adı:", value="103. Özel Elektronik Destek Kolu")
            if st.button("➕ Yeni Alt Kolu Filoya Ekle", use_container_width=True):
                parent_node = fleet.find_by_id(parent_id)
                if isinstance(parent_node, UAVSquadronComposite):
                    try:
                        parent_node.add(UAVSquadronComposite(sqn_id, sqn_name, "Özel Görev Kolu"))
                        st.session_state["fleet_feedback"] = (
                            True,
                            f"✅ Yeni `UAVSquadronComposite` (`{sqn_id}` - {sqn_name}) eklendi!",
                        )
                        st.rerun()
                    except FleetManagementError as exc:
                        st.error(f"❌ Filo Hatası: {exc}")

        st.divider()
        r1, r2 = st.columns([2, 1.3])
        removable_ids = [n.node_id for n in all_nodes if n.node_id != fleet.node_id]
        if removable_ids:
            rem_id = r1.selectbox("Çıkarılacak Düğüm:", options=removable_ids)
            if r2.button("🗑️ Çıkar", use_container_width=True):
                fleet.remove(rem_id)
                st.session_state["fleet_feedback"] = (True, f"🗑️ `{rem_id}` düğümü filo ağacından çıkarıldı.")
                st.rerun()

        if st.button("🔄 Filoyu Varsayılan Yapıya Sıfırla", use_container_width=True):
            sim.reset_fleet()
            st.session_state["fleet_feedback"] = (True, "🔄 Filo varsayılan 3 seviyeli yapısına sıfırlandı.")
            st.rerun()

    with col_vis:
        st.subheader("🌳 Etkileşimli Hiyerarşi Grafikleri (Sunburst & Kol Karşılaştırma)")
        metric_choice = st.radio(
            "Sunburst Dilim Büyüklüğü Metriği:",
            options=["weight_kg", "fuel_kg", "sensor_power_w"],
            format_func=lambda m: {
                "weight_kg": "⚖️ Toplam Ağırlık (kg)",
                "fuel_kg": "⛽ Yakıt Kapasitesi (kg)",
                "sensor_power_w": "⚡ Sensör Gücü (W)",
            }[m],
            horizontal=True,
        )
        sb_fig = create_fleet_hierarchy_sunburst_chart(fleet, metric=metric_choice)
        st.plotly_chart(sb_fig, use_container_width=True)

        bar_fig = create_fleet_squadron_comparison_chart(fleet)
        st.plotly_chart(bar_fig, use_container_width=True)

    st.divider()
    st.subheader("📋 Filo Ağacı Düzleştirilmiş Özyinelemeli Metrik Tablosu (`to_flat_rows`)")
    flat_rows = fleet.to_flat_rows()
    st.dataframe(
        [
            {
                "Seviye": r["depth"],
                "Kimlik (ID)": r["node_id"],
                "Üst Düğüm": r["parent_id"] or "(KÖK)",
                "Bileşen": r["label"],
                "GoF Sınıfı": r["node_type"],
                "Profil": r["mission_type"],
                "İHA Sayısı": r["unit_count"],
                "Ağırlık (kg)": r["weight_kg"],
                "Yakıt (kg)": r["fuel_kg"],
                "Sensör Gücü (W)": r["sensor_power_w"],
                "Aktif Emir": r["current_order"],
            }
            for r in flat_rows
        ],
        use_container_width=True,
        hide_index=True,
    )

    with st.expander("📄 Hiyerarşik JSON Ağaç Yapısını İncele (`fleet_root.to_tree_dict()`)", expanded=False):
        st.json(fleet.to_tree_dict())
