# ESP32-C2 (ESP8684) Specifications

> Last verified: 2026-12-27 | Primary source: Espressif ESP32-C2 Series Datasheet & ESP-IDF v5.5/v6.0 docs

## 1. Core Architecture
- **CPU:** Single-core 32-bit RISC-V, up to 120 MHz.
- **Wireless:** 802.11 b/g/n (Wi-Fi 4, 2.4 GHz), Bluetooth 5 (LE).
- **Application:** Ultra-low-cost, high-volume IoT nodes and direct ESP8266 replacements (smart plugs, bulbs, simple Wi-Fi/BLE bridges).
- **Package:** QFN32 (4×4 mm), often shipped as SiP with 2 MB or 4 MB in-package flash (ESP8684).

## 2. Memory & Storage
- **SRAM:** 272 KB internal (16 KB dedicated to cache).
- **ROM:** 576 KB (includes Wi-Fi/BLE stack routines in ROM to reduce flash footprint).
- **Flash:** 2 MB or 4 MB in-package (SiP) or external SPI flash.
- **PSRAM:** **None.**

## 3. Peripheral Mapping
- **GPIO Count:** 21 physical GPIOs (`GPIO0`–`GPIO20`); **14 user-accessible GPIOs** (`GPIO0`–`GPIO10`, `GPIO18`–`GPIO20`) on SiP flash variants.
- **ADC:** 1× 12-bit SAR ADC (`ADC1`), 5 channels (`ADC1_CH0`–`ADC1_CH4`) on `GPIO0`–`GPIO4`.
- **DAC:** **None.**
- **Touch:** **None.**
- **Hardware PWM:** LEDC (6 low-speed channels, any output-capable GPIO via GPIO matrix).
- **UART:** 2 controllers (`UART0` default TX=`GPIO20`, RX=`GPIO19`).
- **I2C:** 1 master controller (any usable GPIO via matrix).
- **SPI:** 1 general-purpose SPI2 controller (plus SPI0/1 for flash).
- **USB:** **None** (requires external USB-UART bridge for flashing/debugging).

## 4. Hardware Safety & Constraints
- **ADC/Wi-Fi Conflict:** **None** (single ADC1 unit; no ADC2 unit).
- **Flash Pins:** `GPIO12`–`GPIO17` (`SPI0/1`) are reserved for in-package/external flash — **NEVER USE** (`GPIO11` is also typically unbonded/reserved on SiP variants).
- **Strapping Pins:**
  - `GPIO8`: Boot mode / ROM log output control.
  - `GPIO9`: Primary boot mode select (HIGH = SPI Boot, LOW = Download Mode; typically tied to BOOT button).
- **Framework Note:** Supported natively in **ESP-IDF v5.x/v6.0** (`idf.py set-target esp32c2`). In **Arduino-ESP32 v3.x**, ESP32-C2 requires building Arduino as an ESP-IDF component or using Arduino Lib Builder rather than standard pre-compiled board packages.
