"""
GoF Adapter Kalıbı — Client (Görev Bilgisayarı) Modülü: `MissionComputer`.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from src.models.sensor_models import TargetData
from src.patterns.adapter.adapters import TargetSensor
from src.utils.logger import system_logger


class MissionComputer:
    """
    GoF Adapter Kalıbı — Client (İstemci / Görev Bilgisayarı) Sınıfı.

    Somut sensör sınıflarından (`LegacyStanagRadarSDK`, `VendorThermalDevice`)
    tamamen habersizdir; yalnızca `TargetSensor` soyut arayüzü üzerinden
    hedef verilerini toplar ve işler (Open/Closed & Dependency Inversion).
    """

    def __init__(self, sensors: Optional[List[TargetSensor]] = None) -> None:
        self._sensors: List[TargetSensor] = []
        if sensors:
            for sensor in sensors:
                self.register_sensor(sensor)

    def register_sensor(self, sensor: TargetSensor) -> None:
        """Görev bilgisayarına TargetSensor arayüzünü sağlayan bir sensör bağlar."""
        if not isinstance(sensor, TargetSensor):
            raise TypeError(
                f"MissionComputer yalnızca TargetSensor arayüzünü kabul eder; "
                f"verilen tip: {type(sensor).__name__}"
            )
        self._sensors.append(sensor)
        info = sensor.get_sensor_info()
        system_logger.info(
            "MissionComputer",
            f"Sensör kaydedildi: {info.get('sensor_name')} ({info.get('adapter_class')}).",
        )

    def clear_sensors(self) -> None:
        """Kayıtlı tüm sensörleri temizler."""
        self._sensors.clear()

    def get_registered_sensors(self) -> List[Dict[str, Any]]:
        """Kayıtlı tüm sensörlerin meta veri listesini döndürür."""
        return [sensor.get_sensor_info() for sensor in self._sensors]

    def collect_all_targets(self) -> List[TargetData]:
        """
        Kayıtlı tüm sensörlerden polimorfik olarak `read_target_data()` çağrısı
        ile standartlaştırılmış hedef verilerini toplar.
        """
        targets: List[TargetData] = []
        for sensor in self._sensors:
            target = sensor.read_target_data()
            targets.append(target)
        return targets

    def filter_high_confidence_targets(self, min_confidence: float = 0.75) -> List[TargetData]:
        """Belirtilen güven eşiğinin üzerindeki normalize hedefleri filtreler."""
        all_targets = self.collect_all_targets()
        return [t for t in all_targets if t.confidence_score >= min_confidence]
