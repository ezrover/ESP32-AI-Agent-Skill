# LVGL v9.6 Reference Guide

## Contents

- [Release Timeline](#release-timeline)
- [New Features & Highlights Since v9.5](#new-features--highlights-since-v95)
- [Configuration System Overhaul (Kconfig)](#configuration-system-overhaul-kconfig)
- [Header Organization & API Safety](#header-organization--api-safety)
- [Performance & Hardware Acceleration](#performance--hardware-acceleration)
- [Breaking Changes & Deprecations](#breaking-changes--deprecations)
- [ESP32 Specific Notes](#esp32-specific-notes)
- [Compatibility Matrix](#compatibility-matrix)
- [Source Links](#source-links)

> Definitive reference for LVGL v9.6.x series ("The Stability Release" — final minor release of the v9 series).
> Released September 16, 2026; latest patch v9.6.1 released December 2026.
> Official docs: https://docs.lvgl.io/9.6/

## Release Timeline

| Version | Date | Type | Notes |
|---------|------|------|-------|
| v9.6.0 | 2026-09-16 | Minor (Final v9) | Stability & infrastructure release; 18–25% faster SW renderer, Kconfig SoT |
| v9.6.1 | 2026-12 | Patch | File loader hardening, SW renderer/GPU edge-case fixes, CMake & ESP-IDF build refinements |

Previous minor: v9.5 (Feb 2026). Next major: v10.0 (planned).

---

## New Features & Highlights Since v9.5

### Faster Software Renderer (18–25% Speedup)
- Rewrote core software blend and transform paths to operate **word-by-word** instead of pixel-by-pixel.
- Benchmarks measure **18%–25% lower render times** across MCU and MPU targets with **zero user config changes required** — directly benefiting ESP32, ESP32-S3, ESP32-C5/C6, and ESP32-P4.

### Automatic CMake Dependency Management
- CMake now automatically locates optional external dependencies (SDL2, `libjpeg-turbo`, `libdrm`, etc.) on the host or fetches/builds them from source when missing.

### Packaging & Ecosystem Improvements
- Streamlined **ESP Component Registry** and **PlatformIO** archives exclude test suites, docs, CMSIS packs, and demo assets — significantly reducing download and build footprint.
- Native Linux packaging support (including `apt` installable packages on Ubuntu).

---

## Configuration System Overhaul (Kconfig)

The largest architectural update in v9.6 makes **Kconfig the single source of truth** across LVGL's entire configuration tree:

- **Unified Generation:** `lv_conf_template.h`, internal default headers, and compiler bridges are auto-generated directly from `Kconfig`, preventing drift between `lv_conf.h`, ESP-IDF `menuconfig`, and `-D` compiler defines.
- **Hand-written `lv_conf.h` Still Supported:** Standalone/Arduino/PlatformIO projects continue to use `lv_conf.h`. Copy the fresh v9.6 `lv_conf_template.h` when upgrading; deprecated macro names emit compile-time warnings ahead of v10.0.
- **`LV_CONF_MINIMAL` Removed:** Replaced by preset Kconfig defconfigs (e.g., `configs/defconfigs/empty.defconfig`).
- **Custom C Includes in Kconfig:** Standard patterns such as `LV_SYSMON_USE_CUSTOM_INCLUDE` and `LV_SYSMON_CUSTOM_INCLUDE` let Kconfig-based builds (like ESP-IDF `menuconfig`) inject custom header paths cleanly without workarounds.

---

## Header Organization & API Safety

### Public vs. Private Header Split
- Public headers and internal private headers are now separated into distinct directories.
- Direct `#include` of internal files under `src/` triggers a deprecation warning (slated for removal in v10.0).
- **Recommended include:** Always use `#include <lvgl.h>` or `#include <lvgl/lvgl.h>` and public header paths only.

### Defensive Argument Validation
- Every public API function now validates arguments defensively rather than dereferencing invalid pointers unchecked, catching null/misconfigured handles cleanly during development.

### Explicit Driver Backend Flags
- Added explicit `LV_<DRIVER>_BACKEND` selection macros replacing implicit auto-detection so upgrades never silently change rendering backends.

---

## Performance & Hardware Acceleration

- **Word-by-Word SW Blender:** Automatic 18–25% speedup on all MCUs including Xtensa (ESP32/S3) and RISC-V (C3/C5/C6/P4).
- **ESP32-P4 PPA:** Full hardware 2D scaling, blending, and rotation support via `CONFIG_LV_USE_PPA=y`, `CONFIG_LV_DRAW_BUF_ALIGN=64`, and `CONFIG_LV_PPA_BURST_LENGTH`.
- **RISC-V Vector Extension:** Retained from v9.5 (`LV_DRAW_SW_ASM_RISCV_V`).
- **Arm SVE2 & Wayland DMA-BUF:** Added for embedded Linux / MPU targets alongside NEON and Helium.

---

## Breaking Changes & Deprecations

| Item | Change | Migration Path |
|------|--------|----------------|
| `LV_CONF_MINIMAL` | Removed | Use Kconfig preset defconfigs (`configs/defconfigs/empty.defconfig`) |
| Direct `#include "src/..."` private headers | Deprecated (compiler warning; removed in v10.0) | Include `<lvgl.h>` / `<lvgl/lvgl.h>` public headers only |
| `lv_obj_find_by_id()` | Deprecated | Replace with `lv_obj_find_by_name()` |
| Implicit driver backend auto-detect | Deprecated | Set explicit `LV_<DRIVER>_BACKEND` config macro |

---

## ESP32 Specific Notes

- **ESP-IDF `menuconfig` Native Parity:** Because Kconfig is now the single source of truth in v9.6, configuring LVGL in `idf.py menuconfig` maps 1:1 to every LVGL option with zero `lv_conf.h` drift.
- **Recommended `esp_lvgl_port`:** Pair with `espressif/esp_lvgl_port` **`^2.9.3`** (supports LVGL v9.6, ESP-IDF v5.5 LTS & v6.0, and hardware PPA rotation on ESP32-P4).
- **Smaller Component Downloads:** Trimmed registry package speeds up `idf.py reconfigure` and CI builds.
- **ESP32-S3 & ESP32-P4 Default Choice:** v9.6.x is the recommended stable LVGL version for all new ESP32-S3, ESP32-C5 (with PSRAM), ESP32-C61 (with PSRAM), and ESP32-P4 GUI projects.

---

## Compatibility Matrix

| Component | Minimum Version | Recommended |
|-----------|-----------------|-------------|
| ESP-IDF | v5.1 | **v5.5 LTS** or **v6.0** |
| `espressif/esp_lvgl_port` | v2.4.0 | **^2.9.3** |
| Arduino-ESP32 | v3.1.0 | **v3.3.x** |
| PlatformIO | `pioarduino` | Latest `pioarduino/platform-espressif32` |

---

## Source Links

- Release announcement: https://lvgl.io/blog/release-v9-6
- Documentation: https://docs.lvgl.io/9.6/
- GitHub releases: https://github.com/lvgl/lvgl/releases
- ESP Component Registry: https://components.espressif.com/components/lvgl/lvgl
