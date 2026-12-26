"""Strategy ve Iterator Kalıpları: 2B sentetik taktik görev haritası, FOV konisi ve imleç haritası."""

from __future__ import annotations

import math
from typing import Optional, Sequence

import plotly.graph_objects as go

from src.models.navigation_models import Point2D, RestrictedZone, RoutePlan
from src.models.sensor_models import TargetData
from ui.components.charts.theme_constants import DARK_BG, GRID_COLOR, PAPER_BG, TEXT_COLOR


def create_route_map_2d_chart(
    route_plans: Sequence[RoutePlan],
    restricted_zones: Sequence[RestrictedZone],
    active_strategy_name: Optional[str] = None,
    uav_position: Optional[Point2D] = None,
    uav_heading_deg: Optional[float] = None,
    flight_trail: Optional[Sequence[Point2D]] = None,
    sensor_fov_range_km: float = 18.0,
    sensor_fov_half_angle_deg: float = 28.0,
    detected_targets: Optional[Sequence[TargetData]] = None,
) -> go.Figure:
    """
    Strategy Kalıbı + Canlı İHA Takibi:
    2B sentetik harita (100x100 km) üzerinde dairesel kısıtlı bölgeleri, seçilen
    rotaları, İHA'nın kat ettiği uçuş izini (`flight_trail`), ileri yönlü sensör
    tarama konisini (`FOV cone`), anlık İHA konumunu/yönünü ve algılanan hedefleri çizer.
    """
    fig = go.Figure()

    # 0. Taktik Sektör Kılavuz Çizgileri (Quadrant Grid)
    fig.add_vline(x=50.0, line_width=1, line_dash="dot", line_color="#334155")
    fig.add_hline(y=50.0, line_width=1, line_dash="dot", line_color="#334155")

    # 1. Kısıtlı Bölgeleri (RestrictedZone) dış erken-ihbar halkası + iç yasak bölge olarak çiz
    for zone in restricted_zones:
        theta_vals = [math.radians(deg) for deg in range(0, 365, 5)]
        outer_r = round(zone.radius_km * 1.22, 1)
        ox = [zone.center.x_km + outer_r * math.cos(t) for t in theta_vals]
        oy = [zone.center.y_km + outer_r * math.sin(t) for t in theta_vals]
        fig.add_trace(
            go.Scatter(
                x=ox,
                y=oy,
                mode="lines",
                line=dict(color="rgba(245, 158, 11, 0.55)", width=1.2, dash="dot"),
                name=f"Radar İhbar Halkası: {zone.zone_id} ({outer_r} km)",
                showlegend=False,
                hoverinfo="name",
            )
        )

        zx = [zone.center.x_km + zone.radius_km * math.cos(t) for t in theta_vals]
        zy = [zone.center.y_km + zone.radius_km * math.sin(t) for t in theta_vals]

        fig.add_trace(
            go.Scatter(
                x=zx,
                y=zy,
                fill="toself",
                fillcolor="rgba(239, 68, 68, 0.22)",
                line=dict(color="#ef4444", width=2, dash="dash"),
                name=f"Kısıtlı Bölge: {zone.zone_id} (R={zone.radius_km} km)",
                hoverinfo="name",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=[zone.center.x_km],
                y=[zone.center.y_km],
                mode="markers+text",
                text=[f"⚠️ {zone.zone_id}"],
                textposition="middle center",
                marker=dict(size=8, color="#ef4444", symbol="x"),
                showlegend=False,
            )
        )

    style_map = {
        "SHORTEST_PATH": {"color": "#f43f5e", "dash": "dot"},
        "RADAR_EVASION": {"color": "#10b981", "dash": "solid"},
        "LOITERING_SEARCH": {"color": "#38bdf8", "dash": "dashdot"},
    }

    # 2. Rota Planlarını Çiz
    for plan in route_plans:
        st_cfg = style_map.get(plan.strategy_name, {"color": "#a855f7", "dash": "solid"})
        is_highlighted = (
            active_strategy_name is None or plan.strategy_name == active_strategy_name
        )
        line_width = 3.5 if is_highlighted else 2.0
        opacity = 0.85 if is_highlighted else 0.45

        xs = [wp.x_km for wp in plan.waypoints]
        ys = [wp.y_km for wp in plan.waypoints]
        labels = [wp.label for wp in plan.waypoints]

        fig.add_trace(
            go.Scatter(
                x=xs,
                y=ys,
                mode="lines+markers+text" if is_highlighted else "lines+markers",
                name=f"{plan.strategy_title} ({plan.total_distance_km} km)",
                text=labels if is_highlighted else None,
                textposition="top center",
                opacity=opacity,
                line=dict(color=st_cfg["color"], width=line_width, dash=st_cfg["dash"]),
                marker=dict(size=8 if is_highlighted else 6, color=st_cfg["color"]),
            )
        )

    # 3. Başlangıç ve Hedef Noktalarını Vurgula
    if route_plans and route_plans[0].waypoints:
        start_pt = route_plans[0].waypoints[0]
        end_pt = route_plans[0].waypoints[-1]
        fig.add_trace(
            go.Scatter(
                x=[start_pt.x_km],
                y=[start_pt.y_km],
                mode="markers",
                name="Kalkış Üssü (Start)",
                marker=dict(size=15, color="#22c55e", symbol="star"),
            )
        )
        fig.add_trace(
            go.Scatter(
                x=[end_pt.x_km],
                y=[end_pt.y_km],
                mode="markers",
                name="Görev Hedefi (Target)",
                marker=dict(size=15, color="#eab308", symbol="diamond-tall"),
            )
        )

    # 4. Kat Edilen Uçuş İzi (Flight Trail / Breadcrumb)
    if flight_trail and len(flight_trail) >= 2:
        trail_x = [pt.x_km for pt in flight_trail]
        trail_y = [pt.y_km for pt in flight_trail]
        fig.add_trace(
            go.Scatter(
                x=trail_x,
                y=trail_y,
                mode="lines+markers",
                name="✈️ Kat Edilen Uçuş İzi (Flight Trail)",
                line=dict(color="#f59e0b", width=4.0),
                marker=dict(size=6, color="#fbbf24", symbol="circle"),
            )
        )

    # 5. Canlı İHA Konumu, Yön Vektörü ve İleri Sensör Tarama Konisi (FOV Cone)
    if uav_position is not None:
        hdg = uav_heading_deg if uav_heading_deg is not None else 45.0

        # Sensör Tarama Konisi (FOV Sector)
        cone_angles = [
            hdg - sensor_fov_half_angle_deg + (i * (2.0 * sensor_fov_half_angle_deg) / 20.0)
            for i in range(21)
        ]
        cone_x = [uav_position.x_km] + [
            uav_position.x_km + sensor_fov_range_km * math.sin(math.radians(a))
            for a in cone_angles
        ] + [uav_position.x_km]
        cone_y = [uav_position.y_km] + [
            uav_position.y_km + sensor_fov_range_km * math.cos(math.radians(a))
            for a in cone_angles
        ] + [uav_position.y_km]

        fig.add_trace(
            go.Scatter(
                x=cone_x,
                y=cone_y,
                fill="toself",
                fillcolor="rgba(56, 189, 248, 0.17)",
                line=dict(color="rgba(56, 189, 248, 0.65)", width=1.5, dash="dot"),
                name=f"📡 Sensör Tarama Konisi (FOV {sensor_fov_range_km:.0f} km)",
                hoverinfo="name",
            )
        )

        # Algılanan Sensör Hedeflerini İHA Konumuna Göre Harita Üzerinde Göster
        if detected_targets:
            tgt_x = [
                min(102.0, max(2.0, round(uav_position.x_km + t.cartesian_x_km * 0.55, 2)))
                for t in detected_targets
            ]
            tgt_y = [
                min(102.0, max(2.0, round(uav_position.y_km + t.cartesian_y_km * 0.55, 2)))
                for t in detected_targets
            ]
            tgt_labels = [f"🎯 {t.target_id}" for t in detected_targets]
            fig.add_trace(
                go.Scatter(
                    x=tgt_x,
                    y=tgt_y,
                    mode="markers+text",
                    name="🎯 Algılanan Sensör İzleri",
                    text=tgt_labels,
                    textposition="bottom center",
                    marker=dict(
                        size=11,
                        color="#f97316",
                        symbol="cross-thin",
                        line=dict(width=2.5, color="#fb923c"),
                    ),
                )
            )

        # Canlı İHA Sembolü (Pusula açısına göre döndürülmüş üçgen)
        fig.add_trace(
            go.Scatter(
                x=[uav_position.x_km],
                y=[uav_position.y_km],
                mode="markers+text",
                name=f"🛸 Aktif İHA ({uav_position.x_km:.1f}, {uav_position.y_km:.1f})",
                text=[f"🛸 İHA ({hdg:.0f}°)"],
                textposition="bottom right",
                textfont=dict(color="#38bdf8", size=12),
                marker=dict(
                    size=17,
                    color="#38bdf8",
                    symbol="triangle-up",
                    angle=hdg,
                    line=dict(width=2, color="#ffffff"),
                ),
            )
        )

    fig.update_layout(
        title="2B Sentetik Görev Haritası, Canlı İHA Konumu ve Sensör FOV Simülasyonu (100x100 km)",
        xaxis=dict(title="Doğu X Koordinatı (km)", range=[0, 105], gridcolor=GRID_COLOR),
        yaxis=dict(
            title="Kuzey Y Koordinatı (km)",
            range=[0, 105],
            gridcolor=GRID_COLOR,
            scaleanchor="x",
            scaleratio=1,
        ),
        height=540,
        margin=dict(l=30, r=30, t=50, b=30),
        paper_bgcolor=PAPER_BG,
        plot_bgcolor=DARK_BG,
        font=dict(color=TEXT_COLOR),
        legend=dict(orientation="h", yanchor="bottom", y=-0.24, xanchor="center", x=0.5),
    )
    return fig


