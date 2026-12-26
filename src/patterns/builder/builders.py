"""
GoF Builder Kalıbı — Abstract & Concrete Builder Modülü:
`UAVConfigurationBuilder`, `_BaseUAVBuilder`, `StrikeUAVBuilder`, `ReconUAVBuilder`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from copy import deepcopy
from typing import Optional

from src.models.uav_models import (
    COMMS_CATALOG,
    PAYLOAD_CATALOG,
    SENSOR_CATALOG,
    UAVConfigurationError,
)
from src.patterns.builder.platform import UAVPlatform
from src.utils.logger import system_logger


class UAVConfigurationBuilder(ABC):
    """
    GoF Builder Kalıbı — Builder (Soyut Arayüz) Sınıfı.

    Farklı görev profillerine sahip İHA nesnelerinin adım adım oluşturulması
    için gereken standart inşa metotlarını tanımlar.
    """

    @abstractmethod
    def reset(self) -> None:
        """Üzerinde çalışılan taslak UAVPlatform nesnesini sıfırlar."""

    @abstractmethod
    def set_airframe(self, model_name: Optional[str] = None) -> UAVConfigurationBuilder:
        """Görev profiline uygun gövde, boş ağırlık ve MTOW limitlerini ayarlar."""

    @abstractmethod
    def set_fuel_capacity(self, fuel_kg: float) -> UAVConfigurationBuilder:
        """İHA'ya yüklenecek yakıt miktarını (kg) belirler."""

    @abstractmethod
    def add_sensor(self, sensor_name: str) -> UAVConfigurationBuilder:
        """Katalogdan seçilen bir sensörü İHA üzerine ekler."""

    @abstractmethod
    def add_payload(self, payload_name: str) -> UAVConfigurationBuilder:
        """Katalogdan seçilen bir faydalı yükü istasyona (hardpoint) ekler."""

    @abstractmethod
    def set_comms_module(self, comms_name: str) -> UAVConfigurationBuilder:
        """Katalogdan seçilen haberleşme modülünü İHA'ya entegre eder."""

    @abstractmethod
    def get_draft_platform(self) -> UAVPlatform:
        """Doğrulama öncesi mevcut taslak platformun bir kopyasını döndürür (UI önizlemesi için)."""

    @abstractmethod
    def build(self) -> UAVPlatform:
        """
        Tüm yapılandırma ve uyumluluk doğrulamalarını çalıştırır.
        Geçerliyse UAVPlatform nesnesini döndürür, geçersizse UAVConfigurationError fırlatır.
        """


