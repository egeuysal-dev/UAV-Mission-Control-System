"""
GoF Decorator Kalıbı — Component, ConcreteComponent ve Soyut Decorator Modülü:
`TelemetryChannel`, `BaseRadioChannel`, `TelemetryChannelDecorator`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Tuple

from src.models.telemetry_models import (
    TelemetryPacketResult,
    TelemetryProcessingError,
    TelemetryStageRecord,
)
from src.utils.logger import system_logger


class TelemetryChannel(ABC):
    """
    GoF Decorator Kalıbı — Component (Soyut Bileşen Arayüzü) Sınıfı.

    Hem temel radyo kanalı (`BaseRadioChannel`) hem de tüm dekoratör katmanları
    (`TelemetryChannelDecorator` alt sınıfları) bu arayüzü uygular.
    """

    @abstractmethod
    def transmit(self, payload: str) -> TelemetryPacketResult:
        """
        Telemetri mesajını kanal ve sarmalayıcı katmanlar üzerinden işleyerek
        aşama kayıtlarını içeren `TelemetryPacketResult` döndürür.
        """

    @abstractmethod
    def receive(self, frame: str) -> str:
        """
        İletilen çerçeveyi (frame) dış katmandan iç katmana doğru çözerek
        orijinal telemetri mesajını geri elde eder.
        """

    @abstractmethod
    def get_pipeline_layers(self) -> List[str]:
        """İçten dışa doğru aktif nesne sarmalama zincirindeki sınıf isimlerini döndürür."""

    @abstractmethod
    def format_wrapping_chain(self) -> str:
        """Nesne sarmalama yapısını `Outer(Inner(BaseRadioChannel))` biçiminde metinleştirir."""


class BaseRadioChannel(TelemetryChannel):
    """
    GoF Decorator Kalıbı — ConcreteComponent (Somut Temel Bileşen) Sınıfı.

    Hiçbir ek şifreleme, sıkıştırma veya parazit koruma katmanı olmadan
    temel radyo frekansı üzerinden ham telemetri paketi oluşturan çekirdek sınıf.
    """

    def __init__(self, frequency_band: str = "UHF-433MHz") -> None:
        self._frequency_band = frequency_band

    @property
    def frequency_band(self) -> str:
        """Radyo kanalının frekans bandı bilgisini döndürür."""
        return self._frequency_band

    def get_pipeline_layers(self) -> List[str]:
        """Temel kanalın tek elemanlı katman listesini döndürür."""
        return [self.__class__.__name__]

    def format_wrapping_chain(self) -> str:
        """Temel kanalın sınıf adını döndürür."""
        return f"{self.__class__.__name__}({self._frequency_band})"

    def transmit(self, payload: str) -> TelemetryPacketResult:
        """Ham telemetri mesajını temel radyo çerçevesine dönüştürür."""
        if not isinstance(payload, str) or not payload.strip():
            raise TelemetryProcessingError("Telemetri mesajı boş olamaz.")

        prefix = f"RAW_RADIO[{self._frequency_band}]:"
        framed_output = f"{prefix}{payload}"
        in_bytes = len(payload.encode("utf-8"))
        out_bytes = len(framed_output.encode("utf-8"))

        stage = TelemetryStageRecord(
            step_index=0,
            layer_name=self.__class__.__name__,
            operation_summary=f"Temel Radyo Çerçeveleme ({self._frequency_band})",
            input_data=payload,
            output_data=framed_output,
            input_size_bytes=in_bytes,
            output_size_bytes=out_bytes,
            metadata={"frequency_band": self._frequency_band},
        )
        chain = tuple(self.get_pipeline_layers())
        expr = self.format_wrapping_chain()
        system_logger.info(
            "Decorator",
            f"[BaseRadioChannel] Ham telemetri çerçevesi oluşturuldu ({out_bytes} bayt).",
        )
        return TelemetryPacketResult(
            original_payload=payload,
            final_payload=framed_output,
            wrapping_chain=chain,
            wrapping_expression=expr,
            stages=(stage,),
            original_size_bytes=in_bytes,
            final_size_bytes=out_bytes,
        )

    def receive(self, frame: str) -> str:
        """Temel radyo çerçeve başlığını kaldırarak ham mesajı döndürür."""
        prefix = f"RAW_RADIO[{self._frequency_band}]:"
        if not frame.startswith(prefix):
            raise TelemetryProcessingError(
                f"BaseRadioChannel başlığı uyuşmuyor (beklenen: '{prefix}')."
            )
        return frame[len(prefix) :]


class TelemetryChannelDecorator(TelemetryChannel):
    """
    GoF Decorator Kalıbı — Decorator (Soyut Sarmalayıcı) Sınıfı.

    Bir `TelemetryChannel` nesnesini kompozisyon (nesne referansı) yoluyla
    sarmalar ve alt dekoratör sınıflar için ortak şablon davranışını tanımlar.
    """

    def __init__(self, wrapped_channel: TelemetryChannel) -> None:
        if not isinstance(wrapped_channel, TelemetryChannel):
            raise TypeError(
                f"TelemetryChannelDecorator yalnızca TelemetryChannel nesnelerini sarmalayabilir; "
                f"verilen tip: {type(wrapped_channel).__name__}"
            )
        self._wrapped_channel: TelemetryChannel = wrapped_channel

    @property
    def wrapped_channel(self) -> TelemetryChannel:
        """Sarmalanan iç TelemetryChannel nesnesini döndürür."""
        return self._wrapped_channel

    def set_wrapped_channel(self, channel: TelemetryChannel) -> None:
        """Katman kaldırma veya yeniden sıralama işlemlerinde iç referansı günceller."""
        if not isinstance(channel, TelemetryChannel):
            raise TypeError("Sarmalanacak nesne TelemetryChannel arayüzünü uygulamalıdır.")
        self._wrapped_channel = channel

    def get_pipeline_layers(self) -> List[str]:
        """İç katmanların listesine kendi sınıf adını ekleyerek döndürür."""
        return self._wrapped_channel.get_pipeline_layers() + [self.__class__.__name__]

    def format_wrapping_chain(self) -> str:
        """Sarmalama zincirini iç içe fonksiyon/nesne gösterimiyle döndürür."""
        return f"{self.__class__.__name__}({self._wrapped_channel.format_wrapping_chain()})"

    @abstractmethod
    def _apply_layer(self, input_data: str) -> Tuple[str, str, Dict[str, Any]]:
        """
        Alt dekoratör sınıfın kendi veri dönüşümünü uyguladığı soyut metot.

        Returns:
            (output_data, operation_summary, metadata)
        """

    @abstractmethod
    def _reverse_layer(self, framed_data: str) -> str:
        """
        Alt dekoratör sınıfın kendi dönüşümünü tersine çevirdiği (çözdüğü) soyut metot.
        """

    def transmit(self, payload: str) -> TelemetryPacketResult:
        """
        Önce sarmalanan iç kanalın `transmit` işlemini çalıştırır, ardından
        elde edilen çıktıya kendi katman dönüşümünü ekleyerek yeni aşamayı kaydeder.
        """
        inner_result = self._wrapped_channel.transmit(payload)
        current_input = inner_result.final_payload
        in_bytes = len(current_input.encode("utf-8"))

        transformed_output, summary, metadata = self._apply_layer(current_input)
        out_bytes = len(transformed_output.encode("utf-8"))
        step_idx = len(inner_result.stages)

        new_stage = TelemetryStageRecord(
            step_index=step_idx,
            layer_name=self.__class__.__name__,
            operation_summary=summary,
            input_data=current_input,
            output_data=transformed_output,
            input_size_bytes=in_bytes,
            output_size_bytes=out_bytes,
            metadata=metadata,
        )

        chain = tuple(self.get_pipeline_layers())
        expr = self.format_wrapping_chain()
        system_logger.info(
            "Decorator",
            f"[{self.__class__.__name__}] Katman #{step_idx} uygulandı ({in_bytes}B -> {out_bytes}B).",
        )
        return TelemetryPacketResult(
            original_payload=inner_result.original_payload,
            final_payload=transformed_output,
            wrapping_chain=chain,
            wrapping_expression=expr,
            stages=inner_result.stages + (new_stage,),
            original_size_bytes=inner_result.original_size_bytes,
            final_size_bytes=out_bytes,
        )

    def receive(self, frame: str) -> str:
        """
        Dış katmandan başlayarak kendi dönüşümünü tersine çevirir ve
        elde edilen veriyi sarmalanan iç kanala iletir.
        """
        inner_frame = self._reverse_layer(frame)
        return self._wrapped_channel.receive(inner_frame)
