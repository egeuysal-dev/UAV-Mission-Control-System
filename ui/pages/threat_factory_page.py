"""
Ekran 7: Threat Factory — GoF Factory Method Kalıbı ile Dinamik Hava Sahası Tehdit Üretimi.
"""

from __future__ import annotations

import streamlit as st

from src.models.threat_models import ThreatFactoryError
from src.patterns.command import DeployThreatCommand
from src.simulation.mission_simulator import MissionSimulator
from ui.components.charts import (
    create_route_map_2d_chart,
    create_route_map_3d_chart,
)
from ui.components.theme import render_pattern_header


def render_threat_factory_page(sim: MissionSimulator) -> None:
    """Factory Method tasarım kalıbı dinamik tehdit üretimi ve etki analizi ekranını çizer."""
    render_pattern_header(
        badge="6. FACTORY METHOD KALIBI — YARATIMSAL (CREATIONAL)",
        title="Dinamik Hava Sahası Tehdit ve Görev Varlığı Fabrikası",
        problem_solved=(
            "Görev sahasına çalışma zamanında farklı türlerde (SAM Radar Bataryası, Elektronik Harp Karıştırıcı, "
            "Şiddetli Fırtına Hücresi) tehdit nesneleri eklerken istemci kodu (`MissionSimulator`) somut ürün "
            "sınıflarından soyutlar. Her somut fabrika (`SamRadarFactory`, `EwJammerFactory`, `WeatherHazardFactory`) "
            "kendi ürününü (`AirspaceThreat`) üretir ve harita/rota/RF spektrum sistemlerine doğrudan yansıtır."
        ),
        participants="AirspaceThreat (ABC), SamRadarThreat, EwJammerThreat, WeatherStormCell, AirspaceThreatFactory (ABC), SamRadarFactory, EwJammerFactory, WeatherHazardFactory, ThreatFactoryRegistry",
    )

    # Üst Metrikler
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Kayıtlı Fabrika Sayısı", str(len(sim.threat_registry.get_available_types())))
    m2.metric("Dinamik Tehdit (Factory)", str(len(sim.dynamic_threats)))
    m3.metric("Toplam Kısıtlı Bölge", str(len(sim.restricted_zones)))
    m4.metric("Dinamik EW Karıştırma", f"+{sim.get_dynamic_ew_jamming_db():.1f} dB")

    col_ctrl, col_vis = st.columns([1.2, 2.0])

    with col_ctrl:
        st.subheader("🏭 Yeni Hava Sahası Tehdidi Üret")
        type_labels = {
            "SAM_RADAR": "🔴 SAM Radar Bataryası (SamRadarFactory -> SamRadarThreat)",
            "EW_JAMMER": "🟣 EW Karıştırıcı İstasyon (EwJammerFactory -> EwJammerThreat)",
            "WEATHER_STORM": "🔵 Fırtına & Buzlanma Hücresi (WeatherHazardFactory -> WeatherStormCell)",
        }
        selected_type = st.selectbox(
            "Somut Fabrika / Tehdit Türü Seçin:",
            options=list(type_labels.keys()),
            format_func=lambda k: type_labels[k],
        )

        prefix_map = {"SAM_RADAR": "SAM", "EW_JAMMER": "EW", "WEATHER_STORM": "WX"}
        next_num = len(sim.dynamic_threats) + 1
        default_id = f"{prefix_map[selected_type]}-{next_num:02d}"
        threat_id = st.text_input("Tehdit Kimliği (ID):", value=default_id)

        c_x, c_y = st.columns(2)
        tx = c_x.slider("Doğu X (km):", 5.0, 95.0, 34.0, 1.0)
        ty = c_y.slider("Kuzey Y (km):", 5.0, 95.0, 62.0, 1.0)

        factory_obj = sim.threat_registry.get_factory(selected_type)
        radius = st.slider(
            "Etki Yarıçapı (km):",
            min_value=4.0,
            max_value=24.0,
            value=float(factory_obj.default_radius_km),
            step=1.0,
        )

        st.caption(
            f"**Seçili Creator Sınıfı:** `{factory_obj.__class__.__name__}` | "
            f"**Varsayılan Yarıçap:** `{factory_obj.default_radius_km} km`"
        )

        b1, b2 = st.columns(2)
        if b1.button("🏭 Üret & Haritaya Ekle", type="primary", use_container_width=True):
            try:
                created = sim.deploy_factory_threat(
                    threat_type_key=selected_type,
                    threat_id=threat_id,
                    x_km=tx,
                    y_km=ty,
                    radius_km=radius,
                )
                st.session_state["factory_feedback"] = (
                    True,
                    f"✅ `{factory_obj.__class__.__name__}` -> `{created.__class__.__name__}` ({created.threat_id}) "
                    f"üretildi ve kısıtlı bölgelere eklendi; rota yeniden hesaplandı!",
                )
                st.rerun()
            except ThreatFactoryError as exc:
                st.error(f"❌ Fabrika Doğrulama Hatası: {exc}")

        if b2.button("📜 Command ile Ekle (Undo'lu)", use_container_width=True):
            cmd = DeployThreatCommand(
                simulator=sim,
                threat_type_key=selected_type,
                threat_id=threat_id,
                x_km=tx,
                y_km=ty,
                radius_km=radius,
            )
            rec = sim.command_invoker.execute_now(cmd)
            st.session_state["factory_feedback"] = (
                rec.success,
                f"📜 Command + Factory: {rec.detail} (8. Command ekranından Undo ile geri alınabilir!)",
            )
            st.rerun()

        st.divider()
        p1, p2 = st.columns(2)
        if p1.button("⚡ Karma Tehdit Paketi Ekle (3 Ürün)", use_container_width=True):
            sim.deploy_factory_threat("SAM_RADAR", "SAM-N1", 28.0, 56.0, 11.0)
            sim.deploy_factory_threat("EW_JAMMER", "EW-C2", 54.0, 26.0, 13.0)
            sim.deploy_factory_threat("WEATHER_STORM", "WX-E3", 76.0, 42.0, 10.0)
            st.session_state["factory_feedback"] = (
                True,
                "✅ 3 farklı ConcreteFactory kullanılarak SAM, EW Jammer ve Fırtına Hücresi haritaya yerleştirildi!",
            )
            st.rerun()
        if p2.button("🧹 Dinamik Tehditleri Temizle", use_container_width=True):
            sim.clear_dynamic_threats()
            st.session_state["factory_feedback"] = (
                True,
                "🧹 Factory ile eklenen tüm dinamik tehditler temizlendi.",
            )
            st.rerun()

        if "factory_feedback" in st.session_state:
            ok, msg = st.session_state.pop("factory_feedback")
            if ok:
                st.success(msg)
            else:
                st.error(msg)

    with col_vis:
        st.subheader("🗺️ Dinamik Tehditler ve Güncellenen Rota Görünümü")
        route = sim.last_route_plan
        if route is not None:
            t_2d, t_3d = st.tabs(["🗺️ 2B Taktik Harita", "🌐 3B Hava Sahası & Kubbeler"])
            with t_2d:
                fig_2d = create_route_map_2d_chart(
                    route_plans=[route],
                    restricted_zones=sim.restricted_zones,
                    active_strategy_name=route.strategy_name,
                    uav_position=sim.uav_position,
                    uav_heading_deg=sim.heading_deg,
                    flight_trail=sim.flight_trail,
                    sensor_fov_range_km=sim.sensor_fov_range_km,
                    sensor_fov_half_angle_deg=sim.sensor_fov_half_angle_deg,
                )
                st.plotly_chart(fig_2d, use_container_width=True)
            with t_3d:
                fig_3d = create_route_map_3d_chart(
                    route_plans=[route],
                    restricted_zones=sim.restricted_zones,
                    active_strategy_name=route.strategy_name,
                    uav_position=sim.uav_position,
                    current_altitude_m=sim.flight_controller.altitude_m,
                    flight_trail=sim.flight_trail,
                )
                st.plotly_chart(fig_3d, use_container_width=True)

    st.divider()
    st.subheader("📋 Factory ile Üretilen Aktif Tehditler ve Polimorfik Etki Değerlendirmesi")
    if not sim.dynamic_threats:
        st.info(
            "Henüz dinamik tehdit üretilmedi. Sol panelden bir tehdit fabrikası seçip "
            "'Üret & Haritaya Ekle' veya 'Karma Tehdit Paketi Ekle' butonuna tıklayın."
        )
    else:
        rows = []
        for t in sim.dynamic_threats:
            impact = t.evaluate_impact(sim.uav_position, sim.flight_controller.altitude_m)
            rows.append(
                {
                    "ID": t.threat_id,
                    "ConcreteProduct Sınıfı": t.__class__.__name__,
                    "Tür": t.threat_type,
                    "Konum (km)": f"({t.center.x_km}, {t.center.y_km})",
                    "Yarıçap (km)": t.radius_km,
                    "Tavan (m)": t.ceiling_m,
                    "RF Jam (dB)": t.rf_jamming_db,
                    "İHA Mesafesi (km)": impact["distance_km"],
                    "Anlık Etki Durumu": impact["status"],
                    "Önerilen Karşı Tedbir": impact["recommended_action"],
                }
            )
        st.dataframe(rows, use_container_width=True, hide_index=True)

        rem_col1, rem_col2 = st.columns([3, 1])
        del_id = rem_col1.selectbox(
            "Kaldırılacak Dinamik Tehdidi Seçin:",
            options=[t.threat_id for t in sim.dynamic_threats],
        )
        if rem_col2.button("🗑️ Seçili Tehdidi Kaldır", use_container_width=True):
            sim.remove_factory_threat(del_id)
            st.rerun()
