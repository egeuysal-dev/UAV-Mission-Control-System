"""
GoF Factory Method Kalıbı — Creator, ConcreteCreators ve OCP Kayıt Defteri Modülü:
`AirspaceThreatFactory`, `SamRadarFactory`, `EwJammerFactory`,
`WeatherHazardFactory`, `ThreatFactoryRegistry`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Dict, List, Optional

from src.models.navigation_models import Point2D
from src.models.threat_models import ThreatFactoryError, ThreatProfileSpec
from src.patterns.factory.threats import (
    AirspaceThreat,
    EwJammerThreat,
    SamRadarThreat,
    WeatherStormCell,
)
from src.utils.logger import system_logger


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
