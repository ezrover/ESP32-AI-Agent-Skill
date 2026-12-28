# ESP32-C6 Specifications

> Last verified: 2026-12-27 | Primary source: Espressif ESP32-C6 Series Datasheet & ESP-IDF v5.5/v6.0 docs

## 1. Core Architecture
- **CPU:** Single-core 32-bit RISC-V High-Performance (HP) up to 160 MHz + Low-Power (LP) RISC-V coprocessor (up to 20 MHz).
- **Wireless:** **Wi-Fi 6** (802.11ax, 2.4 GHz, TWT/OFDMA/MU-MIMO), **Bluetooth 5.3 (LE)**, and **IEEE 802.15.4** (Zigbee 3.0, Thread 1.3/1.4, Matter).
- **Application:** Next-gen Matter/Thread/Zigbee smart-home nodes, battery-powered Wi-Fi 6 TWT sensors, and standard SDIO wireless co-processor paired with ESP32-P4 via `esp-hosted-mcu`.

## 2. Memory & Storage
- **SRAM:** 512 KB HP SRAM + 16 KB LP SRAM.
- **ROM:** 320 KB.
- **Flash:** External / in-package SPI flash (4–16 MB typical on modules/dev boards).
- **PSRAM:** **None** (for Wi-Fi 6 + PSRAM on a RISC-V single-core, choose **ESP32-C5** or **ESP32-C61**).

## 3. Peripheral Mapping
- **GPIO Count:** 31 physical GPIOs (`GPIO0`–`GPIO30`, 22–30 usable depending on QFN32/QFN40 package and flash bonding).
- **ADC:** 1× 12-bit SAR ADC (`ADC1`), 7 channels (`ADC1_CH0`–`ADC1_CH6`) on `GPIO0`–`GPIO6`.
- **DAC:** **None.**
- **Touch:** **None.**
- **Hardware PWM:** LEDC (6 low-speed channels) + MCPWM.
- **USB:** Native USB-Serial/JTAG controller (`GPIO12` D-, `GPIO13` D+).
- **Connectivity:** 2× HP UART + 1× LP UART (`UART0` default TX=`GPIO16`, RX=`GPIO17`), 1× HP I2C + 1× LP I2C, 1× SPI2, 1× I2S, 2× TWAI (CAN 2.0B), SDIO 2.0 Slave, RMT, PCNT, PARLIO, ETM, GDMA.

## 4. Hardware Safety & Constraints
- **ADC/Wi-Fi Conflict:** **None** (single ADC1 unit; all 7 channels work with Wi-Fi active).
- **Flash Pins:** `GPIO24`–`GPIO30` (`SPI0/1`, including `GPIO30` = `SPID`) — **NEVER USE**.
- **Strapping Pins:** `GPIO4` (MTMS), `GPIO5` (MTDI), `GPIO8`, `GPIO9` (HIGH = SPI Boot, LOW = Download Mode), `GPIO15`.
- **USB Pins:** Reserve `GPIO12` and `GPIO13` when using native USB-Serial/JTAG.
- **Framework Support:** Tier-1 support in **ESP-IDF v5.5 LTS / v6.0**, **Arduino-ESP32 v3.3.x**, **PlatformIO (`pioarduino`)**, **Rust `esp-hal` 1.0**, **MicroPython**, **CircuitPython**, **ESPHome**, and **Zephyr**.
