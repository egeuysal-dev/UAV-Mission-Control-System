"""Composite Kalıbı: Hiyerarşik İHA Filo Sunburst ve kol karşılaştırma grafikleri."""

from __future__ import annotations

import plotly.graph_objects as go

from src.patterns.composite import UAVSquadronComposite
from ui.components.charts.theme_constants import DARK_BG, GRID_COLOR, PAPER_BG, TEXT_COLOR


def create_fleet_hierarchy_sunburst_chart(
    fleet_root: UAVSquadronComposite,
    metric: str = "weight_kg",
) -> go.Figure:
    """
    Composite Kalıbı — Hiyerarşik İHA Filosu Sunburst Grafiği:
    `UAVSquadronComposite` -> alt kollar -> `UAVUnitLeaf` ağacını seçilen
    özyinelemeli metriğe (`weight_kg`, `fuel_kg`, `sensor_power_w`) göre çizer.
    """
    rows = fleet_root.to_flat_rows()
    metric_titles = {
        "weight_kg": ("Toplam Ağırlık (kg)", "kg"),
        "fuel_kg": ("Yakıt Kapasitesi (kg)", "kg"),
        "sensor_power_w": ("Sensör Güç Tüketimi (W)", "W"),
    }
    m_title, m_unit = metric_titles.get(metric, ("Toplam Ağırlık (kg)", "kg"))

    ids = [r["node_id"] for r in rows]
    labels = [r["label"] for r in rows]
    parents = [r["parent_id"] for r in rows]
    values = [max(0.1, float(r.get(metric, 0.0))) for r in rows]

    color_map = {
        "MIXED": "#0ea5e9",
        "RECON": "#10b981",
        "STRIKE": "#f97316",
        "EMPTY": "#475569",
    }
    colors = [color_map.get(r["mission_type"], "#6366f1") for r in rows]
    custom_hover = [
        (
            f"<b>{r['name']}</b> ({r['node_type']})<br>"
            f"Profil: {r['mission_type']} | İHA Sayısı: {r['unit_count']}<br>"
            f"Ağırlık: {r['weight_kg']:.1f} kg | Yakıt: {r['fuel_kg']:.1f} kg<br>"
            f"Sensör Gücü: {r['sensor_power_w']:.0f} W<br>"
            f"Aktif Emir: {r['current_order']}"
        )
        for r in rows
    ]

    fig = go.Figure(
        go.Sunburst(
            ids=ids,
            labels=labels,
            parents=parents,
            values=values,
            branchvalues="total",
            marker=dict(colors=colors, line=dict(color="#0b1120", width=2)),
            hovertext=custom_hover,
            hovertemplate="%{hovertext}<extra></extra>",
        )
    )
    fig.update_layout(
        title=f"🌳 Hiyerarşik Filo Ağacı Sunburst Dağılımı ({m_title})",
        height=440,
        margin=dict(l=15, r=15, t=50, b=15),
        paper_bgcolor=PAPER_BG,
        font=dict(color=TEXT_COLOR),
    )
    return fig


def create_fleet_squadron_comparison_chart(
    fleet_root: UAVSquadronComposite,
) -> go.Figure:
    """
    Composite Kalıbı — Üst Filoya Bağlı Kol / Birim Karşılaştırma Grafiği:
    Her doğrudan alt bileşenin özyinelemeli ağırlık, yakıt ve sensör gücünü karşılaştırır.
    """
    children = fleet_root.get_children()
    names = [f"{c.node_id}: {c.name}" for c in children]
    weights = [c.get_total_weight_kg() for c in children]
    fuels = [c.get_total_fuel_kg() for c in children]
    powers = [c.get_total_sensor_power_watts() for c in children]

    fig = go.Figure()
    fig.add_trace(go.Bar(name="Toplam Ağırlık (kg)", x=names, y=weights, marker_color="#38bdf8"))
    fig.add_trace(go.Bar(name="Toplam Yakıt (kg)", x=names, y=fuels, marker_color="#f59e0b"))
    fig.add_trace(go.Bar(name="Sensör Gücü (W)", x=names, y=powers, marker_color="#10b981"))

    fig.update_layout(
        barmode="group",
        title=f"📊 '{fleet_root.name}' Alt Kol / Birim Özyinelemeli Metrik Karşılaştırması",
        xaxis=dict(gridcolor=GRID_COLOR),
        yaxis=dict(title="Değer (kg / W)", gridcolor=GRID_COLOR),
        height=310,
        margin=dict(l=25, r=25, t=48, b=30),
        paper_bgcolor=PAPER_BG,
        plot_bgcolor=DARK_BG,
        font=dict(color=TEXT_COLOR),
        legend=dict(orientation="h", yanchor="bottom", y=-0.26, xanchor="center", x=0.5),
    )
    return fig
