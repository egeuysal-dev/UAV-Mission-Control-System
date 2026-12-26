"""
GoF Factory Method Kalıbı — Product & ConcreteProduct Modülü:
`AirspaceThreat`, `SamRadarThreat`, `EwJammerThreat`, `WeatherStormCell`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict

from src.models.navigation_models import Point2D, RestrictedZone
from src.models.threat_models import ThreatProfileSpec


class AirspaceThreat(ABC):
    """
    GoF Factory Method Kalıbı — Product (Soyut Ürün) Sınıfı.

    Görev sahasına dinamik olarak eklenebilen tüm sentetik tehditlerin ve hava
    olaylarının ortak arayüzünü tanımlar.
    """

    def __init__(self, spec: ThreatProfileSpec) -> None:
        self._spec = spec

    @property
    def spec(self) -> ThreatProfileSpec:
        """Tehdidin teknik özellik paketini döndürür."""
        return self._spec

    @property
    def threat_id(self) -> str:
        return self._spec.threat_id

    @property
    def threat_type(self) -> str:
        return self._spec.threat_type

    @property
    def display_name(self) -> str:
        return self._spec.display_name

    @property
    def center(self) -> Point2D:
        return self._spec.center

    @property
    def radius_km(self) -> float:
        return self._spec.radius_km

    @property
    def ceiling_m(self) -> float:
        return self._spec.ceiling_m

    @property
    def rf_jamming_db(self) -> float:
        return self._spec.rf_jamming_db

    def to_restricted_zone(self) -> RestrictedZone:
        """
        Bu tehdidi `NavigationSystem` (Strategy Kalıbı) tarafından doğrudan
        kullanılabilen standart `RestrictedZone` nesnesine dönüştürür.
        """
        return RestrictedZone(
            zone_id=self._spec.threat_id,
            name=self._spec.display_name,
            center=self._spec.center,
            radius_km=self._spec.radius_km,
        )

    @abstractmethod
    def evaluate_impact(self, uav_position: Point2D, uav_altitude_m: float) -> Dict[str, Any]:
        """
        Verilen İHA konumu ve irtifasına göre tehdidin etki durumunu polimorfik
        olarak değerlendirir.
        """

    def to_dict(self) -> Dict[str, Any]:
        """Kullanıcı arayüzü ve raporlama için tehdit özetini sözlük olarak döndürür."""
        return {
            "threat_id": self._spec.threat_id,
            "threat_type": self._spec.threat_type,
            "display_name": self._spec.display_name,
            "product_class": self.__class__.__name__,
            "x_km": self._spec.center.x_km,
            "y_km": self._spec.center.y_km,
            "radius_km": self._spec.radius_km,
            "ceiling_m": self._spec.ceiling_m,
            "rf_jamming_db": self._spec.rf_jamming_db,
            "severity": self._spec.severity,
            "color_hex": self._spec.color_hex,
            "countermeasure_hint": self._spec.countermeasure_hint,
            "description": self._spec.description,
        }


class SamRadarThreat(AirspaceThreat):
    """
    GoF Factory Method Kalıbı — ConcreteProduct 1 (SAM Radar Tehdit Kubbesi).

    Yüksek irtifa tavanına (5800 m) sahip sentetik radar takip/erisim kısıtlama
    bölgesi. İHA radar zarfına yaklaştığında `RadarEvasionStrategy` önerir.
    """

    def evaluate_impact(self, uav_position: Point2D, uav_altitude_m: float) -> Dict[str, Any]:
        dist = round(self.center.distance_to(uav_position), 2)
        in_core = dist <= self.radius_km and uav_altitude_m <= self.ceiling_m
        in_warning = dist <= (self.radius_km * 1.25) and uav_altitude_m <= self.ceiling_m
        status = "KRİTİK İHLAL" if in_core else ("RADAR İHBARI" if in_warning else "GÜVENLİ")
        return {
            "threat_id": self.threat_id,
            "distance_km": dist,
            "in_danger_zone": in_core,
            "status": status,
            "recommended_action": (
                "RadarEvasionStrategy ile bölgeden kaçının"
                if (in_core or in_warning)
                else "Mevcut rota güvenli"
            ),
        }


class EwJammerThreat(AirspaceThreat):
    """
    GoF Factory Method Kalıbı — ConcreteProduct 2 (Elektronik Harp Karıştırıcı İstasyon).

    Telemetri RF spektrumunda yüksek şiddette (+22 dB) sentetik elektronik
    karıştırma oluşturur ve `AntiJammingDecorator` kullanımını gerektirir.
    """

    def evaluate_impact(self, uav_position: Point2D, uav_altitude_m: float) -> Dict[str, Any]:
        dist = round(self.center.distance_to(uav_position), 2)
        in_jam_zone = dist <= (self.radius_km * 1.4)
        effective_jam_db = (
            round(self.rf_jamming_db * max(0.35, 1.0 - dist / (self.radius_km * 2.0)), 1)
            if in_jam_zone
            else 0.0
        )
        return {
            "threat_id": self.threat_id,
            "distance_km": dist,
            "in_danger_zone": dist <= self.radius_km,
            "effective_jamming_db": effective_jam_db,
            "status": "EW KARIŞTIRMA AKTİF" if in_jam_zone else "GÜVENLİ",
            "recommended_action": (
                "AntiJammingDecorator (CRC32/FEC) katmanını etkinleştirin"
                if in_jam_zone
                else "Veri bağı normal"
            ),
        }


class WeatherStormCell(AirspaceThreat):
    """
    GoF Factory Method Kalıbı — ConcreteProduct 3 (Şiddetli Fırtına & Buzlanma Hücresi).

    3600 m tavanlı sentetik meteorolojik tehlike bölgesi. İHA fırtına tavanının
    üzerinde (ör. 6000 m seyir irtifasında) uçuyorsa üstten güvenle aşabilir.
    """

    def evaluate_impact(self, uav_position: Point2D, uav_altitude_m: float) -> Dict[str, Any]:
        dist = round(self.center.distance_to(uav_position), 2)
        below_ceiling = uav_altitude_m <= self.ceiling_m
        in_storm = dist <= self.radius_km and below_ceiling
        overflying = dist <= self.radius_km and not below_ceiling
        status = (
            "TÜRBÜLANS / BUZLANMA RİSKİ"
            if in_storm
            else ("ÜSTTEN GÜVENLİ GEÇİŞ" if overflying else "GÜVENLİ")
        )
        return {
            "threat_id": self.threat_id,
            "distance_km": dist,
            "in_danger_zone": in_storm,
            "status": status,
            "recommended_action": (
                f"{self.ceiling_m:.0f} m üzerine tırmanın veya etrafından dolaşın"
                if in_storm
                else "Meteorolojik koşullar uygun"
            ),
        }