class _BaseUAVBuilder(UAVConfigurationBuilder):
    """
    StrikeUAVBuilder ve ReconUAVBuilder arasındaki ortak katalog arama,
    adım adım bileşen ekleme ve son doğrulama akışını yöneten taban sınıf.
    """

    def __init__(self) -> None:
        self._platform: UAVPlatform = UAVPlatform()
        self.reset()

    def reset(self) -> None:
        """Taslak platformu sıfırlar ve varsayılan gövde değerlerini yükler."""
        self._platform = UAVPlatform()
        self.set_airframe()

    def set_fuel_capacity(self, fuel_kg: float) -> UAVConfigurationBuilder:
        """Yakıt miktarını (kg) ayarlar."""
        self._platform.fuel_weight_kg = float(fuel_kg)
        return self

    def add_sensor(self, sensor_name: str) -> UAVConfigurationBuilder:
        """Katalogdan sensör bularak platforma ekler."""
        if sensor_name not in SENSOR_CATALOG:
            raise UAVConfigurationError(
                f"Bilinmeyen sensör: '{sensor_name}'. Geçerli sensörler: {list(SENSOR_CATALOG.keys())}"
            )
        self._platform.sensors.append(SENSOR_CATALOG[sensor_name])
        return self

    def add_payload(self, payload_name: str) -> UAVConfigurationBuilder:
        """Katalogdan faydalı yük bularak platforma ekler."""
        if payload_name not in PAYLOAD_CATALOG:
            raise UAVConfigurationError(
                f"Bilinmeyen faydalı yük: '{payload_name}'. Geçerli yükler: {list(PAYLOAD_CATALOG.keys())}"
            )
        self._platform.payloads.append(PAYLOAD_CATALOG[payload_name])
        return self

    def set_comms_module(self, comms_name: str) -> UAVConfigurationBuilder:
        """Katalogdan haberleşme modülü bularak platforma atar."""
        if comms_name not in COMMS_CATALOG:
            raise UAVConfigurationError(
                f"Bilinmeyen haberleşme modülü: '{comms_name}'. Geçerli modüller: {list(COMMS_CATALOG.keys())}"
            )
        self._platform.comms_module = COMMS_CATALOG[comms_name]
        return self

    def get_draft_platform(self) -> UAVPlatform:
        """Mevcut taslağın derin kopyasını döndürür."""
        return deepcopy(self._platform)

    def build(self) -> UAVPlatform:
        """
        Yapılandırılan UAVPlatform nesnesini doğrular; kurallar sağlanıyorsa
        ürünü teslim eder ve builder durumunu yeni inşa için sıfırlar.
        """
        is_valid, errors = self._platform.validate()
        if not is_valid:
            joined_errors = " | ".join(errors)
            system_logger.error(
                "Builder",
                f"[{self._platform.model_name or self._platform.mission_type}] "
                f"Yapılandırma reddedildi: {joined_errors}",
            )
            raise UAVConfigurationError(
                f"İHA yapılandırması geçersiz ({len(errors)} hata): {joined_errors}",
                errors=errors,
            )

        completed_platform = deepcopy(self._platform)
        system_logger.info(
            "Builder",
            f"'{completed_platform.model_name}' ({completed_platform.mission_type}) başarıyla inşa edildi. "
            f"Toplam Ağırlık: {completed_platform.total_weight_kg:.1f}/"
            f"{completed_platform.max_takeoff_weight_kg:.1f} kg.",
        )
        self.reset()
        return completed_platform


class StrikeUAVBuilder(_BaseUAVBuilder):
    """
    GoF Builder Kalıbı — ConcreteBuilder 1 (Taarruz / Ağır Görev İHA İnşacısı).

    Yüksek kalkış ağırlığı kapasitesine (MTOW: 5500 kg) ve 4 faydalı yük istasyonuna
    sahip çift turboprop taarruz/taktik İHA yapılandırmasını yönetir.
    """

    def set_airframe(self, model_name: Optional[str] = None) -> StrikeUAVBuilder:
        """Ağır sınıf taarruz İHA gövde parametrelerini tanımlar."""
        self._platform.model_name = model_name or "AKINCI-S Taktik İHA (Sim)"
        self._platform.mission_type = "STRIKE"
        self._platform.airframe_type = "Çift Turboprop Ağır Taarruz Gövdesi"
        self._platform.empty_weight_kg = 3300.0
        self._platform.max_takeoff_weight_kg = 5500.0
        self._platform.max_fuel_capacity_kg = 1500.0
        self._platform.min_fuel_required_kg = 200.0
        self._platform.max_hardpoints = 4
        self._platform.max_sensor_slots = 3
        return self


class ReconUAVBuilder(_BaseUAVBuilder):
    """
    GoF Builder Kalıbı — ConcreteBuilder 2 (Keşif ve Gözetleme İHA İnşacısı).

    Yüksek irtifa - uzun havada kalış (HALE/MALE) odaklı, hafif kompozit gövdeli
    (MTOW: 1750 kg, 2 istasyonlu) keşif İHA yapılandırmasını yönetir.
    """

    def set_airframe(self, model_name: Optional[str] = None) -> ReconUAVBuilder:
        """Keşif sınıfı İHA gövde parametrelerini tanımlar."""
        self._platform.model_name = model_name or "ANKA-R Keşif İHA (Sim)"
        self._platform.mission_type = "RECON"
        self._platform.airframe_type = "Yüksek Açıklıklı Kompozit Keşif Gövdesi"
        self._platform.empty_weight_kg = 980.0
        self._platform.max_takeoff_weight_kg = 1750.0
        self._platform.max_fuel_capacity_kg = 600.0
        self._platform.min_fuel_required_kg = 120.0
        self._platform.max_hardpoints = 2
        self._platform.max_sensor_slots = 3
        return self
