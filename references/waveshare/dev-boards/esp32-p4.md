# Waveshare ESP32-P4 Based Development Boards

> Last updated: 2026-12-27 | Source: Waveshare official product pages & wiki (`waveshare.com/wiki`, `docs.waveshare.com`)
> All Waveshare ESP32-P4 boards leverage Espressif's dual-core 360–400 MHz RISC-V multimedia MCU with 32 MB in-package PSRAM and MIPI-DSI/CSI, paired with an onboard **ESP32-C6** (or **ESP32-C5**) wireless co-processor over SDIO (`esp-hosted-mcu`) on `WIFI6` models.

---

## Table of Contents

- [Common ESP32-P4 Platform Architecture](#common-esp32-p4-platform-architecture)
- [ESP32-P4-NANO](#esp32-p4-nano)
- [ESP32-P4-WIFI6-Touch-LCD-4B](#esp32-p4-wifi6-touch-lcd-4b)
- [ESP32-P4-WIFI6-Touch-LCD-5](#esp32-p4-wifi6-touch-lcd-5)
- [ESP32-P4-WIFI6-Touch-LCD-7B](#esp32-p4-wifi6-touch-lcd-7b)
- [ESP32-P4-WIFI6-Touch-LCD-10.1](#esp32-p4-wifi6-touch-lcd-101)
- [ESP32-P4-Knob-Touch-AMOLED-1.75](#esp32-p4-knob-touch-amoled-175)
- [ESP32-P4-WIFI6-DB / ESP32-P4-POE-ETH](#esp32-p4-wifi6-db--esp32-p4-poe-eth)
- [ESP32-P4 Firmware Integration Notes](#esp32-p4-firmware-integration-notes)

---

## Common ESP32-P4 Platform Architecture

| Property | Value |
|----------|-------|
| Main SoC | ESP32-P4 (Dual-core RISC-V HP up to 360–400 MHz + LP RISC-V 40 MHz) |
| Internal Memory | 768 KB HP L2 SRAM, 32 KB LP SRAM, 8 KB TCM, 128 KB HP ROM |
| In-Package PSRAM | 32 MB Hex/Octal PSRAM (up to 200 MHz) |
| External Flash | 16 MB or 32 MB NOR Flash |
| Wireless Co-Processor | Onboard **ESP32-C6** (Wi-Fi 6 2.4 GHz + BLE 5) or **ESP32-C5** (Dual-band Wi-Fi 6) via SDIO (`esp-hosted-mcu`) |
| Multimedia | 2-lane MIPI-DSI, 2-lane MIPI-CSI + ISP, H.264 encoder, JPEG codec, PPA 2D accelerator |
| High-Speed I/O | USB 2.0 High-Speed OTG (480 Mbps), 10/100 Ethernet MAC (RMII), SDIO 3.0 TF slot |

---

## ESP32-P4-NANO

| Property | Value |
|----------|-------|
| Form Factor | Compact modular dev board |
| Display / Camera | 2-lane MIPI-DSI & 2-lane MIPI-CSI connectors (compatible with 7"/8"/10.1" Waveshare DSI panels & Raspberry Pi CSI cameras) |
| Wireless | Onboard ESP32-C6 Wi-Fi 6 / BLE 5 co-processor (via SDIO) |
| Interfaces | USB Type-C (power/flashing/UART), USB 2.0 OTG HS, Ethernet RJ45 (optional PoE module header), audio codec + mic/speaker, TF card slot, 2×20 GPIO header |
| Wiki | `https://www.waveshare.com/wiki/ESP32-P4-NANO` |

---

## ESP32-P4-WIFI6-Touch-LCD-4B

| Property | Value |
|----------|-------|
| Form Factor | Smart "86 Box" wall-mount HMI panel |
| Display | **4.0" IPS**, **720 × 720** resolution, MIPI-DSI |
| Touch | 5-point capacitive touch (I2C, dedicated `TP_RST` / `TP_INT`) |
| Wireless | Onboard ESP32-C6 (Wi-Fi 6 + BLE 5 via SDIO) |
| Onboard Peripherals | Audio codec (`ES8311` / `ES7210`) with mic & speaker, 2× onboard **Relay** outputs (Relay 1 / Relay 2), MicroSD slot (SDIO), exposed I2C / UART / GPIO headers |
| Wiki | `https://www.waveshare.com/wiki/ESP32-P4-WIFI6-Touch-LCD-4B` |

---

## ESP32-P4-WIFI6-Touch-LCD-5

| Property | Value |
|----------|-------|
| Display | **5.0" HD IPS**, **720 × 1280** resolution, MIPI-DSI |
| Touch | Multi-point capacitive touch (I2C) |
| Wireless | Onboard ESP32-C6 (Wi-Fi 6 + BLE 5 via SDIO) |
| Onboard Peripherals | MIPI-CSI camera header, `ES8311` audio codec + speaker amplifier, TF card slot, USB 2.0 OTG HS, expansion GPIOs |
| Wiki | `https://www.waveshare.com/wiki/ESP32-P4-WIFI6-Touch-LCD-5` |

---

## ESP32-P4-WIFI6-Touch-LCD-7B

| Property | Value |
|----------|-------|
| Display | **7.0" IPS**, **1024 × 600** resolution, MIPI-DSI |
| Touch | 5-point capacitive touch (I2C) |
| Wireless | Onboard ESP32-C6 (Wi-Fi 6 + BLE 5 via SDIO) |
| Industrial & Expansion | 2×12 GPIO header (17+ programmable GPIOs), onboard **RS485** and **CAN** (TWAI) transceivers, I2C & UART headers |
| Audio & Storage | Dual microphones (echo-cancellation ready for `esp-sr`), speaker header, SDIO 3.0 TF slot, RTC battery holder |
| Wiki | `https://www.waveshare.com/wiki/ESP32-P4-WIFI6-Touch-LCD-7B` |

---

## ESP32-P4-WIFI6-Touch-LCD-10.1

| Property | Value |
|----------|-------|
| Display | **10.1" IPS**, **800 × 1280** resolution, MIPI-DSI (JD9365 / EK79007 family) |
| Touch | 10-point capacitive touch (I2C, GT9271/GT911 family) |
| Wireless | Onboard ESP32-C6 (Wi-Fi 6 + BLE 5 via SDIO) |
| Onboard Peripherals | Dual microphones, speaker driver, USB 2.0 OTG HS, MIPI-CSI camera header, TF card slot, back-side I2C/SPI/UART expansion headers |
| Wiki | `https://www.waveshare.com/wiki/ESP32-P4-WIFI6-Touch-LCD-10.1` |

---

## ESP32-P4-Knob-Touch-AMOLED-1.75

| Property | Value |
|----------|-------|
| Form Factor | Smart rotary knob in CNC metal enclosure |
| Display | **1.75" Round AMOLED**, **466 × 466**, capacitive touch |
| Wireless | Companion Wi-Fi 6 / BLE 5 co-processor |
| Use Cases | Smart home rotary dimmer/thermostat, desktop secondary telemetry dial, Matter controller |
| Wiki | `https://www.waveshare.com/wiki/ESP32-P4-Knob-Touch-AMOLED-1.75` |

---

## ESP32-P4-WIFI6-DB / ESP32-P4-POE-ETH

- **ESP32-P4-WIFI6-DB:** Dual-band Wi-Fi 6 variant pairing ESP32-P4 with an onboard **ESP32-C5** (2.4 GHz + 5 GHz Wi-Fi 6 + BLE 5 + 802.15.4).
- **ESP32-P4-POE-ETH:** Industrial wired variant emphasizing 10/100 Ethernet with PoE (IEEE 802.3af) and USB 2.0 HS OTG.

---

## ESP32-P4 Firmware Integration Notes

1. **Always check board-specific schematic PDF on Waveshare Wiki** before assigning expansion GPIOs — MIPI-DSI backlight/reset, SDIO co-processor lines, and audio I2S pins vary per PCB revision.
2. **Wireless via `esp-hosted-mcu`:** Add `espressif/esp_wifi_remote` and `espressif/esp_hosted` to `idf_component.yml` (or `esp32_hosted` in ESPHome) so standard `esp_wifi` APIs transparently talk to the onboard ESP32-C6/C5 over SDIO.
3. **LVGL v9.6 + PPA:** Use `espressif/esp_lvgl_port: "^2.9.3"` with `lvgl_port_add_disp_dsi()`, `CONFIG_LV_USE_PPA=y`, and `CONFIG_LV_DRAW_BUF_ALIGN=64` for smooth 60 FPS rendering and hardware rotation on 720×1280 / 1024×600 / 800×1280 panels.
4. **Internal LDO Initialization:** Initialize the MIPI PHY internal LDO (`esp_ldo_acquire_channel`) before calling `esp_lcd_new_dsi_bus()`.
