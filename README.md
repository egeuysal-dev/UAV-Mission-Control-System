# 🛸 İHA Görev ve Uçuş Kontrol Yazılımı (UAV Mission & Flight Control)

Nesne yönelimli programlama (OOP) prensiplerine, **SOLID** ilkelerine ve **9 Gang of Four (GoF)** tasarım kalıbına dayanan, modüler ve etkileşimli **İHA Görev ve Uçuş Kontrol Simülasyon Yazılımı**.

> **Not:** Bu proje tamamen eğitim ve yazılım mimarisi simülasyonu amaçlıdır. Gerçek uçuş kontrolü, gerçek sensör bağlantıları veya fiziksel silah sistemleri kullanılmaz; tüm veriler sentetik olarak üretilir.

---

## 🎯 Uygulanan GoF Tasarım Kalıpları

| Kalıp | Kategori | Çözülen Problem | Temel Sınıflar |
|---|---|---|---|
| **Builder** | Yaratımsal (Creational) | Farklı görev profilleri için İHA yapılandırması, MTOW (Maksimum Kalkış Ağırlığı), istasyon uyumluluğu ve aerodinamik performans analizi | `UAVConfigurationBuilder`, `StrikeUAVBuilder`, `ReconUAVBuilder`, `MissionPrepDirector`, `UAVPlatform` |
| **Adapter** | Yapısal (Structural) | Farklı metot imzalarına ve birimlere sahip harici sensörlerin ortak `TargetSensor` arayüzüyle görev bilgisayarına bağlanması | `TargetSensor`, `StanagRadarAdapter`, `ThermalCameraAdapter`, `LegacyStanagRadarSDK`, `VendorThermalDevice`, `MissionComputer` |
| **Decorator** | Yapısal (Structural) | Telemetri kanalına çalışma zamanında dinamik olarak şifreleme (`AES-256-GCM`), sıkıştırma (`ZLIB`) ve hata düzeltme (`CRC32/FEC`) katmanlarının eklenip çıkarılması | `TelemetryChannel`, `BaseRadioChannel`, `TelemetryChannelDecorator`, `AesEncryptionDecorator`, `CompressionDecorator`, `AntiJammingDecorator` |
| **State** | Davranışsal (Behavioral) | İHA'nın uçuş fazlarına göre kabul ettiği komutların, motor/irtifa tepkisinin ve acil durum (Failsafe RTB) geçişlerinin yönetimi | `FlightController`, `FlightPhaseState`, `PreflightIdleState`, `TakeOffState`, `CruiseState`, `CombatState`, `EmergencyReturnState` |
| **Strategy** | Davranışsal (Behavioral) | 2B/3B sentetik hava sahasında en kısa yol, kısıtlı bölgelerden kaçınma ve bölge tarama (loitering) algoritmaları arasında dinamik geçiş | `NavigationSystem`, `RoutePlanningStrategy`, `ShortestPathStrategy`, `RadarEvasionStrategy`, `LoiteringSearchStrategy` |
| **Factory Method** | Yaratımsal (Creational) | Görev sahasına çalışma zamanında dinamik tehdit ve hava olayı varlıklarının (SAM Radar, EW Karıştırıcı, Fırtına Hücresi) soyut fabrika üzerinden üretilmesi | `AirspaceThreat`, `SamRadarThreat`, `EwJammerThreat`, `WeatherStormCell`, `AirspaceThreatFactory`, `SamRadarFactory`, `EwJammerFactory`, `WeatherHazardFactory`, `ThreatFactoryRegistry` |
| **Command** | Davranışsal (Behavioral) | Operatör görev adımlarının kuyruğa (FIFO) alınması, atomik makro görev dizilerinin oluşturulması, denetim kaydı ve tam Geri Al / Yinele (Undo / Redo) | `MissionCommand`, `FlightPhaseCommand`, `SwitchStrategyCommand`, `ToggleTelemetryLayerCommand`, `AdvanceRouteCommand`, `DeployThreatCommand`, `MacroMissionCommand`, `MissionCommandInvoker` |
| **Composite** | Yapısal (Structural) | Tekil İHA birimleri ile alt kol ve filoların parça-bütün ağaç hiyerarşisinde özyinelemeli ağırlık/yakıt hesabı ve tek tip toplu emir dağıtımıyla yönetilmesi | `FleetComponent`, `UAVUnitLeaf`, `UAVSquadronComposite` |
| **Iterator** | Davranışsal (Behavioral) | Filo ağacı (DFS, BFS, görev tipi filtreli), rota dönüş noktaları (ileri/tersine RTB) ve öncelikli tehdit koleksiyonları üzerinde iç yapıyı gizleyerek adım adım gezinti | `MissionIterator`, `MissionIterableCollection`, `DepthFirstFleetIterator`, `BreadthFirstFleetIterator`, `MissionTypeFilterIterator`, `SequentialWaypointIterator`, `ReverseReturnWaypointIterator`, `PriorityThreatIterator` |

---

