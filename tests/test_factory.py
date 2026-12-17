"""
GoF Factory Method Tasarım Kalıbı (Dinamik Hava Sahası Tehdit Fabrikası) Birim Testleri.
"""

from __future__ import annotations

import pytest

from src.models.navigation_models import Point2D, RestrictedZone
from src.models.threat_models import ThreatFactoryError, ThreatProfileSpec
from src.patterns.factory import (
    AirspaceThreat,
    AirspaceThreatFactory,
    EwJammerFactory,
    EwJammerThreat,
    SamRadarFactory,
    SamRadarThreat,
    ThreatFactoryRegistry,
    WeatherHazardFactory,
    WeatherStormCell,
)


def test_concrete_factories_produce_distinct_polymorphic_threats() -> None:
    """Üç somut fabrikanın ortak AirspaceThreat arayüzünü sağlayan farklı ürünler ürettiğini doğrular."""
    sam = SamRadarFactory().deploy_threat("SAM-01", 40.0, 45.0, radius_km=12.0)
    ew = EwJammerFactory().deploy_threat("EW-02", 60.0, 55.0, radius_km=14.0)
    storm = WeatherHazardFactory().deploy_threat("WX-03", 25.0, 70.0, radius_km=10.0)

    assert isinstance(sam, SamRadarThreat)
    assert isinstance(ew, EwJammerThreat)
    assert isinstance(storm, WeatherStormCell)
    assert all(isinstance(t, AirspaceThreat) for t in (sam, ew, storm))

    # RestrictedZone dönüşümünün Strategy kalıbıyla tam uyumlu olduğunu doğrula
    for t in (sam, ew, storm):
        rz = t.to_restricted_zone()
        assert isinstance(rz, RestrictedZone)
        assert rz.zone_id == t.threat_id
        assert rz.radius_km == t.radius_km


def test_polymorphic_impact_evaluation_differs_by_threat_product() -> None:
    """Her ürünün İHA konumu ve irtifasına göre kendine özgü etki değerlendirmesi yaptığını doğrular."""
    sam = SamRadarFactory().deploy_threat("SAM-10", 50.0, 50.0, radius_km=10.0)
    ew = EwJammerFactory().deploy_threat("EW-10", 50.0, 50.0, radius_km=10.0)
    storm = WeatherHazardFactory().deploy_threat("WX-10", 50.0, 50.0, radius_km=10.0)

    pos_inside = Point2D(52.0, 51.0, "İHA")

    # 2000 m irtifada SAM ve Fırtına tehlikeli, EW yüksek karıştırma üretir
    sam_imp = sam.evaluate_impact(pos_inside, uav_altitude_m=2000.0)
    ew_imp = ew.evaluate_impact(pos_inside, uav_altitude_m=2000.0)
    storm_low = storm.evaluate_impact(pos_inside, uav_altitude_m=2000.0)
    storm_high = storm.evaluate_impact(pos_inside, uav_altitude_m=6000.0)

    assert sam_imp["in_danger_zone"] is True
    assert ew_imp["effective_jamming_db"] > 10.0
    assert storm_low["in_danger_zone"] is True
    assert storm_high["in_danger_zone"] is False
    assert storm_high["status"] == "ÜSTTEN GÜVENLİ GEÇİŞ"


def test_factory_validation_rejects_invalid_coordinates_and_radius() -> None:
    """Sınır dışı koordinat, geçersiz yarıçap veya boş ID için ThreatFactoryError fırlatıldığını doğrular."""
    factory = SamRadarFactory()

    with pytest.raises(ThreatFactoryError):
        factory.deploy_threat("", 50.0, 50.0)

    with pytest.raises(ThreatFactoryError):
        factory.deploy_threat("BAD-COORD", 120.0, 50.0)

    with pytest.raises(ThreatFactoryError):
        factory.deploy_threat("BAD-RAD", 50.0, 50.0, radius_km=2.0)

    with pytest.raises(ThreatFactoryError):
        factory.deploy_threat("TOO-BIG", 50.0, 50.0, radius_km=40.0)


def test_threat_factory_registry_supports_ocp_custom_factory() -> None:
    """ThreatFactoryRegistry'nin çalışma zamanında yeni fabrika kaydını (OCP) desteklediğini doğrular."""
    registry = ThreatFactoryRegistry()
    assert set(registry.get_available_types()) == {"SAM_RADAR", "EW_JAMMER", "WEATHER_STORM"}

    with pytest.raises(ThreatFactoryError):
        registry.deploy("UNKNOWN_TYPE", "X-1", 20.0, 20.0)

    class CustomDroneSwarmFactory(AirspaceThreatFactory):
        @property
        def threat_type_key(self) -> str:
            return "DRONE_SWARM"

        @property
        def default_radius_km(self) -> float:
            return 8.0

        def create_threat(self, threat_id: str, x_km: float, y_km: float, radius_km=None) -> AirspaceThreat:
            return SamRadarThreat(
                ThreatProfileSpec(
                    threat_id=threat_id,
                    threat_type=self.threat_type_key,
                    display_name=f"İHA Sürüsü ({threat_id})",
                    center=Point2D(x_km, y_km, threat_id),
                    radius_km=radius_km or self.default_radius_km,
                    ceiling_m=2500.0,
                    rf_jamming_db=8.0,
                    severity="YÜKSEK",
                    color_hex="#f97316",
                    countermeasure_hint="Yüksek irtifa geçişi",
                    description="Özel OCP test ürünü.",
                )
            )

    registry.register_factory(CustomDroneSwarmFactory())
    swarm = registry.deploy("DRONE_SWARM", "SWM-01", 30.0, 30.0)
    assert swarm.threat_type == "DRONE_SWARM"
    assert swarm.radius_km == 8.0
