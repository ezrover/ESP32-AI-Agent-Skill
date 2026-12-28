# ESP32-C5 Specifications

> Last verified: 2026-12-27 | Primary source: Espressif ESP32-C5 Series Datasheet & ESP-IDF v5.5/v6.0 docs

## 1. Core Architecture
- **CPU:** Single-core 32-bit RISC-V High-Performance (HP) processor up to 240 MHz + Low-Power (LP) RISC-V coprocessor (up to 40 MHz).
- **Wireless:**
  - **Wi-Fi:** Dual-band **2.4 GHz & 5 GHz Wi-Fi 6** (802.11ax, 20 MHz bandwidth, TWT, OFDMA, MU-MIMO), backward compatible with 802.11a/b/g/n/ac.
  - **Short-Range:** Bluetooth 5 (LE) with Long Range & 2 Mbps PHY, plus **IEEE 802.15.4** (Zigbee 3.0, Thread 1.4, Matter).
- **Application:** High-reliability dual-band 5 GHz IoT devices, uncongested enterprise/smart-home connectivity, Matter/Thread border routers, and companion wireless co-processor for ESP32-P4 via ESP-Hosted-MCU.
- **Package:** QFN48 / LGA48 (6×6 mm).

## 2. Memory & Storage
- **SRAM:** 384 KB HP internal SRAM + 16 KB LP SRAM.
- **ROM:** 320 KB.
- **Flash:** External / in-package SPI flash.
- **PSRAM:** Supports external **Quad SPI PSRAM** (e.g., 4 MB / 8 MB on modules and Waveshare boards).

## 3. Peripheral Mapping
- **GPIO Count:** 29 programmable GPIOs (`GPIO0`–`GPIO28`).
- **ADC:** 1× 12-bit SAR ADC (`ADC1`), 6 channels (`ADC1_CH0`–`ADC1_CH5`) on `GPIO1`–`GPIO6`.
- **DAC:** **None.**
- **Touch:** **None.**
- **Hardware PWM:** LEDC (6 low-speed channels) + MCPWM.
- **USB:** Native USB-Serial/JTAG controller (`GPIO13` D-, `GPIO14` D+).
- **CAN / TWAI:** Supports **TWAI / CAN FD** (upgrade over classic CAN 2.0B).
- **Connectivity:** UART (`UART0` default TX=`GPIO11`, RX=`GPIO12`), LP UART, I2C, LP I2C, I2S, SPI2, SDIO 2.0 Slave, RMT, PCNT, PARLIO.

## 4. Hardware Safety & Constraints
- **ADC/Wi-Fi Conflict:** **None** (single ADC1 unit).
- **Flash / PSRAM Pins:** `GPIO16`–`GPIO22` (`SPI0/1`: `SPICS0`, `SPIQ`, `SPIWP`, `SPIHD`, `SPICLK`, `SPID`) are dedicated to flash/PSRAM — **NEVER USE**. `GPIO15` (`SPICS1`) is reserved when external PSRAM is present.
- **Strapping Pins:** `GPIO2` (MTMS), `GPIO3` (MTDI), `GPIO7` (JTAG signal source, floating at reset), `GPIO25`, `GPIO26`, `GPIO27`, `GPIO28` (`GPIO28` is commonly wired to the BOOT button for download mode). Ensure external circuits do not pull strapping pins to conflicting states at reset.
- **USB Pins:** Reserve `GPIO13` and `GPIO14` when using native USB-Serial/JTAG debugging/flashing.
- **RF Design:** 5 GHz Wi-Fi requires a dual-band antenna and careful PCB impedance/keep-out layout.
- **Framework Support:** Supported in **ESP-IDF v5.5+ / v6.0**, **Arduino-ESP32 v3.3.x**, **MicroPython**, **ESPHome**, and **Zephyr**.
