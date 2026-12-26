"""Aviyonik kokpit PFD kadranları, uçuş dinamikleri ve canlı State diyagramı grafikleri."""

from __future__ import annotations

import math
from typing import Any, Dict

import plotly.graph_objects as go

from src.patterns.state import FlightController
from ui.components.charts.theme_constants import DARK_BG, GRID_COLOR, PAPER_BG, TEXT_COLOR


def create_avionics_gauges_chart(hud: Dict[str, Any]) -> go.Figure:
    """
    Canlı Uçuş Göstergeleri (Avionics PFD Cluster):
    Hava Hızı (IAS knots), İrtifa (ALT m/ft), Motor İtkisi (THR %) ve Kalan Yakıt (FUEL %/kg)
    değerlerini gerçek zamanlı 4'lü dairesel havacılık kadranı (`go.Indicator`) olarak çizer.
    """
    fig = go.Figure()

    # 1. Kadran: Hava Hızı (Airspeed — knots)
    fig.add_trace(
        go.Indicator(
            mode="gauge+number",
            value=float(hud["airspeed_knots"]),
            number={"suffix": " kts", "font": {"size": 22, "color": "#38bdf8"}},
            title={
                "text": "HAVA HIZI (IAS)<br><span style='font-size:11px;color:#94a3b8'>Seyir Zarbı: 60–145 kts</span>",
                "font": {"size": 13, "color": TEXT_COLOR},
            },
            domain={"x": [0.00, 0.22], "y": [0.05, 0.82]},
            gauge={
                "axis": {"range": [0, 180], "tickwidth": 1, "tickcolor": "#64748b"},
                "bar": {"color": "#38bdf8", "thickness": 0.32},
                "bgcolor": DARK_BG,
                "borderwidth": 1,
                "bordercolor": "#334155",
                "steps": [
                    {"range": [0, 60], "color": "rgba(100, 116, 139, 0.25)"},
                    {"range": [60, 145], "color": "rgba(16, 185, 129, 0.22)"},
                    {"range": [145, 165], "color": "rgba(245, 158, 11, 0.28)"},
                    {"range": [165, 180], "color": "rgba(239, 68, 68, 0.32)"},
                ],
                "threshold": {
                    "line": {"color": "#ef4444", "width": 3},
                    "thickness": 0.8,
                    "value": 165,
                },
            },
        )
    )

    # 2. Kadran: İrtifa (Altimeter — metre & feet)
    fig.add_trace(
        go.Indicator(
            mode="gauge+number",
            value=float(hud["altitude_m"]),
            number={"suffix": " m", "valueformat": ".0f", "font": {"size": 22, "color": "#22c55e"}},
            title={
                "text": f"İRTİFA (ALT)<br><span style='font-size:11px;color:#94a3b8'>{hud['altitude_ft']:,} ft MSL</span>",
                "font": {"size": 13, "color": TEXT_COLOR},
            },
            domain={"x": [0.26, 0.48], "y": [0.05, 0.82]},
            gauge={
                "axis": {"range": [0, 8000], "tickwidth": 1, "tickcolor": "#64748b"},
                "bar": {"color": "#22c55e", "thickness": 0.32},
                "bgcolor": DARK_BG,
                "borderwidth": 1,
                "bordercolor": "#334155",
                "steps": [
                    {"range": [0, 1500], "color": "rgba(56, 189, 248, 0.18)"},
                    {"range": [1500, 6500], "color": "rgba(34, 197, 94, 0.22)"},
                    {"range": [6500, 8000], "color": "rgba(245, 158, 11, 0.28)"},
                ],
                "threshold": {
                    "line": {"color": "#38bdf8", "width": 3},
                    "thickness": 0.8,
                    "value": 6000,
                },
            },
        )
    )

    # 3. Kadran: Motor İtkisi (Throttle — %)
    fig.add_trace(
        go.Indicator(
            mode="gauge+number",
            value=float(hud["throttle_pct"]),
            number={"suffix": "%", "valueformat": ".0f", "font": {"size": 22, "color": "#f59e0b"}},
            title={
                "text": f"MOTOR İTKİSİ (THR)<br><span style='font-size:11px;color:#94a3b8'>Faz: {hud['flight_phase']}</span>",
                "font": {"size": 13, "color": TEXT_COLOR},
            },
            domain={"x": [0.52, 0.74], "y": [0.05, 0.82]},
            gauge={
                "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": "#64748b"},
                "bar": {"color": "#f59e0b", "thickness": 0.32},
                "bgcolor": DARK_BG,
                "borderwidth": 1,
                "bordercolor": "#334155",
                "steps": [
                    {"range": [0, 25], "color": "rgba(100, 116, 139, 0.22)"},
                    {"range": [25, 80], "color": "rgba(16, 185, 129, 0.22)"},
                    {"range": [80, 92], "color": "rgba(245, 158, 11, 0.28)"},
                    {"range": [92, 100], "color": "rgba(239, 68, 68, 0.35)"},
                ],
                "threshold": {
                    "line": {"color": "#ef4444", "width": 3},
                    "thickness": 0.8,
                    "value": 95,
                },
            },
        )
    )

    # 4. Kadran: Kalan Yakıt (Fuel — % & kg)
    fuel_val = float(hud["fuel_pct"])
    fuel_bar_color = "#10b981" if fuel_val > 35 else ("#f59e0b" if fuel_val > 15 else "#ef4444")
    fig.add_trace(
        go.Indicator(
            mode="gauge+number",
            value=fuel_val,
            number={"suffix": "%", "valueformat": ".0f", "font": {"size": 22, "color": fuel_bar_color}},
            title={
                "text": (
                    f"KALAN YAKIT (FUEL)<br><span style='font-size:11px;color:#94a3b8'>"
                    f"{hud['fuel_remaining_kg']:.0f} / {hud['fuel_initial_kg']:.0f} kg</span>"
                ),
                "font": {"size": 13, "color": TEXT_COLOR},
            },
            domain={"x": [0.78, 1.00], "y": [0.05, 0.82]},
            gauge={
                "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": "#64748b"},
                "bar": {"color": fuel_bar_color, "thickness": 0.32},
                "bgcolor": DARK_BG,
                "borderwidth": 1,
                "bordercolor": "#334155",
                "steps": [
                    {"range": [0, 15], "color": "rgba(239, 68, 68, 0.35)"},
                    {"range": [15, 35], "color": "rgba(245, 158, 11, 0.28)"},
                    {"range": [35, 100], "color": "rgba(16, 185, 129, 0.20)"},
                ],
                "threshold": {
                    "line": {"color": "#ef4444", "width": 3},
                    "thickness": 0.8,
                    "value": 15,
                },
            },
        )
    )

    fig.update_layout(
        height=215,
        margin=dict(l=20, r=20, t=35, b=10),
        paper_bgcolor=PAPER_BG,
        plot_bgcolor=DARK_BG,
        font=dict(color=TEXT_COLOR),
    )
    return fig


