"""
GoF Builder Kalıbı — Product (Ürün) Modülü: `UAVPlatform`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from src.models.uav_models import CommsModuleSpec, PayloadSpec, SensorSpec


@dataclass
class UAVPlatform:
    """
    GoF Builder Kalıbı — Product (Ürün) Sınıfı.

    Adım adım yapılandırılan İHA platformunu, alt bileşenlerini, ağırlık dağılımını
    ve teknik/operasyonel doğrulama kurallarını temsil eder.
    """

    model_name: str = ""
    mission_type: str = ""  # "STRIKE" veya "RECON"
    airframe_type: str = ""
    empty_weight_kg: float = 0.0
    max_takeoff_weight_kg: float = 0.0
    max_fuel_capacity_kg: float = 0.0
    min_fuel_required_kg: float = 50.0
    max_hardpoints: int = 0
    max_sensor_slots: int = 3
    fuel_weight_kg: float = 0.0
    sensors: List[SensorSpec] = field(default_factory=list)
    payloads: List[PayloadSpec] = field(default_factory=list)
    comms_module: Optional[CommsModuleSpec] = None

    @property
    def sensors_weight_kg(self) -> float:
        """Takılı tüm sensörlerin toplam ağırlığını (kg) hesaplar."""
        return sum(sensor.weight_kg for sensor in self.sensors)

    @property
    def payloads_weight_kg(self) -> float:
        """Takılı tüm faydalı yüklerin toplam ağırlığını (kg) hesaplar."""
        return sum(payload.weight_kg for payload in self.payloads)

    @property
    def comms_weight_kg(self) -> float:
        """Haberleşme modülünün ağırlığını (kg) döndürür."""
        return self.comms_module.weight_kg if self.comms_module is not None else 0.0

    @property
    def total_weight_kg(self) -> float:
        """
        İHA'nın toplam kalkış ağırlığını (Boş Ağırlık + Yakıt + Sensörler + Yükler + Haberleşme) hesaplar.
        """
        return (
            self.empty_weight_kg
            + self.fuel_weight_kg
            + self.sensors_weight_kg
            + self.payloads_weight_kg
            + self.comms_weight_kg
        )

    @property
    def remaining_weight_capacity_kg(self) -> float:
        """Maksimum kalkış ağırlığına (MTOW) kalan kullanılabilir ağırlık marjını döndürür."""
        return self.max_takeoff_weight_kg - self.total_weight_kg

    @property
    def estimated_endurance_hours(self) -> float:
        """
        Yakıt miktarı (varsa harici yakıt tankı dahil) ve toplam ağırlığa göre
        sentetik tahmini havada kalış süresini (saat) hesaplar.
        """
        if self.fuel_weight_kg <= 0 or self.total_weight_kg <= 0:
            return 0.0
        aux_fuel_bonus = sum(
            120.0 for p in self.payloads if p.category == "AUX_FUEL"
        )
        effective_fuel = self.fuel_weight_kg + aux_fuel_bonus
        burn_rate_kg_per_hr = max(18.0, self.total_weight_kg * 0.025)
        return round(effective_fuel / burn_rate_kg_per_hr, 1)

    def get_performance_metrics(self) -> Dict[str, Any]:
        """
        Aerodinamik performans ve 5 eksenli yetenek analizini `UAVPerformanceService`
        uygulama servisine delege eder.
        """
        from src.services.performance_service import UAVPerformanceService

        return UAVPerformanceService.evaluate(self)

    def validate(self) -> Tuple[bool, List[str]]:
        """
        İHA yapılandırmasının tüm mühendislik ve görev kısıtlarına uygunluğunu denetler.

        Returns:
            (is_valid, errors): Geçerlilik durumu ve tespit edilen hata mesajları listesi.
        """
        errors: List[str] = []

        # 1. Gövde (Airframe) kontrolü
        if not self.model_name or not self.airframe_type or not self.mission_type:
            errors.append("Gövde (Airframe) ve görev profili tanımlanmamış.")

        # 2. Yakıt kapasitesi ve minimum yakıt kontrolü
        if self.fuel_weight_kg <= 0:
            errors.append("Yakıt miktarı 0 kg'dan büyük olmalıdır.")
        elif self.fuel_weight_kg < self.min_fuel_required_kg:
            errors.append(
                f"{self.mission_type} profili için minimum {self.min_fuel_required_kg:.0f} kg "
                f"yakıt gereklidir (girilen: {self.fuel_weight_kg:.0f} kg)."
            )
        elif self.fuel_weight_kg > self.max_fuel_capacity_kg:
            errors.append(
                f"Yakıt miktarı ({self.fuel_weight_kg:.0f} kg), gövde maksimum yakıt "
                f"kapasitesini ({self.max_fuel_capacity_kg:.0f} kg) aşıyor."
            )

        # 3. Haberleşme modülü kontrolü
        if self.comms_module is None:
            errors.append("Haberleşme modülü (Comms Module) seçilmemiş.")

        # 4. Sensör sayısı ve uyumluluk kontrolü
        if len(self.sensors) == 0:
            errors.append("Görev güvenliği için en az 1 sensör seçilmelidir.")
        elif len(self.sensors) > self.max_sensor_slots:
            errors.append(
                f"Sensör sayısı ({len(self.sensors)}), maksimum sensör yuvası "
                f"kapasitesini ({self.max_sensor_slots}) aşıyor."
            )

        for sensor in self.sensors:
            if self.mission_type and self.mission_type not in sensor.compatible_missions:
                errors.append(
                    f"Uyumsuz Sensör: '{sensor.name}' yalnızca {sensor.compatible_missions} "
                    f"görev profiliyle uyumludur ({self.mission_type} gövdesine takılamaz)."
                )

        # 5. Faydalı yük istasyon (hardpoint) sayısı ve uyumluluk kontrolü
        if len(self.payloads) > self.max_hardpoints:
            errors.append(
                f"Takılan faydalı yük sayısı ({len(self.payloads)}), gövde istasyon "
                f"(hardpoint) kapasitesini ({self.max_hardpoints}) aşıyor."
            )

        for payload in self.payloads:
            if self.mission_type and self.mission_type not in payload.compatible_missions:
                errors.append(
                    f"Uyumsuz Faydalı Yük: '{payload.name}' yalnızca {payload.compatible_missions} "
                    f"görev profiliyle uyumludur ({self.mission_type} gövdesine takılamaz)."
                )

        # 6. Maksimum Kalkış Ağırlığı (MTOW) kontrolü
        if self.max_takeoff_weight_kg > 0 and self.total_weight_kg > self.max_takeoff_weight_kg:
            excess = self.total_weight_kg - self.max_takeoff_weight_kg
            errors.append(
                f"Maksimum Kalkış Ağırlığı (MTOW) Aşıldı: Toplam ağırlık "
                f"{self.total_weight_kg:.1f} kg, izin verilen MTOW "
                f"{self.max_takeoff_weight_kg:.1f} kg (Aşım: +{excess:.1f} kg)."
            )

        return (len(errors) == 0, errors)

    def to_summary_dict(self) -> Dict[str, Any]:
        """Kullanıcı arayüzü ve raporlama için yapılandırma özetini sözlük olarak döndürür."""
        is_valid, errors = self.validate()
        return {
            "model_name": self.model_name,
            "mission_type": self.mission_type,
            "airframe_type": self.airframe_type,
            "empty_weight_kg": self.empty_weight_kg,
            "fuel_weight_kg": self.fuel_weight_kg,
            "sensors_weight_kg": self.sensors_weight_kg,
            "payloads_weight_kg": self.payloads_weight_kg,
            "comms_weight_kg": self.comms_weight_kg,
            "total_weight_kg": self.total_weight_kg,
            "max_takeoff_weight_kg": self.max_takeoff_weight_kg,
            "remaining_weight_capacity_kg": self.remaining_weight_capacity_kg,
            "estimated_endurance_hours": self.estimated_endurance_hours,
            "sensors": [s.name for s in self.sensors],
            "payloads": [p.name for p in self.payloads],
            "comms_module": self.comms_module.name if self.comms_module else None,
            "hardpoints_used": f"{len(self.payloads)}/{self.max_hardpoints}",
            "sensor_slots_used": f"{len(self.sensors)}/{self.max_sensor_slots}",
            "is_valid": is_valid,
            "validation_errors": errors,
        }
