# ESP32-S3 Specifications

> Last verified: 2026-12-27 | Primary source: Espressif ESP32-S3 Series Datasheet & ESP-IDF v5.5/v6.0 docs

## 1. Core Architecture
- **CPU:** Dual-core Xtensa® LX7, up to 240 MHz + ULP RISC-V / FSM coprocessor.
- **Wireless:** 802.11 b/g/n (Wi-Fi 4, 2.4 GHz), Bluetooth 5 (LE, Long Range, 2 Mbps, Mesh).
- **Acceleration:** PIE vector/SIMD instructions for edge AI/ML (`esp-dl`, `esp-sr` wake word) and fast GUI blending.
- **Application:** High-performance IoT, voice/AI assistants, camera/vision nodes, and rich RGB/QSPI/SPI touchscreen GUIs.

## 2. Memory & Storage
- **SRAM:** 512 KB internal SRAM + 16 KB RTC SRAM.
- **ROM:** 384 KB.
- **Flash & PSRAM Naming (`N<flash>R<psram>`):**
  - `N4`/`N8`/`N16`/`N32`: 4–32 MB Flash (Quad SPI; 32 MB variants may use Octal Flash).
  - `R2`: 2 MB **Quad SPI PSRAM** — **GPIO33–37 remain FREE** for user I/O.
  - `R8`: 8 MB **Octal SPI PSRAM** (e.g., `ESP32-S3-WROOM-1-N8R8`, `N16R8`) — **GPIO33–37 are RESERVED** and internally wired to PSRAM!

## 3. Peripheral Mapping
- **GPIO Count:** 45 physical GPIOs (`GPIO0`–`GPIO48`, excluding gaps).
- **ADC:** 20 channels (`ADC1_CH0`–`CH9` on `GPIO1`–`GPIO10`; `ADC2_CH0`–`CH9` on `GPIO11`–`GPIO20`).
- **DAC:** **None.**
- **Touch:** 14 capacitive touch channels (`GPIO1`–`GPIO14`).
- **USB:** Native USB 1.1 OTG Full-Speed + USB-Serial/JTAG (`GPIO19` D-, `GPIO20` D+).
- **Hardware PWM:** LEDC (8 low-speed channels in hardware; ESP-IDF/Arduino expose LEDC timers) and 2× MCPWM units.
- **LCD / Camera:** Hardware LCD_CAM peripheral supporting 16-bit RGB parallel, 8080/I80 parallel, and DVP camera interfaces; QSPI via SPI2/SPI3.
- **Connectivity:** 3× UART (`UART0` default TX=`GPIO43`, RX=`GPIO44`), 2× I2C, 2× I2S, SPI2/SPI3, SDMMC Host, TWAI (CAN 2.0B), RMT, PCNT.

## 4. Hardware Safety & Constraints
- **Octal PSRAM Pin Reservation (CRITICAL on N8R8 / N16R8):** `GPIO33` (`DQ4`), `GPIO34` (`DQ5`), `GPIO35` (`DQ6`), `GPIO36` (`DQ7`), and `GPIO37` (`DQS/DM`) are hardwired to Octal SPI PSRAM (or Octal Flash). **NEVER assign GPIO33–37 on N8R8/N16R8 modules** — doing so crashes the system immediately.
- **Flash Pins:** `GPIO26`–`GPIO32` (`SPI0/1`) — **NEVER USE**.
- **Strapping Pins:**
  - `GPIO0`: Boot mode select (HIGH = SPI Boot, LOW = Download Mode; internal pull-up).
  - `GPIO3`: JTAG signal source select.
  - `GPIO45`: **VDD_SPI flash voltage select (CRITICAL)** — LOW = 3.3V (default), HIGH = 1.8V (can prevent boot or damage 3.3V flash).
  - `GPIO46`: Boot mode / ROM log print control — must be LOW for normal SPI boot; **bidirectional (`I/O/T`)** strapping pin with internal weak pull-down (unlike ESP32-S2 where GPIO46 is input-only).
- **ADC2/Wi-Fi Conflict:** `ADC2` (`GPIO11`–`GPIO20`) is unreliable/unavailable when Wi-Fi is active; use `ADC1` (`GPIO1`–`GPIO10`) instead.
- **USB Pins:** Reserve `GPIO19` and `GPIO20` when using native USB OTG or USB-Serial/JTAG.
- **Framework Support:** Tier-1 support across **ESP-IDF v5.5 LTS / v6.0**, **Arduino-ESP32 v3.3.x**, **PlatformIO (`pioarduino`)**, **Rust `esp-hal` 1.0**, **MicroPython**, **CircuitPython**, **ESPHome**, and **Zephyr**.
