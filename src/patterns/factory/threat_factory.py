"""
GoF Factory Method Tasarım Kalıbı (Yaratımsal) — Dinamik Hava Sahası Tehdit ve
Görev Varlığı Fabrikası.

Katılımcı Sınıflar:
- Product (ABC): AirspaceThreat
- ConcreteProduct 1: SamRadarThreat
- ConcreteProduct 2: EwJammerThreat
- ConcreteProduct 3: WeatherStormCell
- Creator (ABC): AirspaceThreatFactory
- ConcreteCreator 1: SamRadarFactory
- ConcreteCreator 2: EwJammerFactory
- ConcreteCreator 3: WeatherHazardFactory
- Registry (OCP): ThreatFactoryRegistry
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Type

from src.models.navigation_models import Point2D, RestrictedZone
from src.models.threat_models import ThreatFactoryError, ThreatProfileSpec
from src.utils.logger import system_logger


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


class AirspaceThreatFactory(ABC):
    """
    GoF Factory Method Kalıbı — Creator (Soyut Fabrika) Sınıfı.

    Ortak doğrulama, loglama ve görev sahasına yerleştirme iş akışını (`deploy_threat`)
    tanımlar; somut ürünün oluşturulmasını alt sınıflardaki `create_threat()`
    fabrika metoduna devreder.
    """

    @property
    @abstractmethod
    def threat_type_key(self) -> str:
        """Fabrikanın ürettiği tehdit tipinin benzersiz anahtarı."""

    @property
    @abstractmethod
    def default_radius_km(self) -> float:
        """Bu tehdit türü için varsayılan etki yarıçapı (km)."""

    @abstractmethod
    def create_threat(
        self,
        threat_id: str,
        x_km: float,
        y_km: float,
        radius_km: Optional[float] = None,
    ) -> AirspaceThreat:
        """GoF Factory Method — Somut `AirspaceThreat` ürününü oluşturur."""

    def deploy_threat(
        self,
        threat_id: str,
        x_km: float,
        y_km: float,
        radius_km: Optional[float] = None,
    ) -> AirspaceThreat:
        """
        Şablon iş akışı: Koordinat ve yarıçap sınırlarını doğrular, `create_threat()`
        fabrika metodunu çağırır ve merkezi olay günlüğüne kaydeder.
        """
        clean_id = threat_id.strip()
        if not clean_id:
            raise ThreatFactoryError("Tehdit kimliği (threat_id) boş olamaz.")
        if not (0.0 <= x_km <= 100.0 and 0.0 <= y_km <= 100.0):
            raise ThreatFactoryError(
                f"Tehdit koordinatları 0-100 km harita sınırları içinde olmalıdır "
                f"(verilen: X={x_km}, Y={y_km})."
            )

        effective_radius = self.default_radius_km if radius_km is None else float(radius_km)
        if not (4.0 <= effective_radius <= 28.0):
            raise ThreatFactoryError(
                f"Tehdit yarıçapı 4.0 ile 28.0 km arasında olmalıdır (verilen: {effective_radius} km)."
            )

        product = self.create_threat(
            threat_id=clean_id,
            x_km=round(float(x_km), 1),
            y_km=round(float(y_km), 1),
            radius_km=round(effective_radius, 1),
        )
        system_logger.warning(
            "Factory",
            f"[{self.__class__.__name__}] Yeni {product.__class__.__name__} üretildi: "
            f"{product.threat_id} @ ({product.center.x_km}, {product.center.y_km}) km, "
            f"R={product.radius_km} km, Tavan={product.ceiling_m:.0f} m.",
        )
        return product


class SamRadarFactory(AirspaceThreatFactory):
    """GoF Factory Method Kalıbı — ConcreteCreator 1 (`SamRadarThreat` Üreticisi)."""

    @property
    def threat_type_key(self) -> str:
        return "SAM_RADAR"

    @property
    def default_radius_km(self) -> float:
        return 12.0

    def create_threat(
        self,
        threat_id: str,
        x_km: float,
        y_km: float,
        radius_km: Optional[float] = None,
    ) -> AirspaceThreat:
        r = self.default_radius_km if radius_km is None else float(radius_km)
        return SamRadarThreat(
            ThreatProfileSpec(
                threat_id=threat_id,
                threat_type=self.threat_type_key,
                display_name=f"SAM Radar Bataryası ({threat_id})",
                center=Point2D(x_km, y_km, threat_id),
                radius_km=r,
                ceiling_m=5800.0,
                rf_jamming_db=4.0,
                severity="KRİTİK",
                color_hex="#ef4444",
                countermeasure_hint="RadarEvasionStrategy ile yatay kaçınma ve alçak irtifa maskeleme",
                description="Sentetik uzun menzilli hava savunma radar takip ve erişim engelleme kubbesi.",
            )
        )


class EwJammerFactory(AirspaceThreatFactory):
    """GoF Factory Method Kalıbı — ConcreteCreator 2 (`EwJammerThreat` Üreticisi)."""

    @property
    def threat_type_key(self) -> str:
        return "EW_JAMMER"

    @property
    def default_radius_km(self) -> float:
        return 14.0

    def create_threat(
        self,
        threat_id: str,
        x_km: float,
        y_km: float,
        radius_km: Optional[float] = None,
    ) -> AirspaceThreat:
        r = self.default_radius_km if radius_km is None else float(radius_km)
        return EwJammerThreat(
            ThreatProfileSpec(
                threat_id=threat_id,
                threat_type=self.threat_type_key,
                display_name=f"EW Karıştırıcı İstasyon ({threat_id})",
                center=Point2D(x_km, y_km, threat_id),
                radius_km=r,
                ceiling_m=6500.0,
                rf_jamming_db=22.0,
                severity="YÜKSEK",
                color_hex="#a855f7",
                countermeasure_hint="AntiJammingDecorator (CRC32/FEC) + FHSS veri bağı koruması",
                description="Telemetri frekans bandında yüksek şiddetli karıştırma oluşturan elektronik harp istasyonu.",
            )
        )


class WeatherHazardFactory(AirspaceThreatFactory):
    """GoF Factory Method Kalıbı — ConcreteCreator 3 (`WeatherStormCell` Üreticisi)."""

    @property
    def threat_type_key(self) -> str:
        return "WEATHER_STORM"

    @property
    def default_radius_km(self) -> float:
        return 11.0

    def create_threat(
        self,
        threat_id: str,
        x_km: float,
        y_km: float,
        radius_km: Optional[float] = None,
    ) -> AirspaceThreat:
        r = self.default_radius_km if radius_km is None else float(radius_km)
        return WeatherStormCell(
            ThreatProfileSpec(
                threat_id=threat_id,
                threat_type=self.threat_type_key,
                display_name=f"Fırtına & Buzlanma Hücresi ({threat_id})",
                center=Point2D(x_km, y_km, threat_id),
                radius_km=r,
                ceiling_m=3600.0,
                rf_jamming_db=6.0,
                severity="ORTA",
                color_hex="#38bdf8",
                countermeasure_hint="3600 m fırtına tavanı üzerine tırmanma veya yanal rota sapması",
                description="Alçak ve orta irtifada şiddetli türbülans ve buzlanma riski taşıyan fırtına hücresi.",
            )
        )


class ThreatFactoryRegistry:
    """
    Açık/Kapalı Prensibi (OCP) destekli merkezi fabrika kayıt defteri.

    İstemci kod (`MissionSimulator` veya arayüz) somut fabrika sınıflarını
    bilmeden tehdit anahtarına göre ilgili `AirspaceThreatFactory` nesnesini alır.
    """

    def __init__(self) -> None:
        self._factories: Dict[str, AirspaceThreatFactory] = {
            "SAM_RADAR": SamRadarFactory(),
            "EW_JAMMER": EwJammerFactory(),
            "WEATHER_STORM": WeatherHazardFactory(),
        }

    def register_factory(self, factory: AirspaceThreatFactory) -> None:
        """Çalışma zamanında yeni bir `AirspaceThreatFactory` alt sınıfı kaydeder (OCP)."""
        if not isinstance(factory, AirspaceThreatFactory):
            raise TypeError(
                f"Yalnızca AirspaceThreatFactory alt sınıfları kaydedilebilir; "
                f"verilen tip: {type(factory).__name__}"
            )
        self._factories[factory.threat_type_key] = factory

    def get_factory(self, threat_type_key: str) -> AirspaceThreatFactory:
        """Tehdit anahtarına karşılık gelen somut fabrikayı döndürür."""
        if threat_type_key not in self._factories:
            raise ThreatFactoryError(
                f"Bilinmeyen tehdit türü: '{threat_type_key}'. "
                f"Geçerli türler: {list(self._factories.keys())}"
            )
        return self._factories[threat_type_key]

    def get_available_types(self) -> List[str]:
        """Kayıtlı tüm tehdit türü anahtarlarını döndürür."""
        return list(self._factories.keys())

    def deploy(
        self,
        threat_type_key: str,
        threat_id: str,
        x_km: float,
        y_km: float,
        radius_km: Optional[float] = None,
    ) -> AirspaceThreat:
        """Kayıtlı uygun fabrika üzerinden doğrulanmış tehdit nesnesi üretir."""
        factory = self.get_factory(threat_type_key)
        return factory.deploy_threat(
            threat_id=threat_id,
            x_km=x_km,
            y_km=y_km,
            radius_km=radius_km,
        )
