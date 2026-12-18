"""
Ekran 8: Command Queue — GoF Command Kalıbı ile Görev Komut Kuyruğu, Makrolar ve Undo/Redo.
"""

from __future__ import annotations

import streamlit as st

from src.models.command_models import CommandExecutionError
from src.models.flight_state_models import FlightCommands
from src.patterns.command import (
    AdvanceRouteCommand,
    DeployThreatCommand,
    FlightPhaseCommand,
    MacroMissionCommand,
    MissionCommand,
    SwitchStrategyCommand,
    ToggleTelemetryLayerCommand,
)
from src.patterns.decorator import DECORATOR_REGISTRY
from src.simulation.mission_simulator import MissionSimulator
from ui.components.charts import create_route_map_2d_chart
from ui.components.theme import render_pattern_header


def render_command_queue_page(sim: MissionSimulator) -> None:
    """Command tasarım kalıbı komut kuyruğu, makro görevler ve Undo/Redo ekranını çizer."""
    render_pattern_header(
        badge="7. COMMAND KALIBI — DAVRANIŞSAL (BEHAVIORAL)",
        title="Görev Komut Kuyruğu, Makro Görev Dizileri ve Geri Al / Yinele (Undo / Redo)",
        problem_solved=(
            "Operatör isteklerini (uçuş fazı komutu, rota stratejisi değişimi, telemetri katmanı açma/kapama, "
            "rota ilerletme, dinamik tehdit ekleme) bağımsız nesneler (`MissionCommand`) olarak kapsüller. "
            "Bu sayede komutlar FIFO kuyruğuna dizilebilir, tek atomik Makro Komut olarak birleştirilebilir, "
            "denetim günlüğüne kaydedilebilir ve `undo()` / `redo()` yığınlarıyla eksiksiz geri alınıp yinelenebilir."
        ),
        participants="MissionCommand (ABC), FlightPhaseCommand, SwitchStrategyCommand, ToggleTelemetryLayerCommand, AdvanceRouteCommand, DeployThreatCommand, MacroMissionCommand, MissionCommandInvoker",
    )

    invoker = sim.command_invoker
    status = invoker.get_status_summary()

    # Üst KPI Metrikleri
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Bekleyen Kuyruk (FIFO)", f"{status['pending_count']} Komut")
    k2.metric("Geri Al Yığını (Undo)", f"{status['undo_depth']} Adım")
    k3.metric("Yinele Yığını (Redo)", f"{status['redo_depth']} Adım")
    k4.metric("Toplam Denetim Kaydı", str(status["total_audit_records"]))

    if "cmd_feedback" in st.session_state:
        ok, fb_text = st.session_state.pop("cmd_feedback")
        if ok:
            st.success(fb_text)
        else:
            st.error(fb_text)

    col_build, col_exec = st.columns([1.15, 1.85])

    with col_build:
        st.subheader("1. Komut Oluşturucu (`ConcreteCommand`)")
        cmd_type = st.selectbox(
            "Komut Sınıfı Seçin:",
            options=[
                "FlightPhaseCommand",
                "SwitchStrategyCommand",
                "AdvanceRouteCommand",
                "ToggleTelemetryLayerCommand",
                "DeployThreatCommand",
            ],
            format_func=lambda c: {
                "FlightPhaseCommand": "🎮 FlightPhaseCommand (Uçuş Fazı Komutu)",
                "SwitchStrategyCommand": "🧭 SwitchStrategyCommand (Rota Stratejisi Değiştir)",
                "AdvanceRouteCommand": "✈️ AdvanceRouteCommand (İHA'yı Rotada İlerlet)",
                "ToggleTelemetryLayerCommand": "🔐 ToggleTelemetryLayerCommand (Decorator Aç/Kapat)",
                "DeployThreatCommand": "🏭 DeployThreatCommand (Factory ile Tehdit Ekle)",
            }[c],
        )

        new_cmd: MissionCommand
        if cmd_type == "FlightPhaseCommand":
            f_cmd = st.selectbox(
                "Uçuş Komutu:",
                options=list(FlightCommands.ALL_COMMANDS),
                index=1,
            )
            new_cmd = FlightPhaseCommand(sim, f_cmd)
        elif cmd_type == "SwitchStrategyCommand":
            s_key = st.selectbox(
                "Hedef Strateji:",
                options=["RADAR_EVASION", "SHORTEST_PATH", "LOITERING_SEARCH"],
            )
            new_cmd = SwitchStrategyCommand(sim, s_key)
        elif cmd_type == "AdvanceRouteCommand":
            steps_n = st.slider("İlerlenecek Adım Sayısı:", 1, 5, 2)
            auto_lc = st.checkbox("Otopilot faz yönetimi aktif", value=True)
            new_cmd = AdvanceRouteCommand(sim, steps=steps_n, auto_lifecycle=auto_lc)
        elif cmd_type == "ToggleTelemetryLayerCommand":
            layer_n = st.selectbox("Decorator Katmanı:", options=list(DECORATOR_REGISTRY.keys()))
            enable_flag = st.radio(
                "İşlem:",
                options=[True, False],
                format_func=lambda v: "➕ Katmanı Ekle (Enable)" if v else "➖ Katmanı Çıkar (Disable)",
                horizontal=True,
            )
            new_cmd = ToggleTelemetryLayerCommand(sim, layer_n, enable=enable_flag)
        else:
            t_type = st.selectbox(
                "Tehdit Türü (Factory):",
                options=["SAM_RADAR", "EW_JAMMER", "WEATHER_STORM"],
            )
            t_id = st.text_input("Tehdit ID:", value=f"CMD-TH-{len(sim.dynamic_threats) + 1:02d}")
            tc1, tc2 = st.columns(2)
            tx = tc1.slider("X (km):", 10.0, 90.0, 32.0, 2.0)
            ty = tc2.slider("Y (km):", 10.0, 90.0, 58.0, 2.0)
            new_cmd = DeployThreatCommand(sim, t_type, t_id, tx, ty)

        st.caption(f"**Önizleme:** `{new_cmd.__class__.__name__}` — {new_cmd.description}")

        ab1, ab2 = st.columns(2)
        if ab1.button("➕ Kuyruğa Ekle (Enqueue)", use_container_width=True):
            invoker.enqueue(new_cmd)
            st.session_state["cmd_feedback"] = (True, f"📥 Kuyruğa eklendi: {new_cmd.name}")
            st.rerun()
        if ab2.button("⚡ Hemen Yürüt (Execute)", type="primary", use_container_width=True):
            rec = invoker.execute_now(new_cmd)
            st.session_state["cmd_feedback"] = (
                rec.success,
                f"{'✅ Yürütüldü' if rec.success else '❌ Hata'}: {rec.command_name} -> {rec.detail}",
            )
            st.rerun()

        st.divider()
        st.subheader("2. 📦 Hazır Makro Görevler (`MacroMissionCommand`)")
        st.caption(
            "Birden fazla komutu tek bir atomik bileşik komut olarak yürütür; tek `Undo` ile "
            "tüm adımlar ters sırayla geri alınır."
        )

        if st.button("🚀 Makro 1: Kalkış + Seyir + Radar Kaçınma + 2 Adım Uç", use_container_width=True):
            macro1 = MacroMissionCommand(
                "Tam Kalkış ve Kaçınma",
                [
                    FlightPhaseCommand(sim, FlightCommands.TAKE_OFF),
                    FlightPhaseCommand(sim, FlightCommands.CLIMB_TO_CRUISE),
                    SwitchStrategyCommand(sim, "RADAR_EVASION"),
                    AdvanceRouteCommand(sim, steps=2, auto_lifecycle=False, step_distance_km=18.0),
                ],
            )
            rec = invoker.execute_now(macro1)
            st.session_state["cmd_feedback"] = (rec.success, f"📦 {rec.detail}")
            st.rerun()

        if st.button("🟣 Makro 2: EW Jammer Üret + AntiJam Aç + Loitering Tarama", use_container_width=True):
            macro2 = MacroMissionCommand(
                "EW Karşı Tedbir & Bölge Tarama",
                [
                    DeployThreatCommand(
                        sim, "EW_JAMMER", f"EW-M{len(sim.dynamic_threats) + 1}", 50.0, 25.0, 13.0
                    ),
                    ToggleTelemetryLayerCommand(sim, "AntiJammingDecorator", enable=True),
                    SwitchStrategyCommand(sim, "LOITERING_SEARCH"),
                ],
            )
            rec = invoker.execute_now(macro2)
            st.session_state["cmd_feedback"] = (rec.success, f"📦 {rec.detail}")
            st.rerun()

        if st.button("🧪 Atomik Rollback Testi (Hatalı Ara Adımlı Makro)", use_container_width=True):
            sim.reset_flight_position()
            bad_macro = MacroMissionCommand(
                "Rollback Doğrulama Testi",
                [
                    FlightPhaseCommand(sim, FlightCommands.TAKE_OFF),
                    FlightPhaseCommand(sim, FlightCommands.ENTER_MISSION_ZONE),  # TAKE_OFF'tan geçersiz!
                ],
            )
            rec = invoker.execute_now(bad_macro)
            st.session_state["cmd_feedback"] = (
                False,
                f"🔄 Atomik Rollback Kanıtı: 2. adım reddedildiği için 1. adım (TAKE_OFF) otomatik geri alındı! "
                f"Aktif Faz: `{sim.flight_controller.current_phase_name}` | Detay: {rec.detail}",
            )
            st.rerun()

    with col_exec:
        st.subheader("3. Kuyruk Yürütme ve Canlı Undo / Redo Kontrolü")
        ex1, ex2, ex3, ex4, ex5 = st.columns(5)

        if ex1.button(
            "▶️ Sıradakini Yürüt",
            type="primary",
            use_container_width=True,
            disabled=status["pending_count"] == 0,
        ):
            rec = invoker.execute_next()
            if rec:
                st.session_state["cmd_feedback"] = (rec.success, f"▶️ {rec.command_name}: {rec.detail}")
            st.rerun()

        if ex2.button(
            "⏩ Tüm Kuyruğu Yürüt",
            use_container_width=True,
            disabled=status["pending_count"] == 0,
        ):
            recs = invoker.execute_all_queued()
            ok_cnt = sum(1 for r in recs if r.success)
            st.session_state["cmd_feedback"] = (
                ok_cnt == len(recs),
                f"⏩ Kuyruk çalıştırıldı: {ok_cnt}/{len(recs)} komut başarıyla tamamlandı.",
            )
            st.rerun()

        if ex3.button(
            "↩️ Geri Al (Undo)",
            use_container_width=True,
            disabled=status["undo_depth"] == 0,
        ):
            try:
                rec = invoker.undo_last()
                st.session_state["cmd_feedback"] = (True, f"↩️ Geri Alındı: {rec.command_name} -> {rec.detail}")
            except CommandExecutionError as exc:
                st.session_state["cmd_feedback"] = (False, str(exc))
            st.rerun()

        if ex4.button(
            "↪️ Yinele (Redo)",
            use_container_width=True,
            disabled=status["redo_depth"] == 0,
        ):
            try:
                rec = invoker.redo_last()
                st.session_state["cmd_feedback"] = (True, f"↪️ Yinelendi: {rec.command_name} -> {rec.detail}")
            except CommandExecutionError as exc:
                st.session_state["cmd_feedback"] = (False, str(exc))
            st.rerun()

        if ex5.button(
            "🧹 Kuyruğu Temizle",
            use_container_width=True,
            disabled=status["pending_count"] == 0,
        ):
            invoker.clear_queue()
            st.rerun()

        # Canlı 2B Harita (Undo/Redo etkisini anında görmek için)
        if sim.last_route_plan is not None:
            fig_live = create_route_map_2d_chart(
                route_plans=[sim.last_route_plan],
                restricted_zones=sim.restricted_zones,
                active_strategy_name=sim.last_route_plan.strategy_name,
                uav_position=sim.uav_position,
                uav_heading_deg=sim.heading_deg,
                flight_trail=sim.flight_trail,
                sensor_fov_range_km=sim.sensor_fov_range_km,
                sensor_fov_half_angle_deg=sim.sensor_fov_half_angle_deg,
            )
            st.plotly_chart(fig_live, use_container_width=True)

    st.divider()

    # Alt Bölüm: Kuyruk, Undo/Redo Yığınları ve Denetim Kaydı Sekmeleri
    tab_q, tab_stacks, tab_audit = st.tabs(
        [
            f"📥 Bekleyen Kuyruk ({status['pending_count']})",
            f"📚 Undo ({status['undo_depth']}) / Redo ({status['redo_depth']}) Yığınları",
            f"📜 Komut Denetim Kaydı ({status['total_audit_records']})",
        ]
    )

    with tab_q:
        if not invoker.pending_queue:
            st.info("Bekleyen kuyrukta komut yok. Sol panelden 'Kuyruğa Ekle' ile görev adımları dizin.")
        else:
            st.dataframe(
                [
                    {
                        "Sıra (FIFO)": idx + 1,
                        "Komut Sınıfı": c.__class__.__name__,
                        "Komut Adı": c.name,
                        "Açıklama": c.description,
                    }
                    for idx, c in enumerate(invoker.pending_queue)
                ],
                use_container_width=True,
                hide_index=True,
            )

    with tab_stacks:
        sc1, sc2 = st.columns(2)
        with sc1:
            st.markdown("#### ↩️ Undo Yığını (Tepeden Aşağıya LIFO)")
            if not invoker.undo_stack:
                st.caption("Henüz yürütülmüş komut yok.")
            else:
                st.dataframe(
                    [
                        {"Öncelik": idx + 1, "Sınıf": c.__class__.__name__, "Komut": c.name}
                        for idx, c in enumerate(reversed(invoker.undo_stack))
                    ],
                    use_container_width=True,
                    hide_index=True,
                )
        with sc2:
            st.markdown("#### ↪️ Redo Yığını (Tepeden Aşağıya LIFO)")
            if not invoker.redo_stack:
                st.caption("Geri alınmış komut bulunmuyor.")
            else:
                st.dataframe(
                    [
                        {"Öncelik": idx + 1, "Sınıf": c.__class__.__name__, "Komut": c.name}
                        for idx, c in enumerate(reversed(invoker.redo_stack))
                    ],
                    use_container_width=True,
                    hide_index=True,
                )

    with tab_audit:
        if not invoker.audit_log:
            st.info("Henüz yürütülen veya geri alınan komut kaydı bulunmuyor.")
        else:
            st.dataframe(
                [
                    {
                        "Saat (UTC)": r.timestamp_utc,
                        "İşlem": r.action,
                        "Sınıf": r.command_class,
                        "Komut": r.command_name,
                        "Sonuç": "✅ BAŞARILI" if r.success else "❌ HATA",
                        "Detay": r.detail,
                    }
                    for r in reversed(invoker.audit_log[-30:])
                ],
                use_container_width=True,
                hide_index=True,
            )
