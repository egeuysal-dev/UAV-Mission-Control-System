# 🧪 İHA Görev ve Uçuş Kontrol Yazılımı — Test Rehberi ve Doğrulama Raporu

Bu doküman; projedeki **74 otomatik birim ve entegrasyon testinin** nasıl çalıştırılacağını, hangi mimari kuralları doğruladığını, manuel kullanıcı arayüzü kabul test listesini ve mevcut doğrulama sonuçlarını içerir.

---

## 1. Test Çalıştırma Komutları

### 1.1. Tüm Test Paketini Çalıştırma (Önerilen)
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

### 1.2. Kısa Özet Çıktı ile Çalıştırma
```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

### 1.3. Belirli Bir Tasarım Kalıbının Testlerini Çalıştırma
```powershell
# 1. Builder Kalıbı Testleri (10 test)
.\.venv\Scripts\python.exe -m pytest tests/test_builder.py -v

# 2. Adapter Kalıbı Testleri (7 test)
.\.venv\Scripts\python.exe -m pytest tests/test_adapter.py -v

# 3. Decorator Kalıbı Testleri (7 test)
.\.venv\Scripts\python.exe -m pytest tests/test_decorator.py -v

# 4. State Kalıbı Testleri (7 test)
.\.venv\Scripts\python.exe -m pytest tests/test_state.py -v

# 5. Strategy Kalıbı Testleri (5 test)
.\.venv\Scripts\python.exe -m pytest tests/test_strategy.py -v

# 6. Factory Method, Command, Composite & Iterator Testleri (18 test)
.\.venv\Scripts\python.exe -m pytest tests/test_factory.py tests/test_command.py tests/test_composite.py tests/test_iterator.py -v

# 7. Uygulama Servis Katmanı Testleri (3 test)
.\.venv\Scripts\python.exe -m pytest tests/test_services.py -v

# 8. Simülasyon Orkestratörü, Grafik ve UI Testleri (13 test)
.\.venv\Scripts\python.exe -m pytest tests/test_ui_and_simulator.py -v