def create_flight_dynamics_chart(controller: FlightController) -> go.Figure:
    """
    State Kalıbı: Uçuş kontrolcüsünün durum geçiş geçmişindeki irtifa (m),
    hız (knot) ve motor itkisi (%) değişimini görselleştirir.
    """
    history = controller.get_transition_history()
    accepted_steps = [h for h in history if h.accepted]

    if not accepted_steps:
        steps_x = ["Başlangıç (PREFLIGHT_IDLE)"]
        altitudes = [controller.altitude_m]
        speeds = [controller.speed_knots]
        throttles = [controller.throttle_pct]
    else:
        steps_x = ["0: IDLE"] + [
            f"{idx + 1}: {item.current_phase}" for idx, item in enumerate(accepted_steps)
        ]
        altitudes = [0.0] + [item.altitude_m for item in accepted_steps]
        speeds = [0.0] + [item.speed_knots for item in accepted_steps]
        throttles = [12.0] + [item.throttle_pct for item in accepted_steps]

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=steps_x,
            y=altitudes,
            mode="lines+markers",
            name="İrtifa (m)",
            line=dict(color="#38bdf8", width=3),
            marker=dict(size=9),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=steps_x,
            y=speeds,
            mode="lines+markers",
            name="Hız (knot)",
            yaxis="y2",
            line=dict(color="#22c55e", width=2.5, dash="dot"),
            marker=dict(size=8),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=steps_x,
            y=throttles,
            mode="lines+markers",
            name="Motor İtkisi (%)",
            yaxis="y2",
            line=dict(color="#f59e0b", width=2.5),
            marker=dict(size=8),
        )
    )

    fig.update_layout(
        title="Uçuş Fazı Geçişlerine Göre İrtifa, Hız ve Motor Tepkisi",
        xaxis=dict(title="Durum Geçiş Adımı", gridcolor=GRID_COLOR),
        yaxis=dict(title="İrtifa (m)", range=[-200, 7000], gridcolor=GRID_COLOR),
        yaxis2=dict(
            title="Hız (kts) / Motor (%)",
            overlaying="y",
            side="right",
            range=[0, 200],
            showgrid=False,
        ),
        height=340,
        margin=dict(l=30, r=30, t=50, b=30),
        paper_bgcolor=PAPER_BG,
        plot_bgcolor=DARK_BG,
        font=dict(color=TEXT_COLOR),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
    )
    return fig


