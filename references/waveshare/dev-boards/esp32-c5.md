# Waveshare ESP32-C5 Based Development Boards

> Last updated: 2026-12-27 | Source: Waveshare official product pages & wiki (`waveshare.com/wiki`, `docs.waveshare.com`)
> Built around Espressif's **ESP32-C5** dual-band Wi-Fi 6 (2.4 GHz & 5 GHz) + BLE 5 + IEEE 802.15.4 (Zigbee 3.0 / Thread 1.4) RISC-V SoC (240 MHz + LP core, external PSRAM support).

---

## Table of Contents

- [ESP32-C5 Chip Advantages on Waveshare Boards](#esp32-c5-chip-advantages-on-waveshare-boards)
- [ESP32-C5-Touch-AMOLED-1.8](#esp32-c5-touch-amoled-18)
- [ESP32-C5-Touch-LCD-1.54](#esp32-c5-touch-lcd-154)
- [Firmware & Pinout Safety Notes](#firmware--pinout-safety-notes)

---

## ESP32-C5 Chip Advantages on Waveshare Boards

| Property | Value |
|----------|-------|
| CPU | Single-core 32-bit RISC-V HP up to 240 MHz + LP core |
| Wi-Fi | **Dual-band 2.4 GHz & 5 GHz Wi-Fi 6** (802.11ax) |
| Short-Range Wireless | Bluetooth 5 (LE) + IEEE 802.15.4 (Zigbee 3.0, Thread 1.4, Matter) |
| Internal SRAM | 384 KB HP SRAM + 16 KB LP SRAM |
| External PSRAM | Supported (8 MB Quad PSRAM on AMOLED voice/AI models) |
| Extra Peripherals | CAN FD (TWAI), USB-Serial/JTAG (`GPIO13`/`14`) |

---

## ESP32-C5-Touch-AMOLED-1.8

| Property | Value |
|----------|-------|
| Display | **1.8" AMOLED**, **368 × 448** resolution, 16.7M colors, QSPI interface (SH8601 family) |
| Touch | Capacitive multi-touch (I2C, FT3168 family) |
| Memory | 16 MB Flash + **8 MB PSRAM** |
| Wireless | Dual-band Wi-Fi 6 (2.4/5 GHz), BLE 5, Zigbee/Thread |
| Target Use Case | AI voice / LLM assistant wearables, uncongested 5 GHz smart-home mini HMI |
| Wiki | `https://www.waveshare.com/wiki/ESP32-C5-Touch-AMOLED-1.8` |

---

## ESP32-C5-Touch-LCD-1.54

| Property | Value |
|----------|-------|
| Display | **1.54" IPS LCD**, **240 × 240** resolution, SPI interface |
| Touch | Capacitive touch (I2C) |
| Wireless | Dual-band Wi-Fi 6 (2.4/5 GHz), BLE 5, Zigbee/Thread |
| Target Use Case | Compact dual-band Wi-Fi 6 IoT monitor, Matter/Thread sensor node with local UI |
| Wiki | `https://www.waveshare.com/wiki/ESP32-C5-Touch-LCD-1.54` |

---

## Firmware & Pinout Safety Notes

- **ESP-IDF / Arduino Versions:** Require **ESP-IDF v5.5 LTS / v6.0** (`idf.py set-target esp32c5`) or **Arduino-ESP32 v3.3.x** (via `pioarduino` on PlatformIO).
- **Reserved Flash/PSRAM Pins:** Do NOT assign `GPIO16`–`GPIO22` (SPI0/1 flash/PSRAM) or `GPIO15` (`SPICS1` PSRAM CS).
- **Strapping Pins:** `GPIO2`, `GPIO3`, `GPIO7` (JTAG signal source, floating at reset), `GPIO25`, `GPIO26`, `GPIO27`, `GPIO28` (`GPIO28` is typically the BOOT button).
- **LVGL Recommendation:** On 8 MB PSRAM boards (`ESP32-C5-Touch-AMOLED-1.8`), use **LVGL v9.6** with `espressif/esp_lvgl_port: "^2.9.3"`.
- **Exact Pin Tables:** Cross-check the board-specific Waveshare Wiki schematic PDF for QSPI/I2C/PMU/audio GPIO assignments before allocating remaining expansion pins.
