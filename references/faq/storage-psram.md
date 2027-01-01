# ESP-FAQ: Storage and PSRAM

PSRAM boot errors, SPI flash sizing, NVS, FATFS, SPIFFS/LittleFS, SD/eMMC and memory-placement gotchas, distilled from espressif/esp-faq (2026-12-28) and adjusted to ESP-IDF v5.5/v6.0.

## Contents
- [PSRAM boot and configuration errors](#psram-boot-and-configuration-errors)
- [PSRAM memory use](#psram-memory-use)
- [SPI flash](#spi-flash)
- [NVS](#nvs)
- [FATFS](#fatfs)
- [SPIFFS and LittleFS](#spiffs-and-littlefs)
- [SD, SDSPI and eMMC](#sd-sdspi-and-emmc)
- [Memory, partitions, RTC variables](#memory-partitions-rtc-variables)

## PSRAM boot and configuration errors
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/storage/psram.html

PSRAM options are under Component config > ESP PSRAM (`CONFIG_SPIRAM`).

- `psram: PSRAM ID read error: 0xffffffff` + `SPI RAM enabled but initialization failed` (e.g. WROOM-32E) -> PSRAM enabled but the module has none -> disable `CONFIG_SPIRAM`.
- `psram ID read error: 0x00ffff` + `Failed to init external RAM!` on ESP32-S3R8/R8V (8 MB octal) -> mode is Quad -> `CONFIG_SPIRAM_MODE_OCT=y`.
- `Virtual address not enough for PSRAM!` on ESP32-S3R2 (2 MB quad) -> mode is Octal -> `CONFIG_SPIRAM_MODE_QUAD=y`.
- Swapped in a different PSRAM chip and it is not detected (ESP32) -> change "Type of SPI RAM chip in use"; unsupported parts need a driver added by hand.
- ESP32-PICO-V3-02 seems limited to 40 MHz -> set flash SPI speed to 80 MHz too; 80 MHz flash + 80 MHz PSRAM is the usual pairing.
- ESP32 supports 16 MB flash together with 8 MB PSRAM.
- ESP32-C6 has no external PSRAM support; ESP32-C61 does.

## PSRAM memory use
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/storage/psram.html

- Size at runtime: `esp_psram_get_size()` (`esp_psram.h`); also printed in the boot log.
- 8 MB fitted but only 4 MB usable (ESP32) -> data address window for external RAM is 4 MB -> the rest only via the himem API (IDF `system/himem` example).
- `BLE_INIT: Malloc failed` with PSRAM on (seen on S3 N4R2 with BLE 5.0) -> internal RAM exhausted: allocations below `CONFIG_SPIRAM_MALLOC_ALWAYSINTERNAL` go internal -> lower that threshold, or use `CONFIG_SPIRAM_USE_CAPS_ALLOC` so only explicit `MALLOC_CAP_SPIRAM` calls use PSRAM.
- `assert failed: xTaskCreateStaticPinnedToCore ... (xPortcheckValidStackMem(puxStackBuffer))` from `xTaskCreateWithCaps()` with a PSRAM stack -> enable `CONFIG_SPIRAM`, SPI RAM access method "allocatable using malloc()" and "Allow external memory as an argument to xTaskCreateStatic".
- A task whose stack is in PSRAM must not run code that disables the cache (flash/NVS writes) unless code executes from PSRAM.

## SPI flash
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/storage/spi-flash.html

- `Detected size(8192K) smaller than the size in the binary image header(16384K)` -> `CONFIG_ESPTOOLPY_FLASHSIZE_*` larger than the chip -> set the real size.
- ESP32 limits: 16 MB external flash; mapped instructions up to 11 MB + 248 KB (cache performance may drop above 3 MB + 248 KB); mapped rodata up to 4 MB.
- `qio_mode: Failed to set QIE bit, not enabling QIO mode` on an octal-flash module (e.g. WROOM-2 N32R8V) -> enable `CONFIG_ESPTOOLPY_OCT_FLASH` (OPI flash mode) and octal PSRAM mode.
- Quad flash above 16 MB (e.g. S3R8 + GD25Q256): OTA fails with `esp_image: Checksum failed` / `New image failed verification`, or an app beyond 0x1000000 fails `Segment 0 ... invalid: overlaps bootloader stack` -> no 32-bit addressing -> `CONFIG_IDF_EXPERIMENTAL_FEATURES` + `CONFIG_BOOTLOADER_CACHE_32BIT_ADDR_QUAD_FLASH` (IDF >= v5.3.4; experimental, not stable on every flash part). Octal modules have the equivalent on by default.
- C3 with XMC-D flash and flash suspend: OTA fails with `only xmc is supported` -> fixed in IDF v5.3.3.
- Erase time differs between modules and batches (different flash parts); do not hard-code timeouts from one board.
- Flash writes occupy the CPU and disable cache; keep them out of latency-critical paths.

## NVS
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/storage/nvs.html

- Endurance: page = one 4 KB sector = 126 entries of 32 bytes; ~100k erase cycles. A 4-byte value written every minute for 10 years costs about 42k erases on a single page, and NVS spreads them across its pages.
- For heavier data, size by: sectors >= (writes x bytes / 4096) / 100000, plus margin (10 M writes of 1 KB -> 25 sectors minimum; allow ~150 KB).
- NVS has its own wear levelling and is power-loss safe.
- open/get/set/commit/close are thread-safe; init and deinit are not.
- NVS writes disable the cache: ISRs running then must be entirely in IRAM and touch no flash.
- Wi-Fi credentials persist in NVS by default; `esp_wifi_set_storage(WIFI_STORAGE_RAM)` keeps them volatile (`WIFI_STORAGE_FLASH` is the default).
- User data that survives OTA and stays rewritable: a separate NVS partition; pre-load at manufacture with the NVS partition generator / mass-manufacturing utility.

## FATFS
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/storage/fatfs.html

- Corruption after power loss -> FAT has no transactions -> keep two mirrored partitions at application level, or use LittleFS.
- `vfs_fat_spiflash: f_mkfs failed (14)` / `Failed to mount FATFS (ESP_FAIL)` on a small partition -> FAT needs 128 sectors plus 4 for wear levelling: at 4096-byte sectors the partition must be >= 528 KB.
- Prebuilt image: use IDF's `fatfs_create_spiflash_image(<partition> <dir> FLASH_IN_PROJECT)` in CMake. The image size and wear-levelling sector size must match the partition and `CONFIG_WL_SECTOR_SIZE`, or mounting fails.
- Long filenames fail to open -> FATFS Long filename support = heap or stack buffer (`CONFIG_FATFS_LFN_HEAP`/`_STACK`), length `CONFIG_FATFS_MAX_LFN`.
- CJK or other non-Latin names garbled/not found -> `CONFIG_FATFS_API_ENCODING_UTF_8` plus the matching OEM code page; `CONFIG_FATFS_CODEPAGE_DYNAMIC` covers all pages at ~500 KB extra binary.
- exFAT is off: requires editing `FF_FS_EXFAT` to 1 in `components/fatfs/src/ffconf.h`. SDXC cards (> 32 GB) ship as exFAT.

## SPIFFS and LittleFS
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/storage/spiffs.html (LittleFS: `.../storage/other-storages.html`)

- Ship certs/files as an image: `spiffsgen.py` or `spiffs_create_partition_image()`. SPIFFS is not covered by flash encryption, so do not put private keys there in production; use encrypted NVS.
- SPIFFS mounts on external SPI flash. Do not let several tasks write the same partition concurrently.
- LittleFS: managed component `joltwallet/littlefs`; host images with `mklittlefs`.

## SD, SDSPI and eMMC
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/storage/sd-sdio-mmc.html

- SD/eMMC protocol limit is 2 TB (both SDMMC and SDSPI); the filesystem usually limits first.
- ESP32 with eMMC: of the fast modes only DDR52, at 40 MHz (no HS200/HS400/SDR52).
- SDSPI is 1-bit SPI only (no quad), 40 MHz max, including C5/C6. Faster: IO_MUX pins, short traces, DMA, larger buffers, SPI ISR in IRAM.

## Memory, partitions, RTC variables
Source: https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/storage/other-storages.html

- Static usage: `idf.py size-components`. Runtime: `esp_get_free_heap_size()`, `heap_caps_get_info()`.
- Partition table is 0xC00 bytes: at most 95 entries.
- `RTC_NOINIT_ATTR uint32_t counter = 0;` prints garbage (e.g. 1368610594) -> `.rtc_noinit` is never initialized, the initializer is ignored -> assign in code, guarded by `esp_reset_reason()` (power-on) or a magic value so retained data is not wiped on every reset.
