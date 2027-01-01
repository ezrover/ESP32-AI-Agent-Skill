# ESP32 (Original) Specifications

> Last verified: 2026-12-27 | Primary source: Espressif ESP32 Series Datasheet & ESP-IDF v5.5/v6.0 docs

## 1. Core Architecture
- **CPU:** Dual-core Xtensa® LX6, up to 240 MHz + ULP FSM coprocessor.
- **Wireless:** 802.11 b/g/n (Wi-Fi 4, 2.4 GHz), Bluetooth Classic (BR/EDR v4.2), BLE (v4.2).
- **Application:** Legacy projects requiring Bluetooth Classic (BR/EDR) support or built-in DAC channels (for new designs needing BT Classic + Wi-Fi 6, evaluate **ESP32-S31**).

## 2. Memory & Storage
- **SRAM:** 520 KB internal (DRAM + IRAM) + 16 KB RTC SRAM.
- **ROM:** 448 KB.
- **PSRAM:** Supports external Quad SPI PSRAM (4–8 MB on **WROVER** modules; reserves `GPIO16`/`17`). Only 4 MB is directly mapped; more needs the himem bank-switching API.

## 3. Peripheral Mapping
- **GPIO Count:** 34 GPIOs on the chip (`GPIO0`–`19`, `21`–`23`, `25`–`27`, `32`–`39`; `GPIO24` and `28`–`31` are absent from silicon, and `GPIO20` is only available on PICO-V3); WROOM-32/WROVER-32 modules do not expose `GPIO37` or `38`, and `GPIO6`–`11` are reserved for SPI flash.
- **ADC:** 18 channels — `ADC1` (`GPIO32`–`39`, 8 channels, always Wi-Fi safe) and `ADC2` (`GPIO0`, `2`, `4`, `12`–`15`, `25`–`27`, 10 channels).
- **DAC:** 2× 8-bit channels (`GPIO25` DAC1, `GPIO26` DAC2).
- **Touch:** 10 capacitive touch channels (`GPIO0`, `2`, `4`, `12`–`15`, `27`, `32`, `33`).
- **Hardware PWM:** LEDC (**16 channels**: 8 high-speed + 8 low-speed) + 2× MCPWM units.
- **Connectivity:** 3× UART (`UART0` default TX=`GPIO1`, RX=`GPIO3`), 2× I2C, 2× user SPI (`VSPI`/SPI3, `HSPI`/SPI2), 2× I2S, 10/100 Ethernet MAC, SDMMC Host, TWAI (CAN 2.0B), RMT, PCNT.

## 4. Hardware Safety & Constraints
- **Flash Voltage Trap (CRITICAL):** `GPIO12` (`MTDI`). If HIGH at boot, sets `VDD_SPI` flash voltage to 1.8V — boot failure / damage risk on 3.3V modules.
- **ADC2/Wi-Fi Conflict:** `ADC2` cannot be used when Wi-Fi is active. Always use `ADC1` (`GPIO32`–`39`).
- **Input-Only Pins:** `GPIO34`, `35`, `36`, `39` (and unbonded `37`, `38`). No output drivers and no internal pull-up/pull-down resistors.
- **Flash Pins:** `GPIO6`–`11` (`SPI0/1`) — **NEVER USE**.
- **PSRAM Pins:** `GPIO16`, `17` — **RESERVED on WROVER modules** (free on WROOM).
- **Strapping Pins:** `GPIO0`, `2`, `5`, `12`, `15`.
- **Framework Support:** Supported in **ESP-IDF v5.5 LTS / v6.0**, **Arduino-ESP32 v3.3.x**, **PlatformIO (`pioarduino`)**, **Rust `esp-hal` 1.0**, **MicroPython**, **ESPHome**, and **Zephyr**.
