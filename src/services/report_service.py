"""
Uygulama Servisi 2 — Görev Sonu Raporu (After-Action Report / JSON) ve CSV Dışa Aktarım Servisi.
"""

from __future__ import annotations

import csv
import io
from typing import TYPE_CHECKING, Any, Dict

from src.utils.logger import system_logger

if TYPE_CHECKING:
    from src.simulation.mission_simulator import MissionSimulator


class MissionReportService:
    """
    Simülasyon durumunu JSON Görev Sonu Raporu (AAR) ve CSV olay günlüğü
    formatlarına dönüştüren uygulama servisi.
    """

    @staticmethod
    def build_after_action_report(simulator: MissionSimulator) -> Dict[str, Any]:
        """Tüm 9 GoF kalıbının güncel durumunu yapısal bir AAR sözlüğünde toplar."""
        return {
            "report_title": "İHA Görev ve Uçuş Kontrol Yazılımı — Görev Sonu Raporu (AAR)",
            "hud_telemetry": simulator.get_hud_telemetry(),
            "builder_platform": simulator.active_platform.to_summary_dict(),
            "aerodynamic_performance": simulator.active_platform.get_performance_metrics(),
            "state_flight_controller": {
                "summary": simulator.flight_controller.get_status_summary(),
                "transition_history": [
                    {
                        "command": h.command,
                        "accepted": h.accepted,
                        "previous_phase": h.previous_phase,
                        "current_phase": h.current_phase,
                        "altitude_m": h.altitude_m,
                        "speed_knots": h.speed_knots,
                        "throttle_pct": h.throttle_pct,
                        "message": h.message,
                    }
                    for h in simulator.flight_controller.get_transition_history()
                ],
            },
            "strategy_navigation": (
                {
                    "strategy_name": simulator.last_route_plan.strategy_name,
                    "strategy_title": simulator.last_route_plan.strategy_title,
                    "total_distance_km": simulator.last_route_plan.total_distance_km,
                    "recommended_altitude_m": simulator.last_route_plan.recommended_altitude_m,
                    "is_safe": simulator.last_route_plan.is_safe,
                    "route_distance_traveled_km": simulator.route_distance_traveled_km,
                    "route_progress_pct": simulator.route_progress_pct,
                    "flight_trail_points": [
                        {"x_km": pt.x_km, "y_km": pt.y_km, "label": pt.label}
                        for pt in simulator.flight_trail
                    ],
                }
                if simulator.last_route_plan
                else None
            ),
            "adapter_targets": [t.to_dict() for t in simulator.last_targets],
            "decorator_telemetry": (
                {
                    "wrapping_expression": simulator.last_telemetry_packet.wrapping_expression,
                    "wrapping_chain": list(simulator.last_telemetry_packet.wrapping_chain),
                    "original_size_bytes": simulator.last_telemetry_packet.original_size_bytes,
                    "final_size_bytes": simulator.last_telemetry_packet.final_size_bytes,
                }
                if simulator.last_telemetry_packet
                else None
            ),
            "factory_dynamic_threats": [t.to_dict() for t in simulator.dynamic_threats],
            "command_invoker_summary": simulator.command_invoker.get_status_summary(),
            "composite_fleet_tree": simulator.fleet_root.to_tree_dict(),
            "system_events": [
                {
                    "timestamp_utc": ev.timestamp,
                    "level": ev.level,
                    "module": ev.module,
                    "message": ev.message,
                }
                for ev in system_logger.get_events()
            ],
        }

    @staticmethod
    def export_events_csv() -> str:
        """Merkezi olay günlüğünü (`MissionEventLogger`) indirilebilir UTF-8 CSV metnine çevirir."""
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Timestamp_UTC", "Level", "Module", "Message"])
        for ev in system_logger.get_events():
            writer.writerow([ev.timestamp, ev.level, ev.module, ev.message])
        return output.getvalue()
