# System and Security FAQ

Gotchas for watchdogs, memory, clocks, sleep, reset, OTA, NVS, Secure Boot, flash encryption and eFuse (distilled from ESP-FAQ; ESP-IDF v5.5/v6.0 names). esptool/espefuse commands use the v4 spelling shipped with ESP-IDF v5.5; esptool v5 spells them with hyphens.

## Contents

- Watchdogs and resets
- Crashes and stack
- Memory, IRAM, PSRAM
- CPU, cores, clocks, flash
- ESP32 silicon errata workarounds
- Sleep and wake
- Time and timers
- Console, MAC, chip identity
- OTA and partitions
- NVS and data storage
- Build output
- Secure Boot
- Flash encryption
- NVS encryption
- eFuse, download mode, JTAG

## Watchdogs and resets
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/system.html

- Disable: task WDT `CONFIG_ESP_TASK_WDT_INIT=n`, interrupt WDT `CONFIG_ESP_INT_WDT=n`.
- Task WDT monitoring is per task: each task subscribes itself (`esp_task_wdt_add`) and resets its own entry.
- `SW_CPU_RESET` -> software reset: `esp_restart()` or a panic. Read the log above it before blaming hardware.
- Reset right after a new app starts, with an old or new bootloader mismatch -> bootloader WDT left running; `CONFIG_BOOTLOADER_WDT_ENABLE` controls it.
- RTC timer keeps counting across every reset and sleep mode except power-on reset.
- Crystal glitch reset (on by default) can be turned off only from the bootloader: `REG_CLR_BIT(RTC_CNTL_ANA_CONF_REG, RTC_CNTL_GLITCH_RST_EN)` (chips that have that register).

## Crashes and stack
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/system.html

- `Stack canary watchpoint triggered (<task>)` or `stack overflow in task <name>` -> enlarge that task's stack.
- `stack overflow in task sys_evt` -> raise `CONFIG_ESP_SYSTEM_EVENT_TASK_STACK_SIZE`, but better hand work from the event handler to your own task so later events are not delayed.
- `uxTaskGetStackHighWaterMark()` gives the minimum free stack. `vTaskList()` needs `CONFIG_FREERTOS_USE_TRACE_FACILITY` and `CONFIG_FREERTOS_USE_STATS_FORMATTING_FUNCTIONS`; `vTaskGetRunTimeStats()` needs `CONFIG_FREERTOS_GENERATE_RUN_TIME_STATS`.
- UART0 logs can be redirected (e.g. to a file) with `esp_log_set_vprintf()`.

## Memory, IRAM, PSRAM
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/system.html

- ESP32 shows about 300 KB free heap of 520 KB SRAM after startup; that is normal.
- Free IRAM: `CONFIG_LWIP_IRAM_OPTIMIZATION=n`, `CONFIG_ESP_WIFI_IRAM_OPT=n`, `CONFIG_ESP_WIFI_RX_IRAM_OPT=n`, `CONFIG_COMPILER_OPTIMIZATION_SIZE=y` (costs throughput).
- ESP32 with 8 MB PSRAM: only 4 MB is cache-mapped; reach the rest through the `himem` API.
- PSRAM contents survive modem sleep and light sleep; deep sleep loses them.
- ESP32 boot loop with `CONFIG_PM_TRACE` plus `CONFIG_SPIRAM_ALLOW_BSS_SEG_EXTERNAL_MEMORY` -> PM trace drives GPIO16/17, which PSRAM uses. Do not combine.
- ESP32-C5/C61 using flash and PSRAM at mismatched bus clocks can crash randomly; follow advisory AR2026-002: https://documentation.espressif.com/AR2026-002_Bug_Advisory_for_System_Stability_Issues_When_Using_PSRAM_on_ESP32-C5_and_ESP32-C61_EN.html
- No dynamic library loading; static linking only.
- ESP32-P4: HP cores have an FPU, the LP core does not.

## CPU, cores, clocks, flash
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/system.html

