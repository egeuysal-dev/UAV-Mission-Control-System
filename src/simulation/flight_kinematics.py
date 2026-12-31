"""
Sentetik 2B İHA Uçuş Kinematiği ve Rota İnterpolasyon Yardımcıları.

`MissionSimulator` orkestratörünün tek sorumluluk ilkesini (SRP) korumak için
pusula açısı, ana yön dönüşümü, rota üzerinde mesafe bazlı nokta interpolasyonu
ve acil eve dönüş (RTB) vektör ilerleme hesaplarını izole eder.
"""

from __future__ import annotations

import math
from typing import Tuple

from src.models.navigation_models import Point2D, RoutePlan


def compute_bearing_deg(p1: Point2D, p2: Point2D) -> float:
    """İki 2B nokta arasındaki pusula açısını (0°=Kuzey, 90°=Doğu) hesaplar."""
    dx = p2.x_km - p1.x_km
    dy = p2.y_km - p1.y_km
    if abs(dx) <= 1e-6 and abs(dy) <= 1e-6:
        return 0.0
    return round(math.degrees(math.atan2(dx, dy)) % 360.0, 1)


def cardinal_direction(heading_deg: float) -> str:
    """Derece cinsinden pusula açısını 8 ana/ara yöne (K, KD, D, GD...) çevirir."""
    directions = ["K", "KD", "D", "GD", "G", "GB", "B", "KB"]
    idx = int(((heading_deg + 22.5) % 360.0) // 45.0)
    return directions[idx]


def interpolate_point_on_route(
    plan: RoutePlan,
    distance_km: float,
) -> Tuple[Point2D, float, int]:
    """
    Verilen `RoutePlan` üzerinde başlangıçtan itibaren `distance_km` mesafedeki
    2B koordinatı, aktif segmentin pusula açısını (`heading_deg`) ve aktif
    waypoint indeksini döndürür.
    """
    wps = plan.waypoints
    if not wps:
        return Point2D(0.0, 0.0, "İHA"), 0.0, 0
    if len(wps) == 1 or distance_km <= 0.0:
        hdg = compute_bearing_deg(wps[0], wps[1]) if len(wps) >= 2 else 0.0
        return (
            Point2D(round(wps[0].x_km, 2), round(wps[0].y_km, 2), "İHA Konumu"),
            hdg,
            0,
        )

    remaining = distance_km
    for idx in range(len(wps) - 1):
        p1 = wps[idx]
        p2 = wps[idx + 1]
        seg_len = p1.distance_to(p2)
        if seg_len <= 1e-6:
            continue
        if remaining <= seg_len or idx == len(wps) - 2:
            ratio = min(1.0, max(0.0, remaining / seg_len))
            ix = round(p1.x_km + ratio * (p2.x_km - p1.x_km), 2)
            iy = round(p1.y_km + ratio * (p2.y_km - p1.y_km), 2)
            hdg = compute_bearing_deg(p1, p2)
            return Point2D(ix, iy, f"İHA (Seg {idx + 1})"), hdg, idx
        remaining -= seg_len

    last_wp = wps[-1]
    prev_wp = wps[-2]
    return (
        Point2D(round(last_wp.x_km, 2), round(last_wp.y_km, 2), "Hedefe Ulaşıldı"),
        compute_bearing_deg(prev_wp, last_wp),
        len(wps) - 2,
    )


def step_toward_home(
    current_pos: Point2D,
    home_point: Point2D,
    step_km: float,
    current_heading_deg: float,
) -> Tuple[Point2D, float]:
    """Acil Eve Dönüş (RTB) fazında İHA'yı doğrudan Ana Üsse doğru bir adım ilerletir."""
    dist_to_home = current_pos.distance_to(home_point)
    if dist_to_home <= 0.25:
        return (
            Point2D(home_point.x_km, home_point.y_km, "Üsse Dönüldü (RTB)"),
            current_heading_deg,
        )
    hdg = compute_bearing_deg(current_pos, home_point)
    ratio = min(1.0, step_km / dist_to_home)
    nx = round(current_pos.x_km + ratio * (home_point.x_km - current_pos.x_km), 2)
    ny = round(current_pos.y_km + ratio * (home_point.y_km - current_pos.y_km), 2)
    return Point2D(nx, ny, "İHA (Acil RTB)"), hdg