# 9. Çekirdek ve Duman (Smoke) Testleri (4 test)
.\.venv\Scripts\python.exe -m pytest tests/test_smoke.py -v
```

---

## 2. Güncel Otomatik Test Sonuç Özeti

| Metrik | Değer |
|---|---|
| **Test Çalıştırma Ortamı** | Windows (`win32`), Python `3.14.1`, `pytest 9.2.0` |
| **Toplam Test Dosyası** | `12` dosya ([`tests/`](../tests/)) |
| **Toplam Otomatik Test** | **`74` test** |
| **Başarılı (PASSED)** | **`74` (%100)** |
| **Başarısız (FAILED)** | `0` |
| **Ortalama Çalışma Süresi** | `~2.1 – 3.5 saniye` |

---

## 3. Otomatik Test Kapsam Matrisi (74 Test)

### 3.1. Çekirdek ve Duman Testleri — [`tests/test_smoke.py`](../tests/test_smoke.py) (4 Test)
| # | Test Fonksiyonu | Doğrulanan Davranış |
|---|---|---|
| 1 | `test_package_version` | Paket sürümünün (`__version__`) tanımlı ve geçerli olduğu |
| 2 | `test_pattern_packages_importable` | 9 GoF alt paketinin (`builder`, `adapter`, `decorator`, `state`, `strategy`, `factory`, `command`, `composite`, `iterator`) ve katmanların sorunsuz içe aktarıldığı |
| 3 | `test_mission_event_logger` | `MissionEventLogger` olay kaydı ekleme, okuma ve temizleme işlemleri |
| 4 | `test_architecture_overview_structure` | Mimari özet tablosunun 9 GoF kalıbı için beklenen alanları içerdiği |

### 3.2. Builder Kalıbı Testleri — [`tests/test_builder.py`](../tests/test_builder.py) (10 Test)
| # | Test Fonksiyonu | Doğrulanan Davranış |
|---|---|---|
| 5 | `test_director_constructs_valid_standard_recon_uav` | `MissionPrepDirector` + `ReconUAVBuilder` ile standart ve uzun menzilli keşif İHA üretimi ve MTOW uygunluğu |
| 6 | `test_director_constructs_valid_strike_uavs` | `MissionPrepDirector` + `StrikeUAVBuilder` ile standart ve ağır taktik İHA üretimi |
| 7 | `test_builder_resets_cleanly_after_build` | `build()` sonrası taslak durumunun yeni inşa için temizce sıfırlandığı |
| 8 | `test_mtow_exceeded_is_rejected` | Maksimum Kalkış Ağırlığı (MTOW) aşıldığında `UAVConfigurationError` fırlatıldığı |
| 9 | `test_incompatible_sensor_and_payload_rejected_for_recon` | `RECON` gövdesine `STRIKE`-özel sensör/yük takılmasının reddedildiği |
| 10 | `test_incompatible_sensor_and_payload_rejected_for_strike` | `STRIKE` gövdesine `RECON`-özel sensör/yük takılmasının reddedildiği |
| 11 | `test_hardpoint_and_sensor_slot_limits_enforced` | Maksimum sensör yuvası (`3`) ve kanat istasyonu (`2`/`4`) limitlerinin zorlandığı |
| 12 | `test_fuel_limits_and_missing_comms_enforced` | Minimum/maksimum yakıt ve eksik haberleşme modülü doğrulamaları |
| 13 | `test_unknown_catalog_items_raise_configuration_error` | Katalogda olmayan bileşen isimlerinin `UAVConfigurationError` ile yakalandığı |
| 14 | `test_platform_summary_dict` | `UAVPlatform.to_summary_dict()` özet çıktısının tüm zorunlu alanları içerdiği |

### 3.3. Adapter Kalıbı Testleri — [`tests/test_adapter.py`](../tests/test_adapter.py) (7 Test)
| # | Test Fonksiyonu | Doğrulanan Davranış |
|---|---|---|
| 15 | `test_adaptees_have_incompatible_interfaces_and_formats` | `LegacyStanagRadarSDK` ve `VendorThermalDevice` sınıflarının `TargetSensor` arayüzünü doğrudan uygulamadığı |
| 16 | `test_stanag_radar_adapter_normalizes_units_accurately` | Miliradyan ➡️ Derece, Yard ➡️ km, Feet ➡️ m, SNR ➡️ Güven `[0,1]` birim dönüşüm hassasiyeti |
| 17 | `test_thermal_camera_adapter_normalizes_units_accurately` | Radyan ➡️ Derece, Deniz Mili (NM) ➡️ km, Kelvin ➡️ Güven skoru dönüşüm hassasiyeti |
| 18 | `test_mission_computer_collects_targets_polymorphically` | `MissionComputer` istemcisinin `TargetSensor` üzerinden polimorfik hedef toplama ve güven filtresi |
| 19 | `test_mission_computer_rejects_unadapted_raw_sensors` | Adaptörsüz ham sensör nesnelerinin `TypeError` ile reddedildiği |
| 20 | `test_stanag_radar_adapter_raises_on_hardware_fault_or_bad_packet` | Radar donanım arıza kodu (`!= 0x00`) veya bozuk ASCII çerçevesinde `SensorIntegrationError` fırlatıldığı |
| 21 | `test_thermal_adapter_raises_on_unhealthy_sensor_or_missing_keys` | Sağlıksız termal sensör (`COOLER_FAULT`) veya eksik JSON anahtarında hata yakalama |

### 3.4. Decorator Kalıbı Testleri — [`tests/test_decorator.py`](../tests/test_decorator.py) (7 Test)
| # | Test Fonksiyonu | Doğrulanan Davranış |
|---|---|---|
| 22 | `test_base_radio_channel_transmit_and_receive` | `BaseRadioChannel` temel çerçeveleme ve geri çözme döngüsü |
| 23 | `test_empty_telemetry_payload_raises_error` | Boş telemetri mesajının `TelemetryProcessingError` ile reddedildiği |
| 24 | `test_full_decorator_chain_stage_by_stage_and_roundtrip` | 3 katmanlı (`Compression` + `AES-256-GCM` + `AntiJamming`) zincirde aşamalı gönderim ve tam geri çözme |
| 25 | `test_decorator_layer_order_changes_output_and_packet_size` | `Compression -> AES` ile `AES -> Compression` sıra değişiminin paket boyutunu etkilediği |
| 26 | `test_remove_and_readd_decorator_layer_dynamically` | Çalışma zamanında `remove_decorator_layer()` ile katman çıkarma ve yeniden ekleme |
| 27 | `test_aes_encryption_detects_tampering_and_uses_dynamic_keys` | `AES-256-GCM` dinamik oturum anahtarı ve MITM paket değişikliğinin (`InvalidTag`) yakalanması |
| 28 | `test_antijamming_fec_recovers_corrupted_payload_or_fails_if_unrecoverable` | Bozulmuş gövdenin `CRC32/FEC` ile onarılması ve kurtarılamayan paketin reddedilmesi |

### 3.5. State Kalıbı Testleri — [`tests/test_state.py`](../tests/test_state.py) (6 Test)
| # | Test Fonksiyonu | Doğrulanan Davranış |
|---|---|---|
| 29 | `test_initial_state_is_preflight_idle` | `FlightController` başlangıç fazının `PreflightIdleState` (0 m, 0 kts) olduğu |
| 30 | `test_full_nominal_flight_lifecycle_transitions` | `IDLE -> TAKE_OFF -> CRUISE -> COMBAT -> CRUISE -> IDLE` tam uçuş yaşam döngüsü |
| 31 | `test_invalid_commands_are_rejected_in_each_phase` | Her uçuş fazında yetkisiz komutların aktif durum sınıfı tarafından reddedildiği |
| 32 | `test_emergency_return_scenario_locks_mission_commands_until_landing` | `EmergencyReturnState` fazında görev komutlarının kilitlenip yalnızca iniş komutuna izin verildiği |
| 33 | `test_emergency_on_ground_cuts_throttle_without_flying` | Yerdeyken tetiklenen acil durumun İHA'yı havalandırmadan motor takatini kestiği |
| 34 | `test_transition_history_and_logger_integration` | Geçiş geçmişinin (`get_transition_history`) ve merkezi log kaydının tutarlılığı |

### 3.6. Strategy Kalıbı Testleri — [`tests/test_strategy.py`](../tests/test_strategy.py) (5 Test)
| # | Test Fonksiyonu | Doğrulanan Davranış |
|---|---|---|
| 35 | `test_shortest_path_strategy_computes_direct_euclidean_route` | En kısa Öklid rotasının ve kısıtlı bölge ihlal tespitinin doğruluğu |
| 36 | `test_radar_evasion_strategy_avoids_all_restricted_zones` | `RadarEvasionStrategy` rotasının tüm kısıtlı bölgelerden (`is_safe=True`) güvenli kaçındığı |
| 37 | `test_loitering_search_strategy_generates_serpentine_scan_pattern` | Serpantin bölge tarama (Loitering) çoklu waypoint üretimi |
| 38 | `test_navigation_system_switches_strategies_dynamically_at_runtime` | `NavigationSystem.set_strategy()` ile çalışma zamanında kesintisiz algoritma değişimi |
| 39 | `test_navigation_system_rejects_invalid_strategy_or_identical_points` | Geçersiz strateji nesnesi veya aynı başlangıç-hedef koordinatının reddedildiği |

### 3.7. Simülasyon Orkestratörü, Görselleştirme ve UI Testleri — [`tests/test_ui_and_simulator.py`](../tests/test_ui_and_simulator.py) (11 Test)
| # | Test Fonksiyonu | Doğrulanan Davranış |
|---|---|---|
| 40 | `test_mission_simulator_end_to_end_initialization_and_tick` | 5 kalıbın `MissionSimulator` içinde uçtan uca başlatılması ve simülasyon döngüsü (`run_simulation_tick`) |
| 41 | `test_mission_simulator_auto_switches_to_radar_evasion_on_radar_emitter` | Yüksek güvenli `RADAR_EMITTER` algılandığında otomatik `RadarEvasionStrategy` geçişi |
| 42 | `test_mission_simulator_preset_platforms_and_strategy_switching` | 4 hazır İHA reçetesi ve 3 rota stratejisinin çalışma zamanı geçişleri |
| 43 | `test_plotly_chart_builders_return_valid_figures` | Ağırlık, sensör, telemetri, uçuş dinamiği, 2B harita ve 4'lü PFD kadran grafiklerinin üretimi |
| 44 | `test_uav_movement_trail_and_automatic_low_fuel_failsafe` | Canlı İHA hareketi, uçuş izi (`flight_trail`), `%15` kritik yakıtta otomatik `EMERGENCY_RETURN` ve Ana Üsse dönüş |
| 45 | `test_3d_route_map_and_altitude_profile_charts` | 3B Hava Sahası / Radar Kubbeleri (`Scatter3d`) ve Dikey İrtifa/Arazi Kesiti (`VSD`) grafikleri |
| 46 | `test_uav_performance_metrics_blueprint_and_capability_radar_charts` | Aerodinamik performans hesabı, 2B İHA CAD gövde şeması ve 5 eksenli yetenek radar grafiği |
| 47 | `test_ppi_radar_sweep_and_flir_thermal_view_charts` | PPI Radar tarama hüzmesi ve EO/IR Termal Kamera FLIR (`WHOT`/`BHOT`) vizör grafikleri |
| 48 | `test_rf_spectrum_analyzer_chart` | Elektronik Harp (EW) RF Spektrum Analizörü (karıştırmalı/temiz, FHSS+FEC korumalı/korumasız) |
| 49 | `test_state_machine_graph_tactical_scenarios_and_report_exports` | Canlı State diyagramı, 3 hazır taktik senaryo ve JSON/CSV Görev Sonu Raporu (AAR) dışa aktarımı |
| 50 | `test_mermaid_uml_extractor_and_live_pattern_inspector` | 8 Mermaid UML bloğunun ayrıştırılması ve 7 GoF kalıbı için Canlı Nesne Denetçisi doğrulaması |

### 3.8. Factory Method Kalıbı Testleri — [`tests/test_factory.py`](../tests/test_factory.py) (4 Test)
| # | Test Fonksiyonu | Doğrulanan Davranış |
|---|---|---|
| 51 | `test_concrete_factories_produce_distinct_polymorphic_threats` | `SamRadarFactory`, `EwJammerFactory`, `WeatherHazardFactory` ürünlerinin polimorfik `AirspaceThreat` ve `RestrictedZone` dönüşümü |
| 52 | `test_polymorphic_impact_evaluation_differs_by_threat_product` | SAM, EW Jammer ve Fırtına ürünlerinin irtifa/mesafe etki değerlendirme farkları |
| 53 | `test_factory_validation_rejects_invalid_coordinates_and_radius` | Sınır dışı koordinat, geçersiz yarıçap veya boş ID için `ThreatFactoryError` doğrulaması |
| 54 | `test_threat_factory_registry_supports_ocp_custom_factory` | `ThreatFactoryRegistry` ile çalışma zamanında yeni fabrika kaydı (OCP) |

### 3.9. Command Kalıbı Testleri — [`tests/test_command.py`](../tests/test_command.py) (4 Test)
| # | Test Fonksiyonu | Doğrulanan Davranış |
|---|---|---|
| 55 | `test_command_queue_fifo_execution_undo_and_redo` | FIFO kuyruk yürütme, LIFO `undo_last()` ve `redo_last()` tam durum geri yüklemesi |
| 56 | `test_advance_route_and_deploy_threat_commands_undo_cleanly` | Rota ilerletme ve Factory tehdit ekleme komutlarının geri sarılması (Command + Factory entegrasyonu) |
| 57 | `test_macro_mission_command_executes_and_rolls_back_atomically` | `MacroMissionCommand` çoklu yürütme, tek adımda geri alma ve hatalı ara adımda atomik rollback |
| 58 | `test_empty_undo_or_redo_raises_command_execution_error` | Boş Undo/Redo yığınlarında `CommandExecutionError` fırlatıldığı |

### 3.10. Composite Kalıbı Testleri — [`tests/test_composite.py`](../tests/test_composite.py) (4 Test)
| # | Test Fonksiyonu | Doğrulanan Davranış |
|---|---|---|
| 59 | `test_default_fleet_recursive_aggregations_match_leaf_sums` | 3 seviyeli filo ağacında özyinelemeli ağırlık, yakıt, sensör gücü ve birim sayısı toplamları |
| 60 | `test_uniform_order_propagation_on_leaf_and_composite` | Tekil `UAVUnitLeaf` ile `UAVSquadronComposite` üzerinde aynı `issue_fleet_order()` arayüzü |
| 61 | `test_dynamic_add_remove_and_flat_tree_export` | Dinamik İHA/kol ekleme, çıkarma, `to_flat_rows()` ve `to_tree_dict()` dönüşümleri |
| 62 | `test_composite_prevents_cycles_and_duplicate_ids` | Döngüsel hiyerarşi ve yinelenen kimlik eklemesinin `FleetManagementError` ile engellendiği |

### 3.11. Iterator Kalıbı Testleri — [`tests/test_iterator.py`](../tests/test_iterator.py) (6 Test) & Filo/İmleç Grafik Testi (1 Test)
| # | Test Fonksiyonu | Doğrulanan Davranış |
|---|---|---|
| 63 | `test_fleet_dfs_and_bfs_iterators_produce_distinct_traversal_orders` | Composite filo ağacında DFS vs. BFS ziyaret sıralarının doğruluğu |
| 64 | `test_fleet_mission_type_filter_iterator_yields_matching_leaves_only` | `RECON_ONLY`, `STRIKE_ONLY` ve `LEAVES_ONLY` yaprak filtreleme |
| 65 | `test_iterator_cursor_has_next_reset_and_stop_iteration` | `has_next()`, `next_item()`, `peek_current()`, `reset()` ve `StopIteration` sözleşmesi |
| 66 | `test_route_waypoint_forward_and_reverse_rtb_iterators` | İleri (`FORWARD`) ve tersine eve dönüş (`REVERSE_RTB`) rota gezgini |
| 67 | `test_priority_and_nearest_threat_iterators` | Şiddet (`KRİTİK -> ORTA`) ve İHA'ya en yakın mesafe öncelikli tehdit gezintisi |
| 68 | `test_invalid_iterator_modes_raise_value_error` | Geçersiz gezinti modu için `ValueError` doğrulaması |
| 69 | `test_composite_fleet_and_iterator_cursor_charts` | Composite Sunburst/Karşılaştırma ve Iterator rota imleç haritası Plotly figür doğrulaması |

### 3.12. Uygulama Servisleri & GoF Kapsülleme / Canlı Zincir Testleri — [`tests/test_services.py`](../tests/test_services.py), [`tests/test_state.py`](../tests/test_state.py), [`tests/test_ui_and_simulator.py`](../tests/test_ui_and_simulator.py) (5 Test)
| # | Test Fonksiyonu | Doğrulanan Davranış |
|---|---|---|
| 70 | `test_uav_performance_service_computes_flight_envelope_and_radar_scores` | `UAVPerformanceService` uçuş zarfı (menzil, dayanım, tırmanma) ve 5 eksenli yetenek skoru hesabı |
| 71 | `test_mission_scenario_service_executes_all_scenarios_and_rejects_unknown` | `MissionScenarioService` ile 3 hazır taktik senaryonun yürütülmesi ve geçersiz anahtarın reddedilmesi |
| 72 | `test_mission_report_service_exports_full_aar_and_csv` | `MissionReportService` tam JSON Görev Sonu Raporu (AAR) ve CSV olay günlüğü dışa aktarımı |
| 73 | `test_capture_and_restore_snapshot_encapsulation` | `FlightController.capture_snapshot()` ve `restore_snapshot()` ile özel alanlara erişmeden durum geri yükleme |
| 74 | `test_persistent_live_decorator_chain_identity_and_dynamic_wrapping` | `MissionSimulator.telemetry_channel` kalıcılığı ve çalışma zamanında canlı katman sarma/çıkarma |

---

## 4. Manuel Arayüz Kabul Test Listesi (UI Acceptance Checklist)

Projede yeni bir değişiklik yaptıktan sonra aşağıdaki adımlarla görsel arayüzün tüm bileşenlerini 3–4 dakika içinde doğrulayabilirsiniz:

1. **Üst HUD Şeridi & Dashboard (`1. 📊 Dashboard`):**
   - [ ] Üst şeritte İHA modeli, görev saati, faz rozeti, pusula açısı, yakıt, SNR ve Decorator güvenlik çipleri görünüyor.
   - [ ] **⏩ 5 Adım Hızlı Uçuş** tıklandığında İHA 2B haritada rota boyunca hareket ediyor, arkasında uçuş izi bırakıyor ve sensör FOV konisi dönüyor.
   - [ ] **🌐 3B Hava Sahası & Radar Kubbeleri (3D)** sekmesinde 3B silindirler ve yörünge fareyle döndürülebiliyor.
   - [ ] **🎬 Senaryo 1, 2 ve 3** butonları 5 kalıbı senkronize biçimde güncelliyor; **📥 JSON / CSV** rapor indirme butonları dosya indiriyor.
2. **İHA Yapılandırması (`2. 🛠️ UAV Configuration`):**
   - [ ] `RECON` gövdesine `STANAG Atış Kontrol Radarı` eklendiğinde `builder.build()` doğrulama hatası veriyor ve CAD şemasında ilgili yuva kırmızıya dönüyor.
   - [ ] Yakıt ve yük değiştikçe **2B Gövde/İstasyon Şeması** ve **5 Eksenli Radar Grafiği** anında güncelleniyor.
3. **Sensör Entegrasyonu (`3. 📡 Sensor Integration`):**
   - [ ] **🔄 360° Tam Sektör Taraması** 6 hedefi PPI Radar ve Kartezyen ekrana çiziyor.
   - [ ] **FLIR Vizörü** hedef seçimi ve `WHOT`/`BHOT` polarite değişimine anında tepki veriyor.
   - [ ] Laboratuvardan özel paket enjekte edildiğinde hedef listesine ekleniyor; donanım arıza kodu (`0x04`) `SensorIntegrationError` fırlatıyor.
4. **Telemetri Sistemi (`4. 🔐 Telemetry System`):**
   - [ ] Katman sırası (`Sıkıştırma -> AES` vs. `AES -> Sıkıştırma`) değiştirildiğinde paket boyutu değişiyor.
   - [ ] **⚡ RF Paraziti Testi** `AntiJammingDecorator` açıkken paketi FEC ile onarıyor; **🕵️ MITM Saldırısı** `AesEncryptionDecorator` açıkken `InvalidTag` ile engelleniyor.
5. **Uçuş Kontrolcüsü (`5. 🎮 Flight Controller`):**
   - [ ] Komut butonlarına tıklandığında hem 4'lü PFD kadranları hem de **Canlı Durum Makinesi Diyagramı** anlık güncelleniyor.
   - [ ] `🚫` işaretli yetkisiz komutlar reddediliyor; `🚨 Acil Eve Dönüş Tetikle` görev komutlarını kilitliyor.
6. **Navigasyon (`6. 🧭 Navigation`):**
   - [ ] Kısıtlı bölge yarıçapı ve koordinat kaydırıcıları 2B, 3B ve VSD grafiklerini canlı yeniden hesaplıyor.
7. **Tasarım Kalıpları (`7. 📐 Design Patterns`):**
   - [ ] **Canlı Kalıp Nesne Denetçisi** diğer ekranlarda yapılan değişiklikleri gerçek sınıf adları ve bellek adresleriyle gösteriyor.
   - [ ] 0–5 arası tüm 6 Mermaid UML diyagramı seçildiğinde SVG olarak eksiksiz çiziliyor.
