"""
9 GoF Tasarım Kalıbını (Builder, Adapter, Decorator, State, Strategy, Factory Method,
Command, Composite, Iterator) uçtan uca birleştiren merkezi simülasyon orkestratörü (`MissionSimulator`).

Kullanıcı arayüzünden (Streamlit) tamamen bağımsızdır; hem arayüz durumu
(session state) olarak hem de entegrasyon testlerinde doğrudan kullanılabilir.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

from src.models.flight_state_models import FlightCommands
from src.models.navigation_models import (
    DEFAULT_RESTRICTED_ZONES,
    Point2D,
    RestrictedZone,
    RoutePlan,
)
from src.models.sensor_models import TargetData
from src.models.telemetry_models import TelemetryMessage, TelemetryPacketResult
from src.patterns.adapter import (
    LegacyStanagRadarSDK,
    MissionComputer,
    StanagRadarAdapter,
    ThermalCameraAdapter,
    VendorThermalDevice,
)
from src.patterns.builder import (
    MissionPrepDirector,
    ReconUAVBuilder,
    StrikeUAVBuilder,
    UAVPlatform,
)
from src.patterns.command import MissionCommandInvoker
from src.patterns.composite import UAVSquadronComposite, build_default_uav_fleet
from src.patterns.decorator import (
    TelemetryChannel,
    build_telemetry_chain,
    remove_decorator_layer,
    wrap_telemetry_layer,
)
from src.patterns.factory import AirspaceThreat, ThreatFactoryRegistry
from src.patterns.iterator import (
    FleetCollection,
    RouteWaypointCollection,
    ThreatCollection,
)
from src.patterns.state import FlightController, PreflightIdleState
from src.patterns.strategy import (
    STRATEGY_CLASSES_BY_KEY,
    NavigationSystem,
    RadarEvasionStrategy,
)
from src.simulation.flight_kinematics import (
    cardinal_direction,
    compute_bearing_deg,
    interpolate_point_on_route,
    step_toward_home,
)
from src.utils.logger import system_logger


_PLATFORM_PRESET_FACTORIES: Dict[str, Callable[[], UAVPlatform]] = {
    "STD_RECON": lambda: MissionPrepDirector(ReconUAVBuilder()).construct_standard_recon_uav(),
    "LONG_RECON": lambda: MissionPrepDirector(ReconUAVBuilder()).construct_long_range_recon_uav(),
    "STD_STRIKE": lambda: MissionPrepDirector(StrikeUAVBuilder()).construct_standard_strike_uav(),
    "HEAVY_STRIKE": lambda: MissionPrepDirector(StrikeUAVBuilder()).construct_heavy_strike_uav(),
}


@dataclass
class MissionSimulator:
    """
    İHA Görev ve Uçuş Kontrol Yazılımının 9 GoF tasarım kalıbını koordine eden
    merkezi simülasyon bağlamı.
    """

    active_platform: UAVPlatform = field(init=False)
    flight_controller: FlightController = field(init=False)
    mission_computer: MissionComputer = field(init=False)
    radar_adapter: StanagRadarAdapter = field(init=False)
    thermal_adapter: ThermalCameraAdapter = field(init=False)
    navigation_system: NavigationSystem = field(init=False)
    threat_registry: ThreatFactoryRegistry = field(init=False)
    command_invoker: MissionCommandInvoker = field(init=False)
    fleet_root: UAVSquadronComposite = field(init=False)
    telemetry_channel: TelemetryChannel = field(init=False)
    _telemetry_signature: Tuple[Tuple[str, ...], str, bool] = field(init=False, repr=False)
    dynamic_threats: List[AirspaceThreat] = field(default_factory=list)
    decorator_layers: List[str] = field(
        default_factory=lambda: [
            "CompressionDecorator",
            "AesEncryptionDecorator",
            "AntiJammingDecorator",
        ]
    )
    frequency_band: str = "SATCOM-Ku"
    simulate_interference: bool = True
    start_point: Point2D = field(default_factory=lambda: Point2D(10.0, 10.0, "Ana Üs (Home)"))
    destination_point: Point2D = field(
        default_factory=lambda: Point2D(85.0, 80.0, "Görev Sektörü")
    )
    restricted_zones: List[RestrictedZone] = field(
        default_factory=lambda: list(DEFAULT_RESTRICTED_ZONES)
    )
    last_targets: List[TargetData] = field(default_factory=list)
    last_route_plan: Optional[RoutePlan] = None
    last_telemetry_packet: Optional[TelemetryPacketResult] = None
    tick_count: int = 0
    mission_elapsed_seconds: int = 0
    current_fuel_kg: float = 0.0
    heading_deg: float = 47.0
    uav_position: Point2D = field(init=False)
    route_distance_traveled_km: float = 0.0
    route_progress_pct: float = 0.0
    active_waypoint_index: int = 0
    flight_trail: List[Point2D] = field(default_factory=list)
    sensor_fov_range_km: float = 18.0
    sensor_fov_half_angle_deg: float = 28.0

    def __post_init__(self) -> None:
        # 1. Builder: Varsayılan olarak standart keşif İHA'sı inşa et
        director = MissionPrepDirector(ReconUAVBuilder())
        self.active_platform = director.construct_standard_recon_uav()
        self.current_fuel_kg = self.active_platform.fuel_weight_kg

        # 2. Adapter: Radar ve Termal kamera adaptörlerini MissionComputer'a kaydet
        self.radar_adapter = StanagRadarAdapter(LegacyStanagRadarSDK())
        self.thermal_adapter = ThermalCameraAdapter(VendorThermalDevice())
        self.mission_computer = MissionComputer([self.radar_adapter, self.thermal_adapter])

        # 3. State: Uçuş kontrolcüsünü başlat
        self.flight_controller = FlightController()

        # 4. Strategy: Navigasyon sistemini RadarEvasionStrategy ile başlat
        self.navigation_system = NavigationSystem(RadarEvasionStrategy())
        self.last_route_plan = self.navigation_system.calculate_route(
            self.start_point,
            self.destination_point,
            self.restricted_zones,
        )
        self.uav_position = Point2D(
            self.start_point.x_km, self.start_point.y_km, "İHA Anlık Konumu"
        )
        self.flight_trail = [self.uav_position]
        self._update_heading_from_route()

        # 5. Decorator: Kalıcı canlı telemetri kanalını inşa et ve ilk paketi ilet
        self.sync_telemetry_channel(force_rebuild=True)
        self.transmit_current_telemetry(status_note="INITIAL_SYSTEM_BOOT")

        # 6. Factory Method & 7. Command: Tehdit fabrikası kayıt defteri ve komut kuyruğu
        self.threat_registry = ThreatFactoryRegistry()
        self.command_invoker = MissionCommandInvoker()

        # 8. Composite & 9. Iterator: Varsayılan 3 seviyeli İHA Filosu ağacı
        self.fleet_root = build_default_uav_fleet()

    def _update_heading_from_route(self) -> None:
        """Aktif rotadaki mevcut ilerleme mesafesine göre konum ve pusula açısını günceller."""
        if self.last_route_plan and len(self.last_route_plan.waypoints) >= 2:
            total_dist = max(0.01, self.last_route_plan.total_distance_km)
            clamped_dist = min(self.route_distance_traveled_km, total_dist)
            pos, hdg, seg_idx = interpolate_point_on_route(
                self.last_route_plan, clamped_dist
            )
            self.uav_position = pos
            self.heading_deg = hdg
            self.active_waypoint_index = seg_idx
            self.route_progress_pct = round(
                min(100.0, (clamped_dist / total_dist) * 100.0), 1
            )

    def advance_uav_along_route(self, step_km: Optional[float] = None) -> Point2D:
        """
        İHA'yı aktif rota üzerinde (veya `EMERGENCY_RETURN` fazındaysa Ana Üsse doğru)
        bir adım ilerletir ve uçuş izini (`flight_trail`) günceller.
        """
        if self.last_route_plan is None or not self.last_route_plan.waypoints:
            return self.uav_position

        if step_km is None:
            speed_kts = self.flight_controller.speed_knots
            step_km = round(max(9.0, speed_kts * 0.11), 2) if speed_kts > 0 else 12.0

        # Acil Eve Dönüş (EMERGENCY_RETURN) fazındaysa doğrudan Ana Üsse yönel
        if self.flight_controller.current_phase_name == "EMERGENCY_RETURN":
            self.uav_position, self.heading_deg = step_toward_home(
                self.uav_position, self.start_point, step_km, self.heading_deg
            )
            self.flight_trail.append(self.uav_position)
            return self.uav_position

        total_dist = max(0.01, self.last_route_plan.total_distance_km)
        self.route_distance_traveled_km = round(
            min(total_dist, self.route_distance_traveled_km + step_km), 2
        )
        self._update_heading_from_route()
        self.flight_trail.append(self.uav_position)
        return self.uav_position

    def reset_flight_position(self) -> None:
        """İHA konumunu, uçuş izini, yakıtı ve uçuş fazını başlangıç üssüne sıfırlar."""
        self.route_distance_traveled_km = 0.0
        self.route_progress_pct = 0.0
        self.active_waypoint_index = 0
        self.mission_elapsed_seconds = 0
        self.current_fuel_kg = self.active_platform.fuel_weight_kg
        self.flight_controller.clear_emergency_reason()
        self.flight_controller.transition_to(PreflightIdleState())
        self.uav_position = Point2D(
            self.start_point.x_km, self.start_point.y_km, "İHA Anlık Konumu"
        )
        self.flight_trail = [self.uav_position]
        self._update_heading_from_route()

    @staticmethod
    def _compute_bearing_deg(p1: Point2D, p2: Point2D) -> float:
        return compute_bearing_deg(p1, p2)

    @staticmethod
    def _cardinal_direction(heading_deg: float) -> str:
        return cardinal_direction(heading_deg)

    def _current_telemetry_signature(self) -> Tuple[Tuple[str, ...], str, bool]:
        return (tuple(self.decorator_layers), self.frequency_band, self.simulate_interference)

    def sync_telemetry_channel(self, force_rebuild: bool = False) -> TelemetryChannel:
        """
        Kalıcı canlı `TelemetryChannel` Decorator zincirini döndürür.

        Katman listesi, frekans bandı veya parazit bayrağı değişmedikçe bellekteki
        mevcut sarmalanmış nesne zincirini (`self.telemetry_channel`) korur.
        """
        sig = self._current_telemetry_signature()
        if (
            force_rebuild
            or not hasattr(self, "_telemetry_signature")
            or self._telemetry_signature != sig
        ):
            self.telemetry_channel = build_telemetry_chain(
                layer_names=self.decorator_layers,
                frequency_band=self.frequency_band,
                simulate_interference=self.simulate_interference,
            )
            self._telemetry_signature = sig
        return self.telemetry_channel

    def set_decorator_layers(
        self,
        layer_names: List[str],
        frequency_band: Optional[str] = None,
        simulate_interference: Optional[bool] = None,
    ) -> TelemetryChannel:
        """Telemetri katman listesini ve kanal ayarlarını güncelleyip canlı zinciri senkronize eder."""
        self.decorator_layers = list(layer_names)
        if frequency_band is not None:
            self.frequency_band = frequency_band
        if simulate_interference is not None:
            self.simulate_interference = simulate_interference
        return self.sync_telemetry_channel()

    def add_decorator_layer(self, layer_name: str) -> TelemetryChannel:
        """
        Çalışma zamanında mevcut canlı `self.telemetry_channel` nesnesini
        `wrap_telemetry_layer()` aracılığıyla doğrudan yeni Decorator katmanıyla sarmalar.
        """
        channel = self.sync_telemetry_channel()
        if layer_name in self.decorator_layers:
            return channel

        channel = wrap_telemetry_layer(
            channel=channel,
            layer_name=layer_name,
            simulate_interference=self.simulate_interference,
        )
        self.decorator_layers = list(self.decorator_layers) + [layer_name]
        self.telemetry_channel = channel
        self._telemetry_signature = self._current_telemetry_signature()
        return self.telemetry_channel

    def remove_decorator_layer_by_name(self, layer_name: str) -> TelemetryChannel:
        """
        Mevcut canlı `self.telemetry_channel` nesne zincirinden belirtilen katmanı
        `remove_decorator_layer()` ile iç nesneleri koruyarak çıkarır.
        """
        channel = self.sync_telemetry_channel()
        if layer_name not in self.decorator_layers:
            return channel

        self.telemetry_channel = remove_decorator_layer(channel, layer_name)
        self.decorator_layers = [l for l in self.decorator_layers if l != layer_name]
        self._telemetry_signature = self._current_telemetry_signature()
        return self.telemetry_channel

    def build_telemetry_channel(self) -> TelemetryChannel:
        """Aktif kalıcı `TelemetryChannel` Decorator zincirini döndürür."""
        return self.sync_telemetry_channel()

    def transmit_current_telemetry(
        self,
        status_note: str = "PERIODIC_MISSION_TELEMETRY",
    ) -> TelemetryPacketResult:
        """
        Aktif İHA platformu (Builder), uçuş fazı (State) ve rota (Strategy)
        verilerinden bir `TelemetryMessage` oluşturup canlı Decorator zincirinden geçirir.
        """
        msg = TelemetryMessage(
            uav_id=self.active_platform.model_name,
            flight_phase=self.flight_controller.current_phase_name,
            altitude_m=self.flight_controller.altitude_m,
            speed_knots=self.flight_controller.speed_knots,
            heading_deg=self.heading_deg,
            fuel_remaining_kg=round(self.current_fuel_kg, 1),
            status_note=status_note,
        )
        channel = self.sync_telemetry_channel()
        self.last_telemetry_packet = channel.transmit(msg.to_payload_string())
        return self.last_telemetry_packet

    def run_simulation_tick(
        self,
        auto_evade_radar_threat: bool = True,
        auto_lifecycle: bool = False,
        step_distance_km: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Beş tasarım kalıbının tamamını içeren bir simülasyon döngüsü (tick) çalıştırır:
        1. Opsiyonel otopilot yaşam döngüsü (`auto_lifecycle`) aktifse uçuş fazını
           (IDLE -> TAKE_OFF -> CRUISE -> COMBAT) rota ilerleyişine göre otomatik yönetir.
        2. MissionComputer (Adapter) üzerinden sensör hedeflerini okur.
        3. Yüksek güvenli bir RADAR_EMITTER algılanırsa ve `auto_evade_radar_threat` aktifse,
           NavigationSystem (Strategy) stratejisini otomatik olarak `RadarEvasionStrategy`'ye geçirir.
        4. İHA'yı aktif rota üzerinde (veya acil durumda Ana Üsse doğru) ilerletir, uçuş izini
           (`flight_trail`), pusula açısını (`heading_deg`) ve yakıt tüketimini günceller.
        5. Yakıt %15 veya altına düşerse otomatik olarak `EmergencyReturnState` (Failsafe) tetikler.
        6. Güncel uçuş fazı (State) ve platform (Builder) telemetrisini Decorator zinciriyle iletir.
        """
        self.tick_count += 1

        if auto_lifecycle and self.flight_controller.current_phase_name != "EMERGENCY_RETURN":
            cur_phase = self.flight_controller.current_phase_name
            if cur_phase == "PREFLIGHT_IDLE":
                self.flight_controller.execute_command(FlightCommands.TAKE_OFF)
            elif cur_phase == "TAKE_OFF" and self.route_progress_pct >= 12.0:
                self.flight_controller.execute_command(FlightCommands.CLIMB_TO_CRUISE)
            elif cur_phase == "CRUISE" and self.route_progress_pct >= 68.0:
                self.flight_controller.execute_command(FlightCommands.ENTER_MISSION_ZONE)
            elif cur_phase == "COMBAT":
                self.flight_controller.execute_command(FlightCommands.EXECUTE_SIM_TASK)

        phase = self.flight_controller.current_phase_name
        if phase == "PREFLIGHT_IDLE":
            self.mission_elapsed_seconds += 30
            fuel_burn = 1.5
        else:
            self.mission_elapsed_seconds += 180
            throttle_factor = max(0.35, self.flight_controller.throttle_pct / 100.0)
            fuel_burn = round(14.0 * throttle_factor, 2)

        self.current_fuel_kg = max(0.0, round(self.current_fuel_kg - fuel_burn, 1))
        initial_fuel = max(1.0, self.active_platform.fuel_weight_kg)
        fuel_pct = (self.current_fuel_kg / initial_fuel) * 100.0

        emergency_triggered = False
        if (
            fuel_pct <= 15.0
            and self.flight_controller.current_phase_name != "EMERGENCY_RETURN"
        ):
            self.flight_controller.trigger_emergency(
                f"Kritik Yakıt Seviyesi Uyarısı (%{fuel_pct:.1f} / {self.current_fuel_kg:.1f} kg kaldı — Otomatik Failsafe RTB)"
            )
            emergency_triggered = True

        self.last_targets = self.mission_computer.collect_all_targets()

        strategy_switched = False
        for target in self.last_targets:
            if (
                auto_evade_radar_threat
                and target.classification == "RADAR_EMITTER"
                and target.confidence_score >= 0.75
                and not isinstance(self.navigation_system.strategy, RadarEvasionStrategy)
            ):
                self.navigation_system.set_strategy(RadarEvasionStrategy())
                strategy_switched = True
                system_logger.warning(
                    "Simulator",
                    f"Sensörlerden yüksek güvenli radar emisyonu ({target.target_id}) algılandı; "
                    f"rota stratejisi otomatik olarak RadarEvasionStrategy'ye geçirildi.",
                )

        self.last_route_plan = self.navigation_system.calculate_route(
            self.start_point,
            self.destination_point,
            self.restricted_zones,
        )
        self.advance_uav_along_route(step_km=step_distance_km)

        packet = self.transmit_current_telemetry(
            status_note=f"SIM_TICK_{self.tick_count}_POS_{self.uav_position.x_km:.1f}_{self.uav_position.y_km:.1f}"
        )

        system_logger.info(
            "Simulator",
            f"Simülasyon döngüsü #{self.tick_count} tamamlandı "
            f"(Konum: [{self.uav_position.x_km:.1f}, {self.uav_position.y_km:.1f}] km, "
            f"İlerleme: %{self.route_progress_pct:.1f}, "
            f"Faz: {self.flight_controller.current_phase_name}, "
            f"Rota: {self.last_route_plan.strategy_name}, "
            f"Paket: {packet.final_size_bytes}B).",
        )
        return {
            "tick": self.tick_count,
            "platform": self.active_platform.model_name,
            "flight_phase": self.flight_controller.current_phase_name,
            "targets_collected": len(self.last_targets),
            "active_strategy": self.last_route_plan.strategy_name,
            "strategy_switched": strategy_switched,
            "emergency_triggered": emergency_triggered,
            "telemetry_bytes": packet.final_size_bytes,
            "fuel_remaining_kg": self.current_fuel_kg,
            "uav_x_km": self.uav_position.x_km,
            "uav_y_km": self.uav_position.y_km,
            "route_progress_pct": self.route_progress_pct,
        }

    def set_preset_platform(self, preset_key: str) -> UAVPlatform:
        """Director üzerinden hazır bir İHA platform reçetesi yükler."""
        factory = _PLATFORM_PRESET_FACTORIES.get(preset_key)
        if factory is None:
            raise ValueError(f"Bilinmeyen platform reçetesi: {preset_key}")

        self.active_platform = factory()
        self.current_fuel_kg = self.active_platform.fuel_weight_kg
        return self.active_platform

    def switch_navigation_strategy_by_name(self, strategy_key: str) -> RoutePlan:
        """`STRATEGY_CLASSES_BY_KEY` kayıt defterinden strateji seçip yeni rotayı döndürür."""
        strategy_cls = STRATEGY_CLASSES_BY_KEY.get(strategy_key)
        if strategy_cls is None:
            raise ValueError(f"Bilinmeyen navigasyon stratejisi: {strategy_key}")

        self.navigation_system.set_strategy(strategy_cls())
        self.last_route_plan = self.navigation_system.calculate_route(
            self.start_point,
            self.destination_point,
            self.restricted_zones,
        )
        self._update_heading_from_route()
        return self.last_route_plan

    def get_hud_telemetry(self) -> Dict[str, Any]:
        """Üst HUD şeridi ve PFD telemetri üretimini `HudTelemetryService` servisine delege eder."""
        from src.services.hud_telemetry_service import HudTelemetryService

        return HudTelemetryService.build_hud_telemetry(self)

    def run_tactical_scenario(self, scenario_key: str) -> Dict[str, Any]:
        """Hazır taktik görev senaryolarını `MissionScenarioService` servisine delege eder."""
        from src.services.scenario_service import MissionScenarioService

        return MissionScenarioService.run_scenario(self, scenario_key)

    def export_mission_report_dict(self) -> Dict[str, Any]:
        """Görev Sonu Raporu (AAR) üretimini `MissionReportService` servisine delege eder."""
        from src.services.report_service import MissionReportService

        return MissionReportService.build_after_action_report(self)

    def export_events_csv(self) -> str:
        """Sistem olay günlüğü CSV dışa aktarımını `MissionReportService` servisine delege eder."""
        from src.services.report_service import MissionReportService

        return MissionReportService.export_events_csv()

    def deploy_factory_threat(
        self,
        threat_type_key: str,
        threat_id: str,
        x_km: float,
        y_km: float,
        radius_km: Optional[float] = None,
    ) -> AirspaceThreat:
        """
        Factory Method Kalıbı: Seçilen tehdit fabrikası üzerinden yeni bir
        `AirspaceThreat` üretir, haritadaki kısıtlı bölgelere ekler ve rotayı günceller.
        """
        threat = self.threat_registry.deploy(
            threat_type_key=threat_type_key,
            threat_id=threat_id,
            x_km=x_km,
            y_km=y_km,
            radius_km=radius_km,
        )
        # Aynı ID varsa güncelle, yoksa ekle
        self.dynamic_threats = [t for t in self.dynamic_threats if t.threat_id != threat.threat_id]
        self.dynamic_threats.append(threat)
        self.restricted_zones = [z for z in self.restricted_zones if z.zone_id != threat.threat_id]
        self.restricted_zones.append(threat.to_restricted_zone())

        if threat.threat_type == "EW_JAMMER":
            self.simulate_interference = True

        self.last_route_plan = self.navigation_system.calculate_route(
            self.start_point,
            self.destination_point,
            self.restricted_zones,
        )
        self._update_heading_from_route()
        return threat

    def remove_factory_threat(self, threat_id: str) -> bool:
        """Factory ile eklenmiş bir tehdidi haritadan ve kısıtlı bölgelerden kaldırır."""
        before = len(self.dynamic_threats)
        self.dynamic_threats = [t for t in self.dynamic_threats if t.threat_id != threat_id]
        self.restricted_zones = [z for z in self.restricted_zones if z.zone_id != threat_id]
        removed = len(self.dynamic_threats) < before
        if removed:
            self.last_route_plan = self.navigation_system.calculate_route(
                self.start_point,
                self.destination_point,
                self.restricted_zones,
            )
            self._update_heading_from_route()
            system_logger.info("Factory", f"Dinamik tehdit kaldırıldı: {threat_id}")
        return removed

    def clear_dynamic_threats(self) -> None:
        """Factory ile eklenen tüm dinamik tehditleri temizleyip varsayılan bölgelere döner."""
        dynamic_ids = {t.threat_id for t in self.dynamic_threats}
        self.dynamic_threats.clear()
        self.restricted_zones = [z for z in self.restricted_zones if z.zone_id not in dynamic_ids]
        self.last_route_plan = self.navigation_system.calculate_route(
            self.start_point,
            self.destination_point,
            self.restricted_zones,
        )
        self._update_heading_from_route()

    def get_dynamic_ew_jamming_db(self) -> float:
        """Haritaya eklenmiş EW karıştırıcıların toplam ek RF karıştırma şiddetini (dB) döndürür."""
        if not self.dynamic_threats:
            return 0.0
        extra = sum(t.rf_jamming_db for t in self.dynamic_threats if t.threat_type == "EW_JAMMER")
        return round(min(30.0, extra), 1)

    def reset_fleet(self) -> UAVSquadronComposite:
        """Composite İHA Filosu ağacını varsayılan 3 seviyeli başlangıç yapısına sıfırlar."""
        self.fleet_root = build_default_uav_fleet()
        return self.fleet_root

    def get_fleet_collection(self) -> FleetCollection:
        """Composite filo ağacı üzerinde çoklu Iterator üreten `FleetCollection` döndürür."""
        return FleetCollection(self.fleet_root)

    def get_waypoint_collection(self) -> RouteWaypointCollection:
        """Aktif rota waypoint'leri üzerinde ileri/tersine Iterator üreten koleksiyonu döndürür."""
        plan = self.last_route_plan or self.navigation_system.calculate_route(
            self.start_point, self.destination_point, self.restricted_zones
        )
        return RouteWaypointCollection(plan)

    def get_threat_collection(self) -> ThreatCollection:
        """Dinamik tehditler üzerinde şiddet/mesafe öncelikli Iterator üreten koleksiyonu döndürür."""
        return ThreatCollection(self.dynamic_threats, uav_position=self.uav_position)
