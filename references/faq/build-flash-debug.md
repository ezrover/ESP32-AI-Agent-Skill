# Build, Flash and Debug FAQ

Gotchas for toolchain setup, building, flashing, boot failures and on-target debugging (distilled from ESP-FAQ, converted to ESP-IDF v5.5/v6.0 naming). esptool/espefuse commands use the v4 spelling shipped with ESP-IDF v5.5; esptool v5 spells them with hyphens.

## Contents

- Serial ports and USB detection
- Download mode and flashing failures
- Flashing tools and production programming
- Boot log and reset loop triage
- Power: brownout, programming supply, wake hang
- Runtime crashes seen while debugging
- Logging and console
- JTAG, core dump, task inspection
- Build and project configuration
- Install, component manager, Windows
- OTA and bootloader compatibility

## Serial ports and USB detection
Source: https://docs.espressif.com/projects/esp-faq/en/latest/development-environment/debugging.html

- Port names: Windows `COMx`; Linux `/dev/ttyUSB*` (UART bridge) or `/dev/ttyACM*` (native USB); macOS `/dev/cu.usbserial-*` or `/dev/cu.usbmodem*`.
- Not detected on Windows: check Device Manager, cable and driver, and security software. In a Linux VM, attach the USB device to the guest (VMware: "Show all USB input devices").
- Windows 7 and native USB-Serial/JTAG: the driver must be installed by hand.

## Download mode and flashing failures
Source: https://docs.espressif.com/projects/esp-faq/en/latest/development-environment/firmware-update.html

- ESP32 `boot:` value: normal SPI boot `0x13`, download `0x03` (3.3 V flash). On 1.8 V flash modules (WROVER, WROVER-B): `0x33` and `0x23`. Bit order: GPIO12, GPIO0, GPIO2, GPIO4, GPIO15, GPIO5.
- `invalid header: 0xffffffff` (`boot:0x37`) -> GPIO12 high at reset selects 1.8 V flash; pull it low. Other causes: incomplete flashing, damaged flash, bad power-on/off sequencing.
- `flash read err, 1000` with `RTCWDT_RTC_RESET` -> flash bus disturbed. Modules that expose the flash pins (WROVER-B) fail if external circuitry uses them (e.g. CMD tied to GND); WROVER-E does not expose them.
- `Invalid head of packet` or `Invalid chip id ... Bootloader for wrong chip?` -> image or IDF/esptool does not match the silicon (wrong target, or an IDF too old for the chip). Check with `esptool chip_id`, then `idf.py set-target`.
- `partition 0 invalid magic number` / `Failed to verify partition table` -> partition table flashed at an address different from `CONFIG_PARTITION_TABLE_OFFSET`. Take addresses from `build/flash_project_args`.
- ESP32-P4 rev v3.2 with IDF v5.5.3/v5.5.4: `Write timeout` after stub start, or `Guru Meditation Error detected` at baud change -> upgrade esptool (`pip install esptool==5.3.dev3`, or `4.12.dev2` on the v4 line). If `idf.py flash` then rejects the version, edit the `esptool` line in `~/.espressif/espidf.constraints.v5.5.txt` (under `IDF_TOOLS_PATH`).
- ESP32-P4 rev v1.3 with IDF v5.5.3: default minimum revision is v3.1, giving `bootloader.bin requires chip revision in range [v3.1 - v3.99]`. Set `CONFIG_ESP32P4_SELECTS_REV_LESS_V3=y` (such builds do not support v3.x). Prefer this over `--force`.

## Flashing tools and production programming
Source: https://docs.espressif.com/projects/esp-faq/en/latest/development-environment/firmware-update.html

- Host MCU flashing an ESP32: use `espressif/esp-serial-flasher` (C) or the esptool serial protocol.
- Baud above about 1152000 gives little gain; chip and host processing dominate.
- JTAG can also program flash (through OpenOCD). For mass production use Flash Download Tool (factory mode: multi-port, relative paths; developer mode: one port, absolute paths).
- The GUI tool has no scripting; script with `esptool` instead.
- ESP32-C3 over USB, repeated `8-download data fail` in Flash Download Tool -> full erase first; fixed in tool V3.9.4+.
- Repartitioning over serial is possible: flash a new `partition-table.bin` (and images at the new offsets).
- Arduino: enable verbose compile output to get the esptool command with bin files and offsets.

## Boot log and reset loop triage
Source: https://docs.espressif.com/projects/esp-faq/en/latest/development-environment/debugging.html

