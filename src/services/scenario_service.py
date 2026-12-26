"""
Uygulama Servisi 3 — Hazır Taktik Görev Senaryoları Orkestrasyon Servisi.

Birden fazla GoF tasarım kalıbının birlikte çalıştığı önceden tanımlı taktik
görev senaryolarını `MissionSimulator` üzerinden yürütür.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict

from src.patterns.adapter import (
    LegacyStanagRadarSDK,
    MissionComputer,
    StanagRadarAdapter,
    ThermalCameraAdapter,
    VendorThermalDevice,
)
from src.utils.logger import system_logger

if TYPE_CHECKING:
    from src.simulation.mission_simulator import MissionSimulator


class MissionScenarioService:
    """Tek tıkla çalıştırılabilen çoklu-kalıp taktik görev senaryolarını yönetir."""

    AVAILABLE_SCENARIOS = (
        "RECON_PATROL",
        "STRIKE_RADAR_EVASION",
        "EW_JAMMING_FAILSAFE_RTB",
    )

    @classmethod
    def run_scenario(
        cls,
        simulator: MissionSimulator,
        scenario_key: str,
    ) -> Dict[str, Any]:
        """Verilen anahtara karşılık gelen taktik görev senaryosunu uçtan uca çalıştırır."""
        simulator.reset_flight_position()

        if scenario_key == "RECON_PATROL":
            simulator.set_preset_platform("LONG_RECON")
            simulator.set_decorator_layers(
                layer_names=[
                    "CompressionDecorator",
                    "AesEncryptionDecorator",
                    "AntiJammingDecorator",
                ],
                frequency_band="SATCOM-Ku",
                simulate_interference=False,
            )
            simulator.switch_navigation_strategy_by_name("LOITERING_SEARCH")
            for _ in range(4):
                simulator.run_simulation_tick(
                    auto_evade_radar_threat=False,
                    auto_lifecycle=True,
                    step_distance_km=22.0,
                )
            summary_msg = (
                "🛰️ Senaryo 1 (Uzun Menzilli Keşif Devriyesi) tamamlandı: AKSUNGUR-R platformu "
                "LoiteringSearchStrategy ile serpantin taramaya girdi, tüm Decorator katmanları aktif."
            )

        elif scenario_key == "STRIKE_RADAR_EVASION":
            simulator.set_preset_platform("STD_STRIKE")
            simulator.set_decorator_layers(
                layer_names=[
                    "CompressionDecorator",
                    "AesEncryptionDecorator",
                    "AntiJammingDecorator",
                ],
                frequency_band="L-Band-Tactical",
                simulate_interference=True,
            )
            simulator.switch_navigation_strategy_by_name("SHORTEST_PATH")
            simulator.radar_adapter = StanagRadarAdapter(LegacyStanagRadarSDK())
            simulator.thermal_adapter = ThermalCameraAdapter(VendorThermalDevice())
            simulator.mission_computer = MissionComputer(
                [simulator.radar_adapter, simulator.thermal_adapter]
            )
            for _ in range(4):
                simulator.run_simulation_tick(
                    auto_evade_radar_threat=True,
                    auto_lifecycle=True,
                    step_distance_km=20.0,
                )
            summary_msg = (
                "⚡ Senaryo 2 (Ani Radar Tehdidi & Alçak İrtifa Kaçınma) tamamlandı: AKINCI-S "
                "ShortestPathStrategy ile kalktı; STANAG radarı yüksek güvenli RADAR_EMITTER tespit "
                "edince NavigationSystem otomatik olarak RadarEvasionStrategy'ye geçti!"
            )

        elif scenario_key == "EW_JAMMING_FAILSAFE_RTB":
            simulator.set_preset_platform("HEAVY_STRIKE")
            simulator.set_decorator_layers(
                layer_names=[
                    "CompressionDecorator",
                    "AesEncryptionDecorator",
                    "AntiJammingDecorator",
                ],
                frequency_band="SATCOM-Ku",
                simulate_interference=True,
            )
            simulator.switch_navigation_strategy_by_name("RADAR_EVASION")
            for _ in range(3):
                simulator.run_simulation_tick(
                    auto_evade_radar_threat=True,
                    auto_lifecycle=True,
                    step_distance_km=24.0,
                )
            simulator.current_fuel_kg = round(simulator.active_platform.fuel_weight_kg * 0.13, 1)
            for _ in range(2):
                simulator.run_simulation_tick(
                    auto_evade_radar_threat=True,
                    auto_lifecycle=True,
                    step_distance_km=18.0,
                )
            summary_msg = (
                "🚨 Senaryo 3 (EW Karıştırma & Kritik Yakıt Acil Eve Dönüş) tamamlandı: AKINCI-B "
                "elektronik karıştırma altında uçarken yakıt %15'in altına düştü, State Kalıbı "
                "otomatik EMERGENCY_RETURN fazına geçti ve İHA Ana Üsse yöneldi!"
            )
        else:
            raise ValueError(f"Bilinmeyen taktik senaryo: {scenario_key}")

        system_logger.info("Scenario", summary_msg)
        return {
            "scenario_key": scenario_key,
            "summary": summary_msg,
            "flight_phase": simulator.flight_controller.current_phase_name,
            "active_strategy": (
                simulator.last_route_plan.strategy_name if simulator.last_route_plan else "NONE"
            ),
            "uav_model": simulator.active_platform.model_name,
            "route_progress_pct": simulator.route_progress_pct,
        }
