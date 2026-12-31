"""
GoF Decorator Kalıbı — Dinamik Katman Kayıt Defteri ve Zincir Yönetimi Modülü:
`DECORATOR_REGISTRY`, `build_telemetry_chain`, `remove_decorator_layer`.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Type, Union

from src.models.telemetry_models import TelemetryProcessingError
from src.patterns.decorator.base_channel import (
    BaseRadioChannel,
    TelemetryChannel,
    TelemetryChannelDecorator,
)
from src.patterns.decorator.layers import (
    AesEncryptionDecorator,
    AntiJammingDecorator,
    CompressionDecorator,
)


# Dinamik Katman Yönetimi Yardımcıları (Sıra Değiştirme / Katman Ekleme-Çıkarma)
DECORATOR_REGISTRY: Dict[str, Type[TelemetryChannelDecorator]] = {
    "CompressionDecorator": CompressionDecorator,
    "AesEncryptionDecorator": AesEncryptionDecorator,
    "AntiJammingDecorator": AntiJammingDecorator,
}


def wrap_telemetry_layer(
    channel: TelemetryChannel,
    layer_name: str,
    aes_key: Optional[bytes] = None,
    simulate_interference: bool = False,
) -> TelemetryChannel:
    """
    `DECORATOR_REGISTRY` kayıt defteri üzerinden verilen `channel` nesnesini
    belirtilen tek bir Decorator katmanıyla çalışma zamanında sarmalar (OCP).
    """
    decorator_cls = DECORATOR_REGISTRY.get(layer_name)
    if decorator_cls is None:
        raise TelemetryProcessingError(
            f"Bilinmeyen telemetri dekoratörü: '{layer_name}'. "
            f"Geçerli katmanlar: {list(DECORATOR_REGISTRY.keys())}"
        )

    layer_kwargs: Dict[str, object] = {}
    if decorator_cls is AesEncryptionDecorator:
        layer_kwargs["key"] = aes_key
    elif decorator_cls is AntiJammingDecorator:
        layer_kwargs["simulate_interference"] = simulate_interference
    return decorator_cls(channel, **layer_kwargs)


def build_telemetry_chain(
    layer_names: List[str],
    frequency_band: str = "UHF-433MHz",
    aes_key: Optional[bytes] = None,
    simulate_interference: bool = False,
) -> TelemetryChannel:
    """
    Verilen katman isimleri listesine göre çalışma zamanında `BaseRadioChannel`
    üzerine istenilen sırada Decorator zinciri inşa eder.
    """
    channel: TelemetryChannel = BaseRadioChannel(frequency_band=frequency_band)
    for name in layer_names:
        channel = wrap_telemetry_layer(
            channel=channel,
            layer_name=name,
            aes_key=aes_key,
            simulate_interference=simulate_interference,
        )
    return channel


def remove_decorator_layer(
    channel: TelemetryChannel,
    layer_to_remove: Union[str, Type[TelemetryChannelDecorator]],
) -> TelemetryChannel:
    """
    Mevcut bir Decorator sarmalama zincirinden belirtilen katmanı (sınıf adı veya
    sınıf tipi ile) çalışma zamanında çıkarır ve kalan zinciri koruyarak döndürür.
    """
    target_name = (
        layer_to_remove if isinstance(layer_to_remove, str) else layer_to_remove.__name__
    )

    # İçten dışa tüm dekoratör nesnelerini topla
    decorators: List[TelemetryChannelDecorator] = []
    cursor: TelemetryChannel = channel
    while isinstance(cursor, TelemetryChannelDecorator):
        decorators.append(cursor)
        cursor = cursor.wrapped_channel

    base_channel = cursor
    # İçten dışa sırala ve çıkarılmak istenen katmanı filtrele
    decorators.reverse()
    remaining = [d for d in decorators if d.__class__.__name__ != target_name]

    rebuilt: TelemetryChannel = base_channel
    for dec in remaining:
        dec.set_wrapped_channel(rebuilt)
        rebuilt = dec
    return rebuilt
