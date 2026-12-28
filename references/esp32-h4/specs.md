# ESP32-H4 Specifications

> Last verified: 2026-12-27 | Primary source: Espressif ESP32-H4 Product Announcements & ESP-IDF v5.5/v6.0 docs

## 1. Core Architecture
- **CPU:** **Dual-core** 32-bit ultra-low-power RISC-V architecture (designed for high efficiency at low power).
- **Wireless:**
  - **Wi-Fi:** **None** (strictly non-Wi-Fi ultra-low-power radio footprint).
  - **Bluetooth:** **Bluetooth 5.4 (LE)** supporting **Bluetooth 6.0** features — **LE Audio** (Isochronous Channels BIS/CIS), Connection Subrating, Periodic Advertising with Responses (**PAwR**), and Channel Sounding readiness.
  - **802.15.4:** **IEEE 802.15.4** supporting **Thread 1.4**, **Zigbee 3.0**, and **Matter**.
- **Power Management:** Integrated high-efficiency **DC-DC buck regulator**, advanced low-power sleep modes, and autonomous low-power BLE advertising without waking the main CPU.
- **Application:** Battery-powered BLE Audio / Auracast devices, Electronic Shelf Labels (ESL via PAwR), ultra-low-power Matter-over-Thread sensors, wearables, and smart home controllers.
- **Package:** QFN48 (7×7 mm).

## 2. Memory & Storage
- **SRAM:** Internal HP & LP SRAM (with expanded RAM over ESP32-H2 to support concurrent BLE 5.4/6.0 + Thread/Matter stacks).
- **Flash:** In-package (SiP) or external SPI flash depending on SKU.
- **PSRAM:** Check specific SiP SKU datasheet.

## 3. Peripheral Mapping
- **GPIO Count:** Up to **40 programmable GPIOs** (`GPIO0`–`GPIO39`).
- **ADC:** 12-bit SAR ADC supporting oneshot and continuous modes (no Wi-Fi conflict).
- **Hardware PWM:** LEDC (6 low-speed channels via GPIO matrix), MCPWM.
- **Connectivity:** UART, I2C, SPI, I2S (for LE Audio codecs), USB-Serial/JTAG, RMT, PCNT, ETM, GDMA.

## 4. Hardware Safety & Constraints
- **ADC/Wi-Fi Conflict:** **None** (no Wi-Fi radio).
- **Strapping Pins:** `GPIO13` and `GPIO14` control boot mode selection (`GPIO14` has an internal weak pull-up; pulling `GPIO14` LOW via a 10 kΩ pull-down or BOOT button at reset enters Serial Download Mode).
- **Flash Pins:** Verify exact reserved SPI0/1 pins against the target SiP module datasheet before assigning higher GPIOs.
- **Power Design:** Leverage the integrated DC-DC converter (requires external inductor/capacitor per reference schematic) to achieve lowest active/sleep current.
- **Framework Support:** Supported in **ESP-IDF v5.5+ / v6.0** (`idf.py set-target esp32h4`; use `idf.py --preview set-target esp32h4` on preview/earlier v5.5 builds).
