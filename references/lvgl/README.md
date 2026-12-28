# LVGL Reference Index

## Contents

- [Directory Structure](#directory-structure)
- [Version Selection Guide](#version-selection-guide)
- [Version Timeline](#version-timeline)
- [Migration Guides](#migration-guides)
- [ESP32 Compatibility Summary](#esp32-compatibility-summary)
- [Version Folder Contents](#version-folder-contents)
- [Key Differences Between Major Versions (Summary)](#key-differences-between-major-versions-summary)
- [External Resources](#external-resources)

> Top-level index for all LVGL version references, migration guides, and ESP32 compatibility notes.
> Structured for AI agent consumption during ESP32 GUI development tasks.

---

## Directory Structure

```
references/lvgl/
├── README.md                          # This file - top-level index
├── migration/
│   ├── v8-to-v9.md                    # Definitive v8 -> v9 migration guide
│   └── version-matrix.md             # Feature/widget/API matrix across versions
├── v8.2/ … v9.6/                      # Per-version README.md + api-reference.md
│                                      # (extra files listed under Version Folder Contents)
```

---

## Version Selection Guide

### Quick Decision Tree

```
Starting a new ESP32 GUI project?
├── ESP32-S3, ESP32-P4, or ESP32-S31 (with PSRAM)?
│   └── Use v9.6 (latest stable & final v9 release — 18–25% faster SW renderer, Kconfig SoT)
├── ESP32 original / S2 / C5 / C61 with PSRAM?
│   └── Use v9.6 (PSRAM covers v9 draw/heap budgets)
├── ESP32-C3/C6/H2/H4 (no PSRAM)?
│   └── Use v8.4 (lower memory footprint) or v9.6 with small partial buffers
├── Need maximum community examples/tutorials?
│   └── Start with v8.3 (most content available)
└── Need GPU/PPA acceleration or vector graphics?
    └── Use v9.6 (draw pipeline, ESP32-P4 PPA, ThorVG)

Migrating an existing project?
├── Currently on v7?
│   └── Migrate directly to v9.6 (skip v8)
├── Currently on v8 and working fine?
│   ├── Need v9 features? → Migrate to v9.6
│   └── No new needs? → Stay on v8.4
└── Currently on v9.0-v9.5?
    └── Upgrade to v9.6 (backward compatible within v9; note public headers & Kconfig updates)
```

---

## Version Timeline

```
2020    2021        2022        2023        2024              2025              2026
 |       |           |           |           |                 |                 |
 v7.0   v8.0       v8.3        v8.3.9      v9.0  v9.1  v9.2   v9.3   v9.4       v9.5   v9.6 / v9.6.1
 May    Jun         Jul         Aug         Jan   Mar   Aug    Jun    Oct        Feb    Sep  / Dec
        |                                   |
        v7.9                                v8.4
        Jan                                 Mar
```

### Major Version Eras

| Era | Versions | Period | Key Characteristics |
|-----|----------|--------|---------------------|
| v7 era | 7.0 - 7.9 | May 2020 - Jan 2021 | Legacy style system, basic layout |
| v8 era | 8.0 - 8.4 | Jun 2021 - Mar 2024 | Flexbox/grid, CSS-like styles, mature ecosystem |
| v9 era | 9.0 - 9.6 | Jan 2024 - Dec 2026 | New driver API, draw pipeline, observer, Kconfig SoT, 18–25% faster SW renderer (v9.6 final v9 minor) |

---

## Migration Guides

| Migration Path | Document | Effort Level |
|---------------|----------|-------------|
| v8.x to v9.x | [migration/v8-to-v9.md](migration/v8-to-v9.md) | High |
| Version comparison | [migration/version-matrix.md](migration/version-matrix.md) | Reference |

### Migration Effort Summary

| From | To | Breaking Changes | Compatibility Layer | Estimated Effort |
|------|-----|-----------------|--------------------|-----------------| 
| v8.3 | v8.4 | None | N/A | Trivial (recompile) |
| v8.x | v9.0+ | Major | `lv_api_map_v8.h` (partial) | 2-5 days typical |
| v9.x | v9.y | Minor (v9.6 removes `LV_CONF_MINIMAL` and deprecates private `src/` includes; `lv_obj_find_by_id` deprecated since v9.3) | N/A | Low (check Kconfig & public headers) |
| v7.x | v9.x | Extreme | `lv_api_map_v7.h` + `v8.h` | 5-10 days typical |

---

## ESP32 Compatibility Summary

### Recommended LVGL Version by ESP32 Chip

| ESP32 Chip | PSRAM | Recommended LVGL | Rationale |
|-----------|-------|------------------|-----------|
| ESP32 (original) | None | v8.4 | RAM too limited for v9 |
| ESP32 (original) | 4MB+ | v9.6 | PSRAM compensates for v9 RAM usage |
| ESP32-S2 | None | v8.4 | 320KB RAM, too tight for v9 |
| ESP32-S2 | 2MB+ | v9.6 | Viable with PSRAM |
| ESP32-S3 | 2-8MB | v9.6 | Ideal target for v9 (word-by-word SW blend boost) |
| ESP32-C3 | None | v8.4 | No PSRAM, 400KB RAM |
| ESP32-C5 | 4-8MB | v9.6 | 240 MHz + external PSRAM handles v9.6 cleanly |
| ESP32-C5 | None | v8.4 | 384KB RAM without PSRAM |
| ESP32-C6 | None | v8.4 or v9.6 | 512KB RAM, monitor usage with small partial buffers |
| ESP32-C61 | SiP PSRAM | v9.6 | In-package PSRAM supports v9.6 |
| ESP32-H2 / H4 | None | v8.4 | Low-power BLE/802.15.4 chips |
| ESP32-P4 | 16-32MB | v9.6 | Best ESP32 for GUI workloads (MIPI-DSI + PPA) |
| ESP32-S31 | DDR PSRAM | v9.6 | Dual-core 320 MHz + PPA + 24-bit RGB LCD |

### ESP-IDF Version Compatibility

| LVGL | ESP-IDF 4.4 | ESP-IDF 5.1–5.4 | ESP-IDF 5.5 LTS | ESP-IDF 6.0 |
|------|:-----------:|:---------------:|:---------------:|:-----------:|
| v8.3/v8.4 | Yes | Yes | Yes | Partial (check legacy driver deps) |
| v9.0-v9.2 | Yes | Yes | Yes | Upgrade to v9.6 |
| v9.3-v9.5 | No | Yes | Yes | Yes |
| v9.6 | No | Yes | **Recommended** | **Recommended** (native Kconfig SoT) |

### Integration Methods for ESP32

1. **ESP Component Registry** (recommended for ESP-IDF): Add `lvgl/lvgl: "^9.6.0"` to `idf_component.yml`
2. **esp_lvgl_port (^2.9.3)**: Official ESP-IDF LVGL port with FreeRTOS locking, driver integration, and ESP32-P4 PPA rotation (supports v8 and v9)
3. **PlatformIO (`pioarduino`)**: Add `lvgl/lvgl@^9.6.0` to `platformio.ini` `lib_deps` with `pioarduino/platform-espressif32`
4. **Arduino Library Manager**: Search "lvgl" in Library Manager
5. **Git submodule**: Manual integration into project

---

## Version Folder Contents

Each version folder holds a `README.md` (version overview, `lv_conf.h` notes, ESP32 guidance) and an `api-reference.md`. Load the folder for the version the project targets.

| Folder | Files |
|--------|-------|
| `v8.2/` | [README.md](v8.2/README.md), [api-reference.md](v8.2/api-reference.md) |
| `v8.3/` | [README.md](v8.3/README.md), [api-reference.md](v8.3/api-reference.md), [widgets.md](v8.3/widgets.md) |
| `v8.4/` | [README.md](v8.4/README.md), [api-reference.md](v8.4/api-reference.md) |
| `v9.0/` | [README.md](v9.0/README.md), [api-reference.md](v9.0/api-reference.md), [migration-from-v8.md](v9.0/migration-from-v8.md) |
| `v9.1/` | [README.md](v9.1/README.md), [api-reference.md](v9.1/api-reference.md) |
| `v9.2/` | [README.md](v9.2/README.md), [api-reference.md](v9.2/api-reference.md) |
| `v9.3/` | [README.md](v9.3/README.md), [api-reference.md](v9.3/api-reference.md) |
| `v9.4/` | [README.md](v9.4/README.md), [api-reference.md](v9.4/api-reference.md) |
| `v9.5/` | [README.md](v9.5/README.md), [api-reference.md](v9.5/api-reference.md), [widgets.md](v9.5/widgets.md), [esp32-integration.md](v9.5/esp32-integration.md) |
| `v9.6/` | [README.md](v9.6/README.md), [api-reference.md](v9.6/api-reference.md), [esp32-integration.md](v9.6/esp32-integration.md) |

---

## Key Differences Between Major Versions (Summary)

### v8 Highlights

- Flexbox and grid layout support
- CSS-like cascading style system with local styles per widget
- `lv_disp_drv_t` / `lv_indev_drv_t` struct-based driver model
- `lv_meter` widget for gauge displays
- `lv_msg` messaging system
- `lv_coord_t` coordinate type
- Buffer sizes in pixels
- Abbreviated API names (`btn`, `img`, `disp`, `scr`)

### v9 Highlights

- New display/indev API: opaque types with setter functions
- Draw pipeline architecture (task-based, GPU-extensible)
- Parallel rendering support
- Observer pattern replacing `lv_msg`
- Built-in drivers (SDL, Linux FB, TFT_eSPI, ST7789, ILI9341)
- `lv_scale` widget (replaces `lv_meter` ticks)
- ThorVG vector graphics on Canvas
- Full-word API names (`button`, `image`, `display`, `screen`)
- `lv_color_t` always RGB888 internally
- Buffer sizes in bytes
- Kconfig full support
- Built-in OS abstraction (pthread, FreeRTOS)
- Runtime color format adjustment
- `lv_coord_t` removed (use `int32_t`)

---

## External Resources

| Resource | URL | Description |
|----------|-----|-------------|
| LVGL Official Docs (v9.6 stable) | https://docs.lvgl.io/9.6/ | Latest v9.6 stable release docs |
| LVGL Official Docs (master) | https://docs.lvgl.io/master/ | Next-gen development docs |
| LVGL v8.3 Docs | https://docs.lvgl.io/8.3/ | Last major v8 docs |
| LVGL GitHub | https://github.com/lvgl/lvgl | Source code and releases |
| LVGL Forum | https://forum.lvgl.io/ | Community support |
| ESP Component Registry | https://components.espressif.com/components/lvgl/lvgl | ESP-IDF integration |
| lv_api_map_v8.h | https://github.com/lvgl/lvgl/blob/master/src/lv_api_map_v8.h | v8 compatibility macros |
| ESP32 LVGL Tips | https://docs.lvgl.io/master/integration/chip_vendors/espressif/tips_and_tricks.html | ESP32-specific optimization |
