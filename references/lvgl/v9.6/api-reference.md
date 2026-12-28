# LVGL v9.6 API Reference (Delta & Core Patterns)

> Covers API changes, deprecations, and configuration macros introduced in LVGL v9.6.x.
> All v9.0–v9.5 core APIs (`lv_display_*`, `lv_indev_*`, `lv_subject_*`, `lv_scale_*`, blur/drop shadow, `LV_STATE_ALT`) remain backward compatible. See [../v9.5/api-reference.md](../v9.5/api-reference.md) for the full v9.x function catalog.

---

## 1. Public Header Includes (v9.6 Mandatory Pattern)

```c
// CORRECT in v9.6+ (public headers only)
#include "lvgl.h"
// or
#include <lvgl/lvgl.h>

// DEPRECATED in v9.6 (emits compiler warning; removed in v10.0)
// #include "src/core/lv_obj_private.h"
```

---

## 2. Object Lookup API Change

| Deprecated (since v9.3) | Replacement | Notes |
|-------------------------|-------------|-------|
| `lv_obj_find_by_id(parent, id)` | `lv_obj_find_by_name(parent, "name")` | Carried over from v9.3; requires `LV_USE_OBJ_NAME 1` (`CONFIG_LV_USE_OBJ_NAME=y`) |

```c
// Requires #define LV_USE_OBJ_NAME 1 (or CONFIG_LV_USE_OBJ_NAME=y in sdkconfig)
lv_obj_t * btn = lv_button_create(lv_screen_active());
lv_obj_set_name(btn, "btn_settings");

lv_obj_t * found = lv_obj_find_by_name(lv_screen_active(), "btn_settings");
```

---

## 3. Defensive Argument Validation

All public API functions in v9.6 validate input pointers and enums before dereferencing:
- Passing `NULL` to object/style/display/indev setters logs an error (when `LV_USE_LOG=1`) and returns safely instead of triggering a hard fault / Guru Meditation panic on ESP32.
- Check return values of creation/lookup helpers (`lv_display_create()`, `lv_indev_create()`, `lv_obj_find_by_name()`) when PSRAM or LVGL heap is constrained.

---

## 4. Kconfig & Configuration Macros (v9.6)

### Custom System Monitor / Idle Hook Includes (Kconfig-safe)
```ini
# sdkconfig.defaults (ESP-IDF menuconfig)
CONFIG_LV_USE_SYSMON=y
CONFIG_LV_USE_PERF_MONITOR=y
CONFIG_LV_SYSMON_USE_CUSTOM_INCLUDE=y
CONFIG_LV_SYSMON_CUSTOM_INCLUDE="my_sysmon_hooks.h"
```

### Explicit Driver Backend Selection
Instead of relying on implicit auto-detection when multiple backends are installed, set explicit backend selectors in Kconfig / `lv_conf.h`:
```c
// Example pattern: LV_<DRIVER>_BACKEND
// Check generated lv_conf_template.h or `idf.py menuconfig` -> LVGL configuration -> Drivers
```

### ESP32-P4 PPA Hardware Acceleration Kconfig
```ini
# sdkconfig.defaults.esp32p4
CONFIG_LV_USE_PPA=y
CONFIG_LV_DRAW_BUF_ALIGN=64
CONFIG_LV_PPA_BURST_LENGTH=128
```

### Minimal Footprint Builds
`LV_CONF_MINIMAL` is removed in v9.6. Start from `configs/defconfigs/empty.defconfig` or disable unused widgets/fonts explicitly in `idf.py menuconfig`.
