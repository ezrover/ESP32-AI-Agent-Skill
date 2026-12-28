# ESP32-C3 Specifications

> Last verified: 2026-12-27 | Primary source: Espressif ESP32-C3 Series Datasheet, SoC Errata (`[ADC-183]`) & ESP-IDF v5.5/v6.0 docs

## 1. Core Architecture
- **CPU:** Single-core 32-bit RISC-V, up to 160 MHz.
- **Wireless:** 802.11 b/g/n (Wi-Fi 4, 2.4 GHz), Bluetooth 5 (LE, Long Range, 2 Mbps).
- **Application:** Standard budget Wi-Fi/BLE IoT nodes with native USB-Serial/JTAG debugging and hardware security.

## 2. Memory & Storage
- **SRAM:** 400 KB internal SRAM (16 KB cache) + 8 KB RTC SRAM.
- **ROM:** 384 KB.
- **Flash:** 4 MB in-package (FH4) or external SPI flash.
- **PSRAM:** **None.**

## 3. Peripheral Mapping
- **GPIO Count:** 22 physical GPIOs (`GPIO0`–`GPIO21`).
- **ADC:** 6 channels across 2 units — **`ADC1`** (`GPIO0`–`GPIO4`, 5 channels `ADC1_CH0`–`CH4`) and **`ADC2`** (`GPIO5`, 1 channel `ADC2_CH0`). All `GPIO0`–`GPIO5` are RTC GPIOs capable of Deep Sleep wake.
- **DAC:** **None.**
- **Touch:** **None.**
- **USB:** Native USB-Serial/JTAG controller (`GPIO18` D-, `GPIO19` D+).
- **Hardware PWM:** LEDC (**6 low-speed channels**).
- **Connectivity:** 2× UART (`UART0` default TX=`GPIO21`, RX=`GPIO20`), 1× I2C, 1× user SPI2, 1× I2S, TWAI (CAN 2.0B), RMT, GDMA.

## 4. Hardware Safety & Constraints
- **ADC2 (`GPIO5`) Wi-Fi Conflict & Silicon Errata `[ADC-183]`:**
  - `ADC1` (`GPIO0`–`GPIO4`) is **always Wi-Fi safe** and supports both oneshot and continuous (DMA) modes.
  - `ADC2` (`GPIO5`, `ADC2_CH0`) shares radio resources with Wi-Fi (conflicts when Wi-Fi is active) **and** is affected by Espressif Silicon Errata `[ADC-183]` (ADC2 continuous/DMA mode is unsupported, and ADC2 oneshot is also disabled by default in ESP-IDF unless `CONFIG_ADC_ONESHOT_FORCE_USE_ADC2_ON_C3` is explicitly enabled). **Always prefer `GPIO0`–`GPIO4` (`ADC1`) for analog inputs.**
- **Flash Pins:** `GPIO12`–`GPIO17` (`SPI0/1`) — **NEVER USE** (reserved on FH4 / external flash modules).
- **Strapping Pins:** `GPIO2` (must be HIGH for normal boot), `GPIO8` (boot mode / ROM log), `GPIO9` (HIGH = SPI Boot, LOW = Download Mode).
- **USB Pins:** Reserve `GPIO18` and `GPIO19` if using native USB-Serial/JTAG debugging/flashing.
- **UART0:** Default console TX=`GPIO21`, RX=`GPIO20`.
- **Framework Support:** Tier-1 support in **ESP-IDF v5.5 LTS / v6.0**, **Arduino-ESP32 v3.3.x**, **PlatformIO (`pioarduino`)**, **Rust `esp-hal` 1.0**, **MicroPython**, **CircuitPython**, **ESPHome**, and **Zephyr**.
