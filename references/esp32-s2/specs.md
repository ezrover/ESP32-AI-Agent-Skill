# ESP32-S2 Specifications

> Last verified: 2026-12-27 | Primary source: Espressif ESP32-S2 Series Datasheet & ESP-IDF v5.5/v6.0 docs

## 1. Core Architecture
- **CPU:** Single-core Xtensa® LX7, up to 240 MHz + ULP RISC-V / FSM coprocessor.
- **Wireless:** 802.11 b/g/n (Wi-Fi 4, 2.4 GHz). **Crucial Note: No Bluetooth support.**
- **Application:** Ultra-low-power Wi-Fi nodes and projects requiring native USB 1.1 OTG/HID (keyboards, mass storage, CDC).

## 2. Memory & Storage
- **SRAM:** 320 KB internal SRAM + 16 KB RTC SRAM.
- **ROM:** 128 KB.
- **PSRAM:** Supports external Quad SPI PSRAM (2–8 MB via dedicated SPI0/1 pins).

## 3. Peripheral Mapping
- **GPIO Count:** 43 programmable GPIOs (`GPIO0`–`GPIO46`, excluding gaps).
- **ADC:** 20 channels — `ADC1` (`GPIO1`–`10`, 10 channels, Wi-Fi safe) and `ADC2` (`GPIO11`–`20`, 10 channels).
- **DAC:** 2× 8-bit channels (`GPIO17` DAC1, `GPIO18` DAC2).
- **Touch:** 14 capacitive touch channels (`GPIO1`–`14`).
- **USB:** Native USB 1.1 OTG Full-Speed (`GPIO19` D-, `GPIO20` D+).
- **Hardware PWM:** LEDC (**8 low-speed channels**).
- **Connectivity:** 2× UART (`UART0` default TX=`GPIO43`, RX=`GPIO44`), 2× I2C, 2× user SPI (SPI2/SPI3), 1× I2S, I80 LCD / DVP camera through I2S0 LCD mode (no LCD_CAM block), TWAI (CAN 2.0B), RMT, PCNT.

## 4. Hardware Safety & Constraints
- **Flash Voltage Trap (CRITICAL):** `GPIO45` selects `VDD_SPI` flash voltage (LOW = 3.3V, HIGH = 1.8V). Ensure external circuitry keeps `GPIO45` LOW at boot.
- **Input-Only Pin:** `GPIO46` is input-only (no output driver, internal pull-down) and a boot strapping pin.
- **ADC2/Wi-Fi Conflict:** `ADC2` (`GPIO11`–`20`) is unreliable/unavailable when Wi-Fi is active; use `ADC1` (`GPIO1`–`10`).
- **Flash Pins:** `GPIO26`–`32` (`SPI0/1`) — **NEVER USE**.
- **Strapping Pins:** `GPIO0`, `45`, `46`.
- **USB Pins:** Reserve `GPIO19` and `GPIO20` when using native USB OTG functionality.
- **Framework Support:** Supported in **ESP-IDF v5.5 LTS / v6.0**, **Arduino-ESP32 v3.3.x**, **PlatformIO (`pioarduino`)**, **Rust `esp-hal` 1.0**, **MicroPython**, **CircuitPython**, **ESPHome**, and **Zephyr**.
