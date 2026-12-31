# ⚙️ İHA Görev ve Uçuş Kontrol Yazılımı — Kurulum ve Kullanım Kılavuzu

Bu doküman; **İHA Görev ve Uçuş Kontrol Yazılımı (UAV Mission & Flight Control)** projesinin yerel geliştirme ortamında sıfırdan kurulması, çalıştırılması, 11 simülasyon ekranının kullanılması ve olası kurulum sorunlarının giderilmesi için hazırlanmıştır.

> **Kapsam Notu:** Bu yazılım tamamen eğitim, yazılım mimarisi ve **9 Gang of Four (GoF)** tasarım kalıbının (`Builder`, `Adapter`, `Decorator`, `State`, `Strategy`, `Factory Method`, `Command`, `Composite`, `Iterator`) uygulamalı simülasyonu için geliştirilmiştir. Gerçek uçuş donanımı veya fiziksel sensör bağlantısı gerektirmez; tüm veriler sentetik olarak üretilir.

---

## 1. Sistem Gereksinimleri

| Bileşen | Minimum Gereksinim | Doğrulanan Sürüm |
|---|---|---|
| **Python** | Python `3.12+` | Python `3.14.1` |
| **Paket Yöneticisi** | `pip` `24.0+` | `pip` (Python dahili) |
| **İşletim Sistemi** | Windows 10/11, macOS veya Linux | Windows 11 (PowerShell) |
| **Web Tarayıcı** | Güncel Chrome, Edge veya Firefox | Chrome / Edge |
| **İnternet Bağlantısı** | Kurulum ve Mermaid UML SVG çizimi için | Opsiyonel (simülasyon çevrimdışı çalışır) |

### Temel Python Bağımlılıkları ([`requirements.txt`](../requirements.txt))
- `streamlit>=1.39.0` — Etkileşimli web tabanlı Yer Kontrol İstasyonu (YKİ / GCS) arayüzü
- `plotly>=5.24.0` — 2B/3B taktik haritalar, PFD havacılık kadranları, radar/FLIR, RF spektrum ve durum makinesi grafikleri
- `cryptography>=43.0.0` — `AesEncryptionDecorator` için gerçek `AES-256-GCM` kimlik doğrulamalı şifreleme
- `pytest>=8.3.0` — Otomatik birim ve entegrasyon test çerçevesi

---

## 2. Adım Adım Kurulum

### 2.1. Depoyu Klonlama
```powershell
git clone https://github.com/egeuysal-dev/UAV-Mission-Control-System.git
cd UAV-Mission-Control-System
```

### 2.2. Sanal Ortam (`.venv`) Oluşturma ve Etkinleştirme

#### Windows (PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

> **PowerShell ExecutionPolicy Notu:** Eğer `Activate.ps1` çalıştırılırken betik çalıştırma ilkesi hatası alırsanız, sanal ortamı etkinleştirmeden tüm komutları doğrudan `.\.venv\Scripts\python.exe -m ...` biçiminde çalıştırabilirsiniz.

#### macOS / Linux (Bash / Zsh)
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2.3. Bağımlılıkların Yüklenmesi ve Doğrulanması
```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Kurulumun başarılı olduğunu doğrulamak için test paketini çalıştırın:
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```
Beklenen çıktı: **`74 passed`** (tüm birim ve entegrasyon testlerinin hatasız geçmesi).

---

## 3. Uygulamayı Çalıştırma

### 3.1. Standart Başlatma (Önerilen)
```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8501
```
Uygulama başlatıldığında tarayıcınızdan aşağıdaki adresi açın:
- **Yerel Adres:** `http://localhost:8501`

### 3.2. Alternatif Port ile Başlatma
`8501` portu başka bir uygulama tarafından kullanılıyorsa farklı bir port belirtebilirsiniz:
```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8502
```

### 3.3. Opsiyonel Ortam Değişkeni (`AES-256-GCM` Oturum Anahtarı)
`AesEncryptionDecorator` kaynak kod içinde **hiçbir sabit anahtar (hardcoded secret)** barındırmaz. Varsayılan olarak çalışma zamanında `AESGCM.generate_key(256)` ile kriptografik dinamik anahtar üretir. İsterseniz kendi Base64 kodlu 32 baytlık anahtarınızı ortam değişkeni olarak verebilirsiniz:
```powershell
$env:UAV_TELEMETRY_AES_KEY_B64 = "<32-byte-base64-encoded-key>"
.\.venv\Scripts\python.exe -m streamlit run app.py
```

---

## 4. Arayüz Ekranları ve Kullanım Rehberi

Uygulama açıldığında tüm ekranların en üstünde sabit bir **Üst Aviyonik Telemetri Durum Şeridi (`Top HUD Bar`)** yer alır; aktif İHA modeli, görev saati (`T+HH:MM:SS`), uçuş fazı rozeti, pusula baş açısı, yakıt seviyesi, veri bağı SNR değeri (`dB`), aktif Decorator güvenlik çipleri (`ZLIB`, `AES-256-GCM`, `CRC32/FEC`) ve GPS/aviyonik voltajı anlık olarak izlenir.

