"""
GoF Builder Kalıbı — Director (Yönetmen) Modülü: `MissionPrepDirector`.
"""

from __future__ import annotations

from src.patterns.builder.builders import UAVConfigurationBuilder
from src.patterns.builder.platform import UAVPlatform
from src.utils.logger import system_logger


class MissionPrepDirector:
    """
    GoF Builder Kalıbı — Director (Yönetici) Sınıfı.

    UAVConfigurationBuilder arayüzünü kullanarak önceden tanımlanmış standart
    veya parametrik görev konfigürasyonlarını belirli bir inşa sırasıyla üretir.
    """

    def __init__(self, builder: Optional[UAVConfigurationBuilder] = None) -> None:
        self._builder: Optional[UAVConfigurationBuilder] = builder

    @property
    def builder(self) -> UAVConfigurationBuilder:
        """Aktif builder nesnesini döndürür; atanmamışsa hata fırlatır."""
        if self._builder is None:
            raise UAVConfigurationError("MissionPrepDirector için aktif bir Builder atanmamış.")
        return self._builder

    def set_builder(self, builder: UAVConfigurationBuilder) -> None:
        """Çalışma zamanında aktif builder nesnesini değiştirir."""
        self._builder = builder

    def construct_standard_recon_uav(self) -> UAVPlatform:
        """
        Standart uzun süreli keşif/gözetleme İHA konfigürasyonu inşa eder.
        """
        b = self.builder
        b.reset()
        return (
            b.set_airframe("ANKA-R Standart Keşif")
            .set_fuel_capacity(420.0)
            .add_sensor("EO/IR Termal Kamera Podu")
            .add_sensor("Hiperspektral Keşif Kamerası")
            .add_payload("Geniş Alan Haritalama Podu")
            .set_comms_module("LOS Görüş Hattı Radyo Bağı (UHF/VHF)")
            .build()
        )

    def construct_long_range_recon_uav(self) -> UAVPlatform:
        """
        Uydu haberleşmeli (SATCOM) ve ek yakıt tanklı uzun menzil stratejik keşif İHA'sı inşa eder.
        """
        b = self.builder
        b.reset()
        return (
            b.set_airframe("AKSUNGUR-R Stratejik Keşif")
            .set_fuel_capacity(350.0)
            .add_sensor("EO/IR Termal Kamera Podu")
            .add_sensor("SAR Sentetik Açıklıklı Radar")
            .add_sensor("SIGINT Elektronik İstihbarat Sensörü")
            .add_payload("Harici Ek Yakıt Tankı (Drop Tank)")
            .set_comms_module("SATCOM Uydu Haberleşme Terminali (Ku-Band)")
            .build()
        )

    def construct_standard_strike_uav(self) -> UAVPlatform:
        """
        Standart taktik görev profili için dengeli yük ve sensör donanımlı İHA inşa eder.
        """
        b = self.builder
        b.reset()
        return (
            b.set_airframe("AKINCI-S Taktik Görev")
            .set_fuel_capacity(1100.0)
            .add_sensor("EO/IR Termal Kamera Podu")
            .add_sensor("STANAG Atış Kontrol Radarı")
            .add_payload("Lazer İşaretleme ve Eğitim Podu")
            .add_payload("Hafif Hassas Görev Yükü (Sim-100)")
            .add_payload("Elektronik Destek (ESM) Karşı Tedbir Podu")
            .set_comms_module("Çift Yedekli Taktik Veri Bağı (STANAG-Link)")
            .build()
        )

    def construct_heavy_strike_uav(self) -> UAVPlatform:
        """
        Uzun menzilli, ağır görev yükü ve SATCOM donanımlı İHA inşa eder.
        """
        b = self.builder
        b.reset()
        return (
            b.set_airframe("AKINCI-B Ağır Görev")
            .set_fuel_capacity(1200.0)
            .add_sensor("EO/IR Termal Kamera Podu")
            .add_sensor("STANAG Atış Kontrol Radarı")
            .add_sensor("SAR Sentetik Açıklıklı Radar")
            .add_payload("Ağır Görev Test Yükü (Sim-500)")
            .add_payload("Lazer İşaretleme ve Eğitim Podu")
            .add_payload("Elektronik Destek (ESM) Karşı Tedbir Podu")
            .set_comms_module("SATCOM Uydu Haberleşme Terminali (Ku-Band)")
            .build()
        )

    def construct_custom_uav(
        self,
        model_name: Optional[str],
        fuel_kg: float,
        sensors: List[str],
        payloads: List[str],
        comms_name: str,
    ) -> UAVPlatform:
        """
        Kullanıcı arayüzünden veya harici servislerden gelen özel parametrelerle
        adım adım İHA konfigürasyonu oluşturur ve doğrular.
        """
        b = self.builder
        b.reset()
        b.set_airframe(model_name)
        b.set_fuel_capacity(fuel_kg)
        for sensor_name in sensors:
            b.add_sensor(sensor_name)
        for payload_name in payloads:
            b.add_payload(payload_name)
        if comms_name:
            b.set_comms_module(comms_name)
        return b.build()
