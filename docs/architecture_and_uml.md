# İHA Görev ve Uçuş Kontrol Yazılımı — Mimari Analiz ve UML Sınıf Diyagramları

> **Proje Kapsamı Notu:** Bu yazılım tamamen eğitim, yazılım mimarisi ve nesne yönelimli tasarım kalıpları (GoF) simülasyonu amaçlıdır. Gerçek uçuş kontrol donanımı, gerçek sensör bağlantısı, elektronik harp veya fiziksel silah sistemi içermez; tüm veriler sentetiktir.

---

## 1. Mimari Problem Tanımları ve GoF Kalıp Eşleştirmesi

Proje kapsamında savunma ve havacılık simülasyonu bağlamında tanımlanan temel yazılım tasarım problemleri ve her biri için uygulanan **Gang of Four (GoF)** tasarım kalıpları aşağıda özetlenmiştir (genişletme kalıpları olan `Factory Method`, `Command`, `Composite` ve `Iterator` dokümanın 5. ve 6. bölümlerinde detaylandırılmıştır):

| # | Problem Tanımı | GoF Grubu & Kalıp | Katılımcı Roller ve Zorunlu Sınıflar | Çözülen Mimari Sorun |
|---|---|---|---|---|
| **1** | **Karmaşık Nesne İnşası ve Doğrulama:** Görev profiline göre faydalı yük, temsili mühimmat/ekipman, yakıt ve haberleşme modüllerinin maksimum kalkış ağırlığı (MTOW) ve istasyon uyumluluk kısıtlarıyla doğrulanarak oluşturulması. | **Yaratımsal (Creational)**<br>**Builder** | - **Builder (ABC):** `UAVConfigurationBuilder`<br>- **ConcreteBuilder:** `StrikeUAVBuilder`, `ReconUAVBuilder`<br>- **Director:** `MissionPrepDirector`<br>- **Product:** `UAVPlatform` | Telescoping constructor (çok parametreli kurucu) karmaşasını önler; adım adım inşa ve son aşamada tutarlılık/ağırlık doğrulaması sağlar. |
| **2** | **Heterojen Sensör Entegrasyonu:** Farklı üreticilere ve protokollere ait (eski nesil STANAG radar SDK'sı ve harici termal kamera cihazı) sensörlerin farklı metot imzaları ve veri çıktılarının tek bir standart hedef verisi formatına dönüştürülmesi. | **Yapısal (Structural)**<br>**Adapter** | - **Target (ABC):** `TargetSensor`<br>- **Adapter:** `StanagRadarAdapter`, `ThermalCameraAdapter`<br>- **Adaptee:** `LegacyStanagRadarSDK`, `VendorThermalDevice`<br>- **Client:** `MissionComputer` | `MissionComputer` kodunu değiştirmeden (Open/Closed) ve `isinstance` kontrollerine başvurmadan yeni/uyumsuz sensörleri sisteme entegre eder. |
| **3** | **Dinamik Haberleşme Güvenliği:** YKİ ile İHA arasındaki telemetri paketlerine çalışma zamanında şifreleme (AES), sıkıştırma ve hata düzeltme/parazit koruma (CRC/FEC simülasyonu) katmanlarının istenilen sıra ve kombinasyonla eklenip çıkarılması. | **Yapısal (Structural)**<br>**Decorator** | - **Component (ABC):** `TelemetryChannel`<br>- **ConcreteComponent:** `BaseRadioChannel`<br>- **Decorator (ABC):** `TelemetryChannelDecorator`<br>- **ConcreteDecorator:** `AesEncryptionDecorator`, `CompressionDecorator`, `AntiJammingDecorator` | Kalıtım ile $2^3 = 8$ farklı alt sınıf oluşmasını (sınıf patlaması) engeller; çalışma zamanında nesne sarmalama (wrapping) zinciri kurar. |
| **4** | **Uçuş Fazına Bağlı Davranış Değişimi:** Yerde Bekleme, Kalkış, Seyir, Görev/Angajman ve Acil Eve Dönüş (Failsafe) fazlarında irtifa kontrolü, motor tepkisi ve geçerli komutların tamamen değişmesi. | **Davranışsal (Behavioral)**<br>**State** | - **Context:** `FlightController`<br>- **State (ABC):** `FlightPhaseState`<br>- **ConcreteState:** `PreflightIdleState`, `TakeOffState`, `CruiseState`, `CombatState`, `EmergencyReturnState` | `FlightController` içindeki devasa `if-elif-else` bloklarını ortadan kaldırır; her uçuş fazının kurallarını kendi sınıfında kapsüller. |
| **5** | **Değişken Güdüm ve Rota Algoritmaları:** Uçuş sırasında kısıtlı bölge tehdidi veya yakıt durumuna göre En Kısa Rota, Kısıtlı Bölgeden Kaçınma ve Bölge Tarama (Loitering) algoritmaları arasında çalışma zamanında geçiş yapılması. | **Davranışsal (Behavioral)**<br>**Strategy** | - **Context:** `NavigationSystem`<br>- **Strategy (ABC):** `RoutePlanningStrategy`<br>- **ConcreteStrategy:** `ShortestPathStrategy`, `RadarEvasionStrategy`, `LoiteringSearchStrategy` | Rota hesaplama algoritmalarını `NavigationSystem`'den soyutlar; çalışma zamanında dinamik algoritma değişimi ve yeni strateji ekleme kolaylığı sağlar. |

---

## 2. Yazılım Mimarisi Değerlendirmesi ve SOLID Prensipleri

Uygulama, **İş Mantığı (Core Domain & Patterns)** ile **Sunum Katmanı (Streamlit UI)** birbirinden tamamen bağımsız olacak şekilde katmanlı mimariyle tasarlanmıştır:

1. **`src/models/`**: Kalıplar arasında taşınan değiştirilemez veya tip güvenli veri yapıları (`dataclass` tabanlı telemetri paketleri, koordinatlar, sensör okumaları, bileşen modelleri).
2. **`src/patterns/`**: 9 GoF tasarım kalıbının kendi rol modüllerine ayrılmış izole alt paketleri (`builder`, `adapter`, `decorator`, `state`, `strategy`, `factory`, `command`, `composite`, `iterator`). Hiçbir kalıp sınıfı `streamlit` veya `plotly` kütüphanesine bağımlı değildir.
3. **`src/simulation/` & `src/services/`**: 9 kalıbı uçtan uca bir görev senaryosunda birleştiren orkestrasyon ve uygulama servis katmanı (`performance_service`, `scenario_service`, `report_service`, `hud_telemetry_service`).
4. **`src/utils/`**: Merkezi olay günlüğü (`MissionEventLogger`) ve yardımcı doğrulama araçları.
5. **`ui/`**: Yalnızca `src/` altındaki servis ve kalıp arayüzlerini çağıran, Plotly grafiklerini ve kullanıcı etkileşimlerini çizen Streamlit bileşenleri.

### Mimari Prensiplerin Karşılanması
- **Single Responsibility Principle (SRP):** Her uçuş fazı, her rota stratejisi, her telemetri katmanı ve her sensör adaptörü yalnızca tek bir sorumluluğa sahiptir.
- **Open/Closed Principle (OCP):** Yeni bir sensör (`TargetSensor`), yeni bir rota algoritması (`RoutePlanningStrategy`), yeni bir telemetri katmanı (`TelemetryChannelDecorator`) veya yeni bir İHA tipi (`UAVConfigurationBuilder`) eklendiğinde mevcut istemci sınıflar (`MissionComputer`, `NavigationSystem`, `FlightController`) değiştirilmez.
- **Dependency Inversion Principle (DIP):** Üst seviye modüller (`MissionComputer`, `NavigationSystem`, `FlightController`, `MissionPrepDirector`) somut sınıflara değil, `ABC` ile tanımlanmış soyut arayüzlere bağımlıdır.
- **Composition over Inheritance:** Kalıtım patlaması yerine nesne kompozisyonu (`Decorator` sarmalama zinciri, `Strategy` enjeksiyonu, `State` referansı, `Adapter` sarmalaması) kullanılır.

---

## 3. Beş Tasarım Kalıbı Arasındaki İlişkiler ve Görev Akışı

Beş tasarım kalıbı tek başına çalışabildiği gibi, bir İHA görev yaşam döngüsünde birbirini tamamlayan bir boru hattı (pipeline) oluşturur:

```mermaid
flowchart TD
    subgraph P1["1. Görev Hazırlık (BUILDER)"]
        Director["MissionPrepDirector"] --> Builder["UAVConfigurationBuilder"]
        Builder --> Platform["UAVPlatform (Doğrulanmış İHA)"]
    end

    subgraph P2["2. Uçuş Fazı Yönetimi (STATE)"]
        Platform --> FC["FlightController"]
        FC <--> State["FlightPhaseState (Idle -> TakeOff -> Cruise -> Combat / EmergencyReturn)"]
    end

    subgraph P3["3. Sensör Okuma (ADAPTER)"]
        RawSensors["LegacyStanagRadarSDK / VendorThermalDevice"] --> Adapters["StanagRadarAdapter / ThermalCameraAdapter"]
        Adapters --> MC["MissionComputer (Normalize Hedef Verisi)"]
    end

    subgraph P4["4. Rota ve Güdüm (STRATEGY)"]
        MC --> Nav["NavigationSystem"]
        FC --> Nav
        Nav <--> Strat["RoutePlanningStrategy (Shortest / RadarEvasion / Loitering)"]
    end

    subgraph P5["5. Haberleşme ve Telemetri (DECORATOR)"]
        FC --> Tel["BaseRadioChannel"]
        Nav --> Tel
        MC --> Tel
        Tel --> Dec["TelemetryChannelDecorator (Compression -> AES -> AntiJamming)"]
        Dec --> GCS["Yer Kontrol İstasyonu (YKİ Paneli)"]
    end
```

1. **Builder -> State & Strategy:** `UAVConfigurationBuilder` ile inşa edilen `UAVPlatform`, sahip olduğu sensör/yük kapasitesi ve maksimum yakıt/ağırlık değerleriyle `FlightController` ve `NavigationSystem` için başlangıç platform parametrelerini sağlar.
2. **Adapter -> Strategy & State:** `MissionComputer`, `TargetSensor` adaptörleri üzerinden normalize edilmiş çevresel hedef/tehdid verilerini okur. Bir kısıtlı bölge veya anomali algılandığında `NavigationSystem` çalışma zamanında `RadarEvasionStrategy`'ye geçebilir veya kritik durumda `FlightController` `EmergencyReturnState` fazını tetikleyebilir.
3. **State & Strategy -> Decorator:** `FlightController`'ın aktif uçuş fazı (`FlightPhaseState`) ve `NavigationSystem`'in ürettiği aktif rota/konum bilgileri bir telemetri mesajına dönüştürülür ve `TelemetryChannel` dekoratör zincirinden (`CompressionDecorator` -> `AesEncryptionDecorator` -> `AntiJammingDecorator`) geçirilerek Yer Kontrol İstasyonu'na iletilir.

---

## 4. UML Sınıf Diyagramı Taslakları

### 4.1. Builder Kalıbı (Yaratımsal)

```mermaid
classDiagram
    class UAVPlatform {
        +str model_name
        +str mission_type
        +str airframe_type
        +float max_takeoff_weight_kg
        +float empty_weight_kg
        +float fuel_weight_kg
        +list~str~ sensors
        +list~str~ payloads
        +str comms_module
        +total_weight_kg() float
        +validate() tuple~bool, list~str~~
    }

    class UAVConfigurationBuilder {
        <<abstract>>
        +reset()* None
        +set_airframe()* UAVConfigurationBuilder
        +set_fuel_capacity(fuel_kg: float)* UAVConfigurationBuilder
        +add_sensor(sensor_name: str)* UAVConfigurationBuilder
        +add_payload(payload_name: str)* UAVConfigurationBuilder
        +set_comms_module(comms_name: str)* UAVConfigurationBuilder
        +build()* UAVPlatform
    }

    class StrikeUAVBuilder {
        -UAVPlatform _platform
        +reset() None
        +set_airframe() StrikeUAVBuilder
        +set_fuel_capacity(fuel_kg: float) StrikeUAVBuilder
        +add_sensor(sensor_name: str) StrikeUAVBuilder
        +add_payload(payload_name: str) StrikeUAVBuilder
        +set_comms_module(comms_name: str) StrikeUAVBuilder
        +build() UAVPlatform
    }

    class ReconUAVBuilder {
        -UAVPlatform _platform
        +reset() None
        +set_airframe() ReconUAVBuilder
        +set_fuel_capacity(fuel_kg: float) ReconUAVBuilder
        +add_sensor(sensor_name: str) ReconUAVBuilder
        +add_payload(payload_name: str) ReconUAVBuilder
        +set_comms_module(comms_name: str) ReconUAVBuilder
        +build() UAVPlatform
    }

    class MissionPrepDirector {
        -UAVConfigurationBuilder _builder
        +set_builder(builder: UAVConfigurationBuilder) None
        +construct_standard_recon_uav() UAVPlatform
        +construct_long_range_strike_uav() UAVPlatform
    }

    MissionPrepDirector o-- UAVConfigurationBuilder : directs
    UAVConfigurationBuilder <|-- StrikeUAVBuilder
    UAVConfigurationBuilder <|-- ReconUAVBuilder
    StrikeUAVBuilder ..> UAVPlatform : builds & validates
    ReconUAVBuilder ..> UAVPlatform : builds & validates
```

---

### 4.2. Adapter Kalıbı (Yapısal)

```mermaid
classDiagram
    class TargetSensor {
        <<abstract>>
        +read_target_data()* TargetData
        +get_sensor_info()* dict
    }

    class LegacyStanagRadarSDK {
        +fetch_polar_blip_buffer() str
        +get_radar_status_code() int
    }

    class VendorThermalDevice {
        +capture_heat_signature_json() dict
    }

    class StanagRadarAdapter {
        -LegacyStanagRadarSDK _adaptee
        +read_target_data() TargetData
        +get_sensor_info() dict
    }

    class ThermalCameraAdapter {
        -VendorThermalDevice _adaptee
        +read_target_data() TargetData
        +get_sensor_info() dict
    }

    class MissionComputer {
        -list~TargetSensor~ _sensors
        +register_sensor(sensor: TargetSensor) None
        +collect_all_targets() list~TargetData~
    }

    MissionComputer --> TargetSensor : uses
    TargetSensor <|-- StanagRadarAdapter
    TargetSensor <|-- ThermalCameraAdapter
    StanagRadarAdapter --> LegacyStanagRadarSDK : adapts
    ThermalCameraAdapter --> VendorThermalDevice : adapts
```

---

### 4.3. Decorator Kalıbı (Yapısal)

```mermaid
classDiagram
    class TelemetryChannel {
        <<abstract>>
        +transmit(payload: str)* TelemetryPacketResult
        +get_pipeline_layers()* list~str~
    }

    class BaseRadioChannel {
        -str _frequency_band
        +transmit(payload: str) TelemetryPacketResult
        +get_pipeline_layers() list~str~
    }

    class TelemetryChannelDecorator {
        <<abstract>>
        #TelemetryChannel _wrapped_channel
        +transmit(payload: str) TelemetryPacketResult
        +get_pipeline_layers() list~str~
    }

    class AesEncryptionDecorator {
        -bytes _key
        +transmit(payload: str) TelemetryPacketResult
    }

    class CompressionDecorator {
        +transmit(payload: str) TelemetryPacketResult
    }

    class AntiJammingDecorator {
        +transmit(payload: str) TelemetryPacketResult
    }

    TelemetryChannel <|-- BaseRadioChannel
    TelemetryChannel <|-- TelemetryChannelDecorator
    TelemetryChannelDecorator o-- TelemetryChannel : wraps
    TelemetryChannelDecorator <|-- AesEncryptionDecorator
    TelemetryChannelDecorator <|-- CompressionDecorator
    TelemetryChannelDecorator <|-- AntiJammingDecorator
```

---

### 4.4. State Kalıbı (Davranışsal)

```mermaid
classDiagram
    class FlightController {
        -FlightPhaseState _state
        -float _altitude_m
        -float _speed_knots
        +transition_to(new_state: FlightPhaseState) None
        +execute_command(command: str) StateActionResult
        +trigger_emergency(reason: str) StateActionResult
        +get_allowed_commands() list~str~
    }

    class FlightPhaseState {
        <<abstract>>
        +phase_name()* str
        +allowed_commands()* list~str~
        +handle_command(controller: FlightController, command: str)* StateActionResult
        +on_emergency(controller: FlightController, reason: str)* StateActionResult
    }

    class PreflightIdleState {
        +handle_command(controller: FlightController, command: str) StateActionResult
    }

    class TakeOffState {
        +handle_command(controller: FlightController, command: str) StateActionResult
    }

    class CruiseState {
        +handle_command(controller: FlightController, command: str) StateActionResult
    }

    class CombatState {
        +handle_command(controller: FlightController, command: str) StateActionResult
    }

    class EmergencyReturnState {
        +handle_command(controller: FlightController, command: str) StateActionResult
    }

    FlightController o-- FlightPhaseState : current state
    FlightPhaseState <|-- PreflightIdleState
    FlightPhaseState <|-- TakeOffState
    FlightPhaseState <|-- CruiseState
    FlightPhaseState <|-- CombatState
    FlightPhaseState <|-- EmergencyReturnState
```

---

### 4.5. Strategy Kalıbı (Davranışsal)

```mermaid
classDiagram
    class NavigationSystem {
        -RoutePlanningStrategy _strategy
        +set_strategy(strategy: RoutePlanningStrategy) None
        +calculate_route(start: Point2D, destination: Point2D, restricted_zones: list~RestrictedZone~) RoutePlan
    }

    class RoutePlanningStrategy {
        <<abstract>>
        +strategy_name()* str
        +plan_route(start: Point2D, destination: Point2D, restricted_zones: list~RestrictedZone~)* RoutePlan
    }

    class ShortestPathStrategy {
        +plan_route(start: Point2D, destination: Point2D, restricted_zones: list~RestrictedZone~) RoutePlan
    }

    class RadarEvasionStrategy {
        +plan_route(start: Point2D, destination: Point2D, restricted_zones: list~RestrictedZone~) RoutePlan
    }

    class LoiteringSearchStrategy {
        +plan_route(start: Point2D, destination: Point2D, restricted_zones: list~RestrictedZone~) RoutePlan
    }

    NavigationSystem o-- RoutePlanningStrategy : active strategy
    RoutePlanningStrategy <|-- ShortestPathStrategy
    RoutePlanningStrategy <|-- RadarEvasionStrategy
    RoutePlanningStrategy <|-- LoiteringSearchStrategy
```

---

### 4.6. Factory Method Kalıbı (Yaratımsal)

```mermaid
classDiagram
    class AirspaceThreat {
        <<abstract>>
        +ThreatProfileSpec spec
        +to_restricted_zone() RestrictedZone
        +evaluate_impact(uav_position: Point2D, uav_altitude_m: float)* dict
    }

    class SamRadarThreat {
        +evaluate_impact(uav_position: Point2D, uav_altitude_m: float) dict
    }

    class EwJammerThreat {
        +evaluate_impact(uav_position: Point2D, uav_altitude_m: float) dict
    }

    class WeatherStormCell {
        +evaluate_impact(uav_position: Point2D, uav_altitude_m: float) dict
    }

    class AirspaceThreatFactory {
        <<abstract>>
        +create_threat(threat_id: str, x_km: float, y_km: float, radius_km: float)* AirspaceThreat
        +deploy_threat(threat_id: str, x_km: float, y_km: float, radius_km: float) AirspaceThreat
    }

    class SamRadarFactory {
        +create_threat(...) SamRadarThreat
    }

    class EwJammerFactory {
        +create_threat(...) EwJammerThreat
    }

    class WeatherHazardFactory {
        +create_threat(...) WeatherStormCell
    }

    class ThreatFactoryRegistry {
        -dict~str, AirspaceThreatFactory~ _factories
        +register_factory(factory: AirspaceThreatFactory) None
        +deploy(threat_type_key: str, ...) AirspaceThreat
    }

    AirspaceThreat <|-- SamRadarThreat
    AirspaceThreat <|-- EwJammerThreat
    AirspaceThreat <|-- WeatherStormCell
    AirspaceThreatFactory <|-- SamRadarFactory
    AirspaceThreatFactory <|-- EwJammerFactory
    AirspaceThreatFactory <|-- WeatherHazardFactory
    SamRadarFactory ..> SamRadarThreat : creates
    EwJammerFactory ..> EwJammerThreat : creates
    WeatherHazardFactory ..> WeatherStormCell : creates
    ThreatFactoryRegistry o-- AirspaceThreatFactory : dispatches
```

---

### 4.7. Command Kalıbı (Davranışsal)

```mermaid
classDiagram
    class MissionCommand {
        <<abstract>>
        +name()* str
        +description()* str
        +execute()* str
        +undo()* str
    }

    class FlightPhaseCommand {
        -MissionSimulator _sim
        +execute() str
        +undo() str
    }

    class SwitchStrategyCommand {
        -MissionSimulator _sim
        +execute() str
        +undo() str
    }

    class ToggleTelemetryLayerCommand {
        -MissionSimulator _sim
        +execute() str
        +undo() str
    }

    class AdvanceRouteCommand {
        -MissionSimulator _sim
        +execute() str
        +undo() str
    }

    class DeployThreatCommand {
        -MissionSimulator _sim
        +execute() str
        +undo() str
    }

    class MacroMissionCommand {
        -list~MissionCommand~ _commands
        +execute() str
        +undo() str
    }

    class MissionCommandInvoker {
        -list~MissionCommand~ _pending_queue
        -list~MissionCommand~ _undo_stack
        -list~MissionCommand~ _redo_stack
        +enqueue(command: MissionCommand) None
        +execute_next() CommandExecutionRecord
        +execute_all_queued() list~CommandExecutionRecord~
        +undo_last() CommandExecutionRecord
        +redo_last() CommandExecutionRecord
    }

    MissionCommand <|-- FlightPhaseCommand
    MissionCommand <|-- SwitchStrategyCommand
    MissionCommand <|-- ToggleTelemetryLayerCommand
    MissionCommand <|-- AdvanceRouteCommand
    MissionCommand <|-- DeployThreatCommand
    MissionCommand <|-- MacroMissionCommand
    MacroMissionCommand o-- MissionCommand : composes
    MissionCommandInvoker o-- MissionCommand : queues & undoes
```

---

### 4.8. Composite Kalıbı (Yapısal)

```mermaid
classDiagram
    class FleetComponent {
        <<abstract>>
        +str node_id
        +str name
        +str role
        +bool is_composite*
        +get_unit_count()* int
        +get_total_weight_kg()* float
        +get_total_fuel_kg()* float
        +get_total_sensor_power_watts()* float
        +issue_fleet_order(order_text: str)* list~str~
        +to_tree_dict()* dict
        +to_flat_rows()* list~dict~
    }

    class UAVUnitLeaf {
        -UAVPlatform _platform
        +get_unit_count() int
        +get_total_weight_kg() float
        +get_total_fuel_kg() float
        +issue_fleet_order(order_text: str) list~str~
    }

    class UAVSquadronComposite {
        -list~FleetComponent~ _children
        -list~FleetOrderRecord~ _order_history
        +add(component: FleetComponent) None
        +remove(target_node_id: str) bool
        +find_by_id(target_node_id: str) FleetComponent
        +get_unit_count() int
        +get_total_weight_kg() float
        +issue_fleet_order(order_text: str) list~str~
    }

    FleetComponent <|-- UAVUnitLeaf
    FleetComponent <|-- UAVSquadronComposite
    UAVSquadronComposite o-- FleetComponent : children (1..N)
    UAVUnitLeaf --> UAVPlatform : wraps
```

---

### 4.9. Iterator Kalıbı (Davranışsal)

```mermaid
classDiagram
    class MissionIterator {
        <<abstract>>
        -list~T~ _items
        -int _cursor
        +has_next() bool
        +next_item() T
        +peek_current() T
        +visited_items() list~T~
        +reset() None
    }

    class MissionIterableCollection {
        <<abstract>>
        +available_modes()* list~str~
        +create_iterator(mode: str)* MissionIterator
    }

    class DepthFirstFleetIterator {
        +next_item() FleetComponent
    }

    class BreadthFirstFleetIterator {
        +next_item() FleetComponent
    }

    class MissionTypeFilterIterator {
        +next_item() FleetComponent
    }

    class SequentialWaypointIterator {
        +next_item() Point2D
    }

    class ReverseReturnWaypointIterator {
        +next_item() Point2D
    }

    class PriorityThreatIterator {
        +next_item() AirspaceThreat
    }

    class FleetCollection {
        -FleetComponent _root
        +create_iterator(mode: str) MissionIterator
    }

    class RouteWaypointCollection {
        -RoutePlan _route_plan
        +create_iterator(mode: str) MissionIterator
    }

    class ThreatCollection {
        -list~AirspaceThreat~ _threats
        +create_iterator(mode: str) MissionIterator
    }

    MissionIterator <|-- DepthFirstFleetIterator
    MissionIterator <|-- BreadthFirstFleetIterator
    MissionIterator <|-- MissionTypeFilterIterator
    MissionIterator <|-- SequentialWaypointIterator
    MissionIterator <|-- ReverseReturnWaypointIterator
    MissionIterator <|-- PriorityThreatIterator
    MissionIterableCollection <|-- FleetCollection
    MissionIterableCollection <|-- RouteWaypointCollection
    MissionIterableCollection <|-- ThreatCollection
    FleetCollection ..> DepthFirstFleetIterator : creates (DFS)
    FleetCollection ..> BreadthFirstFleetIterator : creates (BFS)
    FleetCollection ..> MissionTypeFilterIterator : creates (Filter)
    RouteWaypointCollection ..> SequentialWaypointIterator : creates
    RouteWaypointCollection ..> ReverseReturnWaypointIterator : creates
    ThreatCollection ..> PriorityThreatIterator : creates
```