- ESP32 endless `RTCWDT` reset at boot with external 1.8 V flash -> flash needs more time after `VDD_SDIO` power-up than the chip gives (about 1 ms; some GD 1.8 V parts need 5 ms). The RTC watchdog reset cuts `VDD_SDIO`, so it loops. Fix: add capacitance on `VDD_SDIO`, or use faster flash (readable within 800 us).
- Ethernet example: `emac: Timed out waiting for PHY register 0x2` -> PHY not powered or held in reset. Set the PHY power/reset GPIO to match the schematic (`eth_phy_config_t.reset_gpio_num`; GPIO5 on Espressif's ESP32 Ethernet board).

## Power: brownout, programming supply, wake hang
Source: https://docs.espressif.com/projects/esp-faq/en/latest/development-environment/debugging.html

- `Brownout detector was triggered` -> supply dipped, even briefly. Fix supply/cable, add bulk capacitance, use a battery with more current capability, check power-on sequence. Lowering the threshold or disabling `CONFIG_ESP_BROWNOUT_DET` only hides it.
- Allow a 3.3 V rail that can deliver 500 mA peak (RF calibration at startup). Flashing several boards from an unpowered USB hub fails or stops midway; power the hub.
- Battery bounce or hot-unplug leaves the board unable to wake -> residual capacitor charge violates EN/VCC power-on timing. Add a reset supervisor.

## Runtime crashes seen while debugging
Source: https://docs.espressif.com/projects/esp-faq/en/latest/development-environment/debugging.html

- `Cache disabled but cache memory region accessed` -> an ISR ran during a flash operation and touched flash. Put the ISR and its callees in IRAM (`IRAM_ATTR`), constants in DRAM (`DRAM_ATTR`), and avoid `double` math in ISRs (soft-float helpers can live in flash).

## Logging and console
Source: https://docs.espressif.com/projects/esp-faq/en/latest/development-environment/debugging.html

- Silence ROM boot log (ESP32): GPIO15 low at reset.
- Second-stage bootloader: `CONFIG_BOOTLOADER_LOG_LEVEL_NONE`. App: `CONFIG_LOG_DEFAULT_LEVEL_NONE`. Release UART0 as console: `CONFIG_ESP_CONSOLE_NONE`.
- Per-module level at runtime: `esp_log_level_set("tag", ESP_LOG_DEBUG)` (levels above `CONFIG_LOG_MAXIMUM_LEVEL` are compiled out).

## JTAG, core dump, task inspection
Source: https://docs.espressif.com/projects/esp-faq/en/latest/development-environment/debugging.html

- ESP32 family has no boundary scan and no BSDL files.
- JTAG stops working after flash encryption or Secure Boot is enabled (see the system/security reference).
- ESP-WROVER-KIT: `openocd -f board/esp32-wrover-kit-3.3v.cfg`.
- Core dump from flash: `idf.py coredump-info` (or `coredump-debug`). Manual route: `esptool -p PORT read_flash <coredump_offset> <size> core.bin`, then `esp-coredump info_corefile -t raw -c core.bin app.elf`; offset comes from the partition table, and the ELF must match the running build.
- Identify flash: `esptool -p PORT flash_id`.
- Stack headroom: `uxTaskGetStackHighWaterMark()` (minimum free since start) or `vTaskList()`.

## Build and project configuration
Source: https://docs.espressif.com/projects/esp-faq/en/latest/development-environment/environment-setup.html

- Target resolution order: existing `build/` (CMakeCache) > `sdkconfig` > `IDF_TARGET` variable > `CONFIG_IDF_TARGET` in `sdkconfig.defaults` > `esp32`. Conflicting values are an error.
- Pin a project's target with `CONFIG_IDF_TARGET="esp32s2"` in `sdkconfig.defaults`. `idf.py set-target` is per project and only needed to change target.
- `protocol_examples_common.h` not found (IDF 5.x): in the project `CMakeLists.txt`, `set(EXTRA_COMPONENT_DIRS $ENV{IDF_PATH}/examples/common_components/protocol_examples_common)`.
- Version: `idf.py --version`; CMake `IDF_VERSION_MAJOR/MINOR/PATCH`; C `esp_get_idf_version()` or `esp_idf_version.h`.
- `-Werror=format` on `uint32_t` (`long unsigned int` since IDF 5.0) -> use `PRIu32` / `PRId32` from `<inttypes.h>`; avoid blanket `-Wno-format`.
- Per-component flags: `target_compile_options(${COMPONENT_LIB} PRIVATE ...)`; project-wide: `idf_build_set_property(COMPILE_OPTIONS ... APPEND)`.

## Install, component manager, Windows
Source: https://docs.espressif.com/projects/esp-faq/en/latest/development-environment/environment-setup.html

- `install.sh` fails with `KeyError: 'idfSelectedId'` -> delete `~/.espressif/idf-env.json`.
- Component errors `Invalid manifest format` / `unknown keys ... override_path` -> `pip install --upgrade idf-component-manager` (inside the IDF Python env).
- `Cannot establish a connection to the component registry` (e.g. from China) -> `idf_component_manager.yml` in `IDF_TOOLS_PATH` with `profiles: default: storage_url: ["https://components-file.espressif.cn"]`. Other mirrors: `IDF_GITHUB_ASSETS=dl.espressif.com/github_assets` for tools, a PyPI mirror via `pip config`.
- Windows installer exit code 1 or 2 -> network; use the offline installer.
- Windows Ninja `CreateProcess ... command line too long?` -> `idf.py -D CMAKE_NINJA_FORCE_RESPONSE_FILE=ON reconfigure`, then `idf.py build` (repeat after `fullclean`); shorter paths help less.
- Slow Windows builds -> exclude the IDF tree and `.espressif` from antivirus.
- ESP32-E22 is not an ESP-IDF target; no SDK or toolchain release is planned.

## OTA and bootloader compatibility
Source: https://docs.espressif.com/projects/esp-faq/en/latest/development-environment/firmware-update.html

- `esp_ota_write()` disables the cache during flash writes: non-IRAM interrupts and timing-sensitive SPI work stall. Quiesce them during OTA.
- OTA keeps the installed bootloader. Verify new app versions against the oldest bootloader in the field.
- IDF 5.x app on a pre-v3.1 bootloader: `CONFIG_APP_COMPATIBLE_PRE_V3_1_BOOTLOADERS`.
- ESP32-C6/H2 with a v5.2-era bootloader can reset right after jumping to an IDF v6.0.1 app (locked memory-protection config): read advisory AR2026-007 before shipping that OTA: https://documentation.espressif.com/AR2026-007_Bug_Advisory_Concerning_Bootloader_Forward_Compatibility_Issue_Affecting_OTA_Updates_on_ESP32-C6_ESP32-H2_EN.html
- Resumable HTTPS OTA is supported by `esp_https_ota` (OTA resumption).
- ROM log can be disabled from an OTA app with `CONFIG_BOOT_ROM_LOG_ALWAYS_OFF` (ESP32-C3 and similar); it burns an eFuse and is irreversible.
