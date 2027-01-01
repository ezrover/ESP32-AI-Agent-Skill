# ESP32 Frameworks, SDKs, Tooling & Ecosystem Reference (2026)

> Last verified: 2027-01-01 | Primary sources: Espressif Docs, GitHub (`espressif/esp-idf`, `espressif/arduino-esp32`, `pioarduino/platform-espressif32`, `esp-rs/esp-hal`, `espressif/esp-bsp`)

## Table of Contents

- [1. ESP-IDF (v5.5 LTS & v6.0)](#1-esp-idf-v55-lts--v60)
- [2. ESP-IDF v6.0 Breaking Changes & Modern Driver APIs](#2-esp-idf-v60-breaking-changes--modern-driver-apis)
- [3. Arduino-ESP32 (v3.3.x)](#3-arduino-esp32-v33x)
- [4. PlatformIO & `pioarduino`](#4-platformio--pioarduino)
- [5. Tooling (`idf.py`, `esptool` v5, ESP Component Registry)](#5-tooling-idfpy-esptool-v5-esp-component-registry)
- [6. Official Espressif Middleware & Component Libraries](#6-official-espressif-middleware--component-libraries)
- [7. Alternative Frameworks (Rust, MicroPython, CircuitPython, ESPHome, Zephyr)](#7-alternative-frameworks-rust-micropython-circuitpython-esphome-zephyr)

---

## 1. ESP-IDF (v5.5 LTS & v6.0)

| Release Line | Status (Late 2026) | Key Releases | Notes |
|--------------|--------------------|--------------|-------|
| **ESP-IDF v6.0** | **Current Major** | v6.0.0 (Mar 2026), v6.0.1 (Apr 2026) | Picolibc default, MbedTLS v4 + PSA Crypto, legacy drivers removed, decoupled `esp_driver_*` components |
| **ESP-IDF v5.5** | **Stable / LTS** | v5.5.2 (Dec 2025), v5.5.3 (Feb 2026) | Production baseline for Arduino-ESP32 v3.3.x and existing v5.x products; supports legacy drivers with deprecation warnings |
| **ESP-IDF v5.4** | Maintenance | v5.4.x | Transitional v5.x release; prefer v5.5 or v6.0 for new work |
| **ESP-IDF v4.4** | End-of-Life | Legacy | Do not use for new projects |

### Target Support in ESP-IDF v5.5 / v6.0
`esp32`, `esp32s2`, `esp32s3`, `esp32c2`, `esp32c3`, `esp32c5`, `esp32c6`, `esp32c61`, `esp32h2`, `esp32h4` *(preview flag `--preview` may be required on earlier v5.5 builds)*, `esp32p4` (plus early `esp32s31` bring-up in v6.x).

---

## 2. ESP-IDF v6.0 Breaking Changes & Modern Driver APIs

When generating or reviewing ESP-IDF firmware, **always target the modern v5.2+/v6.0 APIs** (which compile cleanly on both v5.5 and v6.0):

### Legacy Drivers Removed or EOL in ESP-IDF v6.0

| Peripheral | Removed / EOL Legacy Header | Modern Replacement Header | CMake `REQUIRES` Component |
|------------|-----------------------------|---------------------------|----------------------------|
| **I2C** | `driver/i2c.h` *(EOL in v6.0, removal in v7.0)* | `driver/i2c_master.h` (`i2c_new_master_bus`, `i2c_master_bus_add_device`) | `esp_driver_i2c` |
| **ADC** | `driver/adc.h` (`adc1_config_width`, `adc1_get_raw`) | `esp_adc/adc_oneshot.h` (`adc_oneshot_new_unit`, `adc_oneshot_config_channel`) / `esp_adc/adc_continuous.h` | `esp_adc` |
| **ADC Attenuation** | `ADC_ATTEN_DB_11` | `ADC_ATTEN_DB_12` | `esp_adc` |
| **Timers** | `driver/timer.h` (legacy Timer Group) | `driver/gptimer.h` (`gptimer_new_timer`) | `esp_driver_gptimer` |
| **I2S** | `driver/i2s.h` | `driver/i2s_std.h` / `driver/i2s_pdm.h` / `driver/i2s_tdm.h` | `esp_driver_i2s` |
| **RMT** | `driver/rmt.h` | `driver/rmt_tx.h` / `driver/rmt_rx.h` | `esp_driver_rmt` |
| **PCNT** | `driver/pcnt.h` | `driver/pulse_cnt.h` | `esp_driver_pcnt` |
| **MCPWM** | `driver/mcpwm.h` | `driver/mcpwm_prelude.h` | `esp_driver_mcpwm` |
| **DAC** | `driver/dac.h` | `driver/dac_oneshot.h` / `driver/dac_cosine.h` / `driver/dac_continuous.h` | `esp_driver_dac` |
| **Touch Sensor** | `driver/touch_pad.h` / `driver/touch_sensor.h` | `driver/touch_sens.h` (unified v1/v2/v3: ESP32, S2, S3, H4, P4, S31) | `esp_driver_touch_sens` |
| **TWAI (CAN / CAN FD)** | `driver/twai.h` *(legacy deprecated, no CAN FD)* | `esp_twai.h` / `esp_twai_onchip.h` | `esp_driver_twai` |
| **Built-In Aux Peripherals** | (split from omnibus `driver`) | `driver/sdm.h`, `driver/ana_cmpr.h`, `driver/temperature_sensor.h`, `driver/parlio_tx.h`, `esp_etm.h` (+ `driver/gpio_etm.h`) | `esp_driver_sdm`, `esp_driver_ana_cmpr`, `esp_driver_tsens`, `esp_driver_parlio`, `esp_hw_support` (ETM) |
| **ESP-NOW Rate** | `esp_wifi_config_espnow_rate()` *(removed in v6.0)* | `esp_now_set_peer_rate_config()` (after `esp_now_add_peer()`) | `esp_wifi` |
| **GPIO / SPI / UART / LEDC** | (kept, decoupled from omnibus `driver`) | `driver/gpio.h`, `driver/spi_master.h`, `driver/uart.h`, `driver/ledc.h` | `esp_driver_gpio`, `esp_driver_spi`, `esp_driver_uart`, `esp_driver_ledc` |

### Other ESP-IDF v6.0 Changes
1. **Explicit CMake Component Dependencies:** The legacy umbrella `driver` component no longer pulls in all peripheral drivers automatically. List specific `esp_driver_*` and `esp_adc` components in `idf_component_register(... REQUIRES ...)`.
2. **Explicit FreeRTOS Includes:** Public driver headers no longer transitively include FreeRTOS headers. Always explicitly include `#include "freertos/FreeRTOS.h"` and `#include "freertos/task.h"` when using FreeRTOS primitives.
3. **Default C Library → Picolibc:** Replaces Newlib as the default C library for smaller flash/RAM footprint.
4. **MbedTLS v4.x + PSA Crypto API:** Cryptography transitions to PSA Crypto (`psa/crypto.h`) under MbedTLS v4.x.
5. **Externalized Components:** `cJSON`, `wifi_provisioning` (renamed to `espressif/network_provisioning`), `usb` (`espressif/usb`), and `touch_element` (`espressif/touch_element`) moved out of core ESP-IDF into managed components via `idf_component.yml` (`idf.py add-dependency "espressif/usb"`).
6. **I2C NACK Error Code:** `driver/i2c_master.h` returns `ESP_ERR_INVALID_RESPONSE` on NACK.

### Modern ESP-IDF v5.5 / v6.0 Snippets

```c
// Modern I2C Master (ESP-IDF v5.2+ & v6.0)
#include "driver/i2c_master.h"

i2c_master_bus_config_t bus_cfg = {
    .i2c_port = I2C_NUM_0,
    .sda_io_num = GPIO_NUM_21,
    .scl_io_num = GPIO_NUM_22,
    .clk_source = I2C_CLK_SRC_DEFAULT,
    .glitch_ignore_cnt = 7,
    .flags.enable_internal_pullup = true, // Always add 4.7k external pull-ups too
};
i2c_master_bus_handle_t bus_handle = NULL;
ESP_ERROR_CHECK(i2c_new_master_bus(&bus_cfg, &bus_handle));

i2c_device_config_t dev_cfg = {
    .dev_addr_length = I2C_ADDR_BIT_LEN_7,
    .device_address = 0x76,
    .scl_speed_hz = 400000,
};
i2c_master_dev_handle_t dev_handle = NULL;
ESP_ERROR_CHECK(i2c_master_bus_add_device(bus_handle, &dev_cfg, &dev_handle));
```

```c
// Modern ADC Oneshot (ESP-IDF v5.0+ & v6.0)
#include "esp_adc/adc_oneshot.h"

adc_oneshot_unit_handle_t adc1_handle = NULL;
adc_oneshot_unit_init_cfg_t init_cfg = {
    .unit_id = ADC_UNIT_1,
    .clk_src = 0, // 0 selects chip-specific default clock source across all targets
};
ESP_ERROR_CHECK(adc_oneshot_new_unit(&init_cfg, &adc1_handle));

adc_oneshot_chan_cfg_t chan_cfg = {
    .atten = ADC_ATTEN_DB_12,
    .bitwidth = ADC_BITWIDTH_DEFAULT,
};
ESP_ERROR_CHECK(adc_oneshot_config_channel(adc1_handle, ADC_CHANNEL_6, &chan_cfg));

int raw = 0;
ESP_ERROR_CHECK(adc_oneshot_read(adc1_handle, ADC_CHANNEL_6, &raw));
```

---

## 3. Arduino-ESP32 (v3.3.x)

- **Latest Stable Series:** **Arduino-ESP32 v3.3.x** (built on **ESP-IDF v5.5**).
- **Out-of-the-Box Pre-compiled Chips:** `ESP32`, `ESP32-S2`, `ESP32-S3`, `ESP32-C3`, `ESP32-C5`, `ESP32-C6`, `ESP32-H2`, `ESP32-P4`.
- **Conditional Chips (ESP-IDF Component / Lib Builder):** `ESP32-C2`, `ESP32-C61`.
- **Key v2.x → v3.x API Changes (Enforce in All Generated Code):**
  - **LEDC PWM:** `ledcSetup()` + `ledcAttachPin()` removed → use `ledcAttach(pin, freq, resolution)` or `ledcAttachChannel(pin, freq, resolution, channel)` and `ledcWrite(pin, duty)`.
  - **Timers:** `timerBegin(freq_hz)` takes frequency in Hz directly (no timer index/divider); `timerAttachInterrupt(timer, &isr)` takes 2 args.
  - **ADC:** `analogReadMilliVolts(pin)` provides factory-calibrated mV readings.
  - **ESP-NOW (OO API):** `#include "ESP32_NOW.h"` with `ESP_NOW` singleton and subclassed `ESP_NOW_Peer` (`onReceive()`, `onSent()`, `ESP_NOW.onNewPeer()`) replaces legacy raw C wrappers.
  - **Native USB Device:** `#include "USB.h"` plus `USBHIDKeyboard`, `USBHIDMouse`, `USBHIDGamepad`, `USBMSC`, `USBMIDI` (on USB-OTG chips S2/S3/P4 with USB Mode = `USB-OTG (TinyUSB)`).
  - **Smart Home:** Built-in `Zigbee` and `OpenThread` Arduino libraries for native 802.15.4 chips (`ESP32-C5`, `ESP32-C6`, `ESP32-H2`; `ESP32-H4` also includes native 802.15.4 — verify Arduino core support before selecting; non-802.15.4 chips require an external RCP), and `Matter` over Wi-Fi for `ESP32`, `ESP32-S3`, and other Wi-Fi chips.

---

## 4. PlatformIO & `pioarduino`

> **IMPORTANT:** The official `platformio/platform-espressif32` package stalled on older Arduino-ESP32 v2.x / ESP-IDF v4.4/v5.1 releases. For **Arduino-ESP32 v3.3.x**, **ESP-IDF v5.5+**, and newer chips (**ESP32-C5, C6, H2, P4**), use the community-maintained **`pioarduino/platform-espressif32`** platform!

### Recommended `platformio.ini` (2026)

```ini
; Modern Arduino-ESP32 v3.3.x (built on ESP-IDF v5.5) via pioarduino
[env:esp32s3_arduino]
platform = https://github.com/pioarduino/platform-espressif32/releases/download/stable/platform-espressif32.zip
board = esp32-s3-devkitc-1
framework = arduino
monitor_speed = 115200

; Modern ESP-IDF v5.5 via pioarduino (supports ESP32-C6, C5, H2, P4)
[env:esp32c6_idf]
platform = https://github.com/pioarduino/platform-espressif32/releases/download/stable/platform-espressif32.zip
board = esp32-c6-devkitc-1
framework = espidf
monitor_speed = 115200
```

*Tip: Pin a specific release URL (instead of `stable`) in CI/production builds for reproducible toolchains.*

---

## 5. Tooling (`idf.py`, `esptool` v5, ESP Component Registry)

### `idf.py` Standard Commands
```bash
idf.py set-target esp32s3      # Options: esp32, esp32s2, esp32s3, esp32c2, esp32c3, esp32c5, esp32c6, esp32c61, esp32h2, esp32p4
idf.py --preview set-target esp32h4  # Use --preview on ESP-IDF releases where H4 is a preview target
idf.py menuconfig              # Kconfig configuration (also drives LVGL v9.6 natively)
idf.py add-dependency "espressif/esp_lvgl_port^2.9.3"
idf.py build
idf.py -p /dev/cu.usbmodem* flash monitor
idf.py erase-flash
```

### `esptool` v5.x Migration Notes
- **Click-based CLI:** `esptool` v5 migrated to Click argument parsing — always use hyphenated command names (`write-flash`, `read-flash`, `erase-flash`, `chip-id`, `flash-id`).
- **Renamed Commands:** `adc-info` → `calib-info`.
- **Upgraded Flasher Stub:** Uses stub v2.0.0+ and exposes a clean Python public API.

### ESP Component Registry (`idf_component.yml`)
Preferred package manager for ESP-IDF libraries (`https://components.espressif.com/`):
```yaml
dependencies:
  idf: ">=5.5.0"
  espressif/esp_lvgl_port: "^2.9.3"
  lvgl/lvgl: "^9.6.0"
```

---

## 6. Official Espressif Middleware & Component Libraries

| Component / Repo | Purpose | Key Notes (2026) |
|------------------|---------|------------------|
| **`espressif/esp-bsp` & `esp_lvgl_port` (^2.9.3)** | Board Support Packages + thread-safe LVGL port | Supports LVGL v8 & v9 (v9.5/v9.6), ESP-IDF v5.2–v6.0, ESP32-P4 PPA hardware rotation |
| **`esp_lcd` & `esp_lcd_touch_*`** | Official display/touch driver ecosystem | SPI, QSPI, I80, RGB, MIPI-DSI panels (`st7789`, `ili9341`, `gc9a01`, `jd9365`, `ek79007`, `co5300`, `sh8601`) and touch (`gt911`, `ft5x06`, `cst816s`, `cst9217`) |
| **`espressif/esp-hosted-mcu`** | Wireless co-processor bridge (SDIO/SPI/UART) | Standard way to give **ESP32-P4** Wi-Fi 6 & BLE 5 via an onboard **ESP32-C6** or **ESP32-C5** (supports Host Deep Sleep + Co-Processor Light Sleep) |
| **`espressif/esp-matter`** | Official Matter SDK for ESP32 | Tracks upstream Project CHIP & ESP-IDF v5.4/v5.5+, supports Wi-Fi and Thread endpoints & Border Routers |
| **`espressif/esp-dl`** | Edge deep learning inference library | Quantized CNN/vision/audio inference accelerated with ESP32-S3 PIE and ESP32-P4 AI extensions |
| **`espressif/esp-sr`** | On-device Speech Recognition | WakeNet wake-word detection, MultiNet voice commands, AFE echo cancellation (dual-mic boards) |
| **`espressif/esp-brookesia`** | Phone/HMI UI framework over LVGL | Multi-app desktop/launcher UI framework for ESP32-S3 and ESP32-P4 touchscreen devices |
| **`espressif/esp_tinyusb` & `usb_host_*`** | Native USB-OTG Device & Host stacks | `esp_tinyusb` (Device HID/MSC/CDC/MIDI), `usb_host_hid`, `usb_host_msc`, `usb_host_cdc_acm`, `usb_host_uvc`, `esp_msc_ota` (OTG chips: S2, S3, H4, P4, S31) |
| **`espressif/esp-now` & `espressif/esp-csi`** | Connectionless P2P & Wi-Fi sensing | `esp-now` adds fragmentation, groups, OTA, RSSI-gated forwarding; `esp-csi` enables subcarrier motion/presence sensing (all Wi-Fi chips except C2) |
| **`espressif/network_provisioning`** | SoftAP / BLE Wi-Fi provisioning | Externalized successor to `wifi_provisioning` in ESP-IDF v6.0 |

---

## 7. Alternative Frameworks (Rust, MicroPython, CircuitPython, ESPHome, Zephyr)

| Framework | 2026 Status & Highlights | Target Coverage |
|-----------|--------------------------|-----------------|
| **Rust (`esp-rs/esp-hal` 1.0.0)** | **First vendor-backed Rust HAL `1.0.0`!** Stabilizes `esp_hal::init`, blocking & async (Embassy-ready) GPIO, UART, SPI, I2C, `time`, and `esp-config`. Companion `esp-radio` crate (replacing `esp-wifi`) handles Wi-Fi, BLE, ESP-NOW, and 802.15.4. Additional peripherals available behind `unstable`. | ESP32, S2, S3, C2, C3, C6, H2 (and expanding P4/C5) |
| **MicroPython** | Unified `esp32` port on ESP-IDF v5.x with full support for **ESP32-C5**, **ESP32-C6**, and **ESP32-P4** (including ESP-Hosted wireless co-processor profiles). | ESP32, S2, S3, C3, C5, C6, P4 |
| **CircuitPython** | Stable builds for ESP32-S2, S3, C3, **C6**, and active **ESP32-P4** support (up to 400 MHz + large PSRAM). | ESP32-S2, S3, C3, C6, P4 |
| **ESPHome** | Uses ESP-IDF backend; supports **ESP32-C5**, **ESP32-C6** (Wi-Fi 6, BLE proxies, OpenThread/Zigbee), and **ESP32-P4** (MIPI-DSI displays, cameras, Ethernet, plus `esp32_hosted` for C6/C5 wireless). | ESP32, S2, S3, C3, C5, C6, H2, P4 |
| **Zephyr RTOS** | Device-tree RTOS via `hal_espressif`; mature ESP32/S2/S3/C3/C6 support with active **ESP32-P4** (`esp32_p4_function_ev_board`) and **ESP32-C5** target trees. | ESP32, S2, S3, C3, C5, C6, H2, P4 |
