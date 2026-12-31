"""GoF Decorator Tasarım Kalıbı — Dinamik Telemetri Katmanları Modülü."""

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
from src.patterns.decorator.pipeline import (
    DECORATOR_REGISTRY,
    build_telemetry_chain,
    remove_decorator_layer,
    wrap_telemetry_layer,
)

__all__ = [
    "TelemetryChannel",
    "BaseRadioChannel",
    "TelemetryChannelDecorator",
    "CompressionDecorator",
    "AesEncryptionDecorator",
    "AntiJammingDecorator",
    "DECORATOR_REGISTRY",
    "wrap_telemetry_layer",
    "build_telemetry_chain",
    "remove_decorator_layer",
]
