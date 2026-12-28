# ESP32-H2 Specifications

> Last verified: 2026-12-27 | Primary source: Espressif ESP32-H2 Series Datasheet & ESP-IDF v5.5/v6.0 docs

## 1. Core Architecture
- **CPU:** Single-core 32-bit RISC-V processor, up to 96 MHz.
- **Wireless:** Bluetooth 5 (LE) + **IEEE 802.15.4** (Zigbee 3.0, Thread 1.3/1.4, Matter). **Crucial Note: No Wi-Fi support.**
- **Application:** Battery-powered smart home end devices, Matter-over-Thread sensors/switches, Zigbee 3.0 mesh nodes, and Thread RCP (Radio Co-Processor) for border routers.
- **Package:** QFN32 (4×4 mm) and QFN48 (6×6 mm).

## 2. Memory & Storage
- **SRAM:** 320 KB internal SRAM + 4 KB LP memory.
- **ROM:** 128 KB.
- **Flash:** 2 MB or 4 MB in-package (SiP) or external SPI flash.
- **PSRAM:** **None.**

## 3. Peripheral Mapping
- **GPIO Count:** 28 physical GPIOs (`GPIO0`–`GPIO27`); up to 19–25 user-accessible depending on QFN32 vs QFN48 package and SiP flash bonding (typically `GPIO0`–`GPIO5`, `GPIO8`–`GPIO14`, `GPIO22`–`GPIO27` on SiP modules).
- **ADC:** 1× 12-bit SAR ADC (`ADC1`), 5 channels (`ADC1_CH0`–`ADC1_CH4`) on `GPIO1`–`GPIO5`.
- **DAC:** **None.**
- **Touch:** **None.**
- **Hardware PWM:** LEDC (6 low-speed channels), MCPWM.
- **USB:** Native USB-Serial/JTAG controller (`GPIO26` D-, `GPIO27` D+).
- **Connectivity:** 2× UART (`UART0` default TX=`GPIO24`, RX=`GPIO23`), 2× I2C, 1× SPI2, I2S, TWAI (CAN 2.0B), RMT, PCNT, ETM, GDMA.

## 4. Hardware Safety & Constraints
- **ADC/Wi-Fi Conflict:** **None** (single ADC1 unit; no Wi-Fi radio).
- **Flash Pins:** `GPIO15`–`GPIO21` (`SPI0/1`) are reserved for in-package or external SPI flash — **NEVER USE**.
- **Strapping Pins:** `GPIO2`, `GPIO3`, `GPIO8`, `GPIO9`, `GPIO25`. `GPIO8` and `GPIO9` control boot mode and ROM log output (`GPIO9` LOW at reset enters Download Mode).
- **USB Pins:** Reserve `GPIO26` and `GPIO27` if using native USB-Serial/JTAG.
- **Framework Support:** Full support in **ESP-IDF v5.x / v6.0**, **Arduino-ESP32 v3.x** (including built-in Zigbee/Matter libraries), **ESP-Matter**, and **Zephyr**.
