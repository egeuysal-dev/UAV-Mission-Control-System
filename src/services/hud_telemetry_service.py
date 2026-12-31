"""
Uygulama Servisi 4 — Aviyonik Üst HUD Şeridi ve PFD Telemetri Özet Servisi.

`MissionSimulator` içindeki anlık platform, uçuş fazı, rota ve veri bağı
verilerinden Üst Telemetri Şeridi (`Top HUD Bar`) ve 4'lü PFD kadranları
için standart telemetri sözlüğü üretir.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, List

from src.simulation.flight_kinematics import cardinal_direction

if TYPE_CHECKING:
    from src.simulation.mission_simulator import MissionSimulator


class HudTelemetryService:
    """Anlık kokpit HUD ve PFD kadran verilerini hesaplayan uygulama servisi."""

    @staticmethod
    def build_hud_telemetry(simulator: MissionSimulator) -> Dict[str, Any]:
        """Üst HUD şeridi ve PFD kadranları için yapılandırılmış anlık verileri döndürür."""
        fc = simulator.flight_controller
        uav = simulator.active_platform
        initial_fuel = max(1.0, uav.fuel_weight_kg)
        fuel_pct = round(
            min(100.0, max(0.0, (simulator.current_fuel_kg / initial_fuel) * 100.0)),
            1,
        )

        hrs = simulator.mission_elapsed_seconds // 3600
        mins = (simulator.mission_elapsed_seconds % 3600) // 60
        secs = simulator.mission_elapsed_seconds % 60
        clock_str = f"T+{hrs:02d}:{mins:02d}:{secs:02d}"

        has_antijam = "AntiJammingDecorator" in simulator.decorator_layers
        has_aes = "AesEncryptionDecorator" in simulator.decorator_layers
        has_comp = "CompressionDecorator" in simulator.decorator_layers

        snr_db = (
            26.4
            if has_antijam
            else (14.2 if simulator.simulate_interference else 22.0)
        )
        altitude_ft = round(fc.altitude_m * 3.28084)

        sec_badges: List[str] = []
        if has_comp:
            sec_badges.append("ZLIB")
        if has_aes:
            sec_badges.append("AES-256-GCM")
        if has_antijam:
            sec_badges.append("CRC32/FEC")
        if not sec_badges:
            sec_badges.append("AÇIK RADYO (UNPROTECTED)")

        return {
            "mission_clock_str": clock_str,
            "uav_model": uav.model_name,
            "mission_type": uav.mission_type,
            "flight_phase": fc.current_phase_name,
            "phase_title": fc.state.display_title,
            "airspeed_knots": fc.speed_knots,
            "altitude_m": fc.altitude_m,
            "altitude_ft": altitude_ft,
            "throttle_pct": fc.throttle_pct,
            "fuel_remaining_kg": simulator.current_fuel_kg,
            "fuel_initial_kg": uav.fuel_weight_kg,
            "fuel_pct": fuel_pct,
            "heading_deg": simulator.heading_deg,
            "heading_cardinal": cardinal_direction(simulator.heading_deg),
            "datalink_band": simulator.frequency_band,
            "datalink_snr_db": snr_db,
            "security_badges": sec_badges,
            "gps_status": "3D FIX (15 SAT)",
            "bus_voltage_v": 28.4 if fc.throttle_pct > 0 else 24.2,
            "is_emergency": fc.current_phase_name == "EMERGENCY_RETURN",
            "emergency_reason": fc.emergency_reason,
            "uav_x_km": simulator.uav_position.x_km,
            "uav_y_km": simulator.uav_position.y_km,
            "route_progress_pct": simulator.route_progress_pct,
        }
