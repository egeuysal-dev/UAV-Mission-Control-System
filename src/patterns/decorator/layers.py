"""
GoF Decorator Kalıbı — Somut Telemetri İşleme Katmanları Modülü:
`CompressionDecorator`, `AesEncryptionDecorator`, `AntiJammingDecorator`.
"""

from __future__ import annotations

import base64
import binascii
import os
import zlib
from typing import Any, Dict, Optional, Tuple

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from src.models.telemetry_models import TelemetryProcessingError
from src.patterns.decorator.base_channel import (
    TelemetryChannel,
    TelemetryChannelDecorator,
)
from src.utils.logger import system_logger


class CompressionDecorator(TelemetryChannelDecorator):
    """
    GoF Decorator Kalıbı — ConcreteDecorator 1 (Veri Sıkıştırma Katmanı).

    Telemetri verisini `zlib` (DEFLATE) algoritmasıyla sıkıştırır ve güvenli
    metin aktarımı için Base64 formatında kodlar.
    """

    _PREFIX: str = "ZLIB_B64:"

    def __init__(
        self,
        wrapped_channel: TelemetryChannel,
        compression_level: int = 6,
    ) -> None:
        super().__init__(wrapped_channel)
        if not (1 <= compression_level <= 9):
            raise ValueError("Sıkıştırma seviyesi 1 ile 9 arasında olmalıdır.")
        self._compression_level = compression_level

    def _apply_layer(self, input_data: str) -> Tuple[str, str, Dict[str, Any]]:
        raw_bytes = input_data.encode("utf-8")
        compressed_bytes = zlib.compress(raw_bytes, level=self._compression_level)
        encoded_b64 = base64.b64encode(compressed_bytes).decode("ascii")
        output_data = f"{self._PREFIX}{encoded_b64}"

        raw_len = len(raw_bytes)
        comp_len = len(compressed_bytes)
        ratio_pct = round((comp_len / raw_len) * 100.0, 1) if raw_len > 0 else 100.0

        summary = (
            f"ZLIB Sıkıştırma (Seviye {self._compression_level}): "
            f"Ham {raw_len}B -> Sıkıştırılmış {comp_len}B (%{ratio_pct}) + Base64"
        )
        metadata = {
            "algorithm": "DEFLATE (zlib)",
            "compression_level": self._compression_level,
            "raw_bytes": raw_len,
            "compressed_raw_bytes": comp_len,
            "compression_ratio_pct": ratio_pct,
        }
        return output_data, summary, metadata

    def _reverse_layer(self, framed_data: str) -> str:
        if not framed_data.startswith(self._PREFIX):
            raise TelemetryProcessingError(
                f"CompressionDecorator başlığı bulunamadı (beklenen: '{self._PREFIX}')."
            )
        b64_part = framed_data[len(self._PREFIX) :]
        try:
            compressed_bytes = base64.b64decode(b64_part.encode("ascii"), validate=True)
            decompressed_bytes = zlib.decompress(compressed_bytes)
            return decompressed_bytes.decode("utf-8")
        except (binascii.Error, zlib.error, UnicodeDecodeError) as exc:
            raise TelemetryProcessingError(f"Sıkıştırılmış telemetri verisi çözülemedi: {exc}") from exc


