"""
Ekran 10: Mission Iterator — GoF Iterator Kalıbı ile Çoklu Gezinti Politikaları (DFS/BFS/Rota/Tehdit).
"""

from __future__ import annotations

import streamlit as st

from src.patterns.composite import UAVUnitLeaf
from src.simulation.mission_simulator import MissionSimulator
from ui.components.charts import create_iterator_cursor_map_chart
from ui.components.theme import render_pattern_header


def render_mission_iterator_page(sim: MissionSimulator) -> None:
    """Iterator tasarım kalıbı filo (DFS/BFS/filtreli), rota ve tehdit gezgini ekranını çizer."""
    render_pattern_header(
        badge="9. ITERATOR KALIBI — DAVRANIŞSAL (BEHAVIORAL)",
        title="Çoklu Gezinti Politikalarıyla Filo Ağacı, Rota Waypoint ve Tehdit Gezgini",
        problem_solved=(
            "Filo ağacı (`Composite`), rota dönüş noktaları (`RoutePlan`) ve dinamik tehdit listesi gibi "
            "farklı iç veri yapılarına sahip koleksiyonları istemciye iç detaylarını açmadan standart "
            "`has_next()`, `next_item()`, `reset()` arayüzüyle birden fazla gezinti politikasına "
            "(DFS, BFS, Filtreli, İleri, Tersine RTB, Öncelikli) göre adım adım dolaşmayı sağlar."
        ),
        participants="MissionIterator (ABC), MissionIterableCollection (ABC), DepthFirstFleetIterator, BreadthFirstFleetIterator, MissionTypeFilterIterator, SequentialWaypointIterator, ReverseReturnWaypointIterator, PriorityThreatIterator",
    )

    tab_fleet, tab_route, tab_threat = st.tabs(
        [
            "🌳 1. Filo Ağacı Gezgini (DFS / BFS / Filtreli)",
            "🧭 2. Rota Waypoint Gezgini (İleri / Tersine RTB)",
            "⚠️ 3. Öncelikli Tehdit Gezgini (Şiddet / Mesafe)",
        ]
    )

    # ------------------------------------------------------------------
    # SEKME 1: Composite Filo Ağacı Gezgini (DFS / BFS / Filtreli)
    # ------------------------------------------------------------------
    with tab_fleet:
        fleet_col = sim.get_fleet_collection()
        mode_labels = {
            "DFS": "🌲 DFS — Derinlik Öncelikli (DepthFirstFleetIterator)",
            "BFS": "🌊 BFS — Genişlik / Katman Öncelikli (BreadthFirstFleetIterator)",
            "RECON_ONLY": "🛰️ Yalnızca Keşif İHA'ları (MissionTypeFilterIterator: RECON)",
            "STRIKE_ONLY": "⚡ Yalnızca Taarruz İHA'ları (MissionTypeFilterIterator: STRIKE)",
            "LEAVES_ONLY": "🛸 Tüm Yaprak İHA Birimleri (MissionTypeFilterIterator: ALL)",
        }
        sel_fleet_mode = st.selectbox(
            "Filo Gezinti Politikasını Seçin (`FleetCollection.create_iterator(mode)`):",
            options=fleet_col.available_modes(),
            format_func=lambda m: mode_labels[m],
            key="iter_fleet_mode_select",
        )

        # Seçilen mod veya filo boyutu değiştiyse yeni iterator oluştur
        fleet_sig = (sel_fleet_mode, sim.fleet_root.get_unit_count(), len(sim.fleet_root.to_flat_rows()))
        if (
            "active_fleet_iterator" not in st.session_state
            or st.session_state.get("active_fleet_iter_sig") != fleet_sig
        ):
            st.session_state["active_fleet_iterator"] = fleet_col.create_iterator(sel_fleet_mode)
            st.session_state["active_fleet_iter_sig"] = fleet_sig

        f_iter = st.session_state["active_fleet_iterator"]

        # Gezgin Kontrolleri
        fc1, fc2, fc3, fc4 = st.columns([1.5, 1.5, 1.3, 2.2])
        if fc1.button("⏭️ Sonraki Düğüm (next_item)", type="primary", use_container_width=True, disabled=not f_iter.has_next()):
            f_iter.next_item()
            st.rerun()
        if fc2.button("⏩ Tamamını Gez", use_container_width=True, disabled=not f_iter.has_next()):
            while f_iter.has_next():
                f_iter.next_item()
            st.rerun()
        if fc3.button("🔄 Başa Sar (reset)", use_container_width=True):
            f_iter.reset()
            st.rerun()
        fc4.metric(
            "Aktif Gezgin İmleci (Cursor)",
            f"{f_iter.current_index} / {f_iter.total_items}",
            f"Sınıf: {f_iter.__class__.__name__}",
        )

        prog_val = f_iter.current_index / max(1, f_iter.total_items)
        st.progress(prog_val, text=f"Politika: {f_iter.policy_name} — İlerleme: {f_iter.current_index}/{f_iter.total_items}")

        curr_node = f_iter.peek_current()
        if curr_node is not None:
            st.success(
                f"📍 **Aktif Ziyaret Edilen Düğüm (#{f_iter.current_index}):** "
                f"`{curr_node.node_id}` — **{curr_node.name}** (`{curr_node.__class__.__name__}`) | "
                f"Profil: `{curr_node.mission_type}` | Ağırlık: `{curr_node.get_total_weight_kg():.1f} kg` | "
                f"Yakıt: `{curr_node.get_total_fuel_kg():.1f} kg`"
            )
        else:
            st.info("Gezintiyi başlatmak için **⏭️ Sonraki Düğüm (next_item)** butonuna tıklayın.")

        # Ziyaret Edilen Düğümler Tablosu
        visited = f_iter.visited_items()
        if visited:
            st.markdown("#### 👣 Ziyaret Sırası (Adım Adım)")
            st.dataframe(
                [
                    {
                        "Ziyaret Sırası": idx + 1,
                        "Kimlik (ID)": n.node_id,
                        "Bileşen Adı": n.name,
                        "Sınıf": n.__class__.__name__,
                        "Tip": "Yaprak (İHA)" if isinstance(n, UAVUnitLeaf) else "Grup (Composite)",
                        "Profil": n.mission_type,
                        "Ağırlık (kg)": n.get_total_weight_kg(),
                        "Aktif Emir": n.current_order,
                    }
                    for idx, n in enumerate(visited)
                ],
                use_container_width=True,
                hide_index=True,
            )

        # Yan Yana DFS vs BFS Karşılaştırması
        with st.expander("🔍 DFS (Derinlik Öncelikli) vs. BFS (Genişlik Öncelikli) Ziyaret Sırası Karşılaştırması", expanded=True):
            dfs_seq = [f"`{n.node_id}` ({n.name})" for n in fleet_col.create_iterator("DFS")]
            bfs_seq = [f"`{n.node_id}` ({n.name})" for n in fleet_col.create_iterator("BFS")]
            st.markdown("**🌲 DFS Sırası:** " + " ➡️ ".join(dfs_seq))
            st.markdown("**🌊 BFS Sırası:** " + " ➡️ ".join(bfs_seq))

    # ------------------------------------------------------------------
    # SEKME 2: Rota Waypoint Gezgini (FORWARD / REVERSE_RTB)
    # ------------------------------------------------------------------
    with tab_route:
        wp_col = sim.get_waypoint_collection()
        wp_mode = st.radio(
            "Rota Gezinti Yönü (`RouteWaypointCollection.create_iterator`):",
            options=wp_col.available_modes(),
            format_func=lambda m: (
                "➡️ İleri Görev Rotası (SequentialWaypointIterator: Kalkış -> Hedef)"
                if m == "FORWARD"
                else "⬅️ Tersine Eve Dönüş (ReverseReturnWaypointIterator: Hedef -> Ana Üs)"
            ),
            horizontal=True,
            key="iter_wp_mode_radio",
        )

        route_sig = (
            wp_mode,
            sim.last_route_plan.strategy_name if sim.last_route_plan else "",
            len(sim.last_route_plan.waypoints) if sim.last_route_plan else 0,
        )
        if (
            "active_wp_iterator" not in st.session_state
            or st.session_state.get("active_wp_iter_sig") != route_sig
        ):
            st.session_state["active_wp_iterator"] = wp_col.create_iterator(wp_mode)
            st.session_state["active_wp_iter_sig"] = route_sig

        wp_iter = st.session_state["active_wp_iterator"]

        wc1, wc2, wc3, wc4 = st.columns([1.5, 1.5, 1.3, 2.2])
        if wc1.button("⏭️ Sonraki Waypoint", type="primary", use_container_width=True, disabled=not wp_iter.has_next(), key="wp_next_btn"):
            wp_iter.next_item()
            st.rerun()
        if wc2.button("⏩ Tüm Rotayı Gez", use_container_width=True, disabled=not wp_iter.has_next(), key="wp_all_btn"):
            while wp_iter.has_next():
                wp_iter.next_item()
            st.rerun()
        if wc3.button("🔄 Başa Sar", use_container_width=True, key="wp_reset_btn"):
            wp_iter.reset()
            st.rerun()
        wc4.metric(
            "Waypoint İmleci",
            f"{wp_iter.current_index} / {wp_iter.total_items}",
            wp_iter.__class__.__name__,
        )

        if sim.last_route_plan is not None:
            wp_map_fig = create_iterator_cursor_map_chart(
                route_plan=sim.last_route_plan,
                restricted_zones=sim.restricted_zones,
                visited_waypoints=wp_iter.visited_items(),
                current_waypoint=wp_iter.peek_current(),
                policy_name=wp_iter.policy_name,
            )
            st.plotly_chart(wp_map_fig, use_container_width=True)

    # ------------------------------------------------------------------
    # SEKME 3: Öncelikli Tehdit Gezgini (PRIORITY_SEVERITY / NEAREST_FIRST)
    # ------------------------------------------------------------------
    with tab_threat:
        if not sim.dynamic_threats:
            st.warning(
                "Haritada henüz Factory Method ile üretilmiş dinamik tehdit bulunmuyor. "
                "Öncelikli tehdit gezginini test etmek için tek tıkla 3 farklı şiddette örnek tehdit ekleyebilirsiniz:"
            )
            if st.button("🏭 3 Örnek Tehdit Üret (SAM + EW Jammer + Fırtına)", type="primary"):
                sim.deploy_factory_threat("WEATHER_STORM", "WX-IT1", 22.0, 24.0, 9.0)
                sim.deploy_factory_threat("EW_JAMMER", "EW-IT2", 52.0, 32.0, 12.0)
                sim.deploy_factory_threat("SAM_RADAR", "SAM-IT3", 74.0, 68.0, 12.0)
                st.rerun()
        else:
            th_col = sim.get_threat_collection()
            th_mode = st.radio(
                "Tehdit Gezinti Öncelik Politikası (`ThreatCollection.create_iterator`):",
                options=th_col.available_modes(),
                format_func=lambda m: (
                    "🚨 Şiddet Öncelikli (KRİTİK -> YÜKSEK -> ORTA)"
                    if m == "PRIORITY_SEVERITY"
                    else "📏 Mesafe Öncelikli (İHA'ya En Yakın -> En Uzak)"
                ),
                horizontal=True,
                key="iter_threat_mode_radio",
            )

            th_sig = (th_mode, len(sim.dynamic_threats), sim.uav_position.x_km, sim.uav_position.y_km)
            if (
                "active_th_iterator" not in st.session_state
                or st.session_state.get("active_th_iter_sig") != th_sig
            ):
                st.session_state["active_th_iterator"] = th_col.create_iterator(th_mode)
                st.session_state["active_th_iter_sig"] = th_sig

            th_iter = st.session_state["active_th_iterator"]
            tc1, tc2, tc3, tc4 = st.columns([1.5, 1.5, 1.3, 2.2])
            if tc1.button("⏭️ Sonraki Tehdit", type="primary", use_container_width=True, disabled=not th_iter.has_next(), key="th_next_btn"):
                th_iter.next_item()
                st.rerun()
            if tc2.button("⏩ Tümünü Sırala", use_container_width=True, disabled=not th_iter.has_next(), key="th_all_btn"):
                while th_iter.has_next():
                    th_iter.next_item()
                st.rerun()
            if tc3.button("🔄 Başa Sar", use_container_width=True, key="th_reset_btn"):
                th_iter.reset()
                st.rerun()
            tc4.metric("Tehdit İmleci", f"{th_iter.current_index} / {th_iter.total_items}", th_iter.__class__.__name__)

            visited_threats = th_iter.visited_items()
            if visited_threats:
                st.dataframe(
                    [
                        {
                            "Öncelik Sırası": idx + 1,
                            "Tehdit ID": t.threat_id,
                            "Şiddet": t.spec.severity,
                            "Ürün Sınıfı": t.__class__.__name__,
                            "İHA Mesafesi (km)": round(t.center.distance_to(sim.uav_position), 2),
                            "Tavan (m)": t.ceiling_m,
                            "Karşı Tedbir": t.spec.countermeasure_hint,
                        }
                        for idx, t in enumerate(visited_threats)
                    ],
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.info("Tehditleri öncelik sırasıyla gezmek için **⏭️ Sonraki Tehdit** butonuna tıklayın.")