def create_state_machine_graph_chart(controller: FlightController) -> go.Figure:
    """
    Öneri G — Canlı Vurgulanan Durum Makinesi (Interactive State Machine Graph):
    GoF State kalıbındaki 5 uçuş durumunu (`PREFLIGHT_IDLE`, `TAKE_OFF`, `CRUISE`,
    `COMBAT`, `EMERGENCY_RETURN`) düğüm-ok grafiği olarak çizer; o an aktif olan
    durumu ve o durumdan izin verilen geçiş oklarını canlı olarak vurgular.
    """
    active_phase = controller.current_phase_name
    nodes = {
        "PREFLIGHT_IDLE": (0.0, 2.3, "PREFLIGHT_IDLE\n(Yerde Bekleme)", "#64748b"),
        "TAKE_OFF": (2.7, 2.3, "TAKE_OFF\n(Kalkış / 600m)", "#0284c7"),
        "CRUISE": (5.4, 2.3, "CRUISE\n(Seyir / 6000m)", "#10b981"),
        "COMBAT": (8.1, 2.3, "COMBAT\n(Görev / 4500m)", "#f97316"),
        "EMERGENCY_RETURN": (4.05, 0.35, "EMERGENCY_RETURN\n(Acil Eve Dönüş RTB)", "#ef4444"),
    }

    # (source, target, label, is_emergency_edge, curve_y_offset)
    edges = [
        ("PREFLIGHT_IDLE", "TAKE_OFF", "TAKE_OFF", False, 0.0),
        ("TAKE_OFF", "CRUISE", "CLIMB_TO_CRUISE", False, 0.0),
        ("CRUISE", "COMBAT", "ENTER_MISSION_ZONE", False, 0.25),
        ("COMBAT", "CRUISE", "EXIT_MISSION_ZONE", False, -0.25),
        ("CRUISE", "PREFLIGHT_IDLE", "LAND_AND_PARKING", False, 0.72),
        ("TAKE_OFF", "EMERGENCY_RETURN", "trigger_emergency", True, 0.0),
        ("CRUISE", "EMERGENCY_RETURN", "trigger_emergency", True, 0.0),
        ("COMBAT", "EMERGENCY_RETURN", "trigger_emergency", True, 0.0),
        ("EMERGENCY_RETURN", "PREFLIGHT_IDLE", "LAND_AND_PARKING", False, 0.0),
    ]

    fig = go.Figure()
    annotations = []

    for src, dst, lbl, is_emg, y_off in edges:
        x0, y0, _, _ = nodes[src]
        x1, y1, _, _ = nodes[dst]
        is_from_active = src == active_phase

        if is_from_active:
            edge_color = "#ef4444" if is_emg else "#22c55e"
            edge_width = 3.2
        else:
            edge_color = "rgba(239, 68, 68, 0.32)" if is_emg else "rgba(148, 163, 184, 0.35)"
            edge_width = 1.6

        if abs(y_off) > 0.01:
            # Çift yönlü veya uzun dönüş okları için 3 noktalı kavisli çizgi
            xm = (x0 + x1) / 2.0
            ym = (y0 + y1) / 2.0 + y_off
            fig.add_trace(
                go.Scatter(
                    x=[x0, xm, x1],
                    y=[y0, ym, y1],
                    mode="lines",
                    line=dict(
                        color=edge_color,
                        width=edge_width,
                        shape="spline",
                        dash="dash" if is_emg else "solid",
                    ),
                    showlegend=False,
                    hoverinfo="text",
                    hovertext=f"{src} ➡️ {dst} ({lbl})",
                )
            )
            annotations.append(
                dict(
                    x=xm,
                    y=ym + (0.14 if y_off > 0 else -0.14),
                    text=f"<b>{lbl}</b>" if is_from_active else lbl,
                    showarrow=False,
                    font=dict(
                        size=9.5 if is_from_active else 8.5,
                        color="#86efac" if (is_from_active and not is_emg) else ("#fca5a5" if is_emg else "#94a3b8"),
                    ),
                )
            )
        else:
            # Düz yönlü ok (düğüm sınırlarından biraz içeride başlat/bitir)
            dx = x1 - x0
            dy = y1 - y0
            dist = max(0.01, math.hypot(dx, dy))
            ux, uy = dx / dist, dy / dist
            ax, ay = x0 + ux * 0.58, y0 + uy * 0.32
            bx, by = x1 - ux * 0.58, y1 - uy * 0.32

            annotations.append(
                dict(
                    x=bx,
                    y=by,
                    ax=ax,
                    ay=ay,
                    xref="x",
                    yref="y",
                    axref="x",
                    ayref="y",
                    showarrow=True,
                    arrowhead=3,
                    arrowsize=1.25,
                    arrowwidth=edge_width,
                    arrowcolor=edge_color,
                )
            )
            annotations.append(
                dict(
                    x=(ax + bx) / 2.0,
                    y=(ay + by) / 2.0 + (0.15 if not is_emg else -0.08),
                    text=f"<b>{lbl}</b>" if is_from_active else lbl,
                    showarrow=False,
                    font=dict(
                        size=9.5 if is_from_active else 8.5,
                        color="#86efac" if (is_from_active and not is_emg) else ("#fca5a5" if is_emg else "#94a3b8"),
                    ),
                )
            )

    # Durum Düğümlerini (State Nodes) Çiz
    for phase_key, (nx, ny, nlabel, base_col) in nodes.items():
        is_active = phase_key == active_phase
        if is_active:
            # Aktif durum için dış parlama halkası (Halo)
            fig.add_trace(
                go.Scatter(
                    x=[nx],
                    y=[ny],
                    mode="markers",
                    marker=dict(
                        size=62,
                        color="rgba(239, 68, 68, 0.28)"
                        if phase_key == "EMERGENCY_RETURN"
                        else "rgba(34, 197, 94, 0.28)",
                        line=dict(
                            width=2.5,
                            color="#ef4444" if phase_key == "EMERGENCY_RETURN" else "#22c55e",
                        ),
                    ),
                    showlegend=False,
                    hoverinfo="skip",
                )
            )

        fig.add_trace(
            go.Scatter(
                x=[nx],
                y=[ny],
                mode="markers+text",
                name=phase_key,
                text=[f"<b>★ {nlabel}</b>" if is_active else nlabel],
                textposition="middle center",
                textfont=dict(
                    size=10.5 if is_active else 9.5,
                    color="#ffffff" if is_active else "#cbd5e1",
                ),
                marker=dict(
                    size=48 if is_active else 40,
                    color=base_col if is_active else "#1e293b",
                    line=dict(
                        width=3.5 if is_active else 1.8,
                        color="#ffffff" if is_active else base_col,
                    ),
                ),
                hovertext=f"Durum: {phase_key} ({'AKTİF' if is_active else 'Pasif'})",
                hoverinfo="text",
                showlegend=False,
            )
        )

    fig.update_layout(
        title=f"🔀 Canlı Uçuş Durum Makinesi Diyagramı (Aktif Durum: {active_phase})",
        xaxis=dict(range=[-1.1, 9.2], showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(range=[-0.35, 3.35], showgrid=False, zeroline=False, showticklabels=False),
        annotations=annotations,
        height=315,
        margin=dict(l=15, r=15, t=46, b=15),
        paper_bgcolor=PAPER_BG,
        plot_bgcolor=DARK_BG,
        font=dict(color=TEXT_COLOR),
    )
    return fig