class AesEncryptionDecorator(TelemetryChannelDecorator):
    """
    GoF Decorator Kalıbı — ConcreteDecorator 2 (AES-256-GCM Şifreleme Katmanı).

    `cryptography` kütüphanesinin `AESGCM` sınıfını kullanarak gerçek kimlik
    doğrulamalı AES-256-GCM şifrelemesi uygular.

    Güvenlik Prensibi:
    Kaynak kod içerisine hiçbir sabit anahtar gömülmemiştir. Anahtar parametre
    olarak verilmezse önce `UAV_TELEMETRY_AES_KEY_B64` ortam değişkenine bakılır;
    tanımlı değilse çalışma zamanında kriptografik olarak güvenli `AESGCM.generate_key(256)`
    ile dinamik oturum anahtarı üretilir.
    """

    _PREFIX: str = "AES256GCM:"

    def __init__(
        self,
        wrapped_channel: TelemetryChannel,
        key: Optional[bytes] = None,
    ) -> None:
        super().__init__(wrapped_channel)
        self._key: bytes = self._resolve_or_generate_key(key)
        self._aesgcm: AESGCM = AESGCM(self._key)

    @staticmethod
    def _resolve_or_generate_key(explicit_key: Optional[bytes]) -> bytes:
        """
        Çalışma zamanı AES-256 anahtarını doğrular, ortam değişkeninden okur
        veya `os.urandom` tabanlı `AESGCM.generate_key` ile dinamik üretir.
        """
        if explicit_key is not None:
            if len(explicit_key) not in (16, 24, 32):
                raise ValueError("AES anahtarı 16, 24 veya 32 bayt (128/192/256 bit) olmalıdır.")
            return explicit_key

        env_key_b64 = os.environ.get("UAV_TELEMETRY_AES_KEY_B64")
        if env_key_b64:
            decoded = base64.b64decode(env_key_b64)
            if len(decoded) not in (16, 24, 32):
                raise ValueError("UAV_TELEMETRY_AES_KEY_B64 geçerli bir AES anahtar uzunluğunda değil.")
            return decoded

        return AESGCM.generate_key(bit_length=256)

    @property
    def session_key(self) -> bytes:
        """Testlerde alıcı-verici eşleşmesi için oturum anahtarına erişim sağlar."""
        return self._key

    def _apply_layer(self, input_data: str) -> Tuple[str, str, Dict[str, Any]]:
        nonce = os.urandom(12)  # 96-bit GCM standart nonce
        plaintext_bytes = input_data.encode("utf-8")
        ciphertext_with_tag = self._aesgcm.encrypt(nonce, plaintext_bytes, associated_data=None)

        nonce_b64 = base64.b64encode(nonce).decode("ascii")
        cipher_b64 = base64.b64encode(ciphertext_with_tag).decode("ascii")
        output_data = f"{self._PREFIX}{nonce_b64}:{cipher_b64}"

        key_bits = len(self._key) * 8
        nonce_hex_preview = nonce.hex()[:8]
        summary = (
            f"AES-{key_bits}-GCM Şifreleme (Nonce: {nonce_hex_preview}..., "
            f"128-bit GCM Bütünlük Etiketi)"
        )
        metadata = {
            "cipher": f"AES-{key_bits}-GCM",
            "nonce_bits": 96,
            "nonce_hex_preview": nonce_hex_preview,
            "auth_tag_bits": 128,
            "key_source": "RUNTIME_DYNAMIC",
        }
        return output_data, summary, metadata

    def _reverse_layer(self, framed_data: str) -> str:
        if not framed_data.startswith(self._PREFIX):
            raise TelemetryProcessingError(
                f"AesEncryptionDecorator başlığı bulunamadı (beklenen: '{self._PREFIX}')."
            )
        body = framed_data[len(self._PREFIX) :]
        parts = body.split(":", 1)
        if len(parts) != 2:
            raise TelemetryProcessingError("AES256GCM çerçeve formatı geçersiz (nonce:ciphertext bekleniyordu).")

        nonce_b64, cipher_b64 = parts
        try:
            nonce = base64.b64decode(nonce_b64.encode("ascii"), validate=True)
            ciphertext = base64.b64decode(cipher_b64.encode("ascii"), validate=True)
            plaintext_bytes = self._aesgcm.decrypt(nonce, ciphertext, associated_data=None)
            return plaintext_bytes.decode("utf-8")
        except (binascii.Error, InvalidTag, ValueError, UnicodeDecodeError) as exc:
            raise TelemetryProcessingError(
                f"AES-GCM şifre çözme veya bütünlük doğrulaması başarısız oldu: {exc}"
            ) from exc


