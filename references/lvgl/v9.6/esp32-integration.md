# LVGL v9.6 ESP32 Integration Guide (ESP-IDF v5.5 / v6.0 & Arduino v3.3)

> Modern 2026 integration guide for LVGL v9.6.x on ESP32-S3, ESP32-P4, ESP32-C5/C6/C61, and ESP32.
> Uses `espressif/esp_lvgl_port` `^2.9.3`, modern ESP-IDF v5.5/v6.0 `driver/i2c_master.h`, and `pioarduino` for PlatformIO.

---

## 1. ESP-IDF Project Setup (v5.5 LTS & v6.0)

### `main/idf_component.yml`
```yaml
dependencies:
  idf: ">=5.5.0"
  espressif/esp_lvgl_port: "^2.9.3"
  lvgl/lvgl: "^9.6.0"
  # Note: ST7789 (`esp_lcd_new_panel_st7789`) is built into ESP-IDF's `esp_lcd` component (no registry dep needed).
  # Add external panel/touch drivers from the ESP Component Registry as needed:
  espressif/esp_lcd_ili9341: "^2.0.0"
  espressif/esp_lcd_touch_gt911: "^1.1.0"
```

### `main/CMakeLists.txt` (ESP-IDF v6.0 Explicit Driver Dependencies)
```cmake
idf_component_register(
    SRCS "main.c"
    INCLUDE_DIRS "."
    REQUIRES
        esp_driver_gpio
        esp_driver_spi
        esp_driver_i2c
        esp_lcd
)
```

### Recommended `sdkconfig.defaults` (Kconfig Native in LVGL v9.6)
```ini
# Performance (high impact)
CONFIG_COMPILER_OPTIMIZATION_PERF=y
CONFIG_FREERTOS_HZ=1000

# LVGL v9.6 Core (Kconfig is now the single source of truth)
CONFIG_LV_COLOR_DEPTH_16=y
CONFIG_LV_DEF_REFR_PERIOD=10
CONFIG_LV_OBJ_STYLE_CACHE=y
CONFIG_LV_ATTRIBUTE_FAST_MEM_USE_IRAM=y
CONFIG_LV_USE_LOG=y
CONFIG_LV_LOG_LEVEL_WARN=y
```

### Additional `sdkconfig.defaults.esp32p4` (MIPI-DSI + PPA)
```ini
CONFIG_SPIRAM=y
CONFIG_SPIRAM_MODE_HEX=y
CONFIG_SPIRAM_SPEED_200M=y
CONFIG_SPIRAM_RODATA=y
CONFIG_LV_USE_PPA=y
CONFIG_LV_DRAW_BUF_ALIGN=64
CONFIG_LV_PPA_BURST_LENGTH=128
```

---

## 2. Modern I2C Touch Bus Initialization (ESP-IDF v5.5 / v6.0)

> **CRITICAL:** Legacy `driver/i2c.h` (`i2c_param_config`, `i2c_driver_install`) is deprecated/EOL in ESP-IDF v6.0 (scheduled for removal in v7.0). Always initialize the touch I2C bus with `driver/i2c_master.h`.