| Ekran | İlgili GoF Kalıbı | Başlıca Etkileşimli Özellikler |
|---|---|---|
| **1. 📊 Dashboard** | 5 Kalıp Orkestrasyonu | 4'lü PFD havacılık kadranları, zaman adımlı görev oynatıcı (`+1 Adım`, `5x Hızlı Uçuş`, `Kritik Yakıt %14 Failsafe Testi`), **3 Tek Tıkla Hazır Taktik Senaryo**, 2B Harita + FOV Konisi, **3B Hava Sahası & Radar Kubbeleri**, **Dikey İrtifa/Arazi Kesiti (VSD)**, **JSON/CSV Görev Sonu Raporu (AAR)** indirme. |
| **2. 🛠️ UAV Configuration** | **Builder** (Yaratımsal) | `ReconUAVBuilder` / `StrikeUAVBuilder` ile adım adım İHA inşası, MTOW ve görev profili uyumluluk doğrulaması, `MissionPrepDirector` hazır reçeteleri, **2B İHA Gövde & Kanat İstasyon Şeması (CAD Blueprint)**, **5 Eksenli Yetenek Radar Grafiği** ve aerodinamik uçuş zarfı hesabı. |
| **3. 📡 Sensor Integration** | **Adapter** (Yapısal) | `StanagRadarAdapter` ve `ThermalCameraAdapter` ham vs. normalize dönüşüm karşılaştırması, **Taktik PPI Radar Tarama Ekranı (Sweep Beam)**, **Sentetik EO/IR Termal Kamera (FLIR) Vizörü (`WHOT`/`BHOT`)**, 360° tam sektör taraması ve canlı ham paket enjeksiyon laboratuvarı. |
| **4. 🔐 Telemetry System** | **Decorator** (Yapısal) | `BaseRadioChannel` üzerine `Compression`, `AesEncryption` ve `AntiJamming` katmanlarını dinamik ekleme/çıkarma ve sıra değiştirme, paket boyutu & gecikme analizi, **Elektronik Harp (EW) RF Spektrum Analizörü**, canlı **RF Bit-Flip** ve **MITM Tampering** siber saldırı testleri. |
| **5. 🎮 Flight Controller** | **State** (Davranışsal) | 4'lü PFD kokpit kadranları, **Canlı Vurgulanan Durum Makinesi Diyagramı**, izin verilen (`✅`) / reddedilen (`🚫`) komut yetkilendirmesi, `trigger_emergency` acil eve dönüş (Failsafe) testi ve uçuş dinamikleri grafiği. |
| **6. 🧭 Navigation** | **Strategy** (Davranışsal) | `ShortestPathStrategy`, `RadarEvasionStrategy` ve `LoiteringSearchStrategy` algoritmalarının başlangıç/hedef koordinatları ve kısıtlı bölge yarıçaplarına göre **2B Harita**, **3B Yörünge & Radar Kubbeleri** ve **Dikey İrtifa Kesiti (VSD)** sekmelerinde karşılaştırılması. |
| **7. 🏭 Threat Factory** | **Factory Method** (Yaratımsal) | `SamRadarFactory`, `EwJammerFactory` ve `WeatherHazardFactory` üzerinden 2B/3B haritaya dinamik tehdit/fırtına üretimi, polimorfik etki analizi ve RF spektruma canlı EW karıştırma enjeksiyonu. |
| **8. 📜 Command Queue** | **Command** (Davranışsal) | FIFO görev komut kuyruğu, atomik geri almalı `MacroMissionCommand` dizileri, canlı **↩️ Geri Al (Undo) / ↪️ Yinele (Redo)** harita geri sarma ve zaman damgalı denetim kaydı (Audit Log). |
| **9. 🌳 Fleet Hierarchy** | **Composite** (Yapısal) | Hiyerarşik İHA Filo / Sürü ağacı (`UAVSquadronComposite` ➡️ `UAVUnitLeaf`), dinamik İHA/kol ekleme-çıkarma, **Plotly Sunburst** özyinelemeli metrik dağılımı ve tek tip toplu emir yayınlama. |
| **10. 🔁 Mission Iterator** | **Iterator** (Davranışsal) | Filo ağacı (DFS, BFS, RECON/STRIKE filtreli), rota dönüş noktaları (İleri / Tersine RTB imleç haritası) ve öncelikli tehdit gezginleri (`next_item()`, `reset()`). |
| **11. 📐 Design Patterns** | Tüm 9 GoF Kalıbı + UML | Bellekte çalışan gerçek Python nesnelerini ve bellek adreslerini (`id`) gösteren **Canlı Kalıp Nesne Denetçisi**, 10 etkileşimli **Görsel Mermaid SVG UML Diyagramı** ve tam mimari dokümantasyon. |

---

## 5. Sık Karşılaşılan Sorunlar ve Çözümleri

| Sorun | Olası Neden | Çözüm |
|---|---|---|
| `streamlit` komutu tanınmıyor | Sanal ortam etkinleştirilmemiş veya PATH'te değil | Komutu `.\.venv\Scripts\python.exe -m streamlit run app.py` şeklinde çalıştırın. |
| `ImportError` (yeni eklenen fonksiyon bulunamıyor) | Eski çalışan Streamlit oturumu modülü bellekte tutuyor | Terminalde `Ctrl+C` ile sunucuyu durdurup yeniden başlatın. `.streamlit/config.toml` içindeki `runOnSave = true` ayarı değişiklikleri otomatik algılar. |
| `Address already in use (8501)` | 8501 portunda başka bir Streamlit süreci açık | `--server.port 8502` parametresiyle yeni port kullanın veya eski süreci sonlandırın. |
| `11. Design Patterns` ekranında UML çizilmiyor | Tarayıcı çevrimdışı veya CDN engelli | Mermaid v11 CDN erişimi gerekir; çevrimdışı durumda her diyagramın altındaki `Mermaid Kaynak Kodu` açılır kutusu her zaman erişilebilirdir. |
| `ModuleNotFoundError: No module named 'cryptography'` | Bağımlılıklar sanal ortama kurulmamış | `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` komutunu çalıştırın. |