## ✨ Öne Çıkan Simülasyon ve Görselleştirme Özellikleri

- **Üst Aviyonik Telemetri Şeridi (`Top HUD Bar`) & 4'lü PFD Kokpit Kadranları:** Hava hızı (`knots`), irtifa (`m/ft`), motor itkisi (`%`), dinamik yakıt tüketimi (`kg/%`), pusula baş açısı ve veri bağı SNR (`dB`).
- **Canlı Hareket Eden İHA & Zaman Adımlı Görev Oynatıcı:** Aktif rota boyunca ilerleyen İHA, uçuş izi (`flight_trail`), ileri yönlü sensör tarama konisi (`FOV`), otopilot faz yönetimi ve `%15` kritik yakıtta otomatik `EmergencyReturnState` (RTB) tetiklemesi.
- **2B Taktik Harita + 3B Hava Sahası & Radar Kubbeleri + Dikey İrtifa Kesiti (VSD):** 3 boyutlu kısıtlı bölge tehdit silindirleri, sentetik arazi profili, minimum güvenli irtifa (`MSA`) ve `AGL`/`MSL` takibi.
- **Mühendislik & Sensör/EW Laboratuvarları:** 2B İHA CAD gövde/istasyon şeması, 5 eksenli yetenek radar grafiği, PPI radar tarama ekranı, EO/IR FLIR termal kamera vizörü (`WHOT`/`BHOT`), Elektronik Harp (EW) RF Spektrum Analizörü, canlı RF Bit-Flip / MITM siber saldırı testleri.
- **Canlı Durum Makinesi, Hazır Taktik Senaryolar & Görsel UML:** Canlı vurgulanan State diyagramı, 3 tek tıkla taktik senaryo, JSON/CSV Görev Sonu Raporu (AAR) dışa aktarımı, Canlı GoF Nesne Denetçisi ve interaktif Mermaid SVG UML diyagramları.

---

## 📂 Proje Klasör Yapısı

```text
uav-mission-control/
├── app.py                          # Streamlit ana uygulama giriş noktası
├── requirements.txt                # Python bağımlılıkları
├── README.md                       # Proje genel özeti
├── .streamlit/config.toml          # Koyu tema ve sunucu ayarları
├── src/
│   ├── models/                     # Tip güvenli veri modelleri (dataclasses)
│   ├── patterns/                   # Her GoF kalıbı kendi rol modüllerine ayrılmış 9 alt paket
│   │   ├── builder/                # platform.py, builders.py, director.py
│   │   ├── adapter/                # adaptees.py, adapters.py, mission_computer.py
│   │   ├── decorator/              # base_channel.py, layers.py, pipeline.py
│   │   ├── state/                  # base_state.py, concrete_states.py, flight_controller.py
│   │   ├── strategy/               # base_strategy.py, concrete_strategies.py, navigation_system.py
│   │   ├── factory/                # threats.py, factories.py
│   │   ├── command/                # base_command.py, mission_commands.py, invoker.py
│   │   ├── composite/              # base_component.py, fleet_nodes.py, presets.py
│   │   └── iterator/               # base.py, fleet_iterators.py, mission_iterators.py
│   ├── services/                   # Uygulama servis katmanı (performance, scenario, report, hud_telemetry)
│   ├── simulation/                 # Merkezi MissionSimulator orkestratörü ve flight_kinematics.py
│   └── utils/                      # Merkezi MissionEventLogger
├── ui/
│   ├── pages/                      # 11 etkileşimli Streamlit simülasyon ekranı
│   └── components/
│       ├── theme.py                # Koyu aviyonik tema ve üst HUD şeridi
│       └── charts/                 # 8 odaklanmış Plotly grafik modülü (avionics, uav, sensor, telemetry, map_2d, map_3d, fleet)
├── tests/                          # 74 otomatik pytest birim ve entegrasyon testi
└── docs/
    ├── architecture_and_uml.md     # Mimari analiz ve 10 Mermaid UML diyagramı
    ├── installation_and_usage.md   # Detaylı kurulum, çalıştırma ve kullanım kılavuzu
    └── test_guide_and_report.md    # Test rehberi, 74 testlik kapsam matrisi ve kabul listesi
```

---

## ⚙️ Hızlı Kurulum ve Çalıştırma

```powershell
# 1. Sanal ortam oluştur ve bağımlılıkları yükle
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. Tüm otomatik testleri çalıştır (74 passed)
.\.venv\Scripts\python.exe -m pytest -v

# 3. Web simülasyon arayüzünü başlat (http://localhost:8501)
.\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8501
```

---

## 📚 Dokümantasyon

- 📘 **Kurulum ve Kullanım Kılavuzu:** [`docs/installation_and_usage.md`](docs/installation_and_usage.md)
- 🧪 **Test Rehberi ve Doğrulama Raporu (74 Test):** [`docs/test_guide_and_report.md`](docs/test_guide_and_report.md)
- 📐 **Mimari Analiz ve UML Diyagramları:** [`docs/architecture_and_uml.md`](docs/architecture_and_uml.md)