```c
#include "driver/i2c_master.h"
#include "esp_lcd_panel_io.h"
#include "esp_lcd_touch_gt911.h"

i2c_master_bus_handle_t touch_i2c_bus = NULL;
i2c_master_bus_config_t i2c_bus_cfg = {
    .i2c_port = I2C_NUM_0,
    .sda_io_num = GPIO_NUM_8,
    .scl_io_num = GPIO_NUM_9,
    .clk_source = I2C_CLK_SRC_DEFAULT,
    .glitch_ignore_cnt = 7,
    .flags.enable_internal_pullup = true,
};
ESP_ERROR_CHECK(i2c_new_master_bus(&i2c_bus_cfg, &touch_i2c_bus));

esp_lcd_panel_io_handle_t tp_io_handle = NULL;
esp_lcd_panel_io_i2c_config_t tp_io_cfg = ESP_LCD_TOUCH_IO_I2C_GT911_CONFIG();
tp_io_cfg.scl_speed_hz = 400000;
ESP_ERROR_CHECK(esp_lcd_new_panel_io_i2c(touch_i2c_bus, &tp_io_cfg, &tp_io_handle));

esp_lcd_touch_handle_t touch_handle = NULL;
esp_lcd_touch_config_t tp_cfg = {
    .x_max = 320,
    .y_max = 240,
    .rst_gpio_num = GPIO_NUM_NC,
    .int_gpio_num = GPIO_NUM_4,
    .levels = { .reset = 0, .interrupt = 0 },
};
ESP_ERROR_CHECK(esp_lcd_touch_new_i2c_gt911(tp_io_handle, &tp_cfg, &touch_handle));
```

---

## 3. Thread-Safe LVGL v9.6 Setup with `esp_lvgl_port` (^2.9.3)

```c
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_lvgl_port.h"
#include "lvgl.h"

void init_lvgl_ui(esp_lcd_panel_io_handle_t io_handle,
                  esp_lcd_panel_handle_t panel_handle,
                  esp_lcd_touch_handle_t touch_handle)
{
    const lvgl_port_cfg_t lvgl_cfg = ESP_LVGL_PORT_INIT_CONFIG();
    ESP_ERROR_CHECK(lvgl_port_init(&lvgl_cfg));

    const lvgl_port_display_cfg_t disp_cfg = {
        .io_handle = io_handle,
        .panel_handle = panel_handle,
        .buffer_size = 320 * 40,
        .double_buffer = true,
        .hres = 320,
        .vres = 240,
        .monochrome = false,
        .color_format = LV_COLOR_FORMAT_RGB565,
        .rotation = { .swap_xy = false, .mirror_x = false, .mirror_y = false },
        .flags = {
            .buff_dma = true,
            .swap_bytes = true, // SPI RGB565 panels typically require byte swap
        },
    };
    lv_display_t * disp = lvgl_port_add_disp(&disp_cfg);

    const lvgl_port_touch_cfg_t touch_cfg = {
        .disp = disp,
        .handle = touch_handle,
    };
    lvgl_port_add_touch(&touch_cfg);

    if (lvgl_port_lock(0)) {
        lv_obj_t * label = lv_label_create(lv_screen_active());
        lv_label_set_text(label, "LVGL v9.6 on ESP32!");
        lv_obj_center(label);
        lvgl_port_unlock();
    }
}
```

> **ESP32-P4 MIPI-DSI Note:** Use `lvgl_port_add_disp_dsi(&disp_cfg, &dsi_cfg)` (with `espressif/esp_lvgl_port` `^2.9.3`), set `dsi_cfg.flags.avoid_tearing = true` for tear avoidance, and enable `CONFIG_LVGL_PORT_ENABLE_PPA=y` (with the display `sw_rotate` flag) to accelerate rotation via PPA on MIPI-DSI panels.

---

## 4. PlatformIO (`pioarduino`) Setup for LVGL v9.6

Before building under Arduino + PlatformIO, copy LVGL v9.6's `lv_conf_template.h` into `include/lv_conf.h`, change the top `#if 0` to `#if 1`, and set `#define LV_COLOR_DEPTH 16` (Kconfig `sdkconfig.defaults` only applies to ESP-IDF builds).

```ini
[env:esp32s3_lvgl96]
platform = https://github.com/pioarduino/platform-espressif32/releases/download/stable/platform-espressif32.zip
board = esp32-s3-devkitc-1
framework = arduino
monitor_speed = 115200
build_flags =
    -DLV_CONF_INCLUDE_SIMPLE
    -I include
lib_deps =
    lvgl/lvgl@^9.6.0
    lovyan03/LovyanGFX@^1.2.0
```