def create_iterator_cursor_map_chart(
    route_plan: RoutePlan,
    restricted_zones: Sequence[RestrictedZone],
    visited_waypoints: Sequence[Point2D],
    current_waypoint: Optional[Point2D],
    policy_name: str,
) -> go.Figure:
    """
    Iterator Kalıbı — Rota Gezgini İmleç (Cursor) Haritası:
    `RouteWaypointCollection` gezgininin (İleri veya Tersine RTB) şu ana kadar
    ziyaret ettiği waypoint'leri ve aktif imlecin bulunduğu noktayı 2B haritada vurgular.
    """
    fig = create_route_map_2d_chart(
        route_plans=[route_plan],
        restricted_zones=restricted_zones,
        active_strategy_name=route_plan.strategy_name,
    )

    if visited_waypoints:
        fig.add_trace(
            go.Scatter(
                x=[p.x_km for p in visited_waypoints],
                y=[p.y_km for p in visited_waypoints],
                mode="lines+markers",
                name="🔁 Iterator Ziyaret İzi",
                line=dict(color="#f59e0b", width=4.5),
                marker=dict(size=10, color="#fbbf24", symbol="circle"),
            )
        )

    if current_waypoint is not None:
        fig.add_trace(
            go.Scatter(
                x=[current_waypoint.x_km],
                y=[current_waypoint.y_km],
                mode="markers+text",
                name=f"📍 Aktif İmleç ({current_waypoint.label})",
                text=[f"📍 CURSOR: {current_waypoint.label}"],
                textposition="bottom right",
                textfont=dict(color="#38bdf8", size=12),
                marker=dict(
                    size=18,
                    color="#38bdf8",
                    symbol="star",
                    line=dict(width=2, color="#ffffff"),
                ),
            )
        )

    fig.update_layout(
        title=f"🔁 Iterator Rota Gezgini — {policy_name}",
        height=470,
    )
    return fig