- Single-core ESP32 parts (SOLO-1): `CONFIG_FREERTOS_UNICORE=y`.
- OTA cannot move an ESP32 from a unicore bootloader to a dual-core app (second core's cache MMU is never set up; instruction fetch fault). ESP32-S3 and P4 can, since their cores share a cache.
- Flash clock/mode: `CONFIG_ESPTOOLPY_FLASHFREQ_*`, `CONFIG_ESPTOOLPY_FLASHMODE_*`; PSRAM clock: `CONFIG_SPIRAM_SPEED_*`. 80 MHz flash is qualified on Espressif modules.
- Flash auto-suspend with XMC-D flash on ESP32-C2/C3 (log claims suspend enabled but flash is unsupported): upgrade IDF (v5.1.7+, v5.2.6+, v5.3.3+ or v5.4+); v5.5 detects XMC-D itself. Leave `CONFIG_SPI_FLASH_FORCE_ENABLE_XMC_C_SUSPEND` off on new designs: it forces suspend on XMC-C parts, which IDF rates high-risk.
- ESP-IDF version versus chip revision support: https://github.com/espressif/esp-idf/blob/master/COMPATIBILITY.md

## ESP32 silicon errata workarounds
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/system.html

- Rev v0 only: direct 240 MHz <-> 80/160 MHz switching can freeze the CPU (go through 40 MHz). External RAM read/write sequences can corrupt data.
- PSRAM cache errata on early revisions: enable `CONFIG_SPIRAM_CACHE_WORKAROUND` rather than hand-inserting `memw`/`nop`.
- RTC-capable pads take pull-up/down from the RTC IO registers; the GPIO driver handles this, direct register code must too.
- Other errata (v3.0 live-lock, restricted peripheral address ranges): ESP32 SoC errata sections 3.15 and 3.16.

## Sleep and wake
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/system.html

- Long timer wake overflows 32-bit math: use `esp_sleep_enable_timer_wakeup(sec * 1000000ULL)`.
- ESP32-C3 deep-sleep GPIO wake: only GPIO0-GPIO5.
- UART wake from light sleep loses the first characters; have the sender wake, wait about 50 ms, then send. Not for critical links.
- Code in RTC fast memory (wake stub) runs immediately after deep-sleep wake, before flash is ready.
- Brownout level is selectable from 2.43 V to 2.80 V on ESP32 (`CONFIG_ESP_BROWNOUT_DET_LVL_SEL_*`).

## Time and timers
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/system.html

- `esp_timer` is a 64-bit microsecond hardware timer shared with system components: callbacks must not delay or block, or Wi-Fi/Bluetooth misbehave. Use FreeRTOS software timers when precision is not needed.
- `time_t` is 64-bit from IDF v5.0. Set wall-clock time with `settimeofday()`.
- ESP32 internal 150 kHz RC slow clock is about +/-5%.

## Console, MAC, chip identity
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/system.html

- Move log UART pins: `CONFIG_ESP_CONSOLE_UART_CUSTOM=y`, `CONFIG_ESP_CONSOLE_UART_TX_GPIO`, `CONFIG_ESP_CONSOLE_UART_RX_GPIO`.
- No separate chip ID; use the factory base MAC.
- The factory MAC cannot be changed. A custom MAC goes in eFuse BLOCK3 or in a dedicated NVS partition (not the default `nvs`), then apply it with `esp_base_mac_addr_set()` before network init.

## OTA and partitions
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/system.html

- App partition offsets must be 0x10000-aligned. The `factory` app may be removed and `ota_0` placed at 0x10000.
- OTA hangs after the uplink drops and returns -> set `timeout_ms` (10-30 s) and `keep_alive_enable` in `esp_http_client_config_t`; custom OTA code needs `select()` timeouts or TCP keepalive.
- `mbedtls_ssl_setup returned -0x7f00` -> TLS allocation failed. Free heap or shrink mbedTLS buffers (`CONFIG_MBEDTLS_DYNAMIC_BUFFER`, `CONFIG_MBEDTLS_SSL_IN_CONTENT_LEN`); keep TLS.
- `ESP_ERR_OTA_VALIDATE_FAILED` at `esp_ota_end()` -> corrupted or wrong image; `esptool read_flash` the slot and binary-compare with the built file.
- `ota_state` reads `ESP_OTA_IMG_UNDEFINED` (-1) -> enable `CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE`.
- Spaces in an OTA URL must be encoded (`%20`).
- Bootloader update over the air: see the `partitions_ota` example; power loss during it bricks the unit.
- Smaller updates: `bootloader_support_plus` (compressed, decompressed by the bootloader), `esp_delta_ota` (differential, saves traffic but not flash). `esp-bootloader-plus` is unmaintained (C2/C3 only).
- `Not digestSign key in json doc of OTA` only means signed OTA is off; harmless for unsigned OTA.

## NVS and data storage
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/system.html

- NVS keys are at most 15 characters.
- NVS RAM use grows with partition size; do not oversize it.
- cJSON stores numbers as `double`: 64-bit integers lose precision (send as strings).
- Avoid flash erase/write on a nearly flat battery (corruption risk).

## Build output
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/system.html

- Binaries that differ only by path or build time: `CONFIG_APP_REPRODUCIBLE_BUILD=y`.
- `sdkconfig.defaults` only seeds a missing `sdkconfig`; an existing `sdkconfig` wins. `sdkconfig.old` is the automatic backup of the previous one.

## Secure Boot
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/security.html

- V1 is for ESP32 below rev v3.0 only; use V2 (same key and signature format for bootloader and app) on ESP32 v3.0+, S2, S3, C3 and later.
- Build fails on missing `secure_boot_signing_key.pem` -> generate the signing key first (`espsecure generate_signing_key`).
- `csum err`, `Checksum failure` or boot loop right after enabling -> the bigger bootloader overlaps the partition table. Raise `CONFIG_PARTITION_TABLE_OFFSET` (e.g. 0xF000).
- `idf.py flash` does not write the bootloader afterwards: `idf.py bootloader`, then `idf.py -p PORT bootloader-flash`, or from IDF v5.2 `CONFIG_SECURE_BOOT_FLASH_BOOTLOADER_DEFAULT`.
- V2 devices can be reflashed while ROM download mode is still enabled. With esptool: `--no-stub ... write_flash --force`; with Flash Download Tool set `flash_force_write_enable = True` (`security.conf`) and `no_stub = True` (`spi_download.conf`). `--force` skips the protection against writing an image that will not boot.
- OTA images must be signed.
- The public key travels in the image signature block and its digest is burned to eFuse at first enable.
- Key revocation: ship an app signed with two keys, then call `esp_ota_revoke_secure_boot_public_key()`; with rollback, call it only after `esp_ota_mark_app_valid_cancel_rollback()` returns `ESP_OK`.
- Enabling Secure Boot by OTA needs a bootloader rewrite (`CONFIG_SPI_FLASH_DANGEROUS_WRITE_ALLOWED`, enough room before the partition table, staged signed updates). Not recommended: power or network loss bricks the device until serial reflash.
- Signature checking without hardware Secure Boot: "signed app verification" option.
- Arduino: only possible with Arduino as an ESP-IDF component.
- ESP32-E22 supports Secure Boot only with external flash.

## Flash encryption
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/security.html

- Enable: `CONFIG_SECURE_FLASH_ENC_ENABLED` (Security features menu). Read the docs first: eFuse burns are irreversible.
- Release mode: neither flash encryption nor Secure Boot can be turned off. Development mode: encryption can be disabled a limited number of times; Secure Boot never.
- `flash read error` / boot failure after reflashing -> plaintext written to an encrypted device. In development mode use `idf.py encrypted-flash`, or write images pre-encrypted with the device's key.
- Flash Download Tool on an encrypted ESP32/S2 needs `flash_force_write_enable = True` and `no_stub = True`.
- `Failed to enter Flash download mode` -> check the flash command, then `espefuse -p PORT summary` to see whether download mode is disabled.
- `image at 0x... has invalid magic byte` on first encrypted boot -> an app slot is empty; harmless, or flash an app into every slot.
- App built with encryption, delivered by OTA to a non-encrypted device: disable `CONFIG_SECURE_FLASH_CHECK_ENC_EN_IN_APP`. OTA images for encrypted devices keep encryption enabled in the build.
- `esp_partition_mmap()` always decrypts; read plaintext (unencrypted partitions) with `esp_partition_read()` / `esp_flash_read()`.
- FATFS works with flash encryption; SPIFFS does not.
- PSRAM slower with encryption on: reserve an unencrypted PSRAM region for buffers (chips that support it, e.g. P4).
- Several `XTS_AES_128_KEY` eFuse keys: the lowest key block ID is used.
- `CONFIG_EFUSE_VIRTUAL` only exercises eFuse logic; data is not actually encrypted.
- ESP32-S3 with flash encryption or Secure Boot: USB-JTAG debugging and `idf.py dfu-flash` are disabled; USB host/device and `idf.py flash` over USB still work.

## NVS encryption
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/security.html

- Flash-encryption scheme: requires flash encryption; keys live in an `nvs_keys` partition. HMAC scheme: no flash encryption needed; key in eFuse; use when only NVS needs protection.
- `ESP_ERR_NVS_CORRUPT_KEY_PART` (0x1117) at first boot -> `nvs_keys` partition not blank. `idf.py erase-flash` before flashing the first time (destroys all flash data).
- The device does not encrypt a pre-flashed NVS image; generate it encrypted with the NVS partition generator. `nvs_set_*` / `nvs_get_*` encrypt and decrypt transparently.

## eFuse, download mode, JTAG
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/security.html

- GPIO0 low but log says `download mode is disable` -> `UART_DOWNLOAD_DIS` burned, permanently disabling ROM download mode (`CONFIG_SECURE_DISABLE_ROM_DL_MODE`, or release mode on chips without Secure Download Mode; chips that have it default to Secure Download Mode instead). Permanent.
- Security state: `esptool --no-stub get_security_info` (v5: `get-security-info`), works in Secure UART Download mode but cannot dump eFuses; nothing works once download mode is permanently disabled.
- GDB session keeps resetting after enabling encryption or Secure Boot -> JTAG is disabled by default in that case; check with `espefuse summary`.
- A read-protected eFuse block reads as all zeros from software.
- ESP32-C3 BLOCK3 is `USR_DATA`: write it with `espefuse burn_block_data`, not `burn_key` (key blocks only).
- Pre-provisioning is possible: generate keys with `espsecure`, burn with `espefuse`, or let Flash Download Tool burn them.
- Custom data crypto: use PSA Crypto / mbedTLS APIs (IDF v6.0: PSA).
