# ESP32-P4 Specifications

> Last verified: 2027-01-01 | Primary source: Espressif ESP32-P4 Series Datasheet & `espressif/esp-idf` `soc_caps.h` / `touch_sensor_channel.h`

## 1. Core Architecture
- **CPU:** Dual-core 32-bit High-Performance (HP) RISC-V up to **360–400 MHz** (with single-precision FPU and PIE AI/DSP instruction extensions) + single-core Low-Power (LP) RISC-V up to 40 MHz.
- **Wireless:** **None on-chip.** Designed to pair with an external wireless co-processor (**ESP32-C6**, **ESP32-C5**, or **ESP32-C61**) over SDIO/SPI using **ESP-Hosted-MCU** for Wi-Fi 6 / BLE 5 / Thread / Zigbee.
- **Application:** High-resolution HMI touch panels (up to 1080p / 10.1" MIPI-DSI), edge AI vision/voice, H.264 video streaming, industrial gateways with Ethernet + USB 2.0 HS.
- **Package:** QFN104 (10×10 mm).

## 2. Memory & Storage
- **SRAM:** **768 KB** HP L2 SRAM + **32 KB** LP SRAM + **8 KB** TCM (Tightly Coupled Memory).
- **ROM:** 128 KB HP ROM + 16 KB LP ROM.
- **PSRAM:** **16 MB or 32 MB** high-speed in-package **Hex/Octal PSRAM** (up to 200 MHz on chip revisions below v3.0, 250 MHz on v3.0+; 32 MB on ESP32-P4NRW32).
- **Flash:** External SPI NOR flash (commonly 16 MB or 32 MB on dev boards) connected to dedicated flash pads.

## 3. Peripheral Mapping
- **GPIO Count:** **55 programmable GPIOs** (`GPIO0`–`GPIO54`).
- **Multimedia & Graphics:**
  - **MIPI-DSI** (2-lane, up to 1.5 Gbps/lane) for high-res displays.
  - **MIPI-CSI** (2-lane) + **ISP** (Image Signal Processor) for cameras.
  - **H.264 Hardware Video Encoder** (up to 1080p@30fps) & **JPEG Codec**.
  - **PPA** (Pixel Processing Accelerator: 2D hardware scaling, rotation, blending — accelerated natively in LVGL v9.5/v9.6 & `esp_lvgl_port` v2.9.x).
- **High-Speed Interfaces:** **USB 2.0 High-Speed OTG** (480 Mbps), **10/100 Ethernet MAC** (RMII), **SDIO 3.0 Host** / SDMMC.
- **ADC:** 2× 12-bit SAR ADCs (`ADC1` on `GPIO16`–`GPIO23`, `ADC2` on `GPIO49`–`GPIO54`). **No Wi-Fi conflict** (no onboard wireless).
- **Touch:** Capacitive touch sensor **v3** (14 external channels `TOUCH1`–`TOUCH14` on `GPIO2`–`GPIO15`, `T0` internal; 3-frequency hopping, waterproof, proximity, 3 V EMS immunity).
- **Hardware PWM:** LEDC (**8 low-speed channels only** — no high-speed mode), MCPWM.
- **Connectivity:** 5× HP UART + 1× LP UART (`UART0` default TX=`GPIO37`, RX=`GPIO38`), **I3C** + 2× I2C + LP I2C, LP SPI, LP ADC, 3× I2S, SPI2/SPI3, 3× TWAI (CAN 2.0B), RMT (DMA), PCNT, SDM, Analog Comparator, Temperature Sensor, PARLIO (16-bit), BitScrambler, ETM, GDMA (AHB + AXI).
- **Security:** Secure Boot, Flash Encryption, Digital Signature, Key Management Unit (KMU), TRNG, ECDSA/RSA/AES/SHA accelerators.

## 4. Hardware Safety & Constraints
- **Flash Pins:** Uses dedicated package flash pads (`FLASH_CS`, `FLASH_CK`, `FLASH_D`, `FLASH_Q`, `FLASH_WP`, `FLASH_HOLD`) — does not consume user GPIO numbers.
- **Strapping Pins:** `GPIO34`, `GPIO35`, `GPIO36`, `GPIO37`, `GPIO38`:
  - `GPIO35` (internal weak pull-up), `GPIO36`, `GPIO37`, `GPIO38`: Boot mode selection (SPI Boot vs Download Mode).
  - `GPIO36`: ROM message printing control.
  - `GPIO34`: JTAG signal source selection.
  - All 5 strapping pins are usable as normal GPIOs after boot, but note `GPIO37`/`GPIO38` are also default `UART0` TX/RX.
- **USB-Serial/JTAG:** `GPIO24` (D-) / `GPIO25` (D+) (separate from dedicated USB 2.0 HS OTG pins). A Full-Speed OTG controller is also available on `GPIO26`/`GPIO27`.
- **Internal LDOs & Power Domains:** ESP32-P4 includes programmable internal LDOs (e.g., for MIPI PHY and SDIO 3.0 voltage switching). Always configure LDO channels (`esp_ldo_acquire_channel`) in firmware before initializing MIPI-DSI/CSI or SDMMC.
- **Thermal & Power:** Higher power consumption under dual-core 360–400 MHz + H.264/MIPI load; provide adequate 3.3V supply (≥1A recommended) and thermal dissipation.
- **LVGL Alignment Rule:** When using PPA acceleration, set `CONFIG_LV_DRAW_BUF_ALIGN=64` to match cache line size.
- **Framework Support:** Full support in **ESP-IDF v5.4 / v5.5 LTS / v6.0**, **Arduino-ESP32 v3.3.x**, **MicroPython**, **CircuitPython**, **ESPHome** (`esp32_hosted`), and **Zephyr**.
- **Chip revision:** revisions below v3.0 need `CONFIG_ESP32P4_SELECTS_REV_LESS_V3=y` and v3.x needs it off; one binary does not cover both, and the default changes between IDF releases.
