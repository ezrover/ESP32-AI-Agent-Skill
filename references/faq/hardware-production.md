# ESP-FAQ: Hardware, RF, Power and Production

Design and bring-up gotchas: power and reset, pins, antennas and certification, dev boards, sleep current, flashing and production, distilled from ESP-FAQ (2026-12-28). esptool/espefuse commands use the v4 spelling shipped with ESP-IDF v5.5; esptool v5 spells them with hyphens.

## Contents
- [Power supply, reset and boot failures](#power-supply-reset-and-boot-failures)
- [GPIO and peripheral pin limits](#gpio-and-peripheral-pin-limits)
- [Flash and PSRAM wiring](#flash-and-psram-wiring)
- [Clocks, RTC and backup battery](#clocks-rtc-and-backup-battery)
- [PCB, antenna, EMC and ESD](#pcb-antenna-emc-and-esd)
- [RF testing and certification](#rf-testing-and-certification)
- [Sleep and power consumption](#sleep-and-power-consumption)
- [Development boards](#development-boards)
- [Flashing and production](#flashing-and-production)
- [ESP8266 legacy](#esp8266-legacy)

## Power supply, reset and boot failures
Source: https://docs.espressif.com/projects/esp-faq/en/latest/hardware-related/hardware-design.html

- ESP32 chip runs 2.3-3.6 V; modules (flash included) need 3.0-3.6 V. 2.8 V on a module makes RF unreliable. Supply >= 500 mA.
- Slow VDD ramp, chip will not start -> EN must still be <= 0.6 V when VDD reaches 2.3 V -> larger EN RC, or a reset supervisor; pull EN low below 2.3 V.
- Battery board (seen on ESP32-C3) dead after deep discharge and slow recharge -> incomplete reset -> reset IC (best), or adjust the EN RC / divider.
- Needs a manual reset after first power-up -> capacitor on the boot pin too large.
- Reset pin is CHIP_PU/EN, not a GPIO.
- GPIO absolute tolerance is 3.6 V; not 5 V tolerant.

## GPIO and peripheral pin limits
Source: https://docs.espressif.com/projects/esp-faq/en/latest/hardware-related/hardware-design.html

- ESP32: GPIO34-39 input only, no internal pulls, but valid as UART RX. GPIO6-11 flash; GPIO16/17 PSRAM on WROVER; external flash that must execute code can only be on GPIO6-11.
- ESP32 I2S: data/BCLK/WS route anywhere; **MCLK only GPIO0, 1 or 3** (GPIO0 preferred).
- ESP32 I2C on GPIO0: fine with pull-up, but the flasher must still be able to pull it low.
- ESP32 GPIO12 reuse on 3.3 V flash modules: `espefuse set_flash_voltage 3.3V` (irreversible eFuse) ignores the strap; otherwise it must be low at reset.
- ESP32-S2: LCD, DVP camera and I2S share one I2S hardware block; not usable at the same time.
- ESP32-S3: GPIO47/48 are 1.8 V on 1.8 V VDD_SPI variants (R8V).
- ESP32-S3: reserve a 499 ohm series resistor on U0TXD to suppress 80 MHz harmonics.
- ESP32-S3 ADC noise: 100 nF at the pin and multisampling.
- ESP32-P4 GPIO25 is USB-Serial/JTAG D+ with a strong pull-up from power-on: firmware cannot prevent a high pulse. Use another non-strapping, non-USB pin with no default pull-up; a 10 kohm pull-down is too weak.
- ESP32-C6 GPIO6 (MTCK) powers up with pull-up; burning eFuse `DIS_PAD_JTAG` removes it (irreversible, kills pad JTAG).
- ESP32 light sleep: keep outputs with `gpio_hold_en()` (optionally `ESP_PD_DOMAIN_RTC_PERIPH` on).

## Flash and PSRAM wiring
Source: https://docs.espressif.com/projects/esp-faq/en/latest/hardware-related/hardware-design.html
Source: https://docs.espressif.com/projects/esp-faq/en/latest/hardware-related/production-test.html

- ESP32-C2, C3, C6: no external PSRAM support. ESP32-E22: external flash, no PSRAM.
- ESP32-S3R8: no second PSRAM (MSPI has only two CS lines, and GP-SPI RAM is not cache-mapped).
- ESP32-U4WDH: only Espressif ESP-PSRAM parts; all PSRAM pins except CS shared with flash; keep ground return short.
- Flash on SPI0/1 must be NOR; SD NAND goes on SPI2/3 or SDMMC.
- ESP32 modules support 80 MHz QIO.
- Runs in DIO/DOUT but crashes in QIO/QOUT -> flash lacks quad support, routing, or QE bit clear. Flash in DIO and select QIO in menuconfig; the second-stage bootloader sets QE.
- Erase time varies strongly by flash vendor.

## Clocks, RTC and backup battery
Source: https://docs.espressif.com/projects/esp-faq/en/latest/hardware-related/hardware-design.html
Source: https://docs.espressif.com/projects/esp-faq/en/latest/hardware-related/chip-comparison.html

- External 32.768 kHz crystal is optional, but BLE light sleep may not work correctly in some applications without it, and it cuts Wi-Fi/BLE keep-alive current by avoiding wide RX windows.
- ESP32, S2, S3, C3: cannot keep only the RTC domain powered from a backup battery; use an external RTC chip.
- ESP32-H2 and P4 have a `VBAT` pin (P4 2.3-3.6 V, H2 2.5-3.6 V), `CONFIG_ESP_VBAT_INIT_AUTO`, IDF example `lowpower/vbat`. Needs the 32.768 kHz crystal; switches over only in deep sleep; no automatic takeover if main power is lost unexpectedly. On H2 **modules** VBAT is tied to 3.3 V internally, so unavailable.
- Wi-Fi association problems on a custom board -> trim crystal load capacitors; series ~24 nH on XTAL_P.

## PCB, antenna, EMC and ESD
Source: https://docs.espressif.com/projects/esp-faq/en/latest/hardware-related/hardware-design.html
Source: https://docs.espressif.com/projects/esp-faq/en/latest/hardware-related/RF-related.html
Source: https://docs.espressif.com/projects/esp-faq/en/latest/hardware-related/process-and-ESD.html

- Four layers recommended, two tested; single layer not recommended for a chip design.
- Module placement: PCB antenna outside (or at the edge of) the base board, feed point at the edge; 15 mm around the antenna free of copper, traces, parts and metal enclosure.
- Put vias/copper on the module's 3x3 ground pad grid.
- EMC: solid ground, supply filtering, ESD part or bead at the antenna, 0 ohm series resistors on flash lines to lower drive/tune timing, shield can if other radios or strict EMC.
- 80 MHz harmonics (160/240/320 MHz) too high -> series resistor on TXD (~470 ohm).
- Second harmonic/spurs (ESP32) -> ~2.4 pF to ground in the RF match; series inductor on the PA supply (pins 3 and 4).
- 50 ohm RF on FPC and chip-down on FPC: not recommended.
- Reboot during ESD test -> EN trace too long.
- `-U` modules (IPEX/U.FL) need an adapter cable for SMA antennas. Connect the antenna before power-up; no manual power calibration is needed.

## RF testing and certification
Source: https://docs.espressif.com/projects/esp-faq/en/latest/hardware-related/RF-related.html

- Module FCC/CE data can be partly reused, but the end product still needs EMC testing. To reuse the module report, the external antenna's gain must not exceed the certified antenna's.
- External antenna targets: 50 ohm, end-product S11 <= -10 dB (if worse, measure efficiency).
- TX power: `esp_wifi_set_max_tx_power()` (units of 0.25 dBm) or `CONFIG_ESP_PHY_MAX_WIFI_TX_POWER` (default 20 dBm).
- `CONFIG_ESP_PHY_INIT_DATA_IN_PARTITION=y` -> add `phy_init, data, phy, , 0x1000` to the partition table and flash `phy_init_data.bin` there; forgetting it errors at run time. Otherwise PHY data is built into the app.
- RF Test Tool firmware disables temperature compensation, so power sags at ~80 C: send `txpwr_track_en 1 1 0` on the log UART. "TX tone" = single carrier. Certification APIs: IDF `examples/phy/cert_test`.
- Bad Wi-Fi signalling-test numbers after BLE provisioning -> Bluetooth still holds the RF front end -> fully deinit Bluetooth before testing.

## Sleep and power consumption
Source: https://docs.espressif.com/projects/esp-faq/en/latest/test-verification/power-consumption-verification.html

- Deep sleep reboots on wake by design; keep state in `RTC_DATA_ATTR`/NVS.
- Timer wake fires early (9000 s becomes ~1 h) -> 32-bit overflow -> `esp_sleep_enable_timer_wakeup(9000 * 1000000ULL)`.
- Light sleep current higher without a timer wake source (e.g. ~3 mA on S3 with GPIO wake only) -> flash is deliberately left powered. `esp_sleep_pd_config(ESP_PD_DOMAIN_VDDSDIO, ESP_PD_OPTION_OFF)` or `CONFIG_ESP_SLEEP_POWER_DOWN_FLASH` lowers it, but an immediate re-wake can then corrupt flash; see the IDF "Power-down of Flash" notes before shipping it.
- RF needs CPU >= 80 MHz when scaling frequency down.
- ESP32 deep sleep can wake from RTC GPIOs only.

## Development boards
Source: https://docs.espressif.com/projects/esp-faq/en/latest/hardware-related/development-board.html

- ESP32-S3-DevKitC-1 RGB LED: **v1.0 = GPIO48, v1.1 = GPIO38**.
- `invalid header: 0xffffffff` (ESP32 v3) or `flash read err, 1000` (v1) on a new module -> flash is blank; flash firmware.
- Feeding a board by header: 5V or 3V3 pin with GND, >= 500 mA (3V3 feeding does not power 5 V parts).
- LyraT will not enter download mode: hold Boot, press and release RST, keep Boot until download starts.
- ESP32-LyraT-Mini routes ES8311 DAC output into ES7243 ADC as the hardware AEC reference.
- ESP32-S3-BOX-3B has no sensor dock, so the demo shows no temperature/humidity.

## Flashing and production
Source: https://docs.espressif.com/projects/esp-faq/en/latest/hardware-related/production-test.html
Source: https://docs.espressif.com/projects/esp-faq/en/latest/hardware-related/chip-comparison.html

- Custom MAC lives in eFuse BLOCK3: `read_mac` still shows the factory MAC. Use `espefuse get_custom_mac` (write with `espefuse burn_custom_mac`, irreversible).
- Flash Download Tool fails on a large merged image (mostly 0xFF) after ~7 s timeout -> set `compress = False`, `no_compress = True` in its spi_download config.
- Single-core parts: `CONFIG_FREERTOS_UNICORE=y`.
- Chip revision: second character of the tracking line in the chip marking.
- Linux host using an ESP as radio: `esp-hosted` NG (802.11 interface), FG (802.3 interface); MCU hosts: ESP-Hosted-MCU.

## ESP8266 legacy
Source: https://docs.espressif.com/projects/esp-faq/en/latest/hardware-related/hardware-design.html

- Supply 2.7/3.0-3.6 V, >= 500 mA; not 5 V tolerant; reset by CHIP_EN low < 0.6 V for > 200 us.
- TOUT ADC range 0-1.0 V (higher up to 3.6 V does no damage but reads wrong). 26 MHz crystal, +/-10 ppm.
