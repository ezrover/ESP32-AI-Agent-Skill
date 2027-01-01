# ESP32-C61 Specifications

> Last verified: 2027-01-01 | Primary source: Espressif ESP32-C61 Series Datasheet & `espressif/esp-idf` `soc_caps.h` / `io_mux_reg.h`

## 1. Core Architecture
- **CPU:** Single-core 32-bit RISC-V processor, up to 160 MHz.
- **Wireless:**
  - **Wi-Fi:** 2.4 GHz **Wi-Fi 6** (802.11ax, 1T1R, TWT, OFDMA, MU-MIMO), backward compatible with 802.11b/g/n.
  - **Short-Range:** Bluetooth 5 (LE).
  - *Note:* Unlike ESP32-C6, ESP32-C61 omits IEEE 802.15.4 (Zigbee/Thread) to deliver lower BOM cost while adding PSRAM support.
- **Application:** Cost-effective Wi-Fi 6 + BLE 5 IoT nodes requiring PSRAM (e.g., Matter-over-Wi-Fi, cloud-connected voice/sensor devices, SDIO wireless co-processor).
- **Package:** QFN40 / LGA40 (5×5 mm).

## 2. Memory & Storage
- **SRAM:** 320 KB internal SRAM.
- **ROM:** 256 KB.
- **Flash & PSRAM:** Integrates 3.3V in-package flash and/or **in-package PSRAM** options (significant advantage over ESP32-C3 and ESP32-C6 which lack PSRAM).

## 3. Peripheral Mapping
- **GPIO Count:** 30 physical GPIOs (`GPIO0`–`GPIO29`).
- **ADC:** 1× 12-bit SAR ADC (`ADC1`), 4 channels (`ADC1_CH0`–`ADC1_CH3`) on `GPIO1`, `GPIO3`, `GPIO4`, `GPIO5`.
- **DAC:** **None.**
- **Touch:** **None.**
- **Hardware PWM:** LEDC (6 low-speed channels via GPIO matrix).
- **USB:** Native USB-Serial/JTAG controller (`GPIO12` D-, `GPIO13` D+; no USB-OTG host/device).
- **Connectivity:** UART (`UART0` default TX=`GPIO11`, RX=`GPIO10`), I2C, I2S, SPI2, **SDIO 2.0 Slave** (ideal for ESP-Hosted co-processor use), Analog Comparator, Temperature Sensor, ETM, GDMA. *(Note: ESP32-C61 omits RMT, PCNT, SDM, TWAI, and PARLIO.)*

## 4. Hardware Safety & Constraints
- **ADC/Wi-Fi Conflict:** **None** (single ADC1 unit).
- **Flash / PSRAM Pins:** `GPIO15`–`GPIO21` (and `GPIO14` on certain SiP flash/PSRAM variants) are wired internally to in-package SPI flash/PSRAM — **NEVER USE**.
- **Strapping Pins:** `GPIO3`, `GPIO4`, `GPIO7`, `GPIO8`, `GPIO9`. `GPIO8` and `GPIO9` control boot mode; keep `GPIO9` pulled HIGH for normal SPI boot and avoid heavy capacitive loads on `GPIO9`.
- **USB Pins:** Reserve `GPIO12` (D-) and `GPIO13` (D+) when using native USB-Serial/JTAG debugging/flashing.
- **Framework Support:** Supported in **ESP-IDF v5.5+ / v6.0** (`idf.py set-target esp32c61`). In **Arduino-ESP32 v3.x**, requires Arduino as an ESP-IDF component or Lib Builder.
