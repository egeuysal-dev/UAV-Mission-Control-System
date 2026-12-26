"""
GoF Adapter Kalıbı — Adaptee (Harici / Uyumsuz Sensör SDK'ları) Modülü:
`LegacyStanagRadarSDK`, `VendorThermalDevice`.
"""

from __future__ import annotations

import math
from copy import deepcopy
from typing import Any, Dict, List, Optional


class LegacyStanagRadarSDK:
    """
    GoF Adapter Kalıbı — Adaptee 1 (Uyumsuz Eski Nesil STANAG Radar SDK'sı).

    Farklı bir metot imzasına (`fetch_polar_blip_buffer`) ve İngiliz/Askeri birimler
    (Miliradyan, Yard, Feet, dB) içeren pipe (`|`) ayracıyla biçimlendirilmiş
    ham ASCII veri yapısına sahiptir. MissionComputer ile doğrudan kullanılamaz.
    """

    _PRESET_BLIPS: List[str] = [
        "STANAG4607|TRK:104|AZ_MRAD:1047.20|RNG_YD:15310.6|ALT_FT:3937.0|SNR_DB:22.0|CLS:2",
        "STANAG4607|TRK:109|AZ_MRAD:2356.19|RNG_YD:24059.5|ALT_FT:8202.1|SNR_DB:19.5|CLS:3",
        "STANAG4607|TRK:115|AZ_MRAD:4712.39|RNG_YD:9842.5|ALT_FT:1640.4|SNR_DB:24.0|CLS:2",
    ]

    def __init__(
        self,
        custom_blip_buffer: Optional[str] = None,
        status_code: int = 0x00,
    ) -> None:
        self._custom_blip_buffer = custom_blip_buffer
        self._status_code = status_code
        self._cursor = 0

    def get_radar_status_code(self) -> int:
        """
        Eski nesil radar donanım durum kodunu döndürür.
        0x00: Normal Çalışma, != 0x00: Donanım/Senkronizasyon Hatası.
        """
        return self._status_code

    def set_radar_status_code(self, status_code: int) -> None:
        """Simülasyon testi için radar durum kodunu günceller."""
        self._status_code = status_code

    def set_custom_blip_buffer(self, blip_buffer: Optional[str]) -> None:
        """Belirli bir ham telemetri dizesini test veya simülasyon için enjekte eder."""
        self._custom_blip_buffer = blip_buffer

    def fetch_polar_blip_buffer(self) -> str:
        """
        Kutupsal koordinatlarda ham STANAG radar izini ASCII dize olarak döndürür.

        Format:
            STANAG4607|TRK:<id>|AZ_MRAD:<miliradyan>|RNG_YD:<yard>|ALT_FT:<feet>|SNR_DB:<db>|CLS:<kod>
        """
        if self._custom_blip_buffer is not None:
            return self._custom_blip_buffer

        blip = self._PRESET_BLIPS[self._cursor % len(self._PRESET_BLIPS)]
        self._cursor += 1
        return blip


class VendorThermalDevice:
    """
    GoF Adapter Kalıbı — Adaptee 2 (Uyumsuz Üçüncü Parti Termal Kamera Cihazı).

    `capture_heat_signature_json()` metodu üzerinden iç içe geçmiş (nested) bir
    sözlük yapısında Radyan, Deniz Mili (NM) ve Kelvin (K) cinsinden ham ısı izi
    verisi üretir. MissionComputer tarafından doğrudan anlaşılamaz.
    """

    _PRESET_SIGNATURES: List[Dict[str, Any]] = [
        {
            "device_header": {
                "vendor": "OptoTherm-X",
                "fw_ver": "4.2.1",
                "sensor_health": "NOMINAL",
            },
            "hotspot": {
                "blob_uid": "208",
                "angle_rad": round(math.pi / 4, 6),  # 45.0 derece
                "slant_range_nm": 6.0,               # 11.112 km
                "elevation_m": 850.0,
                "peak_temp_kelvin": 353.15,          # 80 °C
                "pixel_cluster_pct": 91.0,
                "signature_tag": "ENGINE_PLUME",
            },
        },
        {
            "device_header": {
                "vendor": "OptoTherm-X",
                "fw_ver": "4.2.1",
                "sensor_health": "NOMINAL",
            },
            "hotspot": {
                "blob_uid": "214",
                "angle_rad": round(math.pi, 6),      # 180.0 derece
                "slant_range_nm": 4.5,               # 8.334 km
                "elevation_m": 420.0,
                "peak_temp_kelvin": 335.15,          # 62 °C
                "pixel_cluster_pct": 82.0,
                "signature_tag": "GENERATOR_HEAT",
            },
        },
        {
            "device_header": {
                "vendor": "OptoTherm-X",
                "fw_ver": "4.2.1",
                "sensor_health": "NOMINAL",
            },
            "hotspot": {
                "blob_uid": "221",
                "angle_rad": round(5 * math.pi / 3, 6),  # 300.0 derece
                "slant_range_nm": 8.0,                   # 14.816 km
                "elevation_m": 1150.0,
                "peak_temp_kelvin": 318.15,              # 45 °C
                "pixel_cluster_pct": 74.0,
                "signature_tag": "THERMAL_ANOMALY",
            },
        },
    ]

    def __init__(self, custom_payload: Optional[Dict[str, Any]] = None) -> None:
        self._custom_payload = custom_payload
        self._cursor = 0

    def set_custom_payload(self, payload: Optional[Dict[str, Any]]) -> None:
        """Test veya simülasyon senaryoları için özel ham sözlük verisi ayarlar."""
        self._custom_payload = payload

    def capture_heat_signature_json(self) -> Dict[str, Any]:
        """Üreticiye özgü formatta ham termal kamera verisini döndürür."""
        if self._custom_payload is not None:
            return deepcopy(self._custom_payload)

        frame = deepcopy(self._PRESET_SIGNATURES[self._cursor % len(self._PRESET_SIGNATURES)])
        self._cursor += 1
        return frame