class AntiJammingDecorator(TelemetryChannelDecorator):
    """
    GoF Decorator Kalıbı — ConcreteDecorator 3 (Temsili Parazit ve Hata Düzeltme Katmanı).

    Not: Bu sınıf gerçek radyo frekansı veya elektronik harp algoritması içermez.
    Yalnızca eğitim amaçlı olarak CRC32 sağlama toplamı (checksum), temsili parazit
    (bit/karakter bozulması) enjeksiyonu ve yedekli blok (FEC simülasyonu) ile
    hata kurtarma davranışını modeller.
    """

    _PREFIX: str = "AJ_FEC|"

    def __init__(
        self,
        wrapped_channel: TelemetryChannel,
        simulate_interference: bool = False,
    ) -> None:
        super().__init__(wrapped_channel)
        self._simulate_interference = simulate_interference

    @property
    def simulate_interference(self) -> bool:
        """Temsili parazit enjeksiyonu simülasyonunun aktif olup olmadığını döndürür."""
        return self._simulate_interference

    def _apply_layer(self, input_data: str) -> Tuple[str, str, Dict[str, Any]]:
        raw_bytes = input_data.encode("utf-8")
        crc_value = zlib.crc32(raw_bytes) & 0xFFFFFFFF
        crc_hex = f"{crc_value:08X}"

        # Temsili FEC yedek (parity/recovery) bloğu
        fec_backup_b64 = base64.b64encode(raw_bytes).decode("ascii")

        errors_fixed = 0
        if self._simulate_interference and len(raw_bytes) > 0:
            # Temsili olarak ilk baytın terslenerek bozulduğunu ve FEC yedek bloğu
            # artı CRC32 kontrolüyle otomatik onarıldığını simüle et
            corrupted_sample = bytearray(raw_bytes)
            corrupted_sample[0] ^= 0xFF
            corrupted_crc = zlib.crc32(bytes(corrupted_sample)) & 0xFFFFFFFF
            if corrupted_crc != crc_value:
                recovered_bytes = base64.b64decode(fec_backup_b64.encode("ascii"))
                assert (zlib.crc32(recovered_bytes) & 0xFFFFFFFF) == crc_value
                errors_fixed = 1

        output_data = (
            f"{self._PREFIX}CRC32:{crc_hex}|FEC:{fec_backup_b64}|FIXED:{errors_fixed}|{input_data}"
        )

        if errors_fixed > 0:
            summary = (
                f"Anti-Jamming CRC32 ({crc_hex}) + Temsili FEC: "
                f"1 simüle edilmiş kanal hatası tespit edildi ve onarıldı"
            )
        else:
            summary = f"Anti-Jamming CRC32 ({crc_hex}) + Temsili FEC Koruma Bloğu Eklendi"

        metadata = {
            "crc32_hex": crc_hex,
            "simulated_interference": self._simulate_interference,
            "simulated_errors_fixed": errors_fixed,
            "fec_redundancy_active": True,
        }
        return output_data, summary, metadata

    def _reverse_layer(self, framed_data: str) -> str:
        if not framed_data.startswith(self._PREFIX):
            raise TelemetryProcessingError(
                f"AntiJammingDecorator başlığı bulunamadı (beklenen: '{self._PREFIX}')."
            )

        parts = framed_data.split("|", 4)
        if len(parts) != 5:
            raise TelemetryProcessingError("AntiJammingDecorator çerçeve yapısı bozuk.")

        _, crc_token, fec_token, _fixed_token, payload = parts
        if not crc_token.startswith("CRC32:") or not fec_token.startswith("FEC:"):
            raise TelemetryProcessingError("AntiJammingDecorator CRC32 veya FEC alanı eksik.")

        expected_crc_hex = crc_token.split(":", 1)[1]
        fec_b64 = fec_token.split(":", 1)[1]

        actual_crc_val = zlib.crc32(payload.encode("utf-8")) & 0xFFFFFFFF
        actual_crc_hex = f"{actual_crc_val:08X}"

        if actual_crc_hex == expected_crc_hex:
            return payload

        # Gövde bozulmuşsa temsili FEC yedek bloğundan kurtarmayı dene
        try:
            recovered_bytes = base64.b64decode(fec_b64.encode("ascii"), validate=True)
            recovered_crc_hex = f"{(zlib.crc32(recovered_bytes) & 0xFFFFFFFF):08X}"
            if recovered_crc_hex == expected_crc_hex:
                system_logger.warning(
                    "Decorator",
                    f"[AntiJammingDecorator] CRC uyuşmazlığı ({actual_crc_hex} != {expected_crc_hex}) "
                    f"temsili FEC bloğu ile onarıldı.",
                )
                return recovered_bytes.decode("utf-8")
        except Exception as exc:
            raise TelemetryProcessingError(
                "AntiJammingDecorator: Bozuk paket FEC ile kurtarılamadı."
            ) from exc

        raise TelemetryProcessingError(
            f"AntiJammingDecorator: CRC32 doğrulaması başarısız ({actual_crc_hex} != {expected_crc_hex}) "
            f"ve FEC kurtarma bloğu geçersiz."
        )
