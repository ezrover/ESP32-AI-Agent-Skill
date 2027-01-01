# ESP32-S31 Specifications

> Last verified: 2027-01-01 | Primary source: Espressif ESP32-S31 Technical Briefs & `espressif/esp-idf` `soc_caps.h` / `touch_sensor_channel.h`

## 1. Core Architecture
- **CPU:** **Dual-core** 32-bit High-Performance (HP) RISC-V processor, clocked up to **320 MHz** (next-generation successor to the Xtensa-based ESP32-S3).
- **Wireless:**
  - **Wi-Fi:** 2.4 GHz **Wi-Fi 6** (802.11ax).
  - **Bluetooth:** **Bluetooth 5.4 (LE)** with **LE Audio**, plus **Bluetooth Classic (BR/EDR)** (making ESP32-S31 the modern upgrade path for legacy ESP32 Bluetooth Classic designs!).
  - **802.15.4:** **Thread 1.4**, **Zigbee 3.0**, and **Matter**.
- **Application:** High-performance all-in-one wireless multimedia, AI/voice HMI displays, smart speakers with LE Audio + Wi-Fi 6, Gigabit Ethernet gateways, and modern drop-in evolution beyond ESP32 and ESP32-S3.
- **Package:** QFN 8×8 mm (in-package flash/PSRAM SKUs such as `ESP32-S31NRV16` and `ESP32-S31NRV32`).

## 2. Memory & Storage
- **SRAM:** **512 KB** internal SRAM.
- **PSRAM:** Supports high-bandwidth **8-bit DDR PSRAM** running up to **250 MHz**.
- **Flash:** High-capacity in-package flash variants (up to 16 MB / 32 MB) or external SPI flash.

## 3. Peripheral Mapping
- **Multimedia & Graphics:**
  - **24-bit RGB LCD** interface.
  - **16-bit DVP** camera interface.
  - **PPA** (Pixel Processing Accelerator) for 2D hardware scaling/rotation/blending.
  - **JPEG Hardware Codec**.
- **High-Speed Interfaces:** **USB 2.0 High-Speed OTG** + **USB-Serial/JTAG** (`GPIO33` D-, `GPIO34` D+), **1000 Mbps (Gigabit) Ethernet MAC** (with IEEE 1588v2 PTP).
- **Standard Peripherals:** Flexible GPIO matrix with LP Core (LP-I2C, LP-UART, LP-SPI), Capacitive Touch **v3** (14 channels `TOUCH0`–`TOUCH13` on `GPIO6`–`GPIO19`), **2× 8-bit DAC**, SDM, Analog Comparator, Temperature Sensor, UART, I2C, I2S, SPI, LEDC PWM (8 ch), MCPWM, **2× TWAI (CAN FD)**, RMT (DMA), PCNT, PARLIO (16-bit), BitScrambler, ETM, ADC, and hardware crypto/security accelerators.

## 4. Hardware Safety & Constraints
- **Ecosystem Maturity:** Announced in the 2026 Espressif roadmap; verify exact silicon revision, final pinout/strapping table, and ESP-IDF v6.x target readiness in the official Espressif ESP32-S31 Datasheet before PCB tape-out.
- **PSRAM / Flash Routing:** Prefer SiP variants (`NRV16`/`NRV32`) to avoid high-speed 250 MHz DDR PSRAM PCB routing complexity.
- **Script Support Note:** Advisory reference only; pin validation scripts do not yet model ESP32-S31 until final production pinout tables are locked in the Espressif datasheet.
