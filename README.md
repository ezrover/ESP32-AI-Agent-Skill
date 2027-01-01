# ESP32

A Claude Code plugin for ESP32 embedded systems development. Provides expert-level chip selection across **12 Espressif SoCs**, GPIO pin validation with anti-bricking safety checks across **11 variants**, modern code generation for **Arduino-ESP32 v3.x** and **ESP-IDF v5.5 LTS / v6.0**, and up-to-date reference documentation for **LVGL (v8.2–v9.6)**, **Waveshare hardware (70+ boards)**, and the 2026 ESP32 framework ecosystem (`pioarduino`, `esptool` v5, `esp-hal` 1.0, `esp-hosted-mcu`, `esp-matter`).

## Installation

```bash
claude /install-plugin https://github.com/ezrover/ESP32-AI-Agent-Skill
```

Or install from a local clone:

```bash
git clone https://github.com/ezrover/ESP32-AI-Agent-Skill.git
claude /install-plugin ./ESP32-AI-Agent-Skill
```

### Prerequisites

- [Claude Code](https://docs.anthropic.com/en/docs/claude-code) CLI installed
- Python 3.9+ (for validation and code generation scripts)

## Overview

Once installed, Claude automatically activates this plugin when you work on ESP32 projects. It loads hardware reference data on demand and uses validation scripts to prevent common mistakes that can damage hardware or break builds.

**What it covers:**

- **Chip selection & built-in BOM savings** across **12 ESP32 SoCs** (ESP32, S2, S3, C2, C3, C5, C6, C61, H2, H4, P4, S31) via `scripts/check_features.py` and `references/builtin-tools-and-bom-savings.md` (SoftAP/captive portal, USB-OTG Host/Device, Bluetooth HID, ESP-NOW v2.0, promiscuous/CSI/FTM, capacitive touch, GPIO Matrix/ETM, ULP/LP Core, RMT, PCNT, SDM, analog comparator, temp sensor, TWAI/CAN FD)
- **GPIO validation** across **11 variants** catching strapping pin traps, ADC2/Wi-Fi conflicts, flash pin violations, ESP32-S3 Octal PSRAM (GPIO33–37) conflicts, native USB D-/D+ pin clashes, fixed touch/DAC/USB-OTG/peripheral silicon mismatches, and input-only pin misuse
- **Modern code generation** for **Arduino-ESP32 v3.x** (`ledcAttach`, `Wire`, `SPI`) and **ESP-IDF v5.5 LTS / v6.0** (`driver/i2c_master.h`, `esp_adc/adc_oneshot.h`, `ADC_ATTEN_DB_12`, decoupled `esp_driver_*` CMake `REQUIRES` hints)
- **Ecosystem & framework references** covering ESP-IDF v5.5/v6.0, Arduino-ESP32 v3.3.x, PlatformIO (`pioarduino`), `esptool` v5, `esp-rs/esp-hal` 1.0, MicroPython, CircuitPython, ESPHome, and Zephyr
- **Troubleshooting references** (`references/faq/`) distilled from Espressif's ESP-FAQ: build, flash and boot faults, panics, Wi-Fi and Bluetooth, peripherals, storage, networking and production
- **LVGL references** for versions **8.2 through 9.6** (final v9 stability release) with API docs, widget catalogs, migration guides, and `esp_lvgl_port` `^2.9.3` integration
- **Waveshare board references** for **70+ dev boards and LCD/AMOLED/MIPI-DSI displays** including ESP32-S3, ESP32-C6, ESP32-C5, and ESP32-P4 series

## Usage

Ask Claude naturally about any ESP32 topic:

```
I need to wire a BME280 sensor and ST7789 display to an ESP32-S3 N16R8 with WiFi
```

```
Generate ESP-IDF v6.0 initialization code for my pin assignments on ESP32-P4
```

```
What changed in LVGL v9.6 and how do I configure esp_lvgl_port on ESP32-P4 with PPA?
```

```
Show me the specs and integration notes for the Waveshare ESP32-P4-WIFI6-Touch-LCD-7B
```

Claude will load the relevant reference files, validate your configuration, and generate working code.

### Validation Scripts

The plugin includes Python scripts that Claude invokes during its workflow. You can also run them directly:

```bash
# Check built-in feature eligibility & BOM-saving replacements across all 12 SoCs
python3 scripts/check_features.py --require usb_host ble_hid touch --format text
python3 scripts/check_features.py --replaces nrf24l01 --format text
python3 scripts/check_features.py --chip esp32-c6 --check usb_host esp_now --format text

# Validate a GPIO pin assignment (supports hyphenated names and N8R8/N16R8 modules)
echo '{"platform":"esp32-s3","module":"N16R8","pins":[{"gpio":8,"function":"I2C_SDA","protocol_bus":"i2c"}]}' \
  | python3 scripts/validate_pinmap.py

# Generate Arduino v3.x boilerplate
python3 scripts/generate_config.py input.json --framework arduino --format text

# Generate modern ESP-IDF v5.5+/v6.0 boilerplate
python3 scripts/generate_config.py input.json --framework espidf --format text
```

### Input JSON Format

Both scripts accept the same JSON structure:

```json
{
  "platform": "esp32s3",
  "module": "N16R8",
  "wifi_enabled": true,
  "pins": [
    {
      "gpio": 8,
      "function": "I2C_SDA",
      "protocol_bus": "i2c",
      "device": "BME280",
      "pull": "external_up"
    },
    {
      "gpio": 9,
      "function": "I2C_SCL",
      "protocol_bus": "i2c",
      "device": "BME280",
      "pull": "external_up"
    }
  ]
}
```

## Supported Variants

| Variant | Validation | Code Gen | Reference Docs | Best For |
|---------|:----------:|:--------:|:--------------:|----------|
| ESP32 | Yes | Yes | Yes | Bluetooth Classic, legacy projects |
| ESP32-S2 | Yes | Yes | Yes | Ultra-low power, native USB OTG/HID |
| ESP32-S3 | Yes | Yes | Yes | Edge AI/ML, RGB/QSPI GUIs, cameras (WROOM / N8R8 / N16R8) |
| ESP32-C2 | Yes | Yes | Yes | Ultra-low-cost Wi-Fi 4/BLE (ESP8684) |
| ESP32-C3 | Yes | Yes | Yes | Budget IoT nodes (RISC-V) |
| ESP32-C5 | Yes | Yes | Yes | Dual-band Wi-Fi 6 (2.4/5 GHz), BLE 5, Thread/Zigbee, CAN FD |
| ESP32-C6 | Yes | Yes | Yes | Wi-Fi 6 (2.4 GHz), Matter/Thread, Zigbee, P4 co-processor |
| ESP32-C61 | Yes | Yes | Yes | Value Wi-Fi 6 + BLE 5 with in-package PSRAM |
| ESP32-H2 | Yes | Yes | Yes | Low-power Zigbee/Thread/BLE nodes (no Wi-Fi) |
| ESP32-H4 | Yes | Yes | Yes | Dual-core ULP BLE 5.4/6.0 LE Audio + Thread/Zigbee (no Wi-Fi) |
| ESP32-P4 | Yes | Yes | Yes | High-perf multimedia, H.264, MIPI-CSI/DSI, PPA, USB 2.0 HS |
| ESP32-S31 | - | - | Yes | Next-gen dual-core RISC-V Wi-Fi 6 + BLE 5.4 + BT Classic + GbE |

## Safety Checks

The plugin actively prevents these common hardware mistakes:

| Check | What It Catches |
|-------|----------------|
| **GPIO12 / GPIO45 Flash Voltage Traps** | Pulling GPIO12 (ESP32) or GPIO45 (S2/S3) HIGH at boot sets flash to 1.8V, risking bricking 3.3V modules |
| **ADC2/Wi-Fi Conflict** | ADC2 pins are unavailable when Wi-Fi is active on ESP32/S2/S3 and ESP32-C3 `GPIO5` (Errata `ADC-183`; zero conflict on C2/C5/C6/C61/H2/H4/P4) |
| **Variant Flash Pin Protection** | Blocks GPIO6–11 (ESP32), GPIO26–32 (S2/S3), GPIO12–17 (C2/C3), GPIO16–22 (C5), GPIO24–30 (C6, incl. GPIO30 SPID), GPIO15–21 (C61/H2) |
| **Octal & Quad PSRAM Conflicts** | Blocks GPIO16–17 on ESP32 PSRAM (`WROVER`/`R2`/`R4`/`R8`), **GPIO33–37 on ESP32-S3 Octal PSRAM (`N4R8`/`N8R8`/`N16R8`/`OCTAL_PSRAM`)**, GPIO15 on ESP32-C5 PSRAM (`R2`/`R4`/`R8`/`WROVER`), and GPIO14 on ESP32-C61 PSRAM |
| **Input-Only Pins** | Rejects output/open-drain assignments to GPIO34–39 (ESP32) or GPIO46 (ESP32-S2 only; S3 GPIO46 is bidirectional strapping) |
| **Non-Exposed Pins** | Rejects pins not physically bonded on the module (GPIO20, 24, 28–31, 37, 38 on WROOM-32) |
| **Native USB & Built-In Silicon Checks** | Warns when non-USB peripherals claim native USB D-/D+ pins; rejects `usb_host`/`usb_device`, `touch`, `dac`, `pcnt`, `rmt`, `sdm`, `twai`, `can_fd`, `ana_cmpr`, or `parlio` on chips or pins lacking hardware support |
| **LEDC & Current Budget** | Enforces variant-specific LEDC PWM limits (6/8/16 ch) and warns/blocks near the 200mA GPIO limit |

## Reference Documentation

The plugin includes structured reference docs that Claude loads on demand:

### ESP32 Hardware & Ecosystem
- Per-variant GPIO pin databases and spec sheets for all 12 Espressif SoCs
- Strapping pin behavior and boot mode implications
- Frameworks & ecosystem guide (ESP-IDF v5.5 LTS / v6.0, Arduino-ESP32 v3.3.x, `pioarduino`, `esptool` v5, Rust `esp-hal` 1.0, MicroPython, CircuitPython, ESPHome, Zephyr)
- Protocol quick reference (I2C, I3C, SPI, UART, PWM, 1-Wire, CAN/TWAI/CAN FD, ADC, DAC)
- Electrical constraints (voltage levels, current limits, pull-up requirements, level shifting)

### LVGL (v8.2 – v9.6)
- Per-version API references with function signatures (including v9.6 Stability Release)
- Complete widget catalogs (32+ widgets in v8, 37+ in v9.5/v9.6)
- v8-to-v9 migration guide with 100+ renamed functions
- Modern ESP32 integration guides (`espressif/esp_lvgl_port` `^2.9.3`, `driver/i2c_master.h`, ESP32-P4 PPA/MIPI-DSI, PSRAM, FreeRTOS)

### Waveshare
- 70+ ESP32 dev board specs (pinout tables for selected ESP32-S3/C6 boards; feature summaries for Camera/E-Paper/General and ESP32-P4/C5 boards, with P4/C5 linking Waveshare Wiki schematics)
- LCD & AMOLED display modules (SPI, I2C, parallel, QSPI, MIPI-DSI, round, e-paper)
- Display & touch controller ICs (ST7789, ILI9341, GC9A01, CO5300, SH8601, JD9365, CST816S, GT911, FT3168, FT6336)

## Plugin Structure

```
ESP32-AI-Agent-Skill/
├── .claude-plugin/
│   └── plugin.json           # Plugin metadata (v2.2.0)
├── skills/
│   └── esp32/
│       └── SKILL.md          # Main skill (auto-activates on ESP32 topics)
├── references/               # Loaded on demand by the skill
│   ├── builtin-tools-and-bom-savings.md  # Built-in ESP32 tools, 12-SoC matrix & part replacements
│   ├── frameworks-and-ecosystem.md  # ESP-IDF v5.5/v6.0, Arduino v3.3, pioarduino, esp-hal 1.0
│   ├── faq/                  # Symptom-to-fix notes from Espressif ESP-FAQ
│   ├── platforms/            # GPIO databases, pin specifics
│   ├── esp32*/               # Per-variant spec sheets (12 SoCs)
│   ├── lvgl/                 # LVGL v8.2–v9.6
│   └── waveshare/            # Waveshare boards (S3, C6, C5, P4) and displays
├── scripts/                  # Validation, feature checking, and modern code generation
│   ├── check_features.py     # 12-SoC built-in feature & BOM-replacement checker
│   ├── validate_pinmap.py
│   ├── generate_config.py
│   └── platforms/
└── tests/                    # Automated pytest suite
```

## Testing

```bash
pip install pytest
python3 -m pytest tests/ -v
```

## Contributing

Contributions welcome. To extend the reference documentation:

- **New ESP32 variant**: Add `references/esp32-XX/specs.md` and register in `scripts/platforms/`
- **New LVGL version**: Add `references/lvgl/vX.Y/README.md` and `api-reference.md`
- **New Waveshare board**: Add to the appropriate file in `references/waveshare/dev-boards/`
- **New display/touch controller**: Add to `references/waveshare/common/`

## Author

[ezrover](https://github.com/ezrover)

## License

MIT
