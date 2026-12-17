"""
Hava sahası tehditleri ve dinamik görev varlıkları (Factory Method Kalıbı) için
veri modelleri ve özel hatalar.

Tüm tehdit ve hava olayı verileri eğitim ve simülasyon amaçlı sentetik değerlerdir.
"""

from __future__ import annotations

from dataclasses import dataclass

from src.models.navigation_models import Point2D


class ThreatFactoryError(ValueError):
    """
    Factory Method üzerinden geçersiz bir tehdit türü, sınır dışı koordinat veya
    hatalı yarıçap istendiğinde fırlatılan özel istisna sınıfı.
    """


@dataclass(frozen=True)
class ThreatProfileSpec:
    """Üretilen bir hava sahası tehdidinin temel teknik ve operasyonel parametreleri."""

    threat_id: str
    threat_type: str
    display_name: str
    center: Point2D
    radius_km: float
    ceiling_m: float
    rf_jamming_db: float
    severity: str
    color_hex: str
    countermeasure_hint: str
    description: str
